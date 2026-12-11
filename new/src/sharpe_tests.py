"""GĐ3: kiểm định chênh lệch tỷ số m/σ ngoài mẫu (chuỗi đã lưu, không chạy solver).

    OPENBLAS_NUM_THREADS=1 .venv/bin/python -B -m new.src.sharpe_tests --run-id gd3_YYYYMMDD [--resume]

- Ledoit–Wolf (2008) Boot-TS: dùng lại experiments/ledoit_wolf_2008.py (đã đối chiếu mục 3.2.2,
  Algorithm 3.1, (7)–(9) của WP320). Khác bài báo: lợi suất thô đơn, không trừ lãi suất phi rủi ro.
- Jobson–Korkie/Memmel: BLOCKED (thiếu tài liệu gốc trong workspace), không tính p-value.
Checkpoint mỗi kiểm định vào new/results/statistics/<run_id>/tests/.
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

from experiments.ledoit_wolf_2008 import lw_test
from new.src import metrics as mt

ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "new"
P_CORES = (0, 2, 4, 6)


def _init(q):
    if hasattr(os, "sched_setaffinity"):
        os.sched_setaffinity(0, {q.get()})


def load_series(run_id, ds, method, stop):
    R = pd.read_csv(NEW / "results" / ds / run_id / "returns_oos.csv")
    sid = stop if method not in ("Brodie", "Naive") else {"Brodie": "lars_exact", "Naive": "none"}[method]
    g = R[(R.method_id == method) & (R.stop_id == sid)].sort_values("date")
    return g.date.tolist(), g.return_gross.to_numpy()


def one_test(args):
    key, ds, stop, a, b, src_run, lw_cfg, out_dir = args
    ck = Path(out_dir) / "tests" / f"{key}.json"
    if ck.exists():
        return key, "skipped"
    da, ra = load_series(src_run, ds, a, stop)
    db, rb = load_series(src_run, ds, b, stop)
    if da != db or len(da) != 360:
        raise ValueError(f"{key}: chuỗi không ghép cặp đúng tháng.")
    pa, pb = mt.performance(ra), mt.performance(rb)
    t0 = time.perf_counter()
    lw = lw_test(ra, rb, blocks=tuple(lw_cfg["blocks"]), K=lw_cfg["K"], M_calib=lw_cfg["M_calib"], M=lw_cfg["M"],
                 seed=lw_cfg["seed"], identical_tol=lw_cfg["identical_tol"],
                 max_degenerate_frac=lw_cfg["max_degenerate_frac"])
    out = dict(key=key, dataset=ds, stop_id=stop, method_a=a, method_b=b, n=len(ra),
               sharpe_a=pa["sharpe"], sharpe_b=pb["sharpe"], delta=pa["sharpe"] - pb["sharpe"],
               corr=float(np.corrcoef(ra, rb)[0, 1]), max_abs_diff=float(np.abs(ra - rb).max()),
               p_jk="BLOCKED", jk_status="BLOCKED: thiếu Jobson–Korkie (1981), Memmel (2003)",
               p_lw=lw.get("p_value"), lw_status=lw["status"], block_length=lw.get("block"),
               lw_delta_annual=lw.get("delta_annual"), lw_ci_low_annual=lw.get("ci_low_annual"),
               lw_ci_high_annual=lw.get("ci_high_annual"), lw_se_monthly=lw.get("se"), lw_stat=lw.get("stat"),
               lw_M_valid=lw.get("M"), lw_n_degenerate=lw.get("n_degenerate"), lw_coverage=lw.get("coverage"),
               lw_hac_bandwidth=lw.get("hac_bandwidth"), lw_hac_var_sv_max=lw.get("hac_var_sv_max"),
               seed=lw_cfg["seed"], seconds=time.perf_counter() - t0)
    tmp = ck.with_suffix(".tmp")
    tmp.write_text(json.dumps(out, default=lambda v: v.item() if hasattr(v, "item") else str(v)), encoding="utf-8")
    tmp.replace(ck)
    return key, "done"


def significance(p):
    if p is None or isinstance(p, str) or not np.isfinite(p):
        return "—"
    return "**" if p < 0.01 else ("*" if p < 0.05 else "")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--resume", action="store_true")
    args = ap.parse_args(argv)
    cfg_path = NEW / "configs" / "gd3.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    st = cfg["statistics"]
    src = cfg["source_run"].split()[0]
    out = NEW / "results" / "statistics" / args.run_id
    fp = dict(gd3_sha256=hashlib.sha256(cfg_path.read_bytes()).hexdigest(),
              lw_code_sha256=hashlib.sha256((ROOT / "experiments" / "ledoit_wolf_2008.py").read_bytes()).hexdigest(),
              returns_sha256={d: hashlib.sha256((NEW / "results" / d / src / "returns_oos.csv").read_bytes()).hexdigest()
                              for d in st["datasets"]})
    if out.exists() and not args.resume:
        raise SystemExit(f"{out} đã tồn tại; dùng --resume hoặc run-id mới.")
    if args.resume:
        if json.loads((out / "manifest.json").read_text())["fingerprint"] != fp:
            raise SystemExit("Hash khác manifest; không resume.")
    else:
        (out / "tests").mkdir(parents=True)
        (out / "manifest.json").write_text(json.dumps(dict(fingerprint=fp, source_run=src), indent=2))
    tasks = [(f"{ds}_{s}_{a}_vs_{b}", ds, s, a, b, src, st["ledoit_wolf_2008"], str(out))
             for ds in st["datasets"] for s in st["stops"] for a, b in st["pairs"]]
    q = mp.Manager().Queue()
    for c in P_CORES[:st["workers"]]:
        q.put(c)
    with mp.get_context("fork").Pool(st["workers"], initializer=_init, initargs=(q,)) as pool:
        for i, (k, status) in enumerate(pool.imap_unordered(one_test, tasks), 1):
            print(f"[{i}/{len(tasks)}] {status} {k}", flush=True)
    rows = [json.loads((out / "tests" / f"{t[0]}.json").read_text()) for t in tasks]
    df = pd.DataFrame(rows)
    df["pair"] = df.method_a + " vs " + df.method_b
    df["significance"] = df.p_lw.apply(significance)
    df["significance_rule"] = "LW Boot-TS only (JK BLOCKED): ** p<0.01, * p<0.05"
    df.to_csv(out / "sharpe_tests.csv", index=False)
    (out / "complete.json").write_text(json.dumps(dict(stage="new-GD3", status="complete", n_tests=len(df))))
    print(df[["key", "sharpe_a", "sharpe_b", "delta", "p_lw", "block_length", "lw_status", "corr"]].to_string())


if __name__ == "__main__":
    main()
