"""Giai đoạn 8C/8D/8E và tổng hợp. Tái sử dụng output GĐ3, 6, 7, 8B; không sửa thuật toán/mô hình.

    .venv/bin/python -B experiments/stage8_runner.py --part c --config configs/stage_08c.json
    .venv/bin/python -B experiments/stage8_runner.py --part d --config configs/stage_08d.json [--workers 10]
    .venv/bin/python -B experiments/stage8_runner.py --part e --config configs/stage_08e.json
    .venv/bin/python -B experiments/stage8_runner.py --part summary --config configs/stage_08e.json

8D có checkpoint runs/<id>/row.json (ghi cuối) và kiểm tra hash config khi resume.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
import portfolio_metrics as pm  # noqa: E402
import stage8_tools as st  # noqa: E402
from portfolio_data import load_dataset, sha256  # noqa: E402
from rolling_window import make_windows, slice_window  # noqa: E402

B8 = ROOT / "results" / "stage08b_benchmarks_20261211"
HIST = {"FF48": ROOT / "results" / "stage06_ff48_20261211", "FF100": ROOT / "results" / "stage07_ff100_20261211"}
BENCH = ["EW", "GMV", "IVP", "S-GMV"]
COL = {"EW": "#7f7f7f", "GMV": "#17becf", "IVP": "#bcbd22", "S-GMV": "#e377c2", "reference": "#000000"}


def plt_():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def save(fig, path):
    for ext in ("png", "pdf"):
        fig.savefig(f"{path}.{ext}", dpi=150, bbox_inches="tight")
    plt_().close(fig)


def prepare_out(cfg, args):
    out = ROOT / "results" / cfg["run_id"]
    (out / "tables").mkdir(parents=True, exist_ok=True)
    (out / "figures").mkdir(exist_ok=True)
    h = sha256(args.config)
    stamp = out / "config_sha256.txt"
    if stamp.exists() and stamp.read_text().strip() != h:
        raise SystemExit("Config đã đổi so với run hiện có; dùng run_id mới, không ghi đè.")
    stamp.write_text(h)
    (out / "config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False))
    return out


def finish(out, stage, **kw):
    (out / "complete.json").write_text(json.dumps(dict(stage=stage, complete=True, **kw), indent=2, ensure_ascii=False))


# ---------------------------------------------------------------- 8C
def part_c(cfg, out):
    R = pd.read_csv(B8 / "oos_returns.csv")
    rows, sens = [], []
    for ds in cfg["datasets"]:
        P = R[R.dataset == ds].pivot(index="month", columns="strategy", values="oos_return")
        assert len(P) == 360
        for k, b in enumerate(BENCH):
            for L in cfg["block_lengths"]:
                res = st.paired_block_bootstrap(P["reference"], P[b], L, cfg["n_boot"], cfg["seed"] + k, cfg["alpha"])
                rec = dict(dataset=ds, benchmark=b, block=L, msr_research=st.msr(P["reference"]),
                           msr_benchmark=st.msr(P[b]), **res)
                sens.append(rec)
                if L == cfg["main_block"]:
                    rows.append(dict(rec, **{f"jkm_{kk}": v for kk, v in st.jobson_korkie_memmel(P["reference"], P[b]).items()}))
    T = pd.DataFrame(rows)
    T["p_holm_within_dataset"] = T.groupby("dataset").p_value.transform(lambda s: st.holm(s.values))
    T["p_holm_all8"] = st.holm(T.p_value.values)
    T["jkm_p_holm_all8"] = st.holm(T.jkm_p_value.values)
    T["significant_5pct_holm_all8"] = T.p_holm_all8 < cfg["alpha"]
    T.to_csv(out / "tables" / "table1_sharpe_tests.csv", index=False)
    S = pd.DataFrame(sens)
    S.to_csv(out / "tables" / "table2_block_sensitivity.csv", index=False)
    plt = plt_()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), sharey=True)
    for ax, ds in zip(axes, cfg["datasets"]):
        for b in BENCH:
            s = S[(S.dataset == ds) & (S.benchmark == b)]
            ax.errorbar(s.block + 0.15 * BENCH.index(b), s["diff"], yerr=[s["diff"] - s.ci_low, s.ci_high - s["diff"]],
                        fmt="o-", capsize=3, color=COL[b], label=f"NC − {b}")
        ax.axhline(0, color="k", lw=0.8); ax.set_xscale("log"); ax.set_xticks(cfg["block_lengths"], cfg["block_lengths"])
        ax.set_xlabel("Độ dài khối (tháng)"); ax.set_title(f"{ds}: Δ m/σ và CI 95% bootstrap")
    axes[0].set_ylabel("Δ m/σ năm (NC − benchmark)"); axes[0].legend(fontsize=8)
    save(fig, out / "figures" / "fig01_sharpe_diff_ci")
    # Hiệu năng thuật toán (mô tả, không suy luận: 30 cửa sổ có train chồng lấn)
    perf = algorithm_performance()
    perf.to_csv(out / "tables" / "table3_irfbsm_relaxed_vs_original.csv", index=False)
    finish(out, "8C", n_tests=len(T), n_boot=cfg["n_boot"], seed=cfg["seed"])
    return T, perf


def algorithm_performance():
    rows = []
    for ds, d in HIST.items():
        r = pd.read_csv(d / "runs.csv")
        for stop in ["case3_1e-5", "case3_1e-8"]:
            s = r[r.stop_run == stop].set_index(["window_id", "algorithm"])
            o, n = s.xs("IRFBSM", level=1), s.xs("IRFBSM_relaxed_mu", level=1)
            both = o.official & n.official
            red = 100 * (o.iterations - n.iterations) / o.iterations
            redB = 100 * (o.n_B_total - n.n_B_total) / o.n_B_total
            red, redB = red[both], redB[both]
            q = np.percentile(red, [10, 25, 50, 75, 90])
            rows.append(dict(dataset=ds, stop_run=stop, n_pairs=int(both.sum()),
                             official_rate_orig=float(o.official.mean()), official_rate_relaxed=float(n.official.mean()),
                             iter_red_mean=red.mean(), iter_red_median=red.median(), iter_red_std=red.std(ddof=1),
                             iter_red_min=red.min(), iter_red_max=red.max(),
                             iter_red_p10=q[0], iter_red_p25=q[1], iter_red_p75=q[3], iter_red_p90=q[4],
                             win=int((n.iterations < o.iterations)[both].sum()), tie=int((n.iterations == o.iterations)[both].sum()),
                             loss=int((n.iterations > o.iterations)[both].sum()),
                             nB_orig_median=o.n_B_total[both].median(), nB_relaxed_median=n.n_B_total[both].median(),
                             nprox_orig_median=o.n_prox_total[both].median(), nprox_relaxed_median=n.n_prox_total[both].median(),
                             nB_red_median=redB.median(),
                             timing_note="FF48 tuần tự (tham khảo)" if ds == "FF48" else "FF100 phần lớn 10 worker: chỉ tham khảo"))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- 8D
def _d_task(args):
    cfg, ds, wid, c, p, out = args
    from portfolio_model import PortfolioProblem
    import portfolio_stage5 as s5
    import portfolio_stage4 as s4
    rid = f"{ds}_{wid}_c{c}_p{p}"
    rdir = Path(out) / "runs" / rid
    if (rdir / "row.json").exists():
        return rid
    returns, mask, _ = load_dataset(ds, ROOT)
    w = next(x for x in make_windows() if x.window_id == wid)
    s = slice_window(returns, w, mask)
    base = json.loads((HIST[ds] / "config.json").read_text())
    conf = dict(base, relaxed_mu=dict(c=c, p=p))
    P = PortfolioProblem(s["R_train"], lambda_reg=base["lambda_reg"], asset_ids=tuple(returns.columns))
    wdir = HIST[ds] / "windows" / f"{ds}_{wid}"
    ref = dict(best=dict(x=np.load(wdir / "reference.npz")["x_star"],
                         objective=json.loads((wdir / "reference.json").read_text())["f_star"]))
    stop = next(x for x in base["stopping_runs"] if x["name"] == cfg["stop_run"])
    alg = "IRFBSM" if c == 0 else "IRFBSM_relaxed_mu"
    try:
        row, *_ = s5.run_one(P, s["R_test"], alg, conf, stop, ref, repeats=1)
        res, _ = s4.solver_call(P, alg, conf, stop, record_history=True) if wid == cfg["gamma_history_window"] else (None, None)
        if res is not None:
            g = res["gamma_next_history"]
            pd.DataFrame(dict(k=list(g.keys()), gamma=list(g.values()), L=P.L)).to_csv(rdir.parent.parent / "gamma" / f"{rid}.csv", index=False)
        row = {k: row[k] for k in ("iterations", "status", "official", "stop_reason", "n_B_total", "n_prox_total",
                                     "gamma_final", "L", "r_vi_raw", "r_feas_raw", "objective_gap_raw", "wall_seconds_median")}
        row["error_message"] = None
    except Exception as e:  # ghi nhận lỗi, không bỏ qua
        row = dict(iterations=None, status="error", official=False, error_message=repr(e))
    from benchmark_vi import parameter_group
    row.update(dict(dataset=ds, window_id=wid, c=c, p=p, algorithm=alg, **parameter_group(0.5, 0.8, 0.1, c, p)))
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "row.json").write_text(json.dumps(row, default=float))
    return rid


def part_d(cfg, out, workers):
    (out / "gamma").mkdir(exist_ok=True)
    tasks = []
    for ds in cfg["datasets"]:
        for wid in cfg["windows"]:
            tasks.append((cfg, ds, wid, 0.0, 1.1, str(out)))  # c=0: một cấu hình (p không tác động)
            tasks += [(cfg, ds, wid, c, p, str(out)) for c in cfg["c"] if c > 0 for p in cfg["p"]]
    with ProcessPoolExecutor(workers) as ex:
        for i, rid in enumerate(ex.map(_d_task, tasks), 1):
            if i % 20 == 0:
                print(f"[8D] {i}/{len(tasks)}", flush=True)
    rows = [json.loads(f.read_text()) for f in sorted((out / "runs").glob("*/row.json"))]
    D = pd.DataFrame(rows)
    D.to_csv(out / "tables" / "table0_raw_runs.csv", index=False)
    # Đối chiếu c=0 với IRFBSM GĐ6/7
    chk = []
    for ds in cfg["datasets"]:
        h = pd.read_csv(HIST[ds] / "runs.csv")
        h = h[(h.stop_run == cfg["stop_run"]) & (h.algorithm == "IRFBSM")].set_index("window_id").iterations
        z = D[(D.dataset == ds) & (D.c == 0)].set_index("window_id").iterations
        chk += [dict(dataset=ds, window_id=w, iter_stage8d=z[w], iter_historical=h[w], match=bool(z[w] == h[w])) for w in z.index]
    pd.DataFrame(chk).to_csv(out / "tables" / "table1_c0_reproduces_irfbsm.csv", index=False)
    base = D[D.c == 0].set_index(["dataset", "window_id"]).iterations
    E = D[D.c > 0].copy()
    E["iter_red_pct"] = [100 * (base[(r.dataset, r.window_id)] - r.iterations) / base[(r.dataset, r.window_id)]
                         if r.official else np.nan for r in E.itertuples()]
    E.to_csv(out / "tables" / "table2_by_window.csv", index=False)
    G = E.groupby(["dataset", "c", "p"]).agg(parameter_group=("parameter_group", "first"), mu_eff_upper=("mu_eff_upper", "first"),
                                             official_rate=("official", "mean"), iter_median=("iterations", "median"),
                                             iter_red_mean=("iter_red_pct", "mean"), iter_red_median=("iter_red_pct", "median"),
                                             iter_red_min=("iter_red_pct", "min"), iter_red_max=("iter_red_pct", "max"),
                                             n_worse=("iter_red_pct", lambda s: int((s < 0).sum())),
                                             nB_median=("n_B_total", "median")).reset_index()
    G.to_csv(out / "tables" / "table3_c_p_summary.csv", index=False)
    plt = plt_()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, ds in zip(axes, cfg["datasets"]):
        M = G[G.dataset == ds].pivot(index="c", columns="p", values="iter_red_median")
        im = ax.imshow(M.values, cmap="RdYlGn", vmin=-15, vmax=15, aspect="auto")
        ax.set_xticks(range(M.shape[1]), M.columns); ax.set_yticks(range(M.shape[0]), M.index)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                grp = G[(G.dataset == ds) & (G.c == M.index[i]) & (G.p == M.columns[j])].parameter_group.iloc[0]
                ax.text(j, i, f"{M.values[i, j]:.1f}{'' if grp == 'A' else '*'}", ha="center", va="center", fontsize=8)
        ax.set_xlabel("p"); ax.set_ylabel("c"); ax.set_title(f"{ds}: trung vị % giảm vòng vs IRFBSM (* = nhóm B)")
    fig.colorbar(im, ax=axes); save(fig, out / "figures" / "fig01_heatmap_c_p")
    for key, xlab, other in [("c", "c", "p"), ("p", "p", "c")]:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4))
        for ax, ds in zip(axes, cfg["datasets"]):
            for v, g in G[G.dataset == ds].groupby(other):
                ax.plot(g[key], g.iter_red_median, "o-", label=f"{other}={v}")
            ax.axhline(0, color="k", lw=.8); ax.set_xlabel(xlab); ax.set_ylabel("trung vị % giảm vòng"); ax.set_title(ds); ax.legend(fontsize=7)
        save(fig, out / "figures" / f"fig0{2 if key == 'c' else 3}_effect_{key}")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, ds in zip(axes, cfg["datasets"]):
        for f in sorted((out / "gamma").glob(f"{ds}_*_p1.1.csv")) + sorted((out / "gamma").glob(f"{ds}_*_c5.0_p*.csv")):
            g = pd.read_csv(f)
            ax.plot(g.k, g.gamma * g.L, lw=1, label=f.stem.split("_", 2)[2])
        ax.set_xscale("log"); ax.set_xlabel("k"); ax.set_ylabel("γ_k · L"); ax.set_title(f"{ds} {cfg['gamma_history_window']}: γ"); ax.legend(fontsize=6)
    save(fig, out / "figures" / "fig04_gamma_history")
    finish(out, "8D", n_runs=len(D))
    return G, pd.DataFrame(chk), D


# ---------------------------------------------------------------- 8E
def _weights(ds, assets):
    W = pd.read_csv(B8 / "weights.csv.gz")
    W = W[W.dataset == ds]
    return {k: [g[g.window_id == f"W{i}"][assets].to_numpy(float)[0] for i in range(1, 31)]
            for k, g in W.groupby("strategy")}, assets


def cost_table(weights, R_tests, months, costs, ds, policy):
    rows, paths = [], []
    Rm = np.vstack(R_tests)
    for k, ws in weights.items():
        targets = [x for x, R in zip(ws, R_tests) for _ in range(len(R))]
        base = None
        for c_bps in costs:
            net, tau = st.net_returns(targets, Rm, c_bps * 1e-4)
            perf = pm.performance(net)
            if base is None:
                base = perf
            rows.append(dict(dataset=ds, policy=policy, strategy=k, cost_bps=c_bps, annual_net_return=perf["annual_return"],
                             annual_volatility=perf["annual_volatility"], msr_net=perf["sharpe_m_over_sigma"],
                             net_wealth=perf["final_wealth"], total_cost_fraction=float((c_bps * 1e-4 * tau).sum()),
                             trading_turnover_total=float(tau.sum()), annual_trading_turnover=float(tau.sum()) / 30,
                             msr_drop_vs_0=base["sharpe_m_over_sigma"] - perf["sharpe_m_over_sigma"],
                             wealth_drop_pct_vs_0=100 * (1 - perf["final_wealth"] / base["final_wealth"]),
                             mean_n_active=float(np.mean([pm.n_active(x) for x in ws]))))
            paths += [dict(dataset=ds, policy=policy, strategy=k, cost_bps=c_bps, month=m, net_return=r) for m, r in zip(months, net)]
    return rows, paths


def part_e(cfg, out):
    from reference_solver import reference_solution
    import financial_benchmarks as fb
    rows, paths, uni = [], [], []
    for ds in cfg["datasets"]:
        returns, mask, _ = load_dataset(ds, ROOT)
        assets = list(returns.columns)
        ws, _ = _weights(ds, assets)
        sel = {k: ws[k] for k in ["reference"] + BENCH}
        wins = make_windows()
        sl = [slice_window(returns, w, mask) for w in wins]
        R_tests, months = [s["R_test"] for s in sl], sum((s["test_months"] for s in sl), [])
        r, p = cost_table(sel, R_tests, months, cfg["cost_bps"], ds, "fill_zero")
        rows += r; paths += p
        if ds != "FF100":
            continue
        # Độ nhạy: loại tài sản có ô thiếu trong TRAIN (chỉ thông tin train); tháng test thiếu vẫn ghi 0 (fill-zero),
        # vì tại thời điểm quyết định không biết trước ô test sẽ thiếu.
        alt = {k: [] for k in ["reference"] + BENCH}
        for w, s in zip(wins, sl):
            tr = pd.period_range(w.train_start, w.train_end, freq="M")
            te = pd.period_range(w.test_start, w.test_end, freq="M")
            keep = ~mask.loc[tr].any().to_numpy()
            Rk = s["R_train"][:, keep]
            mr = Rk.mean(0)
            ref = reference_solution(Rk, mr, float(mr.mean()))
            xs = {"reference": ref["best"]["x"], "EW": np.full(keep.sum(), 1 / keep.sum()),
                  "GMV": fb.solve_gmv(Rk)[0], "IVP": fb.ivp(Rk)[0], "S-GMV": fb.solve_gmv(Rk, shrink=True)[0]}
            for k, x in xs.items():
                full = np.zeros(len(assets)); full[keep] = x
                alt[k].append(full)
            uni.append(dict(window_id=w.window_id, n_universe=int(keep.sum()),
                            dropped=";".join(np.array(assets)[~keep]),
                            test_filled_cells_in_universe=int(mask.loc[te].to_numpy()[:, keep].sum()),
                            ref_kkt=ref["best"]["kkt_max_error"],
                            ref_n_active=pm.n_active(ref["best"]["x"]),
                            weight_l1_diff_vs_fillzero=float(np.abs(alt["reference"][-1] - ws["reference"][len(uni)]).sum())))
        r, p = cost_table(alt, R_tests, months, cfg["cost_bps"], ds, "drop_missing_train")
        rows += r; paths += p
    T = pd.DataFrame(rows)
    T.to_csv(out / "tables" / "table1_costs.csv", index=False)
    U = pd.DataFrame(uni)
    U.to_csv(out / "tables" / "table2_ff100_drop_universe.csv", index=False)
    Pth = pd.DataFrame(paths)
    Pth.to_csv(out / "net_returns.csv.gz", index=False)
    plt = plt_()
    order = ["reference"] + BENCH
    for metric, name, lab in [("msr_net", "fig01_msr_vs_cost", "m/σ sau phí"), ("net_wealth", "fig02_wealth_vs_cost", "Wealth ròng cuối kỳ")]:
        fig, axes = plt.subplots(1, 2, figsize=(12, 4))
        for ax, ds in zip(axes, cfg["datasets"]):
            for k in order:
                s = T[(T.dataset == ds) & (T.policy == "fill_zero") & (T.strategy == k)]
                ax.plot(s.cost_bps, s[metric], "o-", color=COL[k], lw=2.2 if k == "reference" else 1.2,
                        label="Mô hình NC" if k == "reference" else k)
            ax.set_xlabel("Phí (bps, trên mỗi đơn vị L1 giao dịch)"); ax.set_ylabel(lab); ax.set_title(ds); ax.legend(fontsize=8)
        save(fig, out / "figures" / name)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.5))
    for ax, ds in zip(axes, cfg["datasets"]):
        for k in order:
            for c_bps, ls in [(0, ":"), (max(cfg["cost_bps"]), "-")]:
                s = Pth[(Pth.dataset == ds) & (Pth.policy == "fill_zero") & (Pth.strategy == k) & (Pth.cost_bps == c_bps)]
                ax.plot(pd.PeriodIndex(s.month, freq="M").to_timestamp(), pm.wealth_path(s.net_return), ls=ls, color=COL[k],
                        label=f"{'NC' if k == 'reference' else k} {c_bps}bps")
        ax.set_yscale("log"); ax.set_title(f"{ds}: wealth ròng (… 0 bps, — {max(cfg['cost_bps'])} bps)"); ax.legend(fontsize=6, ncol=2)
    save(fig, out / "figures" / "fig03_net_wealth_paths")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, ds in zip(axes, cfg["datasets"]):
        s = T[(T.dataset == ds) & (T.policy == "fill_zero")].pivot(index="strategy", columns="cost_bps", values="msr_net").loc[order]
        s.plot.bar(ax=ax); ax.set_ylabel("m/σ sau phí"); ax.set_title(f"{ds}: so sánh chiến lược sau phí"); ax.tick_params(axis="x", rotation=0)
    save(fig, out / "figures" / "fig04_strategies_after_cost")
    s = T[(T.dataset == "FF100") & (T.cost_bps == 0)].pivot(index="strategy", columns="policy", values=["msr_net", "net_wealth"]).loc[order]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    s["msr_net"].plot.bar(ax=axes[0]); axes[0].set_title("FF100 m/σ: fill-zero vs loại tài sản thiếu (0 bps)")
    s["net_wealth"].plot.bar(ax=axes[1]); axes[1].set_title("FF100 wealth: fill-zero vs loại tài sản thiếu")
    for ax in axes:
        ax.tick_params(axis="x", rotation=0)
    save(fig, out / "figures" / "fig05_ff100_missing_policy")
    finish(out, "8E", cost_bps=cfg["cost_bps"])
    return T, U


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--part", required=True, choices=["c", "d", "e"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--workers", type=int, default=10)
    a = ap.parse_args()
    cfg = json.loads(Path(a.config).read_text())
    out = prepare_out(cfg, a)
    if a.part == "c":
        T, perf = part_c(cfg, out)
        print(T.to_string()); print(perf.to_string())
    elif a.part == "d":
        G, chk, D = part_d(cfg, out, min(a.workers, 10))
        print(chk.match.all(), (D.status == "error").sum()); print(G.to_string())
    else:
        T, U = part_e(cfg, out)
        print(T.to_string()); print(U.to_string())


if __name__ == "__main__":
    main()
