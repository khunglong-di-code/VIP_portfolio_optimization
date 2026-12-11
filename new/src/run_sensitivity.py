"""GĐ3: độ nhạy c, p của IRMFBFM nới lỏng (tiêu chuẩn vip, 30 cửa sổ × FF48/FF100).

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    .venv/bin/python -B -m new.src.run_sensitivity --run-id gd3_YYYYMMDD [--resume]

Cấu hình mới (c=0.1, 1 với p=1.1; p=1.5, 2, 3 với c=0.5) đo CPU 3 lần, lấy trung vị (4 worker ghim
P-core). Hai cấu hình tái sử dụng từ gd2 (c=0 ≡ IRFBSM; c=0.5,p=1.1) chạy lại MỘT lần không đo
thời gian để lấy lịch sử cỡ bước và kiểm tra số vòng trùng gd2. Checkpoint từng tác vụ.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import argparse
import hashlib
import json
import multiprocessing as mp
import time
from pathlib import Path

import numpy as np
import pandas as pd

from new.src import metrics as mt
from new.src import portfolio as pf
from new.src import rolling as rl

ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "new"
P_CORES = (0, 2, 4, 6)


def configs(sens):
    out = []
    for c in sens["c_grid"]:
        out.append(dict(c=float(c), p=float(sens["c_fixed_p"])))
    for p in sens["p_grid"]:
        d = dict(c=float(sens["p_fixed_c"]), p=float(p))
        if d not in out:
            out.append(d)
    return out


def cfg_key(c, p):
    return f"c{c:g}_p{p:g}"


def param_condition(theta, mu, alpha, c, p):
    """Nhóm A nếu thay μ bằng cận trên μ+μ_1 = μ + c/2^p vẫn có μ_max<1 và C(θ,μ_max) > α(1+α)/(1−α)².

    C(θ,μ) giảm theo μ trên [0,1) nên kiểm tra tại cận trên là đủ cho mọi k. Không phải chứng minh hội tụ.
    """
    mu_max = mu + c / 2.0 ** p
    lhs = theta * (1 - mu_max ** 2) / (2 - theta + mu_max * theta) ** 2 + (1 - theta) / theta
    rhs = alpha * (1 + alpha) / (1 - alpha) ** 2
    ok = bool(mu_max < 1 and lhs > rhs)
    return dict(mu_max=mu_max, C_at_mu_max=lhs, rhs=rhs, group="A" if ok else "B (exploratory)")


def _init(q):
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {q.get()})


def task(args):
    ds, wid, c, p, reused, config, out_dir = args
    ck = Path(out_dir) / "checkpoints" / f"{ds}_{wid}_{cfg_key(c, p)}.json"
    if ck.exists():
        return str(ck), "skipped"
    params = json.loads(json.dumps(config["solver_params"]))
    params["relaxed_mu"] = dict(c=c, p=p)
    returns, mask, _ = rl.load(ds, ROOT)
    w = next(x for x in rl.windows(config["rolling"]) if x.window_id == wid)
    wd = rl.slice_window(returns, mask, ds, w)
    P = pf.problem(wd.R_train, params)
    repeats = 1 if reused else int(config["timing"]["repeats"])
    cpus, xs = [], []
    for _ in range(repeats):
        res, gamma0 = pf.call_solver(P, "IRFBSM_relaxed_mu", "vip", params)
        cpus.append(res["cpu_seconds"]), xs.append(res["x"])
    x_used = P.project(res["x"])
    gh = res["gamma_next_history"]
    events, prev = [], gamma0
    for k in sorted(gh):
        if gh[k] != prev:
            events.append((int(k), float(gh[k])))
            prev = gh[k]
    r = mt.buy_and_hold_returns(wd.R_test, x_used)
    out = dict(dataset=ds, window_id=wid, c=c, p=p, config=cfg_key(c, p), reused_from_gd2=reused,
               iterations=int(res["iterations"]), stop_met=bool(res.get("stop_met")),
               optimal_verified=bool(res.get("optimality_met")), status=res.get("status"),
               cpu_seconds=None if reused else float(np.median(cpus)), cpu_seconds_all=None if reused else cpus,
               reproducible=all(np.array_equal(xs[0], x) for x in xs[1:]),
               n_B_total=res.get("n_B_total"), n_prox_total=res.get("n_prox_total"),
               r_vip=res.get("r_vi"), gamma0=gamma0, L=P.L, gamma_final=float(gh.get(res["iterations"], gamma0)),
               gamma_final_times_L=float(gh.get(res["iterations"], gamma0)) * P.L,
               n_gamma_changes=len(events), last_gamma_change_k=events[-1][0] if events else 0,
               gamma_events=events, mu_eff_1=params["irfbsm"]["mu"] + c / 2.0 ** p,
               n_active=mt.n_active(x_used, params["active_threshold"]),
               assets=wd.assets, x_used=x_used.tolist(), test_months=wd.test_months, oos=r.tolist())
    tmp = ck.with_suffix(".tmp")
    tmp.write_text(json.dumps(out), encoding="utf-8")
    tmp.replace(ck)
    return str(ck), "done"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args(argv)
    config = json.loads((NEW / "configs" / "experiment.json").read_text(encoding="utf-8"))
    gd3 = json.loads((NEW / "configs" / "gd3.json").read_text(encoding="utf-8"))
    sens = gd3["sensitivity"]
    src = gd3["source_run"].split()[0]
    out = NEW / "results" / "sensitivity" / args.run_id
    fp = dict(experiment=hashlib.sha256((NEW / "configs" / "experiment.json").read_bytes()).hexdigest(),
              gd3=hashlib.sha256((NEW / "configs" / "gd3.json").read_bytes()).hexdigest(),
              code={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in
                    [NEW / "src" / "run_sensitivity.py", NEW / "src" / "portfolio.py", NEW / "src" / "rolling.py",
                     ROOT / "IRFBSM_relaxed_mu.py"]})
    if out.exists() and not args.resume:
        raise SystemExit(f"{out} đã tồn tại; dùng --resume hoặc run-id mới.")
    if args.resume:
        if json.loads((out / "manifest.json").read_text())["fingerprint"] != fp:
            raise SystemExit("Hash khác manifest; không resume.")
    else:
        (out / "checkpoints").mkdir(parents=True)
        (out / "manifest.json").write_text(json.dumps(dict(fingerprint=fp, source_run=src), indent=2))
    cfgs = configs(sens)
    reused = {(0.0, 1.1), (0.5, 1.1)}
    wins = [w.window_id for w in rl.windows(config["rolling"])]
    tasks = [(ds, wid, d["c"], d["p"], (d["c"], d["p"]) in reused, config, str(out))
             for ds in ("FF100", "FF48") for d in cfgs for wid in wins]
    q = mp.Manager().Queue()
    for c in P_CORES[:args.workers]:
        q.put(c)
    t0 = time.perf_counter()
    with mp.get_context("fork").Pool(args.workers, initializer=_init, initargs=(q,)) as pool:
        for i, (path, status) in enumerate(pool.imap_unordered(task, tasks), 1):
            if i % 20 == 0 or i == len(tasks):
                print(f"[{i}/{len(tasks)}] {status} ({time.perf_counter() - t0:.0f}s)", flush=True)
    # Gộp + đối chiếu với gd2
    rows = [json.loads(p.read_text()) for p in sorted((out / "checkpoints").glob("*.json"))]
    df = pd.DataFrame(rows)
    checks = {}
    for ds in ("FF48", "FF100"):
        g2 = pd.read_csv(NEW / "results" / ds / src / "runs.csv")
        g2 = g2[g2.stop_id == "vip"].set_index(["method_id", "window_id"])
        for (c, p), m in (((0.0, 1.1), "IRFBSM"), ((0.5, 1.1), "IRFBSM_relaxed_mu")):
            sel = (df.dataset == ds) & (df.c == c) & (df.p == p)
            ref_it = df.loc[sel, "window_id"].map(lambda w: int(g2.loc[(m, w), "iterations"]))
            checks[f"{ds}_{cfg_key(c, p)}_iterations_equal_gd2_{m}"] = bool((df.loc[sel, "iterations"] == ref_it).all())
            df.loc[sel, "cpu_seconds"] = df.loc[sel, "window_id"].map(lambda w: float(g2.loc[(m, w), "cpu_seconds"]))
    df["cpu_source"] = np.where(df.reused_from_gd2, "gd2_20261212 (same protocol)", "this run")
    df.drop(columns=["x_used", "oos", "assets", "test_months"]).to_csv(out / "runs.csv", index=False)
    (out / "checks.json").write_text(json.dumps(checks, indent=2))
    (out / "complete.json").write_text(json.dumps(dict(stage="new-GD3", status="complete", n=len(df),
                                                       elapsed=time.perf_counter() - t0)))
    print(json.dumps(checks, indent=2))


if __name__ == "__main__":
    main()
