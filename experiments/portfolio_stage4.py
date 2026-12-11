"""Giai đoạn 4: manifest dữ liệu, kiểm tra mô hình, nghiệm tham chiếu, smoke W1 cho FF48 và FF100.

    python -B -m experiments.portfolio_stage4 --run-id stage04_YYYYMMDD

Không chạy rolling window/backtest, không dùng SA-IFB, không đánh giá ngoài mẫu.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import argparse
import importlib
import inspect
import json
import platform
import sys
from pathlib import Path

import numpy as np

from experiments.benchmark_vi import SOLVERS, clean, save_json, write_csv
from experiments.portfolio_data import DATASETS, load_dataset, missing_summary, window
from experiments.reference_solver import reference_solution
from portfolio_model import PortfolioProblem
from stopping_criteria import StoppingCriteria, make_portfolio_feasibility


def model_checks(P, rng):
    """Gradient (sai phân hữu hạn), L (Lipschitz), phép chiếu (KKT, không giãn)."""
    x = P.x_equal + rng.normal(scale=0.05, size=P.n)
    v = rng.normal(size=P.n)
    h = 1e-6
    fd = (P.f(x + h * v) - P.f(x - h * v)) / (2 * h)
    grad_err = abs(fd - P.B(x) @ v) / max(abs(fd), 1e-300)
    ratios = []
    for _ in range(20):
        a, b = rng.normal(size=P.n), rng.normal(size=P.n)
        ratios.append(np.linalg.norm(P.B(a) - P.B(b)) / np.linalg.norm(a - b))
    eig_max = float(np.linalg.eigvalsh(2.0 / P.T * P.R.T @ P.R).max())
    proj = []
    for _ in range(20):
        z1, z2 = P.x_equal + rng.normal(scale=0.5, size=(2, P.n))
        p1, p2 = P.project(z1), P.project(z2)
        # Bất đẳng thức đặc trưng phép chiếu: <z - P z, c - P z> <= 0 với c thuộc C (c = 1/N).
        char = float((z1 - p1) @ (P.x_equal - p1))
        proj.append(dict(feas=abs(p1.sum() - 1) + abs(P.mean_returns @ p1 - P.rho) + max(0.0, -p1.min()),
                         nonexpansive=float(np.linalg.norm(p1 - p2) - np.linalg.norm(z1 - z2)),
                         characterization=char, idempotent=float(np.max(np.abs(P.project(p1) - p1)))))
    return dict(gradient_rel_error=float(grad_err), L=P.L, L_eigvalsh=eig_max,
                L_rel_diff=abs(P.L - eig_max) / eig_max, max_lipschitz_ratio=float(max(ratios)),
                projection_max_feas=max(p["feas"] for p in proj),
                projection_max_nonexpansive_violation=max(p["nonexpansive"] for p in proj),
                projection_max_characterization=max(p["characterization"] for p in proj),
                projection_max_idempotent_error=max(p["idempotent"] for p in proj),
                rank_R=int(np.linalg.matrix_rank(P.R)), T=P.T, n=P.n, rho=P.rho)


def solver_call(P, algorithm, config, stop, *, record_history=False):
    module, name = SOLVERS[algorithm]
    function = getattr(importlib.import_module(module), name)
    gamma = config["steps"][algorithm]["gamma_multiplier"] / P.L
    criteria = StoppingCriteria(case=stop["case"], gamma_ref=1.0 / P.L,
                                feasibility=make_portfolio_feasibility(P.mean_returns, P.rho, no_short=True),
                                tol=stop["tol"], strict=stop["strict"], check_initial=True,
                                record_history=record_history, final_diagnostics=True)
    kw = dict(x0=P.x_equal, B=P.B, prox=P.prox, gamma=gamma, max_iter=stop["max_iter"],
              stopping=criteria, iter_list=())
    if "x_minus1" in inspect.signature(function).parameters:
        kw["x_minus1"] = P.x_equal
    if algorithm == "RFBSM":
        kw.update(theta=config["irfbsm"]["theta"], mu=config["irfbsm"]["mu"])
    elif algorithm.startswith("IRFBSM"):
        kw.update(config["irfbsm"])
        if algorithm == "IRFBSM_relaxed_mu":
            kw.update(config["relaxed_mu"])
    elif algorithm == "Tseng_LS":
        kw.update(config["line_search"])
    return function(**kw), gamma


def summarize(P, algorithm, stop, result, gamma, ref, walls, cpus, config, meta):
    x = result["x"]
    x_star = ref["best"]["x"]
    thr = config["active_threshold"]
    keys = ("iterations", "stop_met", "stop_reason", "status", "error_message", "r_x", "r_feas",
            "r_fixed_point", "r_vi", "optimality_met", "n_B", "n_prox", "n_B_total", "n_prox_total")
    row = dict(meta, algorithm=algorithm, stop_run=stop["name"], stop_case=stop["case"], stop_tol=stop["tol"],
               lambda_reg=P.lambda_reg, L=P.L, gamma_init=gamma,
               gamma_final=result["gamma_next_history"].get(result["iterations"], gamma),
               wall_seconds_median=float(np.median(walls)), wall_seconds_all=json.dumps(walls),
               cpu_seconds_median=float(np.median(cpus)),
               **{k: result.get(k) for k in keys},
               objective=P.objective(x), f=P.f(x), f_star=ref["best"]["objective"],
               objective_gap=P.f(x) - ref["best"]["objective"],
               dist_to_ref=float(np.linalg.norm(x - x_star)),
               dist_to_ref_inf=float(np.max(np.abs(x - x_star))),
               n_active=int(np.sum(x > thr)), n_active_ref=int(np.sum(x_star > thr)),
               negative_exposure=float(np.sum(np.minimum(x, 0))), min_weight=float(x.min()),
               sum_weights_minus_1=float(x.sum() - 1), return_gap=float(P.mean_returns @ x - P.rho))
    for k in ("mu", "theta", "alpha"):
        row[k] = config["irfbsm"][k] if algorithm in ("RFBSM", "IRFBSM", "IRFBSM_relaxed_mu") and (k != "alpha" or algorithm != "RFBSM") else None
    row["c"] = config["relaxed_mu"]["c"] if algorithm == "IRFBSM_relaxed_mu" else None
    row["p"] = config["relaxed_mu"]["p"] if algorithm == "IRFBSM_relaxed_mu" else None
    if algorithm == "Tseng_LS":
        row["total_backtracks"] = result.get("total_backtracks")
    return row


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", default="configs/stage_04.json")
    args = ap.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    root = Path("results") / args.run_id
    if root.exists():
        raise SystemExit(f"{root} đã tồn tại; dùng run-id mới, không ghi đè.")
    root.mkdir(parents=True)
    save_json(root / "config.json", config)
    save_json(root / "environment.json", dict(python=sys.version, platform=platform.platform(),
              numpy=np.__version__, scipy=importlib.import_module("scipy").__version__,
              cvxpy=getattr(importlib.import_module("cvxpy"), "__version__", None),
              threads={k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}))
    rng = np.random.default_rng(20261211)
    first, last = config["study_period"]["first_train"], config["study_period"]["last_test"]

    # 1. Manifest dữ liệu
    manifest, data = [], {}
    for name in config["datasets"]:
        returns, mask, info = load_dataset(name)
        info["missing_study_period"] = missing_summary(mask, first, last)
        info["missing_by_column_all"] = {k: int(v) for k, v in mask.sum()[mask.sum() > 0].items()}
        info["months_in_study_period"] = int(len(returns.loc[first:last]))
        manifest.append(info)
        data[name] = (returns, mask)
    save_json(root / "data_manifest.json", manifest)

    # 2. Kiểm tra mô hình + nghiệm tham chiếu cửa sổ W1 cho cả ba bộ
    checks, references = [], {}
    for name in config["datasets"]:
        for wid, (ts, te) in config["reference_windows"].items():
            w = window(data[name][0], ts, te)
            P = PortfolioProblem(w["R_train"], lambda_reg=config["lambda_reg"], asset_ids=tuple(data[name][0].columns))
            mc = model_checks(P, rng)
            ref = reference_solution(P.R, P.mean_returns, P.rho)
            references[(name, wid)] = (P, ref)
            row = dict(dataset=name, window_id=wid, train_start=ts, train_end=te,
                       missing_filled_in_window=missing_summary(data[name][1], ts, te)["cells"], **mc,
                       ref_solver=ref["best"]["solver"], ref_objective=ref["best"]["objective"], ref_kkt_max_error=ref["best"]["kkt_max_error"],
                       ref_unique=ref["unique"], ref_solver_agreement_inf=ref["solver_agreement_inf"],
                       ref_objective_spread=ref["objective_spread"],
                       projection_max_root_iterations=P.max_root_iterations)
            for c in ref["candidates"]:
                row[f"{c['solver']}_status"] = c["status"]
                row[f"{c['solver']}_objective"] = c["objective"]
                for k, v in c["kkt"].items():
                    row[f"{c['solver']}_kkt_{k}"] = json.dumps(v) if isinstance(v, list) else v
            checks.append(row)
            np.savez(root / f"reference_{name}_{wid}.npz", x_star=ref["best"]["x"], asset_ids=np.array(P.asset_ids),
                     mean_returns=P.mean_returns, rho=P.rho, L=P.L)
            print(f"[check] {name} {wid}: grad_err={mc['gradient_rel_error']:.1e} "
                  f"proj_feas={mc['projection_max_feas']:.1e} ref={ref['best']['solver']} "
                  f"agree={ref['solver_agreement_inf']:.1e} unique={ref['unique']}", flush=True)
    write_csv(root / "model_checks.csv", checks)

    # 3. Smoke W1: từng bộ dữ liệu x 6 solver x 2 tiêu chuẩn dừng
    sm = config["smoke"]
    rows, weights, histories = [], [], []
    for dataset in sm["datasets"]:
        P, ref = references[(dataset, sm["window_id"])]
        meta = dict(run_id=args.run_id, dataset=dataset, window_id=sm["window_id"],
                    train_start=sm["train_start"], train_end=sm["train_end"],
                    test_start=sm["test_start"], test_end=sm["test_end"])
        for stop in config["stopping_runs"]:
            for algorithm in config["algorithms"]:
                walls, cpus, result = [], [], None
                for _ in range(config["timing_repeats"]):
                    result, gamma = solver_call(P, algorithm, config, stop)
                    walls.append(result["elapsed_time"])
                    cpus.append(result["cpu_seconds"])
                row = summarize(P, algorithm, stop, result, gamma, ref, walls, cpus, config, meta)
                rows.append(row)
                weights.append(dict(dataset=dataset, algorithm=algorithm, stop_run=stop["name"],
                                    **{a: float(v) for a, v in zip(P.asset_ids, result["x"])}))
                print(f"[smoke] {dataset:5s} {stop['name']:15s} {algorithm:18s} it={row['iterations']:>6} "
                      f"status={row['status']} r_vi={row['r_vi']:.2e} gap={row['objective_gap']:.2e} "
                      f"dist={row['dist_to_ref']:.2e} wall={row['wall_seconds_median']:.3f}s", flush=True)
                if stop["name"] == "accuracy_case3":
                    hist, _ = solver_call(P, algorithm, config, stop, record_history=True)
                    for k, v in hist["stopping_residual_history"].items():
                        histories.append(dict(dataset=dataset, algorithm=algorithm, k=k,
                                              time=hist["time_history"].get(k), **v))
        weights.append(dict(dataset=dataset, algorithm="reference_" + ref["best"]["solver"], stop_run="reference",
                            **{a: float(v) for a, v in zip(P.asset_ids, ref["best"]["x"])}))
    write_csv(root / "smoke_summary.csv", rows)
    for dataset in sm["datasets"]:
        write_csv(root / f"smoke_weights_{dataset}.csv", [w for w in weights if w["dataset"] == dataset])
    write_csv(root / "smoke_history_accuracy.csv", histories)
    for dataset in sm["datasets"]:
        plot(root, [h for h in histories if h["dataset"] == dataset], dataset)
    save_json(root / "complete.json", dict(rows=len(rows), stage=4))


def plot(root, histories, dataset):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for algorithm in sorted({h["algorithm"] for h in histories}):
        hs = [h for h in histories if h["algorithm"] == algorithm and h["r_vi"] is not None]
        k = [h["k"] for h in hs]
        r = [max(h["r_vi"], 1e-16) for h in hs]  # chặn dưới chỉ để hiển thị log
        axes[0].semilogy(k, r, label=algorithm, lw=1.3)
        axes[1].semilogy([h["time"] for h in hs], r, label=algorithm, lw=1.3)
    for ax, xl in zip(axes, ("Vòng lặp k", "Wall time (s)")):
        ax.axhline(1e-8, color="gray", ls="--", lw=.8)
        ax.set_xlabel(xl)
        ax.set_ylabel(r"$r_{VIP}(x^k)$ (Case 3)")
        ax.grid(True, ls="--", alpha=.3)
    axes[0].legend(fontsize=8)
    fig.suptitle(f"{dataset}, cửa sổ W1 (train 1971-07..1976-06), tol 1e-8")
    fig.tight_layout()
    (root / "figures").mkdir(exist_ok=True)
    fig.savefig(root / "figures" / f"smoke_{dataset.lower()}_w1_residual.png", dpi=150)
    fig.savefig(root / "figures" / f"smoke_{dataset.lower()}_w1_residual.pdf")


if __name__ == "__main__":
    main()
