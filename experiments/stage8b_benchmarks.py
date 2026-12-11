"""Giai đoạn 8B — benchmark tài chính (EW, GMV, IVP, S-GMV) trên FF48 và FF100.

Tái sử dụng (không chạy lại solver) trọng số đã lưu ở GĐ6/GĐ7: nghiệm tham chiếu và
x_portfolio của 6 thuật toán tại case3_1e-5. Benchmark mới chỉ dùng R_train của từng cửa sổ.
Lợi suất OOS = R_test @ x (tái cân bằng hàng tháng), chỉ tiêu theo portfolio_metrics.

    .venv/bin/python -B experiments/stage8b_benchmarks.py --config configs/stage_08b.json
"""
import argparse
import hashlib
import json
import os
import platform
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
import portfolio_metrics as pm  # noqa: E402
from portfolio_data import load_dataset, sha256  # noqa: E402
from rolling_window import make_windows, slice_window  # noqa: E402
import financial_benchmarks as fb  # noqa: E402

ALGS = ["FBM", "Tseng", "Tseng_LS", "RFBSM", "IRFBSM", "IRFBSM_relaxed_mu"]
ORDER = ["EW", "GMV", "IVP", "S-GMV", "reference"] + ALGS
LABEL = {"EW": "EW (1/N)", "GMV": "GMV", "IVP": "IVP", "S-GMV": "S-GMV (Ledoit–Wolf)",
         "reference": "Mô hình nghiên cứu (tham chiếu)", "FBM": "FBM", "Tseng": "MFBSM Tseng",
         "Tseng_LS": "MFBSM Tseng LS", "RFBSM": "RFBSM", "IRFBSM": "IRFBSM", "IRFBSM_relaxed_mu": "IRFBSM relaxed mu"}
COLORS = {"EW": "#7f7f7f", "GMV": "#17becf", "IVP": "#bcbd22", "S-GMV": "#e377c2", "reference": "#000000",
          "FBM": "#1f77b4", "Tseng": "#9467bd", "Tseng_LS": "#8c564b", "RFBSM": "#d62728",
          "IRFBSM": "#ff7f0e", "IRFBSM_relaxed_mu": "#2ca02c"}
STRATEGIES = ["EW", "GMV", "IVP", "S-GMV", "reference"]  # so sánh chiến lược tài chính (rút gọn)


def load_historical(run_dir, dataset, stop_run):
    W = pd.read_csv(run_dir / "weights.csv.gz")
    W = W[W.dataset == dataset]
    keep = ((W.algorithm == "reference") & (W.kind == "target")) | \
           ((W.stop_run == stop_run) & W.algorithm.isin(ALGS) & (W.kind == "x_portfolio"))
    W = W[keep]
    assets = [c for c in W.columns if c not in ("dataset", "window_id", "stop_run", "algorithm", "kind")]
    out = {}
    for (alg, wid), g in W.groupby(["algorithm", "window_id"]):
        out[(alg, wid)] = g[assets].to_numpy(dtype=float)[0]
    oos = pd.read_csv(run_dir / "oos_returns.csv")
    oos = oos[(oos.dataset == dataset) & (oos.algorithm.isin(["reference", "1/N"]) | (oos.stop_run == stop_run)) &
              oos.algorithm.isin(ALGS + ["reference", "1/N"])]
    runs = pd.read_csv(run_dir / "runs.csv")
    runs = runs[(runs.dataset == dataset) & (runs.stop_run == stop_run)] if "stop_run" in runs else runs
    return out, assets, oos, runs


def run_dataset(cfg, dataset):
    returns, mask, info = load_dataset(dataset, ROOT)
    assets = list(returns.columns)
    run_dir = ROOT / cfg["historical_runs"][dataset]
    hist, hist_assets, hist_oos, hist_runs = load_historical(run_dir, dataset, cfg["stop_run"])
    if hist_assets != assets:
        raise ValueError("Thứ tự tài sản lịch sử khác dữ liệu hiện tại.")
    windows = make_windows(**cfg["rolling"])
    weights, R_tests, months, wrows, checks = {k: [] for k in ORDER}, [], [], [], []
    for w in windows:
        d = slice_window(returns, w, mask)
        Rtr, Rte = d["R_train"], d["R_test"]
        R_tests.append(Rte)
        months += d["test_months"]
        N = Rtr.shape[1]
        x = {"EW": np.full(N, 1.0 / N)}
        x["GMV"], gi = fb.solve_gmv(Rtr)
        x["IVP"], ii = fb.ivp(Rtr)
        x["S-GMV"], si = fb.solve_gmv(Rtr, shrink=True)
        for k in ["reference"] + ALGS:
            x[k] = hist[(k, w.window_id)]
        for k in ORDER:
            weights[k].append(x[k])
            wrows.append(dict(dataset=dataset, window_id=w.window_id, strategy=k, **dict(zip(assets, x[k]))))
        checks.append(dict(dataset=dataset, window_id=w.window_id, filled_train=d["filled_train"],
                           filled_test=d["filled_test"],
                           **{f"gmv_{k}": v for k, v in gi.items()}, **{f"sgmv_{k}": v for k, v in si.items()},
                           ivp_min_std=ii["min_std"], ivp_max_std=ii["max_std"]))
    rows, ret_rows = [], []
    for k in ORDER:
        summ, rets = pm.portfolio_summary(weights[k], R_tests)
        summ["annual_trading_turnover"] = summ["trading_turnover_total"] / (len(rets) / 12)
        summ["annual_target_turnover"] = summ["target_turnover_total"] / (len(rets) / 12)
        rows.append(dict(dataset=dataset, strategy=k, label=LABEL[k], **summ,
                         min_n_active=min(pm.n_active(v) for v in weights[k]),
                         max_n_active=max(pm.n_active(v) for v in weights[k])))
        ret_rows += [dict(dataset=dataset, month=m, strategy=k, oos_return=float(r)) for m, r in zip(months, rets)]
    # Kiểm tra tái sử dụng: lợi suất tính lại khớp lợi suất đã lưu ở GĐ6/7
    R = pd.DataFrame(ret_rows)
    reuse = []
    for k, hk in [("reference", "reference"), ("EW", "1/N")] + [(a, a) for a in ALGS]:
        h = hist_oos[hist_oos.algorithm == hk].drop_duplicates("month").set_index("month").oos_return
        n = R[R.strategy == k].set_index("month").oos_return
        reuse.append(dict(dataset=dataset, strategy=k, n_months=len(h), max_abs_diff=float((n - h.loc[n.index]).abs().max())))
    return dict(info=info, assets=assets, windows=windows, weights=weights, summary=pd.DataFrame(rows),
                returns=R, weight_rows=pd.DataFrame(wrows), checks=pd.DataFrame(checks), reuse=pd.DataFrame(reuse))


def figures(res, dataset, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    def save(fig, name):
        for ext in ("png", "pdf"):
            fig.savefig(out / f"{dataset}_{name}.{ext}", dpi=150, bbox_inches="tight")
        plt.close(fig)

    S = res["summary"].set_index("strategy")
    R = res["returns"]
    main = STRATEGIES + ["IRFBSM", "IRFBSM_relaxed_mu"]
    # 1 wealth
    fig, ax = plt.subplots(figsize=(10, 5))
    for k in main:
        r = R[R.strategy == k]
        ax.plot(pd.PeriodIndex(r.month, freq="M").to_timestamp(), pm.wealth_path(r.oos_return), color=COLORS[k],
                lw=2.2 if k in ("reference", "EW") else 1.2, ls="--" if k in ALGS else "-", label=LABEL[k])
    ax.set_yscale("log"); ax.set_ylabel("Wealth tích lũy (log, khởi đầu 1)"); ax.legend(fontsize=8)
    ax.set_title(f"{dataset}: wealth ngoài mẫu 1976-07..2006-06 (360 tháng, không phí)")
    save(fig, "fig01_wealth")
    # 2-4 bars
    for i, (col, lab) in enumerate([("annual_return", "Lợi suất năm (12·mean)"),
                                    ("annual_volatility", "Độ biến động năm (√12·std)"),
                                    ("sharpe_m_over_sigma", "m/σ (quy ước Sơn, không trừ lãi suất phi rủi ro)")], 2):
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.bar([LABEL[k] for k in ORDER], S.loc[ORDER, col], color=[COLORS[k] for k in ORDER])
        ax.set_ylabel(lab); ax.set_title(f"{dataset}: {lab}"); ax.tick_params(axis="x", rotation=35, labelsize=8)
        ax.set_ylim(min(S[col]) * 0.9, max(S[col]) * 1.03)
        save(fig, f"fig0{i}_{col}")
    # 5 risk-return
    fig, ax = plt.subplots(figsize=(7, 5))
    for k in ORDER:
        ax.scatter(S.loc[k, "annual_volatility"], S.loc[k, "annual_return"], color=COLORS[k], label=LABEL[k],
                   marker="x" if k in ALGS else "o", s=50)
    ax.set_xlabel("Độ biến động năm"); ax.set_ylabel("Lợi suất năm"); ax.legend(fontsize=7)
    ax.set_title(f"{dataset}: lợi suất – rủi ro (6 thuật toán trùng nghiệm tham chiếu)")
    save(fig, "fig05_risk_return")
    # 6-7 active, HHI theo cửa sổ
    for i, (fn, lab) in enumerate([(pm.n_active, "Số tài sản active (|x|>1e-5)"), (pm.herfindahl, "HHI")], 6):
        fig, ax = plt.subplots(figsize=(10, 4))
        for k in STRATEGIES:
            ax.plot(range(1, 31), [fn(v) for v in res["weights"][k]], marker="o", ms=3, color=COLORS[k], label=LABEL[k])
        ax.set_xlabel("Cửa sổ"); ax.set_ylabel(lab); ax.legend(fontsize=8); ax.set_title(f"{dataset}: {lab}")
        if i == 7:
            ax.set_yscale("log")
        save(fig, f"fig0{i}_{'active' if i == 6 else 'hhi'}")
    # 8 turnover
    fig, ax = plt.subplots(figsize=(10, 4))
    xs = np.arange(len(ORDER))
    ax.bar(xs - 0.2, S.loc[ORDER, "annual_target_turnover"], 0.4, label="Target turnover/năm")
    ax.bar(xs + 0.2, S.loc[ORDER, "annual_trading_turnover"], 0.4, label="Trading turnover/năm (có trôi giá)")
    ax.set_xticks(xs, [LABEL[k] for k in ORDER], rotation=35, fontsize=8); ax.legend()
    ax.set_title(f"{dataset}: turnover L1 đầy đủ"); save(fig, "fig08_turnover")
    # 9 trọng số theo thời gian
    fig, axes = plt.subplots(1, 4, figsize=(16, 5), sharey=True)
    for ax, k in zip(axes, ["reference", "GMV", "S-GMV", "IVP"]):
        M = np.vstack(res["weights"][k])
        ax.imshow(M.T, aspect="auto", cmap="viridis", vmin=0, vmax=max(0.05, M.max()), interpolation="nearest",
                  extent=[0.5, 30.5, len(res["assets"]) - 0.5, -0.5])
        ax.set_title(LABEL[k], fontsize=9); ax.set_xlabel("Cửa sổ")
    axes[0].set_ylabel("Chỉ số tài sản")
    fig.suptitle(f"{dataset}: trọng số mục tiêu theo cửa sổ"); save(fig, "fig09_weights")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    args = ap.parse_args()
    cfg = json.loads(Path(args.config).read_text())
    out = ROOT / "results" / cfg["run_id"]
    if (out / "complete.json").exists():
        raise SystemExit(f"{out} đã hoàn thành; không ghi đè.")
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    allres = {ds: run_dataset(cfg, ds) for ds in cfg["datasets"]}
    cat = lambda key: pd.concat([allres[d][key] for d in cfg["datasets"]], ignore_index=True)
    summ = cat("summary")
    summ.to_csv(out / "tables" / "table1_financial_all.csv", index=False)
    short = summ[summ.strategy.isin(STRATEGIES)][["dataset", "label", "annual_return", "annual_volatility",
                                                  "sharpe_m_over_sigma", "final_wealth", "mean_n_active",
                                                  "mean_herfindahl", "annual_target_turnover", "annual_trading_turnover"]]
    short.to_csv(out / "tables" / "table2_research_vs_benchmarks.csv", index=False)
    cat("checks").to_csv(out / "tables" / "table3_benchmark_solver_checks.csv", index=False)
    cat("reuse").to_csv(out / "tables" / "table4_reuse_consistency.csv", index=False)
    cat("returns").to_csv(out / "oos_returns.csv", index=False)
    cat("weight_rows").to_csv(out / "weights.csv.gz", index=False)
    for ds in cfg["datasets"]:
        figures(allres[ds], ds, out / "figures")
    manifest = dict(stage="8B", run_id=cfg["run_id"], python=platform.python_version(), numpy=np.__version__,
                    config_sha256=sha256(args.config),
                    code_sha256={f: sha256(ROOT / f) for f in cfg["code_files"]},
                    data={ds: allres[ds]["info"] for ds in cfg["datasets"]})
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    (out / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    (out / "complete.json").write_text(json.dumps(dict(stage="8B", complete=True,
                                                       windows_per_dataset=30, datasets=cfg["datasets"]), indent=2))
    print(short.to_string())


if __name__ == "__main__":
    main()
