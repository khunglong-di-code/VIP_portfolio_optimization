"""GĐ1 pilot: W01 của FF48 và FF100, sáu solver × {successive, vip}, Brodie, Naive.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    .venv/bin/python -B -m new.src.pilot --run-id pilot_W01_YYYYMMDD

Chạy từ gốc repository. Không ghi đè run đã có. Ghim tiến trình vào CPU 0 (P-core, D7).
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import csv
import gzip
import hashlib
import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from new.src import metrics as mt
from new.src import portfolio as pf
from new.src import rolling as rl

ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "new"
CONFIG = NEW / "configs" / "experiment.json"
OLD_FF48 = ROOT / "results" / "stage06_ff48_20261211"
OLD_STOP = {"successive": "case1_1e-5", "vip": "case3_1e-5"}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: json.dumps(v) if isinstance(v, (list, dict)) else v for k, v in r.items()})


def full_vector(wd, x):
    s = pd.Series(0.0, index=wd.assets_all)
    s[wd.assets] = x
    return s


def weights_for(wd, params):
    """Toàn bộ bước tạo trọng số chỉ dùng R_train (dùng cho kiểm tra không rò rỉ)."""
    P = pf.problem(wd.R_train, params)
    ref = pf.reference(P)
    out = {}
    for m in ("IRFBSM_relaxed_mu",):
        for s in ("successive", "vip"):
            res, _ = pf.call_solver(P, m, s, params)
            out[(m, s)] = P.project(res["x"])
    from experiments.brodie_lars import brodie_wpos
    out[("Brodie", "lars_exact")] = brodie_wpos(wd.R_train)["w"]
    return out, ref


def c0_check(P, params, stop_id):
    """c=0 phải tái tạo IRFBSM gốc từng iterate và từng gamma (so sánh bằng tuyệt đối)."""
    its = range(1, params["max_iter"] + 1)
    a, _ = pf.call_solver(P, "IRFBSM", stop_id, params, iter_list=its)
    b, _ = pf.call_solver(P, "IRFBSM_relaxed_mu", stop_id, params, iter_list=its, overrides=dict(c=0.0))
    same_x = a["iterations"] == b["iterations"] and all(np.array_equal(a["res"][k], b["res"][k]) for k in a["res"])
    same_g = a["gamma_next_history"] == b["gamma_next_history"]
    return dict(stop_id=stop_id, iterations_irfbsm=a["iterations"], iterations_c0=b["iterations"],
                identical_iterates=bool(same_x), identical_gamma=bool(same_g), n_compared=len(a["res"]))


def history_rows(P, wd, params):
    """Lượt riêng (không đo thời gian) ghi lịch sử VIP cho mọi solver, cắt tại vòng dừng."""
    rows = []
    for m in pf.SOLVER_IDS:
        res, _ = pf.call_solver(P, m, "vip", params, record_history=True)
        h = res["stopping_residual_history"]
        for k in sorted(h):
            rows.append(dict(dataset=wd.dataset, window_id=wd.window_id, method_id=m, stop_id="vip", k=k,
                             residual_vip=h[k]["r_vi"], residual_successive=h[k]["r_x"], residual_feas=h[k]["r_feas"],
                             gamma_k=res["gamma_used_history"].get(k)))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--repeats", type=int, default=None)
    args = ap.parse_args(argv)
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {0})
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    params = config["solver_params"]
    repeats = args.repeats or config["timing"]["repeats"]
    out = NEW / "results" / "pilot" / args.run_id
    if out.exists():
        raise SystemExit(f"{out} đã tồn tại; dùng run-id mới (không ghi đè).")
    out.mkdir(parents=True)
    (out / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    code = {str(p.relative_to(ROOT)): sha(p) for p in sorted((NEW / "src").glob("*.py"))}
    w01 = rl.windows(config["rolling"])[0]

    win_rows, run_rows, weight_rows, ret_rows, hist_rows, ref_rows, checks = [], [], [], [], [], [], {}
    for ds in config["data"]["datasets"]:
        returns, mask, info = rl.load(ds, ROOT)
        wd = rl.slice_window(returns, mask, ds, w01)
        P = pf.problem(wd.R_train, params)
        ref = pf.reference(P)
        win_rows.append(dict(dataset=ds, window_id=wd.window_id, train_start=wd.train_start, train_end=wd.train_end,
                             test_start=wd.test_start, test_end=wd.test_end, N=P.n, T=P.T, rho=P.rho, L=P.L,
                             sentinel_train_all=wd.sentinel_train_all, sentinel_test_used=wd.sentinel_test_used,
                             excluded_assets=wd.excluded, rank_R=ref["rank_R"]))
        ref_rows.append(dict(dataset=ds, window_id=wd.window_id, solver=ref["best"].get("solver"),
                             objective=ref["best"]["objective"], kkt_max_error=ref["best"]["kkt_max_error"],
                             solver_agreement_inf=ref["solver_agreement_inf"], objective_spread=ref["objective_spread"],
                             rank_R=ref["rank_R"], unique_by_rank=ref["unique"], seconds=ref["seconds"],
                             n_active=mt.n_active(ref["best"]["x"], params["active_threshold"])))
        weights = {}
        for s in ("successive", "vip"):
            for m in pf.SOLVER_IDS:
                row, x_raw, x_used = pf.run_solver(P, m, s, params, ref, repeats)
                row.update(dataset=ds, window_id=wd.window_id, N=P.n,
                           n_active=mt.n_active(x_used, params["active_threshold"]))
                run_rows.append(row)
                weights[(m, s)] = (x_raw, x_used)
                print(f"{ds} {s:10s} {m:18s} it={row['iterations']:6d} cpu={row['cpu_seconds']:.3f}s "
                      f"opt={row['optimal_verified']} rVIP={row['residual_vip']:.2e}", flush=True)
        brow, w_b = pf.run_brodie(wd.R_train, P, ref, repeats)
        brow.update(dataset=ds, window_id=wd.window_id, N=P.n, n_active=mt.n_active(w_b, params["active_threshold"]))
        run_rows.append(brow)
        weights[("Brodie", "lars_exact")] = (w_b, w_b)
        weights[("Naive", "none")] = (P.x_equal, P.x_equal)

        for (m, s), (x_raw, x_used) in weights.items():
            fr, fu, fref = full_vector(wd, x_raw), full_vector(wd, x_used), full_vector(wd, ref["best"]["x"])
            for a in wd.assets_all:
                weight_rows.append(dict(dataset=ds, window_id=wd.window_id, method_id=m, stop_id=s, asset=a,
                                        in_universe=a in wd.assets, weight_raw=fr[a], weight_used=fu[a],
                                        weight_reference=fref[a]))
            r = mt.buy_and_hold_returns(wd.R_test, x_used)
            for month, v in zip(wd.test_months, r):
                ret_rows.append(dict(date=month, dataset=ds, window_id=wd.window_id, method_id=m, stop_id=s,
                                     return_gross=v, valid=True, rebalancing="buy_and_hold_12m"))

        # Kiểm tra pilot
        chk = {}
        chk["c0"] = [c0_check(P, params, s) for s in ("successive", "vip")]
        # Không rò rỉ: thay toàn bộ test bằng số ngẫu nhiên và mask test bằng True; trọng số phải giữ nguyên.
        rng = np.random.default_rng(20261212)
        r2, m2 = returns.copy(), mask.copy()
        te = pd.period_range(w01.test_start, w01.test_end, freq="M")
        r2.loc[te] = rng.normal(0, 0.2, size=r2.loc[te].shape)
        m2.loc[te] = True
        wd2 = rl.slice_window(r2, m2, ds, w01)
        w_a, _ = weights_for(wd, params)
        w_b2, _ = weights_for(wd2, params)
        chk["no_leakage"] = dict(same_universe=wd.assets == wd2.assets,
                                 identical_weights=all(np.array_equal(w_a[k], w_b2[k]) for k in w_a),
                                 compared=[f"{m}|{s}" for m, s in w_a])
        # Bảo toàn tài sản: tổng trọng số used = 1, không âm
        chk["weights_used"] = {f"{m}|{s}": dict(sum_minus_1=float(xu.sum() - 1), min=float(xu.min()))
                               for (m, s), (_, xu) in weights.items()}
        if ds == "FF48":
            old = pd.read_csv(OLD_FF48 / "runs.csv")
            old = old[old.window_id == "W1"]
            reg = []
            for r_ in run_rows:
                if r_["dataset"] == ds and r_["method_id"] in pf.SOLVER_IDS:
                    o = old[(old.algorithm == r_["method_id"]) & (old.stop_run == OLD_STOP[r_["stop_id"]])].iloc[0]
                    reg.append(dict(method=r_["method_id"], stop=r_["stop_id"], new=r_["iterations"],
                                    old=int(o.iterations), equal=r_["iterations"] == int(o.iterations)))
            chk["regression_stage06_iterations"] = reg
        else:
            chk["regression_stage06_iterations"] = "not comparable: D1 universe (N differs from old fill-zero run)"
        chk["oos"] = {f"{m}|{s}": mt.performance(mt.buy_and_hold_returns(wd.R_test, xu))
                      for (m, s), (_, xu) in weights.items()}
        checks[ds] = chk
        hist_rows += history_rows(P, wd, params)

    write_csv(out / "windows.csv", win_rows)
    write_csv(out / "runs.csv", run_rows)
    write_csv(out / "weights.csv", weight_rows)
    write_csv(out / "returns_oos.csv", ret_rows)
    write_csv(out / "reference.csv", ref_rows)
    hist = pd.DataFrame(hist_rows)
    with gzip.open(out / "history.csv.gz", "wt", encoding="utf-8") as f:
        hist.to_csv(f, index=False)
    (out / "checks.json").write_text(json.dumps(checks, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
    (out / "timing_protocol.json").write_text(json.dumps(dict(
        measure="median of 3 x time.process_time inside solver (SolverMonitor: loop + stopping checks + final diagnostics)",
        wall="perf_counter, same scope", workers=1, affinity="CPU 0 (P-core, 4.5 GHz)",
        blas_threads=1, excluded=["data loading", "reference solver", "projection of x_raw", "history run", "plotting"],
        brodie="process_time around brodie_wpos (LARS breakpoints, not iterations)",
        cpu=platform.processor() or platform.machine()), indent=2), encoding="utf-8")
    (out / "complete.json").write_text(json.dumps(dict(
        stage="new-GD1-pilot", run_id=args.run_id, status="complete", config_sha256=sha(CONFIG),
        code_sha256=code, data_sha256={d: sha(ROOT / config["data"]["files"][d]) for d in config["data"]["datasets"]},
        python=sys.version, platform=platform.platform(), numpy=np.__version__), indent=2), encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
