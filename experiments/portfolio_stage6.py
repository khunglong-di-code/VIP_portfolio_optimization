"""Giai đoạn 6: FF48 toàn kỳ W1–W30, 6 solver × 4 cấu hình dừng = 720 cấu hình.

    python -B -m experiments.portfolio_stage6 --run-id stage06_ff48_YYYYMMDD           # chạy mới
    python -B -m experiments.portfolio_stage6 --run-id stage06_ff48_YYYYMMDD --resume  # tiếp tục

Tái sử dụng `run_one` (GĐ5) và `model_checks`/`solver_call` (GĐ4). Mỗi cấu hình
(cửa sổ, tiêu chuẩn dừng, thuật toán) được checkpoint ngay khi xong vào
runs/<config_id>/ (row.json + arrays.npz). Resume chỉ chạy khi hash cấu hình, dữ
liệu và mã nguồn trùng với manifest; cấu hình đã xong không bị chạy lại/ghi đè.
Phân tích (bảng, hình) ở experiments/analyze_stage6.py, chỉ đọc CSV/checkpoint.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import argparse
import hashlib
import importlib
import json
import platform
import sys
from pathlib import Path

import numpy as np

from experiments.benchmark_vi import save_json, write_csv
from experiments.portfolio_data import DATASETS, load_dataset, sha256
from experiments.portfolio_stage4 import model_checks, solver_call
from experiments.portfolio_stage5 import run_one
from experiments.reference_solver import kkt_certificate, reference_solution
from experiments.rolling_window import make_windows, slice_window
from portfolio_model import PortfolioProblem

CODE_FILES = ("FBM.py", "MFBSM_Tseng.py", "MFBSM_Tseng_LS.py", "RMFBSM.py", "IRFBSM.py", "IRFBSM_relaxed_mu.py",
              "common_libs.py", "stopping_criteria.py", "portfolio_model.py", "portfolio_metrics.py",
              "experiments/portfolio_data.py", "experiments/reference_solver.py", "experiments/rolling_window.py",
              "experiments/portfolio_stage4.py", "experiments/portfolio_stage5.py", "experiments/portfolio_stage6.py",
              "experiments/benchmark_vi.py")


def fingerprint(config_path, config):
    return dict(config_sha256=hashlib.sha256(Path(config_path).read_bytes()).hexdigest(),
                data_sha256={d: sha256(DATASETS[d][0]) for d in config["datasets"]},
                code_sha256={f: sha256(f) for f in CODE_FILES})


def config_id(dataset, window_id, stop_name, algorithm):
    return f"{dataset}_{window_id}_{stop_name}_{algorithm}"


def kkt_sensitivity(x, P, thresholds):
    out = {}
    for t in thresholds:
        k = kkt_certificate(x, P.R, P.mean_returns, P.rho, support_tol=t)
        tag = f"{t:.0e}"
        out.update({f"kkt_stat_{tag}": k["stationarity"], f"kkt_dual_{tag}": k["dual_feasibility"],
                    f"kkt_comp_{tag}": k["complementarity"], f"kkt_support_{tag}": k["support_size"]})
    return out


def prepare(root, config, config_path, resume):
    fp = fingerprint(config_path, config)
    manifest_path = root / "manifest.json"
    if root.exists():
        if not resume:
            raise SystemExit(f"{root} đã tồn tại; dùng --resume hoặc run-id mới (không ghi đè).")
        old = json.loads(manifest_path.read_text(encoding="utf-8"))
        if old["fingerprint"] != fp:
            diff = [k for k in fp if fp[k] != old["fingerprint"].get(k)]
            raise SystemExit(f"Hash khác manifest ({diff}); không resume để tránh trộn kết quả.")
        return
    if resume:
        raise SystemExit(f"{root} chưa tồn tại; không có gì để resume.")
    (root / "runs").mkdir(parents=True)
    save_json(root / "config.json", config)
    save_json(manifest_path, dict(fingerprint=fp, python=sys.version, platform=platform.platform(),
                                  numpy=np.__version__, scipy=importlib.import_module("scipy").__version__,
                                  cvxpy=importlib.import_module("cvxpy").__version__,
                                  threads={k: os.environ.get(k) for k in
                                           ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}))


def run_window(root, config, ds, w, returns, mask, log=print):
    """Chạy (hoặc bỏ qua phần đã checkpoint) mọi cấu hình của một cửa sổ."""
    wdir = root / "windows" / f"{ds}_{w.window_id}"
    s = slice_window(returns, w, mask)
    P = PortfolioProblem(s["R_train"], lambda_reg=config["lambda_reg"], asset_ids=tuple(returns.columns))
    if not (wdir / "reference.json").exists():
        wdir.mkdir(parents=True, exist_ok=True)
        ref = reference_solution(P.R, P.mean_returns, P.rho)
        checks = model_checks(P, np.random.default_rng(int(w.window_id[1:])))
        info = dict(dataset=ds, **w.__dict__, filled_train=s["filled_train"], filled_test=s["filled_test"],
                    rank_R=ref["rank_R"], ref_unique=ref["unique"], ref_solver=ref["best"]["solver"],
                    ref_kkt_max_error=ref["best"]["kkt_max_error"], ref_solver_agreement_inf=ref["solver_agreement_inf"],
                    ref_objective_spread=ref["objective_spread"], f_star=ref["best"]["objective"],
                    **{f"check_{k}": v for k, v in checks.items()},
                    **{f"ref_{c['solver']}_kkt_{k}": v for c in ref["candidates"] for k, v in c["kkt"].items() if k != "nu"},
                    **{f"ref_{k}": v for k, v in kkt_sensitivity(ref["best"]["x"], P, config["kkt_support_thresholds"]).items()})
        np.savez(wdir / "reference.npz", x_star=ref["best"]["x"], asset_ids=np.array(P.asset_ids),
                 R_test=s["R_test"], test_months=np.array(s["test_months"]))
        save_json(wdir / "reference.json", info)  # ghi cuối cùng: đánh dấu hoàn tất
    info = json.loads((wdir / "reference.json").read_text(encoding="utf-8"))
    x_star = np.load(wdir / "reference.npz")["x_star"]
    ref = dict(best=dict(x=x_star, objective=info["f_star"]))
    done = 0
    for stop in config["stopping_runs"]:
        for alg in config["algorithms"]:
            cdir = root / "runs" / config_id(ds, w.window_id, stop["name"], alg)
            if (cdir / "row.json").exists():
                done += 1
                continue
            row, x_raw, x_port, r = run_one(P, s["R_test"], alg, config, stop, ref, repeats=config["timing_repeats"])
            row.update(kkt_sensitivity(x_port, P, config["kkt_support_thresholds"]))
            row = dict(dataset=ds, **w.__dict__, config_id=cdir.name, filled_train=s["filled_train"], **row)
            cdir.mkdir(parents=True, exist_ok=True)
            np.savez(cdir / "arrays.npz", x_raw=x_raw, x_portfolio=x_port, oos_returns=r)
            save_json(cdir / "row.json", row)  # ghi cuối cùng: checkpoint hoàn tất
            log(f"[run] {ds} {w.window_id} {stop['name']:10s} {alg:18s} it={row['iterations']:>6} "
                f"{row['status']} official={row['official']} wall={row['wall_seconds_median']:.2f}s")
    # Lịch sử hội tụ cho cửa sổ đại diện (chọn trước): không tính vào benchmark thời gian.
    if w.window_id in config["representative_windows"] and not (wdir / "history.csv").exists():
        stop = next(st for st in config["stopping_runs"] if st["name"] == config["history_stop_run"])
        hist_rows = []
        for alg in config["algorithms"]:
            res, _ = solver_call(P, alg, config, stop, record_history=True)
            for k, v in res["stopping_residual_history"].items():
                hist_rows.append(dict(dataset=ds, window_id=w.window_id, algorithm=alg, k=k,
                                      time=res["time_history"].get(k), gamma_used=res["gamma_used_history"].get(k),
                                      gamma_next=res["gamma_next_history"].get(k), L=P.L, **v))
        write_csv(wdir / "history.csv", hist_rows)
    return done


def collect(root):
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "runs").glob("*/row.json"))]
    refs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root / "windows").glob("*/reference.json"))]
    return rows, refs


def export(root, config, windows, returns_by_ds):
    """Ghi CSV gộp từ checkpoint (tái lập được hoàn toàn từ runs/ và windows/)."""
    rows, refs = collect(root)
    write_csv(root / "runs.csv", rows)
    write_csv(root / "failures.csv", [r for r in rows if not r["official"]])
    write_csv(root / "reference_checks.csv", refs)
    ret_rows, weight_rows = [], []
    for r in rows:
        a = np.load(root / "runs" / r["config_id"] / "arrays.npz")
        months = [str(m) for m in np.load(root / "windows" / f"{r['dataset']}_{r['window_id']}" / "reference.npz")["test_months"]]
        ret_rows += [dict(dataset=r["dataset"], window_id=r["window_id"], month=m, stop_run=r["stop_run"],
                          algorithm=r["algorithm"], official=r["official"], oos_return=float(v))
                     for m, v in zip(months, a["oos_returns"])]
        ids = returns_by_ds[r["dataset"]].columns
        for kind in ("x_raw", "x_portfolio"):
            weight_rows.append(dict(dataset=r["dataset"], window_id=r["window_id"], stop_run=r["stop_run"],
                                    algorithm=r["algorithm"], kind=kind, **dict(zip(ids, map(float, a[kind])))))
    for ref in refs:
        z = np.load(root / "windows" / f"{ref['dataset']}_{ref['window_id']}" / "reference.npz")
        ids = returns_by_ds[ref["dataset"]].columns
        for name, x in (("reference", z["x_star"]), ("1/N", np.full(len(ids), 1 / len(ids)))):
            ret_rows += [dict(dataset=ref["dataset"], window_id=ref["window_id"], month=str(m), stop_run="-",
                              algorithm=name, official=True, oos_return=float(v))
                         for m, v in zip(z["test_months"], z["R_test"] @ x)]
            weight_rows.append(dict(dataset=ref["dataset"], window_id=ref["window_id"], stop_run="-",
                                    algorithm=name, kind="target", **dict(zip(ids, map(float, x)))))
    write_csv(root / "oos_returns.csv", ret_rows)
    write_csv(root / "weights.csv.gz", weight_rows)
    hist = []
    for p in sorted((root / "windows").glob("*/history.csv")):
        import csv
        with open(p, encoding="utf-8") as fh:
            hist += list(csv.DictReader(fh))
    write_csv(root / "history_representative.csv.gz", hist)
    expected = len(windows) * len(config["stopping_runs"]) * len(config["algorithms"]) * len(config["datasets"])
    save_json(root / "complete.json", dict(stage=6, configurations=len(rows), expected=expected,
                                           windows=len(refs), complete=len(rows) == expected))
    return len(rows), expected


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", default="configs/stage_06.json")
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    root = Path("results") / args.run_id
    prepare(root, config, args.config, args.resume)
    rc = config["rolling"]
    windows = make_windows(rc["first_train"], rc["last_test"], rc["train_months"], rc["test_months"], rc["stride"])
    assert len(windows) == rc["n_windows"] == 30
    returns_by_ds = {}
    for ds in config["datasets"]:
        returns, mask, _ = load_dataset(ds)
        returns_by_ds[ds] = returns
        for w in windows:
            run_window(root, config, ds, w, returns, mask, log=lambda m: print(m, flush=True))
    n, expected = export(root, config, windows, returns_by_ds)
    print(f"[done] {n}/{expected} cấu hình", flush=True)


if __name__ == "__main__":
    main()
