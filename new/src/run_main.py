"""GĐ2: thực nghiệm chính W01–W30 trên FF48 và FF100.

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    .venv/bin/python -B -m new.src.run_main --run-id gd2_YYYYMMDD [--resume]

Mỗi tác vụ = (bộ dữ liệu, cửa sổ): nghiệm tham chiếu, 6 solver × {successive, vip} (3 lần đo
CPU, lấy trung vị), Brodie LARS (KKT), Naive. Checkpoint từng tác vụ vào
new/results/<dataset>/<run_id>/checkpoints/. Resume chỉ khi hash config/code/data trùng.
Lịch sử VIP W30 chạy riêng, không đo thời gian. Tối đa 4 worker, mỗi worker ghim một
P-core (CPU 0, 2, 4, 6), BLAS 1 luồng (D7).
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import gzip
import hashlib
import json
import multiprocessing as mp
import platform
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from new.src import metrics as mt
from new.src import portfolio as pf
from new.src import rolling as rl

ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "new"
CONFIG = NEW / "configs" / "experiment.json"
P_CORES = (0, 2, 4, 6)
OLD_CODE = ("FBM.py", "MFBSM_Tseng.py", "MFBSM_Tseng_LS.py", "RMFBSM.py", "IRFBSM.py", "IRFBSM_relaxed_mu.py",
            "common_libs.py", "stopping_criteria.py", "portfolio_model.py", "experiments/portfolio_data.py",
            "experiments/rolling_window.py", "experiments/reference_solver.py", "experiments/brodie_lars.py",
            "experiments/benchmark_vi.py")
STOPS = ("successive", "vip")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def fingerprint(config):
    return dict(config_sha256=sha(CONFIG),
                data_sha256={d: sha(ROOT / config["data"]["files"][d]) for d in config["data"]["datasets"]},
                code_sha256={str(p.relative_to(ROOT)): sha(p) for p in sorted((NEW / "src").glob("*.py"))}
                | {f: sha(ROOT / f) for f in OLD_CODE})


def _init_worker(q):
    cpu = q.get()
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {cpu})
    os.environ["NEW_WORKER_CPU"] = str(cpu)


def _clean(v):
    if isinstance(v, (np.floating,)):
        return float(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, np.bool_):
        return bool(v)
    return v


def window_task(args):
    """Một (dataset, window): trả về dict JSON-able để checkpoint."""
    ds, wid, config, out_dir = args
    ck = Path(out_dir) / "checkpoints" / f"{wid}.json"
    if ck.exists():
        return str(ck), "skipped"
    params = config["solver_params"]
    repeats = int(config["timing"]["repeats"])
    returns, mask, _ = rl.load(ds, ROOT)
    w = next(x for x in rl.windows(config["rolling"]) if x.window_id == wid)
    wd = rl.slice_window(returns, mask, ds, w)
    P = pf.problem(wd.R_train, params)
    ref = pf.reference(P)
    cpu = os.environ.get("NEW_WORKER_CPU")
    runs, weights = [], {}
    for s in STOPS:
        for m in pf.SOLVER_IDS:
            row, x_raw, x_used = pf.run_solver(P, m, s, params, ref, repeats)
            row.update(dataset=ds, window_id=wid, N=P.n, worker_cpu=cpu,
                       n_active=mt.n_active(x_used, params["active_threshold"]))
            runs.append({k: _clean(v) for k, v in row.items()})
            weights[f"{m}|{s}"] = dict(raw=x_raw.tolist(), used=x_used.tolist())
    brow, w_b = pf.run_brodie(wd.R_train, P, ref, repeats)
    brow.update(dataset=ds, window_id=wid, N=P.n, worker_cpu=cpu,
                n_active=mt.n_active(w_b, params["active_threshold"]),
                kkt_pass=bool(max(brow["kkt_stationarity"], brow["kkt_dual"], brow["kkt_primal"]) < 1e-8))
    runs.append({k: _clean(v) for k, v in brow.items()})
    weights["Brodie|lars_exact"] = dict(raw=w_b.tolist(), used=w_b.tolist())
    weights["Naive|none"] = dict(raw=P.x_equal.tolist(), used=P.x_equal.tolist())
    weights["Reference|ref"] = dict(raw=ref["best"]["x"].tolist(), used=ref["best"]["x"].tolist())
    # Không rò rỉ (cấu trúc): thay test bằng số ngẫu nhiên + mask test = True -> universe, R_train giữ nguyên.
    rng = np.random.default_rng(20261212)
    te = pd.period_range(w.test_start, w.test_end, freq="M")
    r2, m2 = returns.copy(), mask.copy()
    r2.loc[te] = rng.normal(0, 0.2, size=r2.loc[te].shape)
    m2.loc[te] = True
    wd2 = rl.slice_window(r2, m2, ds, w)
    leak_ok = bool(wd2.assets == wd.assets and np.array_equal(wd2.R_train, wd.R_train))
    out = dict(
        window=dict(dataset=ds, window_id=wid, train_start=wd.train_start, train_end=wd.train_end,
                    test_start=wd.test_start, test_end=wd.test_end, N=P.n, T=P.T, rho=P.rho, L=P.L,
                    sentinel_train_all=wd.sentinel_train_all, sentinel_test_used=wd.sentinel_test_used,
                    excluded_assets=wd.excluded, rank_R=ref["rank_R"], no_leakage_structural=leak_ok),
        reference=dict(dataset=ds, window_id=wid, solver=ref["best"].get("solver"), objective=ref["best"]["objective"],
                       kkt_max_error=ref["best"]["kkt_max_error"], solver_agreement_inf=ref["solver_agreement_inf"],
                       objective_spread=ref["objective_spread"], rank_R=ref["rank_R"],
                       full_rank=ref["unique"], seconds=ref["seconds"],
                       n_active=mt.n_active(ref["best"]["x"], params["active_threshold"])),
        assets=wd.assets, assets_all=wd.assets_all, test_months=wd.test_months,
        R_test=wd.R_test.tolist(), runs=runs, weights=weights)
    tmp = ck.with_suffix(".tmp")
    tmp.write_text(json.dumps({k: _clean(v) if not isinstance(v, dict) else v for k, v in out.items()},
                              default=_clean), encoding="utf-8")
    tmp.replace(ck)
    return str(ck), "done"


def history_task(args):
    """Lịch sử VIP (W30) cho mọi solver; lượt riêng, không đo thời gian; dừng đúng tại vòng dừng."""
    ds, wid, config, out_dir = args
    ck = Path(out_dir) / "checkpoints" / f"history_{wid}.csv.gz"
    if ck.exists():
        return str(ck), "skipped"
    params = config["solver_params"]
    returns, mask, _ = rl.load(ds, ROOT)
    w = next(x for x in rl.windows(config["rolling"]) if x.window_id == wid)
    wd = rl.slice_window(returns, mask, ds, w)
    P = pf.problem(wd.R_train, params)
    rows = []
    for m in pf.SOLVER_IDS:
        res, _ = pf.call_solver(P, m, "vip", params, record_history=True)
        h = res["stopping_residual_history"]
        for k in sorted(h):
            rows.append(dict(dataset=ds, window_id=wid, method_id=m, stop_id="vip", k=k, residual_vip=h[k]["r_vi"],
                             residual_successive=h[k]["r_x"], residual_feas=h[k]["r_feas"],
                             gamma_k=res["gamma_used_history"].get(k), stop_met=res["stop_met"],
                             iterations=res["iterations"]))
    tmp = ck.with_name(ck.name + ".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8") as f:
        pd.DataFrame(rows).to_csv(f, index=False)
    tmp.replace(ck)
    return str(ck), "done"


def leak_full_check(ds, config, wid):
    """Kiểm tra đầy đủ (giải lại) trên một cửa sổ: trọng số không đổi khi đổi toàn bộ test."""
    from new.src.pilot import weights_for
    params = config["solver_params"]
    returns, mask, _ = rl.load(ds, ROOT)
    w = next(x for x in rl.windows(config["rolling"]) if x.window_id == wid)
    wd = rl.slice_window(returns, mask, ds, w)
    r2, m2 = returns.copy(), mask.copy()
    te = pd.period_range(w.test_start, w.test_end, freq="M")
    r2.loc[te] = np.random.default_rng(7).normal(0, 0.2, size=r2.loc[te].shape)
    m2.loc[te] = True
    a, _ = weights_for(wd, params)
    b, _ = weights_for(rl.slice_window(r2, m2, ds, w), params)
    return dict(window_id=wid, identical_weights=all(np.array_equal(a[k], b[k]) for k in a),
                compared=[f"{m}|{s}" for m, s in a])


def merge(ds, out, config):
    params = config["solver_params"]
    cks = sorted((out / "checkpoints").glob("W*.json"), key=lambda p: int(p.stem[1:]))
    if len(cks) != config["rolling"]["n_windows"]:
        raise SystemExit(f"{ds}: thiếu checkpoint ({len(cks)}).")
    win, ref, runs, wts, rets = [], [], [], [], []
    for p in cks:
        d = json.loads(p.read_text(encoding="utf-8"))
        win.append(d["window"]), ref.append(d["reference"]), runs.extend(d["runs"])
        R_test = np.array(d["R_test"])
        x_ref = pd.Series(0.0, index=d["assets_all"])
        x_ref[d["assets"]] = d["weights"]["Reference|ref"]["used"]
        for key, v in d["weights"].items():
            m, s = key.split("|")
            raw = pd.Series(0.0, index=d["assets_all"]); raw[d["assets"]] = v["raw"]
            used = pd.Series(0.0, index=d["assets_all"]); used[d["assets"]] = v["used"]
            for a in d["assets_all"]:
                wts.append((ds, d["window"]["window_id"], m, s, a, a in d["assets"], raw[a], used[a], x_ref[a]))
            r = mt.buy_and_hold_returns(R_test, np.array(v["used"]))
            for month, val in zip(d["test_months"], r):
                rets.append((month, ds, d["window"]["window_id"], m, s, val, True, "buy_and_hold_12m"))
    pd.DataFrame(win).to_csv(out / "windows.csv", index=False)
    pd.DataFrame(ref).to_csv(out / "reference.csv", index=False)
    runs = pd.DataFrame(runs)
    runs["method_label"] = runs["method_id"].map(pf.LABELS)
    runs.to_csv(out / "runs.csv", index=False)
    W = pd.DataFrame(wts, columns=["dataset", "window_id", "method_id", "stop_id", "asset", "in_universe",
                                   "weight_raw", "weight_used", "weight_reference"])
    W.to_csv(out / "weights.csv.gz", index=False, compression="gzip")
    Rt = pd.DataFrame(rets, columns=["date", "dataset", "window_id", "method_id", "stop_id", "return_gross",
                                     "valid", "rebalancing"])
    Rt.to_csv(out / "returns_oos.csv", index=False)
    # Kiểm tra ghép chuỗi: mỗi (method, stop) đủ 360 tháng, không trùng, liên tục.
    expected = [str(p) for p in pd.period_range(config["rolling"]["oos"][0], config["rolling"]["oos"][1], freq="M")]
    cover = {}
    for (m, s), g in Rt.groupby(["method_id", "stop_id"]):
        cover[f"{m}|{s}"] = bool(list(g.sort_values("date")["date"]) == expected)
    keys = runs[["window_id", "method_id", "stop_id"]].astype(str).agg("|".join, axis=1)
    hist = sorted((out / "checkpoints").glob("history_*.csv.gz"))
    if hist:
        pd.concat(pd.read_csv(h) for h in hist).to_csv(out / "history.csv.gz", index=False, compression="gzip")
    return dict(months_ok=cover, unique_run_keys=bool(keys.is_unique), n_runs=int(len(runs)),
                n_solver_runs=int(runs.method_id.isin(pf.SOLVER_IDS).sum()))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args(argv)
    if not 1 <= args.workers <= len(P_CORES):
        raise SystemExit("Tối đa 4 worker (P-core).")
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    fp = fingerprint(config)
    outs = {}
    for ds in config["data"]["datasets"]:
        out = NEW / "results" / ds / args.run_id
        if out.exists() and not args.resume:
            raise SystemExit(f"{out} đã tồn tại; dùng --resume hoặc run-id mới.")
        if args.resume:
            old = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
            if old["fingerprint"] != fp:
                raise SystemExit(f"{ds}: hash khác manifest; không resume.")
        else:
            (out / "checkpoints").mkdir(parents=True)
            (out / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
            (out / "manifest.json").write_text(json.dumps(dict(
                fingerprint=fp, stage="new-GD2", run_id=args.run_id, python=sys.version,
                platform=platform.platform(), numpy=np.__version__, started=time.strftime("%Y-%m-%dT%H:%M:%S")),
                indent=2), encoding="utf-8")
        outs[ds] = out
    wins = [w.window_id for w in rl.windows(config["rolling"])]
    tasks = [(ds, wid, config, str(outs[ds])) for ds in config["data"]["datasets"] for wid in reversed(wins)]
    q = mp.Manager().Queue()
    for c in P_CORES[:args.workers]:
        q.put(c)
    t0 = time.perf_counter()
    with mp.get_context("fork").Pool(args.workers, initializer=_init_worker, initargs=(q,)) as pool:
        hist = pool.map_async(history_task, [(ds, wins[-1], config, str(outs[ds])) for ds in outs])
        for i, (path, status) in enumerate(pool.imap_unordered(window_task, tasks), 1):
            print(f"[{i}/{len(tasks)}] {status} {path} ({time.perf_counter() - t0:.0f}s)", flush=True)
        hist.get()
    for ds, out in outs.items():
        checks = merge(ds, out, config)
        checks["leak_full_W30"] = leak_full_check(ds, config, wins[-1])
        (out / "checks.json").write_text(json.dumps(checks, indent=2), encoding="utf-8")
        (out / "timing_protocol.json").write_text(json.dumps(dict(
            measure="median of 3 x time.process_time inside solver (loop + stopping checks + final diagnostics)",
            wall="perf_counter, same scope (reported, not used for conclusions)",
            workers=args.workers, affinity=f"one worker per P-core CPU {list(P_CORES[:args.workers])} (i5-12500H, 4.5 GHz max); HT siblings not pinned",
            blas_threads=1, concurrent="4 workers ran concurrently: shared L3/memory bandwidth and turbo may vary",
            excluded=["data loading", "reference solver", "projection of x_raw", "Brodie/Naive", "history run", "plotting"],
            brodie="process_time around brodie_wpos (LARS breakpoints; not comparable with iterations)"), indent=2),
            encoding="utf-8")
        (out / "complete.json").write_text(json.dumps(dict(
            stage="new-GD2", run_id=args.run_id, dataset=ds, status="complete", fingerprint=fp,
            finished=time.strftime("%Y-%m-%dT%H:%M:%S"), elapsed_seconds=time.perf_counter() - t0), indent=2),
            encoding="utf-8")
        print(ds, json.dumps({k: v for k, v in checks.items() if k != "months_ok"}),
              "months_ok_all=", all(checks["months_ok"].values()))


if __name__ == "__main__":
    main()
