"""Giai đoạn 5: rolling window pilot W1–W3 cho FF48 và FF100, 6 solver, Case 1/2/3.

    python -B -m experiments.portfolio_stage5 --run-id stage05_YYYYMMDD

Không chạy đủ 30 cửa sổ, không FF10, không SA-IFB.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import argparse
import importlib
import json
import platform
import sys
from pathlib import Path
from time import perf_counter

import numpy as np

import portfolio_metrics as pm
from experiments.benchmark_vi import save_json, write_csv
from experiments.portfolio_data import load_dataset
from experiments.portfolio_stage4 import solver_call
from experiments.reference_solver import kkt_certificate, reference_solution
from experiments.rolling_window import make_windows, slice_window
from portfolio_model import PortfolioProblem
from stopping_criteria import fixed_point_residual, portfolio_feasibility


def point_diagnostics(P, x, f_star):
    """Phần dư và objective gap của một điểm; không ép gap âm về 0."""
    r_feas = portfolio_feasibility(x, P.mean_returns, P.rho, no_short=True)
    r_fp = fixed_point_residual(x, P.B, P.prox, 1.0 / P.L)
    return dict(r_feas=r_feas, r_vi=r_fp + r_feas, objective_gap=P.f(x) - f_star)


def run_one(P, R_test, algorithm, config, stop, ref, repeats=1):
    """Một lượt (thuật toán, tiêu chuẩn dừng) trên một cửa sổ.

    Trả về (row, x_raw, x_portfolio, returns). Trạng thái hội tụ chỉ dựa vào x_raw.
    """
    walls, cpus, xs = [], [], []
    for _ in range(repeats):
        result, gamma = solver_call(P, algorithm, config, stop)
        walls.append(result["elapsed_time"])
        cpus.append(result["cpu_seconds"])
        xs.append(result["x"])
    reproducible = all(np.array_equal(xs[0], x) for x in xs[1:])
    x_raw = result["x"]
    t0 = perf_counter()
    x_port = P.project(x_raw)
    projection_seconds = perf_counter() - t0
    f_star = ref["best"]["objective"]
    raw = point_diagnostics(P, x_raw, f_star)
    port = point_diagnostics(P, x_port, f_star)
    kkt = kkt_certificate(x_port, P.R, P.mean_returns, P.rho)
    official = bool(result.get("status") == "stopped" and result.get("optimality_met") is True
                    and result.get("feasible_met") is True)
    row = dict(algorithm=algorithm, stop_run=stop["name"], stop_case=stop["case"], stop_tol=stop["tol"],
               status=result.get("status"), stop_reason=result.get("stop_reason"),
               error_message=result.get("error_message"), iterations=result["iterations"],
               stop_met=result.get("stop_met"), optimality_met=result.get("optimality_met"),
               feasible_met=result.get("feasible_met"), official=official,
               zero_iteration_stop=bool(result["iterations"] == 0 and result.get("stop_met")),
               wall_seconds_median=float(np.median(walls)), cpu_seconds_median=float(np.median(cpus)),
               wall_seconds_all=json.dumps(walls), reproducible_across_repeats=reproducible,
               n_B=result.get("n_B"), n_prox=result.get("n_prox"),
               n_B_total=result.get("n_B_total"), n_prox_total=result.get("n_prox_total"),
               total_backtracks=result.get("total_backtracks"),
               gamma_init=gamma, gamma_final=result["gamma_next_history"].get(result["iterations"], gamma),
               L=P.L, r_x=result.get("r_x"),
               r_feas_raw=raw["r_feas"], r_vi_raw=raw["r_vi"], objective_gap_raw=raw["objective_gap"],
               r_feas_portfolio=port["r_feas"], r_vi_portfolio=port["r_vi"],
               objective_gap_portfolio=port["objective_gap"],
               kkt_stationarity_portfolio=kkt["stationarity"], kkt_dual_feas_portfolio=kkt["dual_feasibility"],
               projection_correction_norm=float(np.linalg.norm(x_port - x_raw)),
               projection_seconds=projection_seconds,
               dist_to_ref=float(np.linalg.norm(x_port - ref["best"]["x"])),
               n_active=pm.n_active(x_port, config["active_threshold"]),
               n_active_ref=pm.n_active(ref["best"]["x"], config["active_threshold"]),
               herfindahl=pm.herfindahl(x_port), negative_exposure_raw=float(np.minimum(x_raw, 0).sum()))
    returns = pm.oos_returns(R_test, x_port)
    row.update({f"oos_{k}": v for k, v in pm.performance(returns).items()})
    return row, x_raw, x_port, returns


def plots(root, rows, wealth):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    (root / "figures").mkdir(exist_ok=True)
    datasets = sorted({r["dataset"] for r in rows}, key=lambda d: int(d[2:]))
    algorithms = list(dict.fromkeys(r["algorithm"] for r in rows))
    for stop_name in ("case3_1e-5", "case3_1e-8"):
        fig, axes = plt.subplots(1, len(datasets), figsize=(6 * len(datasets), 4.2))
        for ax, ds in zip(np.atleast_1d(axes), datasets):
            wins = sorted({r["window_id"] for r in rows if r["dataset"] == ds}, key=lambda w: int(w[1:]))
            width = 0.8 / len(algorithms)
            for i, a in enumerate(algorithms):
                its = [next(r["iterations"] for r in rows if r["dataset"] == ds and r["window_id"] == w
                            and r["algorithm"] == a and r["stop_run"] == stop_name) for w in wins]
                ax.bar(np.arange(len(wins)) + i * width, its, width, label=a)
            ax.set_xticks(np.arange(len(wins)) + 0.4 - width / 2, wins)
            ax.set_ylabel("Số vòng lặp")
            ax.set_title(f"{ds}, {stop_name}")
            ax.grid(True, axis="y", ls="--", alpha=.3)
        np.atleast_1d(axes)[0].legend(fontsize=8)
        fig.tight_layout()
        fig.savefig(root / "figures" / f"iterations_{stop_name}.png", dpi=150)
        fig.savefig(root / "figures" / f"iterations_{stop_name}.pdf")
        plt.close(fig)
    fig, axes = plt.subplots(1, len(datasets), figsize=(6 * len(datasets), 4.2))
    for ax, ds in zip(np.atleast_1d(axes), datasets):
        for (d, name), path in wealth.items():
            if d == ds:
                ax.plot(np.arange(1, len(path) + 1), path, lw=1.2, label=name,
                        ls="--" if name in ("1/N", "reference") else "-")
        ax.set_xlabel("Tháng OOS (1976-07 → 1979-06)")
        ax.set_ylabel("Giá trị tích lũy (bắt đầu 1)")
        ax.set_title(f"{ds}: W1–W3, case3_1e-5, x_portfolio")
        ax.grid(True, ls="--", alpha=.3)
    np.atleast_1d(axes)[0].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(root / "figures" / "wealth_case3_1e-5.png", dpi=150)
    fig.savefig(root / "figures" / "wealth_case3_1e-5.pdf")
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--config", default="configs/stage_05.json")
    args = ap.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    root = Path("results") / args.run_id
    if root.exists():
        raise SystemExit(f"{root} đã tồn tại; dùng run-id mới, không ghi đè.")
    root.mkdir(parents=True)
    save_json(root / "config.json", config)
    save_json(root / "environment.json", dict(python=sys.version, platform=platform.platform(), numpy=np.__version__,
              scipy=importlib.import_module("scipy").__version__, cvxpy=importlib.import_module("cvxpy").__version__,
              threads={k: os.environ.get(k) for k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS")}))
    rc = config["rolling"]
    windows = make_windows(rc["first_train"], rc["last_test"], rc["train_months"], rc["test_months"], rc["stride"])
    assert len(windows) == rc["n_windows"]
    pilot = [w for w in windows if w.window_id in config["pilot_windows"]]

    rows, window_rows, weight_rows, return_rows, manifest = [], [], [], [], []
    per_alg = {}  # (dataset, stop, algorithm) -> list of (x_portfolio, R_test, official)
    bench = {}    # (dataset, name) -> list of (x, R_test)
    for ds in config["datasets"]:
        returns, mask, info = load_dataset(ds)
        manifest.append(info)
        for w in windows:
            s = slice_window(returns, w, mask)
            window_rows.append(dict(dataset=ds, **w.__dict__, filled_train=s["filled_train"],
                                    filled_test=s["filled_test"], pilot=w in pilot))
        for w in pilot:
            s = slice_window(returns, w, mask)
            P = PortfolioProblem(s["R_train"], lambda_reg=config["lambda_reg"], asset_ids=tuple(returns.columns))
            ref = reference_solution(P.R, P.mean_returns, P.rho)
            meta = dict(dataset=ds, **w.__dict__, filled_train=s["filled_train"], filled_test=s["filled_test"],
                        rank_R=ref["rank_R"], ref_unique=ref["unique"], ref_solver=ref["best"]["solver"],
                        ref_kkt_max_error=ref["best"]["kkt_max_error"],
                        ref_solver_agreement_inf=ref["solver_agreement_inf"], f_star=ref["best"]["objective"])
            print(f"[ref] {ds} {w.window_id}: {ref['best']['solver']} kkt={ref['best']['kkt_max_error']:.1e} "
                  f"agree={ref['solver_agreement_inf']:.1e} filled={s['filled_train']}+{s['filled_test']}", flush=True)
            for name, x in (("1/N", P.x_equal), ("reference", ref["best"]["x"])):
                bench.setdefault((ds, name), []).append((x, s["R_test"]))
                r = pm.oos_returns(s["R_test"], x)
                return_rows += [dict(dataset=ds, window_id=w.window_id, month=m, algorithm=name, stop_run="-",
                                     official=True, oos_return=float(v)) for m, v in zip(s["test_months"], r)]
                weight_rows.append(dict(dataset=ds, window_id=w.window_id, algorithm=name, stop_run="-",
                                        kind="target", **dict(zip(P.asset_ids, map(float, x)))))
            for stop in config["stopping_runs"]:
                for alg in config["algorithms"]:
                    row, x_raw, x_port, r = run_one(P, s["R_test"], alg, config, stop, ref,
                                                    repeats=config["timing_repeats"])
                    row = dict(meta, **row)
                    rows.append(row)
                    per_alg.setdefault((ds, stop["name"], alg), []).append((x_port, s["R_test"], row["official"]))
                    for kind, x in (("x_raw", x_raw), ("x_portfolio", x_port)):
                        weight_rows.append(dict(dataset=ds, window_id=w.window_id, algorithm=alg,
                                                stop_run=stop["name"], kind=kind,
                                                **dict(zip(P.asset_ids, map(float, x)))))
                    return_rows += [dict(dataset=ds, window_id=w.window_id, month=m, algorithm=alg,
                                         stop_run=stop["name"], official=row["official"], oos_return=float(v))
                                    for m, v in zip(s["test_months"], r)]
                    print(f"[run] {ds} {w.window_id} {stop['name']:10s} {alg:18s} it={row['iterations']:>6} "
                          f"{row['status']} official={row['official']} r_vi={row['r_vi_raw']:.1e} "
                          f"wall={row['wall_seconds_median']:.2f}s", flush=True)

    # Tổng hợp W1–W3: chỉ tính chính thức khi cả 3 cửa sổ đều official.
    summary, wealth = [], {}
    for (ds, stop_name, alg), items in per_alg.items():
        n_official = sum(o for _, _, o in items)
        out, rets = pm.portfolio_summary([x for x, _, _ in items], [R for _, R, _ in items])
        summary.append(dict(dataset=ds, stop_run=stop_name, algorithm=alg, n_windows=len(items),
                            n_official=n_official, group="official" if n_official == len(items) else "non_official",
                            **out))
        if stop_name == "case3_1e-5":
            wealth[(ds, alg)] = pm.wealth_path(rets)
    for (ds, name), items in bench.items():
        out, rets = pm.portfolio_summary([x for x, _ in items], [R for _, R in items])
        summary.append(dict(dataset=ds, stop_run="-", algorithm=name, n_windows=len(items),
                            n_official=len(items), group="benchmark", **out))
        wealth[(ds, name)] = pm.wealth_path(rets)

    # Ghép cặp relaxed mu vs IRFBSM gốc (cùng cửa sổ, cùng tiêu chuẩn dừng).
    paired = []
    for r in rows:
        if r["algorithm"] != "IRFBSM_relaxed_mu":
            continue
        base = next(b for b in rows if b["algorithm"] == "IRFBSM" and b["dataset"] == r["dataset"]
                    and b["window_id"] == r["window_id"] and b["stop_run"] == r["stop_run"])
        paired.append(dict(dataset=r["dataset"], window_id=r["window_id"], stop_run=r["stop_run"],
                           iterations_irfbsm=base["iterations"], iterations_relaxed=r["iterations"],
                           iteration_change_pct=(100 * (r["iterations"] / base["iterations"] - 1)
                                                 if base["iterations"] else None),
                           wall_change_pct=(100 * (r["wall_seconds_median"] / base["wall_seconds_median"] - 1)
                                            if base["wall_seconds_median"] else None),
                           both_official=r["official"] and base["official"]))

    save_json(root / "data_manifest.json", manifest)
    write_csv(root / "windows.csv", window_rows)
    write_csv(root / "runs.csv", rows)
    write_csv(root / "failures.csv", [r for r in rows if not r["official"]])
    write_csv(root / "weights.csv.gz", weight_rows)
    write_csv(root / "oos_returns.csv", return_rows)
    write_csv(root / "portfolio_summary.csv", summary)
    write_csv(root / "paired_relaxed_vs_irfbsm.csv", paired)
    plots(root, rows, wealth)
    save_json(root / "complete.json", dict(runs=len(rows), stage=5))


if __name__ == "__main__":
    main()
