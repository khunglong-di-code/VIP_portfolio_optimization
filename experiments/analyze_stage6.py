"""Phân tích GĐ6/GĐ7 từ CSV của run (không chạy solver); một dataset mỗi run.

    python -B -m experiments.analyze_stage6 --run-id stage06_ff48_YYYYMMDD
    python -B -m experiments.analyze_stage6 --run-id stage07_ff100_YYYYMMDD

Tạo tables/table1..table12*.csv (độ chính xác đầy đủ) và figures/fig01..fig13 (PNG+PDF).
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

import portfolio_metrics as pm

ALGS = ["FBM", "Tseng", "Tseng_LS", "RFBSM", "IRFBSM", "IRFBSM_relaxed_mu"]
COLORS = {"FBM": "#1f77b4", "Tseng": "#9467bd", "Tseng_LS": "#8c564b", "RFBSM": "#d62728",
          "IRFBSM": "#ff7f0e", "IRFBSM_relaxed_mu": "#2ca02c", "1/N": "#7f7f7f", "reference": "#000000"}
STOPS = ["case1_1e-5", "case2_1e-5", "case3_1e-5", "case3_1e-8"]
PRIMARY = "case3_1e-5"


def wnum(w):
    return int(str(w)[1:])


def style(alg):
    return dict(color=COLORS[alg], lw=2.2 if alg == "IRFBSM_relaxed_mu" else 1.2,
                ls="--" if alg in ("1/N", "reference") else "-")


def performance_table(runs, stop):
    d = runs[runs.stop_run == stop]
    out = []
    for a in ALGS:
        g = d[d.algorithm == a]
        out.append(dict(stop_run=stop, algorithm=a, n_windows=len(g), n_stop_met=int(g.stop_met.sum()),
                        n_official=int(g.official.sum()), n_zero_iteration=int(g.zero_iteration_stop.sum()),
                        n_max_iter=int((g.status == "max_iter").sum()),
                        n_computational_error=int((g.status == "computational_error").sum()),
                        iter_mean=g.iterations.mean(), iter_median=g.iterations.median(), iter_min=g.iterations.min(),
                        iter_max=g.iterations.max(), iter_std=g.iterations.std(ddof=1),
                        cpu_mean=g.cpu_seconds_median.mean(), cpu_median=g.cpu_seconds_median.median(),
                        wall_mean=g.wall_seconds_median.mean(), wall_median=g.wall_seconds_median.median(),
                        n_B_total_mean=g.n_B_total.mean(), n_prox_total_mean=g.n_prox_total.mean(),
                        n_B_solver_mean=g.n_B.mean(), n_prox_solver_mean=g.n_prox.mean(),
                        r_vi_raw_median=g.r_vi_raw.median(), r_vi_raw_max=g.r_vi_raw.max(),
                        r_feas_raw_median=g.r_feas_raw.median(), r_feas_raw_max=g.r_feas_raw.max(),
                        objective_gap_raw_min=g.objective_gap_raw.min(), objective_gap_raw_median=g.objective_gap_raw.median(),
                        objective_gap_raw_max=g.objective_gap_raw.max(),
                        objective_gap_portfolio_max=g.objective_gap_portfolio.max(),
                        dist_to_ref_median=g.dist_to_ref.median(), dist_to_ref_max=g.dist_to_ref.max(),
                        projection_correction_max=g.projection_correction_norm.max(),
                        projection_seconds_mean=g.projection_seconds.mean(),
                        r_feas_portfolio_max=g.r_feas_portfolio.max(), r_vi_portfolio_max=g.r_vi_portfolio.max()))
    return pd.DataFrame(out)


def paired(runs, tie_pct):
    rows = []
    for stop in STOPS:
        d = runs[runs.stop_run == stop]
        base = d[d.algorithm == "IRFBSM"].set_index("window_id")
        new = d[d.algorithm == "IRFBSM_relaxed_mu"].set_index("window_id")
        for w in base.index:
            b, n = base.loc[w], new.loc[w]
            row = dict(stop_run=stop, window_id=w, eligible=bool(b.official and n.official),
                       iterations_original=b.iterations, iterations_relaxed=n.iterations)
            for key, col in (("iter", "iterations"), ("cpu", "cpu_seconds_median"), ("wall", "wall_seconds_median")):
                row[f"{key}_reduction_pct"] = 100 * (b[col] - n[col]) / b[col] if b[col] > 0 else np.nan
            rows.append(row)
    p = pd.DataFrame(rows)
    summ = []
    for stop in STOPS:
        g = p[(p.stop_run == stop) & p.eligible]
        row = dict(stop_run=stop, n_pairs=int((p.stop_run == stop).sum()), n_eligible=len(g))
        for key in ("iter", "cpu", "wall"):
            v = g[f"{key}_reduction_pct"].dropna()
            tie = 0.0 if key == "iter" else tie_pct
            row.update({f"{key}_mean": v.mean(), f"{key}_median": v.median(), f"{key}_min": v.min(), f"{key}_max": v.max(),
                        f"{key}_win": int((v > tie).sum()), f"{key}_tie": int((v.abs() <= tie).sum()),
                        f"{key}_loss": int((v < -tie).sum())})
        summ.append(row)
    return p, pd.DataFrame(summ)


def finance(returns, runs, weights, stops):
    """Bảng tài chính + bảng active/HHI/turnover trên toàn bộ OOS."""
    rows, per_year = [], []
    entries = [(s, a) for s in stops for a in ALGS] + [("-", "1/N"), ("-", "reference")]
    for stop, alg in entries:
        r = returns[(returns.stop_run == stop) & (returns.algorithm == alg)].sort_values("month")
        wts = weights[(weights.stop_run == stop) & (weights.algorithm == alg) &
                      (weights.kind == ("target" if stop == "-" else "x_portfolio"))].copy()
        wts["n"] = wts.window_id.map(wnum)
        wts = wts.sort_values("n")
        if len(r) == 0:
            continue
        months = sorted(r.month.unique())
        assert len(months) == len(r) == 360, (stop, alg, len(r))
        assets = [c for c in wts.columns if c not in ("dataset", "window_id", "stop_run", "algorithm", "kind", "n")]
        X = wts[assets].to_numpy()
        perf = pm.performance(r.oos_return.to_numpy())
        if stop == "-":
            n_off, group = 30, "benchmark"
        else:
            n_off = int(runs[(runs.stop_run == stop) & (runs.algorithm == alg)].official.sum())
            group = "official" if n_off == 30 else "non_official"
        rows.append(dict(stop_run=stop, algorithm=alg, group=group, n_official_windows=n_off, **perf))
        per_year += [dict(stop_run=stop, algorithm=alg, window_id=w, n_active=pm.n_active(x), herfindahl=pm.herfindahl(x))
                     for w, x in zip(wts.window_id, X)]
    return pd.DataFrame(rows), pd.DataFrame(per_year)


def turnover_tables(returns_assets, weights, stops):
    """Turnover mục tiêu và giao dịch (có trôi giá), tổng và theo năm (cửa sổ)."""
    out, per_year = [], []
    entries = [(s, a) for s in stops for a in ALGS] + [("-", "1/N"), ("-", "reference")]
    for stop, alg in entries:
        wts = weights[(weights.stop_run == stop) & (weights.algorithm == alg) &
                      (weights.kind == ("target" if stop == "-" else "x_portfolio"))].copy()
        if len(wts) == 0:
            continue
        wts["n"] = wts.window_id.map(wnum)
        wts = wts.sort_values("n")
        assets = list(returns_assets[wts.window_id.iloc[0]].columns)
        targets, R, labels = [], [], []
        for w, x in zip(wts.window_id, wts[assets].to_numpy()):
            Rw = returns_assets[w].to_numpy()
            targets += [x] * len(Rw)
            R.append(Rw)
            labels += [w] * len(Rw)
        R = np.vstack(R)
        tot = pm.turnover(targets, R)
        out.append(dict(stop_run=stop, algorithm=alg, **tot, years=len(wts),
                        trading_turnover_per_year=tot["trading_turnover_total"] / len(wts),
                        target_turnover_per_year=tot["target_turnover_total"] / len(wts)))
        trading = [0.0] + [float(np.abs(targets[t] - pm.drifted_weights(targets[t - 1], R[t - 1])).sum())
                           for t in range(1, len(targets))]
        df = pd.DataFrame(dict(window_id=labels, trading=trading))
        tgt = [0.0] + [float(np.abs(targets[t] - targets[t - 1]).sum()) for t in range(1, len(targets))]
        df["target"] = tgt
        for w, g in df.groupby("window_id", sort=False):
            per_year.append(dict(stop_run=stop, algorithm=alg, window_id=w,
                                 trading_turnover=g.trading.sum(), target_turnover=g.target.sum()))
    return pd.DataFrame(out), pd.DataFrame(per_year)


def tol_comparison(runs, weights, fin):
    rows = []
    for a in ALGS:
        x5 = weights[(weights.stop_run == "case3_1e-5") & (weights.algorithm == a) & (weights.kind == "x_portfolio")]
        x8 = weights[(weights.stop_run == "case3_1e-8") & (weights.algorithm == a) & (weights.kind == "x_portfolio")]
        assets = [c for c in x5.columns if c not in ("dataset", "window_id", "stop_run", "algorithm", "kind")]
        m = x5.set_index("window_id")[assets].sub(x8.set_index("window_id")[assets])
        diff = np.sqrt((m ** 2).sum(axis=1))
        r5 = runs[(runs.stop_run == "case3_1e-5") & (runs.algorithm == a)]
        r8 = runs[(runs.stop_run == "case3_1e-8") & (runs.algorithm == a)]
        f5 = fin[(fin.stop_run == "case3_1e-5") & (fin.algorithm == a)].iloc[0]
        f8 = fin[(fin.stop_run == "case3_1e-8") & (fin.algorithm == a)].iloc[0]
        rows.append(dict(algorithm=a, weight_diff_l2_mean=diff.mean(), weight_diff_l2_max=diff.max(),
                         objective_gap_1e5_max=r5.objective_gap_portfolio.max(),
                         objective_gap_1e8_max=r8.objective_gap_portfolio.max(),
                         dist_to_ref_1e5_max=r5.dist_to_ref.max(), dist_to_ref_1e8_max=r8.dist_to_ref.max(),
                         iterations_1e5_mean=r5.iterations.mean(), iterations_1e8_mean=r8.iterations.mean(),
                         sharpe_1e5=f5.sharpe_m_over_sigma, sharpe_1e8=f8.sharpe_m_over_sigma,
                         sharpe_diff=f5.sharpe_m_over_sigma - f8.sharpe_m_over_sigma,
                         annual_return_diff=f5.annual_return - f8.annual_return,
                         annual_volatility_diff=f5.annual_volatility - f8.annual_volatility,
                         final_wealth_diff=f5.final_wealth - f8.final_wealth))
    return pd.DataFrame(rows)


def kkt_sensitivity(runs):
    rows = []
    cols = [c for c in runs.columns if c.startswith(("kkt_stat_", "kkt_dual_", "kkt_comp_", "kkt_support_"))]
    for (stop, a), g in runs[runs.official].groupby(["stop_run", "algorithm"]):
        rows.append(dict(stop_run=stop, algorithm=a, n=len(g), **{f"{c}_max": g[c].max() for c in cols}))
    return pd.DataFrame(rows)


def face_uniqueness(x_star, R, mean_returns, rho, support_tol=1e-8):
    """Kiểm tra nghiệm duy nhất trên mặt support của x* (không suy từ rank(R)).

    Với x* có support S, mọi nghiệm khác dạng x*+d với d_S thỏa R_S d=0, 1^T d=0,
    mean_S^T d=0 (f bậc hai: f(x*+d)=f(x*) <=> R d = 0). nullity=0 và bù chặt
    (reduced cost ngoài S > 0) => nghiệm duy nhất. nullity>0 => tồn tại hướng
    nghiệm khác trên mặt (nhiều nghiệm) nếu x*+t d còn khả thi với t nhỏ.
    """
    S = x_star > support_tol
    M = np.vstack([R[:, S], np.ones(S.sum()), mean_returns[S]])
    nullity = int(S.sum() - np.linalg.matrix_rank(M))
    g = (2.0 / R.shape[0]) * R.T @ (R @ x_star - rho)
    A = np.column_stack([np.ones(S.sum()), mean_returns[S]])
    nu, *_ = np.linalg.lstsq(A, g[S], rcond=None)
    reduced = g - nu[0] - nu[1] * mean_returns
    min_reduced_off = float(reduced[~S].min()) if (~S).any() else None
    scale = float(np.abs(g).max())
    strict = min_reduced_off is None or min_reduced_off > 1e-8 * scale
    return dict(support_size=int(S.sum()), face_nullity=nullity, strict_complementarity=bool(strict),
                min_reduced_cost_off_support=min_reduced_off, unique_certified=bool(nullity == 0 and strict))


def extra_tables(root, config, dataset, refs, weights, returns):
    """Bảng 11: dữ liệu thiếu theo cửa sổ/tài sản + tính duy nhất; bảng 12: sai khác lợi suất trong/ngoài mẫu."""
    from experiments.portfolio_data import load_dataset
    from experiments.rolling_window import make_windows, slice_window
    data, mask, _ = load_dataset(dataset)
    cols = list(data.columns)
    rows, xstars, trains = [], {}, {}
    for w in make_windows():
        s = slice_window(data, w, mask)
        tr = mask.loc[pd.Period(w.train_start, "M"):pd.Period(w.train_end, "M")]
        te = mask.loc[pd.Period(w.test_start, "M"):pd.Period(w.test_end, "M")]
        x_star = np.load(root / "windows" / f"{dataset}_{w.window_id}" / "reference.npz")["x_star"]
        R = s["R_train"]
        mean_returns = R.mean(axis=0)
        rho = float(mean_returns.mean())
        xstars[w.window_id], trains[w.window_id] = x_star, R
        rows.append(dict(window_id=w.window_id, filled_train=s["filled_train"], filled_test=s["filled_test"],
                         assets_filled_train=";".join(c for c in cols if tr[c].any()),
                         assets_filled_test=";".join(c for c in cols if te[c].any()),
                         ref_weight_on_filled_assets=float(sum(x_star[cols.index(c)] for c in cols if tr[c].any())),
                         rank_R=int(np.linalg.matrix_rank(R)), **face_uniqueness(x_star, R, mean_returns, rho)))
    pd.DataFrame(rows).to_csv(root / "tables" / "table11_missing_and_uniqueness.csv", index=False)
    ins = []
    for _, r in weights[(weights.kind == "x_portfolio")].iterrows():
        x = r[cols].to_numpy(dtype=float)
        d = trains[r.window_id] @ (x - xstars[r.window_id])
        ins.append(dict(stop_run=r.stop_run, algorithm=r.algorithm, window_id=r.window_id,
                        in_sample_return_rmse=float(np.sqrt(np.mean(d ** 2))),
                        in_sample_mean_return_diff=float(d.mean())))
    ins = pd.DataFrame(ins)
    ref = returns[returns.algorithm == "reference"].set_index("month").oos_return
    oos = returns[returns.stop_run.isin(STOPS)].copy()
    oos["oos_diff_vs_ref"] = (oos.oos_return - oos.month.map(ref)).abs()
    o = oos.groupby(["stop_run", "algorithm"]).oos_diff_vs_ref.agg(oos_return_absdiff_max="max",
                                                                    oos_return_absdiff_mean="mean").reset_index()
    i = ins.groupby(["stop_run", "algorithm"]).agg(in_sample_return_rmse_max=("in_sample_return_rmse", "max"),
                                                   in_sample_return_rmse_median=("in_sample_return_rmse", "median"),
                                                   in_sample_mean_return_diff_absmax=("in_sample_mean_return_diff",
                                                                                      lambda v: v.abs().max())).reset_index()
    i.merge(o, on=["stop_run", "algorithm"]).to_csv(root / "tables" / "table12_in_out_sample_return_diff.csv", index=False)
    ins.to_csv(root / "tables" / "table12_in_sample_by_window.csv", index=False)


def save(fig, root, name):
    fig.tight_layout()
    fig.savefig(root / "figures" / f"{name}.png", dpi=150)
    fig.savefig(root / "figures" / f"{name}.pdf")


def figures(root, runs, pairs, hist, fin_returns, active_year, turnover_year, weights, dataset):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    (root / "figures").mkdir(exist_ok=True)
    d = runs[runs.stop_run == PRIMARY].copy()
    d["n"] = d.window_id.map(wnum)
    for i, (col, label, name) in enumerate((("iterations", "Số vòng lặp", "fig01_iterations_by_window"),
                                            ("cpu_seconds_median", "CPU time (s, trung vị 3 lần)", "fig02_cpu_by_window"),
                                            ("wall_seconds_median", "Wall time (s, trung vị 3 lần)", "fig03_wall_by_window"))):
        fig, ax = plt.subplots(figsize=(10, 4.2))
        for a in ALGS:
            g = d[d.algorithm == a].sort_values("n")
            ax.plot(g.n, g[col], marker="o", ms=3, label=a, **style(a))
        ax.set_xlabel("Cửa sổ (W1 = train 1971-07..1976-06)")
        ax.set_ylabel(label)
        ax.set_yscale("log")
        ax.set_title(f"{dataset}, {PRIMARY}: {label} theo cửa sổ")
        ax.grid(True, ls="--", alpha=.3)
        ax.legend(fontsize=8, ncol=3)
        save(fig, root, name)
        plt.close(fig)
    for col, label, name in (("iterations", "Số vòng lặp", "fig04_box_iterations"),
                             ("cpu_seconds_median", "CPU time (s)", "fig05_box_cpu"),
                             ("wall_seconds_median", "Wall time (s)", "fig06_box_wall")):
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
        for ax, stop in zip(axes, ("case3_1e-5", "case3_1e-8")):
            g = runs[runs.stop_run == stop]
            data = [g[g.algorithm == a][col].to_numpy() for a in ALGS]
            bp = ax.boxplot(data, patch_artist=True)
            ax.set_xticks(range(1, len(ALGS) + 1), ALGS, rotation=25, fontsize=8)
            for patch, a in zip(bp["boxes"], ALGS):
                patch.set_facecolor(COLORS[a])
                patch.set_alpha(.55)
            ax.set_yscale("log")
            ax.set_ylabel(label)
            ax.set_title(f"{dataset}, {stop}, 30 cửa sổ")
            ax.grid(True, axis="y", ls="--", alpha=.3)
        save(fig, root, name)
        plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 4.2))
    for stop, mk in (("case3_1e-5", "o"), ("case3_1e-8", "s")):
        g = pairs[(pairs.stop_run == stop) & pairs.eligible].copy()
        g["n"] = g.window_id.map(wnum)
        g = g.sort_values("n")
        ax.plot(g.n, g.iter_reduction_pct, marker=mk, label=f"{stop} (giảm vòng lặp)", color=COLORS["IRFBSM_relaxed_mu"],
                ls="-" if stop == "case3_1e-5" else ":")
    ax.axhline(0, color="k", lw=.8)
    ax.set_xlabel("Cửa sổ")
    ax.set_ylabel("Giảm số vòng lặp (%) = 100(orig−relaxed)/orig")
    ax.set_title(f"{dataset}: IRFBSM relaxed mu so với IRFBSM gốc (cặp cùng cửa sổ, cùng tiêu chuẩn dừng)")
    ax.grid(True, ls="--", alpha=.3)
    ax.legend(fontsize=8)
    save(fig, root, "fig07_paired_iteration_reduction")
    plt.close(fig)
    reps = sorted(hist.window_id.unique(), key=wnum)
    fig, axes = plt.subplots(1, len(reps), figsize=(5 * len(reps), 4.2), squeeze=False)
    for ax, w in zip(axes[0], reps):
        for a in ALGS:
            g = hist[(hist.window_id == w) & (hist.algorithm == a)]
            ax.semilogy(g.k, g.r_vi.clip(lower=1e-16), label=a, **style(a))
        ax.axhline(1e-8, color="gray", ls="--", lw=.8)
        ax.axhline(1e-5, color="gray", ls=":", lw=.8)
        ax.set_xlabel("Vòng lặp k")
        ax.set_ylabel(r"$r_{VIP}(x^k)$ (Case 3)")
        ax.set_title(f"{dataset} {w} (chọn trước: đầu/giữa/cuối)")
        ax.grid(True, ls="--", alpha=.3)
    axes[0][0].legend(fontsize=8)
    save(fig, root, "fig08_residual_representative")
    plt.close(fig)
    fig, axes = plt.subplots(1, len(reps), figsize=(5 * len(reps), 4.2), squeeze=False)
    for ax, w in zip(axes[0], reps):
        for a in ("IRFBSM", "IRFBSM_relaxed_mu"):
            g = hist[(hist.window_id == w) & (hist.algorithm == a) & hist.gamma_used.notna()]
            ax.plot(g.k, g.gamma_used * g.L, label=a, **style(a))
        ax.set_xscale("log")
        ax.set_xlabel("Vòng lặp k")
        ax.set_ylabel(r"$\gamma_k \cdot L$")
        ax.set_title(f"{dataset} {w}: lịch sử cỡ bước")
        ax.grid(True, ls="--", alpha=.3)
    axes[0][0].legend(fontsize=8)
    save(fig, root, "fig09_gamma_history")
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for (stop, a), g in fin_returns.groupby(["stop_run", "algorithm"]):
        if stop not in (PRIMARY, "-"):
            continue
        g = g.sort_values("month")
        ax.plot(pd.PeriodIndex(g.month, freq="M").to_timestamp(), pm.wealth_path(g.oos_return), label=a, **style(a))
    ax.set_yscale("log")
    ax.set_xlabel("Tháng")
    ax.set_ylabel("Giá trị tích lũy (log, bắt đầu 1)")
    ax.set_title(f"{dataset} OOS 1976-07..2006-06, {PRIMARY}, x_portfolio, tái cân bằng hàng tháng, chưa trừ phí")
    ax.grid(True, ls="--", alpha=.3)
    ax.legend(fontsize=8, ncol=2)
    save(fig, root, "fig10_cumulative_wealth")
    plt.close(fig)
    for df, col, label, name in ((active_year, "n_active", "Số tài sản có |x|>1e-5", "fig11_active_by_year"),
                                 (turnover_year, "trading_turnover", "Turnover giao dịch trong năm (L1)", "fig12_turnover_by_year")):
        fig, ax = plt.subplots(figsize=(10, 4.2))
        for a in ALGS + ["reference"]:
            g = df[(df.algorithm == a) & (df.stop_run.isin([PRIMARY, "-"]))].copy()
            g["n"] = g.window_id.map(wnum)
            g = g.sort_values("n")
            ax.plot(g.n + 1975, g[col], marker="o", ms=3, label=a, **style(a))
        ax.set_xlabel("Năm bắt đầu OOS (tháng 7)")
        ax.set_ylabel(label)
        ax.set_title(f"{dataset}, {PRIMARY}")
        ax.grid(True, ls="--", alpha=.3)
        ax.legend(fontsize=8, ncol=3)
        save(fig, root, name)
        plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    for a in ALGS:
        x5 = weights[(weights.stop_run == "case3_1e-5") & (weights.algorithm == a) & (weights.kind == "x_portfolio")]
        x8 = weights[(weights.stop_run == "case3_1e-8") & (weights.algorithm == a) & (weights.kind == "x_portfolio")]
        assets = [c for c in x5.columns if c not in ("dataset", "window_id", "stop_run", "algorithm", "kind")]
        diff = np.sqrt((x5.set_index("window_id")[assets].sub(x8.set_index("window_id")[assets]) ** 2).sum(axis=1))
        n = [wnum(w) for w in diff.index]
        order = np.argsort(n)
        axes[0].semilogy(np.array(n)[order], diff.to_numpy()[order].clip(1e-16), marker="o", ms=3, label=a, **style(a))
        r5 = fin_returns[(fin_returns.stop_run == "case3_1e-5") & (fin_returns.algorithm == a)].sort_values("month")
        r8 = fin_returns[(fin_returns.stop_run == "case3_1e-8") & (fin_returns.algorithm == a)].sort_values("month")
        axes[1].plot(pd.PeriodIndex(r5.month, freq="M").to_timestamp(),
                     pm.wealth_path(r5.oos_return) - pm.wealth_path(r8.oos_return.to_numpy()), label=a, **style(a))
    axes[0].set_xlabel("Cửa sổ")
    axes[0].set_ylabel(r"$\|x_{1e-5} - x_{1e-8}\|_2$ (x_portfolio)")
    axes[0].set_title("Khác biệt trọng số giữa hai mức tol")
    axes[1].set_xlabel("Tháng")
    axes[1].set_ylabel("Wealth(1e-5) − Wealth(1e-8)")
    axes[1].set_title("Khác biệt giá trị tích lũy")
    for ax in axes:
        ax.grid(True, ls="--", alpha=.3)
    axes[0].legend(fontsize=8)
    save(fig, root, "fig13_tol_comparison")
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--root", default=None, help="thư mục run thay cho results/<run-id> (vd. bản sao để kiểm tra)")
    args = ap.parse_args(argv)
    root = Path(args.root) if args.root else Path("results") / args.run_id
    config = json.loads((root / "config.json").read_text(encoding="utf-8"))
    runs = pd.read_csv(root / "runs.csv")
    returns = pd.read_csv(root / "oos_returns.csv")
    weights = pd.read_csv(root / "weights.csv.gz")
    hist = pd.read_csv(root / "history_representative.csv.gz")
    refs = pd.read_csv(root / "reference_checks.csv")
    # Kiểm tra toàn vẹn trước khi phân tích.
    assert len(runs) == 720 and runs.config_id.is_unique, len(runs)
    assert set(runs.stop_run) == set(STOPS) and set(runs.algorithm) == set(ALGS)
    assert runs.groupby(["stop_run", "algorithm"]).size().eq(30).all()
    assert len(refs) == 30
    dataset = config["datasets"][0]
    assert len(config["datasets"]) == 1, "analyzer xử lý một dataset mỗi run"
    (root / "tables").mkdir(exist_ok=True)
    t1 = pd.DataFrame([dict(parameter=k, value=json.dumps(v, ensure_ascii=False)) for k, v in config.items()])
    t1.to_csv(root / "tables" / "table1_parameters.csv", index=False)
    for i, stop in zip((2, 3, 4, 5), STOPS):
        performance_table(runs, stop).to_csv(root / "tables" / f"table{i}_performance_{stop}.csv", index=False)
    pairs, psum = paired(runs, config["paired_rules"]["time_tie_pct"])
    pairs.to_csv(root / "tables" / "table6_paired_by_window.csv", index=False)
    psum.to_csv(root / "tables" / "table6_paired_summary.csv", index=False)
    fin, active_year = finance(returns, runs, weights, STOPS)
    test_assets = {}
    data_cols = [c for c in weights.columns if c not in ("dataset", "window_id", "stop_run", "algorithm", "kind")]
    for w in refs.window_id:
        z = np.load(root / "windows" / f"{dataset}_{w}" / "reference.npz")
        test_assets[w] = pd.DataFrame(z["R_test"], columns=data_cols)
    tov, tov_year = turnover_tables(test_assets, weights, STOPS)
    fin.to_csv(root / "tables" / "table7_financial.csv", index=False)
    act = active_year.groupby(["stop_run", "algorithm"]).agg(mean_n_active=("n_active", "mean"),
                                                              min_n_active=("n_active", "min"), max_n_active=("n_active", "max"),
                                                              mean_herfindahl=("herfindahl", "mean")).reset_index()
    act.merge(tov, on=["stop_run", "algorithm"]).to_csv(root / "tables" / "table8_active_hhi_turnover.csv", index=False)
    active_year.to_csv(root / "tables" / "table8_active_by_year.csv", index=False)
    tov_year.to_csv(root / "tables" / "table8_turnover_by_year.csv", index=False)
    tol_comparison(runs, weights, fin).to_csv(root / "tables" / "table9_tol_comparison.csv", index=False)
    kkt_sensitivity(runs).to_csv(root / "tables" / "table10_kkt_support_sensitivity.csv", index=False)
    refs.to_csv(root / "tables" / "table10_reference_checks.csv", index=False)
    figures(root, runs, pairs, hist, returns, active_year, tov_year, weights, dataset)
    extra_tables(root, config, dataset, refs, weights, returns)
    print("[analysis] xong:", root / "tables", root / "figures")


if __name__ == "__main__":
    main()
