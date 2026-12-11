"""So sánh Our / Brodie w_pos / Naive và kiểm định JK–Memmel, LW Boot-TS."""
import os

THREAD_VARIABLES = ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS",
                    "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS")
for variable in THREAD_VARIABLES:
    os.environ[variable] = "1"

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict
import fcntl
import json
from pathlib import Path
import sys

import numpy as np
import scipy

from experiments.brodie_lars import BrodieError, brodie_wpos, kkt_nonneg
from experiments.ledoit_wolf_2008 import lw_test
from experiments.portfolio_data import DATASETS, load_dataset, sha256
from experiments.rolling_window import make_windows, slice_window
from experiments.stage8_tools import holm, jobson_korkie_memmel, net_returns
import portfolio_metrics as pm


CONFIG = Path("configs/stage_10_b2.json")
CODE = (
    __file__, "experiments/brodie_lars.py", "experiments/ledoit_wolf_2008.py",
    "experiments/portfolio_data.py", "experiments/rolling_window.py",
    "experiments/stage8_tools.py", "portfolio_metrics.py",
)
OUR, BRODIE, NAIVE = "Our Alg.", "Brodie's Alg.", "Naive"
BENCHMARKS = (BRODIE, NAIVE)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path, payload):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                   encoding="utf-8")
    tmp.replace(path)


def write_table(path, rows):
    import pandas as pd

    tmp = path.with_suffix(".tmp")
    pd.DataFrame(rows).to_csv(tmp, index=False)
    tmp.replace(path)


def source_paths(dataset, window, cfg):
    history = Path(cfg["history"][dataset])
    key = f"{dataset}_{window.window_id}"
    reference = history / "windows" / key
    ours = history / "runs" / f"{key}_{cfg['our_run']}"
    return reference / "reference.json", reference / "reference.npz", ours / "row.json", ours / "arrays.npz"


def manifest(cfg, windows):
    paths = {CONFIG, *(Path(path).resolve().relative_to(Path.cwd()) for path in CODE)}
    for dataset in cfg["history"]:
        paths.add(Path(DATASETS[dataset][0]))
        for window in windows:
            paths.update(source_paths(dataset, window, cfg))
    return dict(stage=cfg["stage"], sha256={str(path): sha256(path) for path in sorted(paths)},
                python=sys.version.split()[0], numpy=np.__version__, scipy=scipy.__version__,
                threads={key: os.environ[key] for key in THREAD_VARIABLES})


def brodie_checkpoint(path, R, x_ref, f_ref, cfg):
    if path.exists():
        return read_json(path)
    try:
        result = brodie_wpos(R)
        w = result.pop("w")
        kkt = kkt_nonneg(R, w)
        passed = (min(w) >= -cfg["negative_tol"]
                  and max(result["budget_err"], result["return_err"]) <= cfg["equality_tol"]
                  and max(kkt["stationarity"], kkt["dual_feas"], kkt["primal"]) <= cfg["kkt_tol"])
        entry = dict(status="ok" if passed else "kkt_failed", w=w.tolist(), **result,
                     **kkt, objective_gap=kkt["objective"] - f_ref,
                     distance_l1=float(np.abs(w - x_ref).sum()),
                     distance_inf=float(np.abs(w - x_ref).max()),
                     train_return_diff_inf=float(np.abs(R @ (w - x_ref)).max()))
    except (BrodieError, np.linalg.LinAlgError) as exc:
        entry = dict(status="solver_error", error=str(exc))
    write_json(path, entry)
    return entry


def dataset_outputs(dataset, windows, cfg, out):
    returns, mask, info = load_dataset(dataset)
    assets = list(returns.columns)
    weights = {name: [] for name in (OUR, BRODIE, NAIVE)}
    monthly, matrices, checks, weight_rows = [], [], [], []
    for window in windows:
        s = slice_window(returns, window, mask)
        ref_json, ref_npz, our_json, our_npz = source_paths(dataset, window, cfg)
        meta = read_json(ref_json)
        if any(meta[key] != value for key, value in asdict(window).items()):
            raise ValueError(f"{ref_json}: lịch khác cấu hình B2.")
        with np.load(ref_npz) as ref:
            np.testing.assert_array_equal(assets, ref["asset_ids"])
            np.testing.assert_array_equal(s["test_months"], ref["test_months"])
            np.testing.assert_array_equal(s["R_test"], ref["R_test"])
            x_ref = ref["x_star"]
        if not read_json(our_json)["official"]:
            raise ValueError(f"{our_json}: lượt Our Alg. chưa đạt chuẩn.")
        with np.load(our_npz) as our:
            x_our = our["x_portfolio"]
            np.testing.assert_allclose(pm.oos_returns(s["R_test"], x_our), our["oos_returns"],
                                       rtol=0, atol=1e-14)
        key = f"{dataset}_{window.window_id}"
        check = brodie_checkpoint(out / "windows" / f"{key}.json", s["R_train"],
                                  x_ref, meta["f_star"], cfg["brodie"])
        checks.append(dict(dataset=dataset, **asdict(window), filled_train=s["filled_train"],
                           filled_test=s["filled_test"], ref_unique=meta["ref_unique"],
                           **{k: v for k, v in check.items() if k not in {"events", "support", "w"}}))
        per_window = {OUR: x_our, NAIVE: np.full(len(assets), 1 / len(assets))}
        if check["status"] == "ok":
            per_window[BRODIE] = np.array(check["w"])
        for name, x in per_window.items():
            weights[name].append(x)
            weight_rows.extend(dict(dataset=dataset, window_id=window.window_id, strategy=name,
                                    asset=asset, weight=float(value)) for asset, value in zip(assets, x))
        monthly.extend(s["test_months"])
        matrices.append(s["R_test"])

    summaries, cost_rows, series_rows, paired = [], [], [], {}
    for name, xs in weights.items():
        if len(xs) != len(windows):
            summaries.append(dict(dataset=dataset, strategy=name, status="incomplete",
                                  valid_windows=len(xs)))
            continue
        summary, gross = pm.portfolio_summary(xs, matrices)
        paired[name] = gross
        summaries.append(dict(dataset=dataset, strategy=name, status="ok", valid_windows=len(xs), **summary))
        targets = np.repeat(np.asarray(xs), [len(R) for R in matrices], axis=0)
        R = np.vstack(matrices)
        for bps in cfg["cost_bps"]:
            net, tau = net_returns(targets, R, bps / 10000)
            cost_rows.append(dict(dataset=dataset, strategy=name, cost_bps=bps, **pm.performance(net),
                                  trading_turnover_total=float(tau.sum())))
            series_rows.extend(dict(dataset=dataset, strategy=name, month=month, cost_bps=bps,
                                    gross_return=g, net_return=n, wealth=wealth, trading_turnover=t)
                               for month, g, n, wealth, t in zip(monthly, gross, net, pm.wealth_path(net), tau))
    return info, checks, weight_rows, summaries, cost_rows, series_rows, paired


def test_pair(ours, other, settings):
    if other is None:
        return dict(jk=dict(status="incomplete", p_value=None), lw=dict(status="incomplete", p_value=None))
    lw = lw_test(ours, other, **settings)
    if lw["max_abs_diff"] <= settings["identical_tol"]:
        jk = dict(status="identical", p_value=None)
    elif lw["status"] == "zero_volatility":
        jk = dict(status="zero_volatility", p_value=None)
    else:
        with np.errstate(invalid="ignore", divide="ignore"):
            jk = jobson_korkie_memmel(ours, other)
        if np.isfinite(jk["p_value"]) and np.isfinite(jk["z"]):
            jk["status"] = "ok"
        else:
            identical = jk["corr"] >= 1 and pm.performance(ours)["sharpe_m_over_sigma"] == (
                pm.performance(other)["sharpe_m_over_sigma"])
            jk = dict(status="identical" if identical else "undefined_standard_error", p_value=None)
    return dict(jk=jk, lw=lw, max_abs_return_diff=lw["max_abs_diff"],
                delta_m_over_sigma=pm.performance(ours)["sharpe_m_over_sigma"]
                - pm.performance(other)["sharpe_m_over_sigma"])


def inference(paired, out, cfg, workers):
    rows = {}
    with ProcessPoolExecutor(max_workers=workers) as pool:
        pending = {}
        for dataset, series in paired.items():
            for benchmark in BENCHMARKS:
                tag = "brodie" if benchmark == BRODIE else "naive"
                path = out / "tests" / f"{dataset}_{tag}.json"
                key = dataset, benchmark
                if path.exists():
                    rows[key] = read_json(path)
                else:
                    pending[pool.submit(test_pair, series[OUR], series.get(benchmark), cfg["lw"])] = key, path
        for future in as_completed(pending):
            key, path = pending[future]
            rows[key] = future.result()
            write_json(path, rows[key])
            print(f"{key[0]} / {key[1]}: LW {rows[key]['lw']['status']}", flush=True)
    keys = sorted(rows)
    result = [dict(dataset=key[0], benchmark=key[1],
                   **{k: v for k, v in rows[key].items() if k not in {"jk", "lw"}}) for key in keys]
    for method in ("jk", "lw"):
        pvalues = [rows[key][method]["p_value"] for key in keys]
        # Giữ họ bốn giả thuyết đã định; ô NA vẫn để trống khi công bố.
        adjusted = holm([1 if p is None else p for p in pvalues])
        for key, row, p, adj in zip(keys, result, pvalues, adjusted):
            row.update({f"{method}_{k}": v for k, v in rows[key][method].items() if k != "coverage"})
            row[f"{method}_p_holm"] = None if p is None else float(adj)
    return result


def run(out, cfg, windows, workers):
    outputs = {dataset: dataset_outputs(dataset, windows, cfg, out) for dataset in cfg["history"]}
    for column, filename in enumerate(("window_checks.csv", "weights.csv", "summary.csv",
                                       "cost_summary.csv", "oos_monthly.csv"), start=1):
        write_table(out / filename, [row for tables in outputs.values() for row in tables[column]])
    write_json(out / "data_manifest.json", {dataset: tables[0] for dataset, tables in outputs.items()})
    valid = {dataset: sum(row["status"] == "ok" for row in tables[1])
             for dataset, tables in outputs.items()}
    print(f"Brodie W1–W30: {valid}", flush=True)
    tests = inference({dataset: tables[-1] for dataset, tables in outputs.items()}, out, cfg, workers)
    write_table(out / "tests.csv", tests)
    status = "ok" if all(n == len(windows) for n in valid.values()) else "incomplete"
    write_json(out / "complete.json", dict(stage=cfg["stage"], status=status, brodie_windows=valid,
                                          n_comparisons=len(tests), workers=workers))
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--workers", type=int, choices=range(1, 11), default=4)
    args = parser.parse_args()
    if Path(args.run_id).name != args.run_id or args.run_id in {"", ".", ".."}:
        parser.error("run-id phải là tên thư mục đơn.")
    cfg, windows = read_json(CONFIG), make_windows()
    signature = manifest(cfg, windows)
    out = Path("results") / args.run_id
    try:
        if not args.resume:
            out.mkdir()
        with (out / ".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            if args.resume:
                if read_json(out / "manifest.json") != signature:
                    raise SystemExit("Hash hoặc môi trường khác manifest.")
                if (out / "complete.json").exists():
                    print(f"Run đã có kết quả tại {out}.")
                    return int(read_json(out / "complete.json")["status"] != "ok")
            else:
                write_json(out / "manifest.json", signature)
                write_json(out / "config.json", cfg)
            (out / "windows").mkdir(exist_ok=True)
            (out / "tests").mkdir(exist_ok=True)
            return int(run(out, cfg, windows, args.workers) != "ok")
    except FileExistsError:
        parser.error(f"{out} đã tồn tại. Dùng --resume hoặc run-id mới.")
    except BlockingIOError:
        parser.error(f"{out} đang có tiến trình giữ khóa.")


if __name__ == "__main__":
    raise SystemExit(main())
