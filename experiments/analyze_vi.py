"""Bảng/hình từ CSV và checkpoint thật của GĐ3, không chạy thêm solver."""
import os
os.environ["MPLBACKEND"] = "Agg"

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from experiments.benchmark_vi import all_records, save_json, write_csv, parameter_group
from experiments.synthetic_problems import make_problem


WALL_TIE_FRACTION = .05  # định nghĩa trước khi xem seed evaluation, chỉ mô tả nhiễu timing
MAIN_ORDER = ["FBM", "Tseng", "Tseng_LS", "RFBSM", "IRFBSM", "SA_IFB", "IRFBSM_relaxed_mu"]


def paired_comparisons(rows, tuned=False):
    originals = {(r["problem_id"], r["gamma_multiplier"]): r for r in rows
                 if r["algorithm"] == ("IRFBSM_tuned" if tuned else "IRFBSM")}
    output = []
    for r in rows:
        if r["algorithm"] != "IRFBSM_relaxed_mu":
            continue
        base = originals.get((r["problem_id"], r["gamma_multiplier"]))
        if base is None:
            continue
        valid = bool(r["stop_met"] and base["stop_met"])
        out = dict(problem_id=r["problem_id"], family=r["family"], dimension=r["dimension"],
                   condition=r["condition"], seed=r["seed"], gamma_multiplier=r["gamma_multiplier"],
                   c=r["c"], p=r["p"], candidate_id=r["configuration_id"], baseline_id=base["configuration_id"],
                   comparison="tuned_auxiliary" if tuned else "matched",
                   both_reached=valid, original_status=base["stop_reason"], relaxed_status=r["stop_reason"],
                   original_iterations=base["iterations"], relaxed_iterations=r["iterations"],
                   original_wall_seconds=base["wall_seconds"], relaxed_wall_seconds=r["wall_seconds"],
                   original_cpu_seconds=base["cpu_seconds"], relaxed_cpu_seconds=r["cpu_seconds"],
                   original_residual=base["r_vi"], relaxed_residual=r["r_vi"],
                   iteration_reduction_pct=None, wall_reduction_pct=None, cpu_reduction_pct=None,
                   wall_speedup=None, cpu_speedup=None, iteration_outcome="not_comparable", wall_outcome="not_comparable")
        if valid:
            out["iteration_reduction_pct"] = 100*(base["iterations"]-r["iterations"])/base["iterations"]
            out["wall_reduction_pct"] = 100*(base["wall_seconds"]-r["wall_seconds"])/base["wall_seconds"]
            out["wall_speedup"] = base["wall_seconds"]/r["wall_seconds"]
            # CPU=0 là giá trị thực của đồng hồ ở ca ngắn; không chia 0 hay gán infinity.
            if base["cpu_seconds"] > 0 and r["cpu_seconds"] > 0:
                out["cpu_reduction_pct"] = 100*(base["cpu_seconds"]-r["cpu_seconds"])/base["cpu_seconds"]
                out["cpu_speedup"] = base["cpu_seconds"]/r["cpu_seconds"]
            out["iteration_outcome"] = "win" if r["iterations"] < base["iterations"] else "loss" if r["iterations"] > base["iterations"] else "tie"
            ratio = r["wall_seconds"]/base["wall_seconds"]
            out["wall_outcome"] = "win" if ratio < 1-WALL_TIE_FRACTION else "loss" if ratio > 1+WALL_TIE_FRACTION else "tie"
        output.append(out)
    return output


def aggregate(rows, keys):
    df = pd.DataFrame(rows)
    return df.groupby(keys, dropna=False).agg(
        cases=("iterations", "size"), reached=("stop_met", "sum"), success_rate=("stop_met", "mean"),
        median_iterations=("iterations", "median"), median_wall_seconds=("wall_seconds", "median"),
        median_cpu_seconds=("cpu_seconds", "median"), median_r_vi=("r_vi", "median"),
        max_r_vi=("r_vi", "max"), median_reference_error=("reference_error", "median"),
        median_objective_gap=("objective_gap", "median"), median_n_B_total=("n_B_total", "median"),
        median_n_prox_total=("n_prox_total", "median"), cpu_zero_cases=("cpu_seconds", lambda x: int((x == 0).sum())),
    ).reset_index()


def pair_stats(rows, keys):
    df = pd.DataFrame(rows)
    def summarize(group):
        valid = group[group.both_reached]
        result = dict(cases=len(group), paired_valid=len(valid), excluded=len(group)-len(valid))
        result["cpu_valid_pairs"] = int(valid["cpu_speedup"].notna().sum())
        for name in ("iteration_reduction_pct", "wall_reduction_pct", "cpu_reduction_pct", "wall_speedup", "cpu_speedup"):
            result["median_"+name] = float(valid[name].median()) if len(valid) and valid[name].notna().any() else None
        for metric in ("iteration", "wall"):
            for outcome in ("win", "tie", "loss"):
                result[f"{metric}_{outcome}"] = int((valid[metric+"_outcome"] == outcome).sum())
        return result
    output = []
    for key, group in df.groupby(keys, dropna=False):
        key = key if isinstance(key, tuple) else (key,)
        output.append(dict(zip(keys, key), **summarize(group)))
    return output


def export_figure(root, name, figure):
    figure.tight_layout()
    for suffix in ("png", "pdf"):
        figure.savefig(root/"figures"/(name+"."+suffix), dpi=160, bbox_inches="tight")
    plt.close(figure)


def positive_for_plot(values):
    # Chỉ xử lý số 0 để vẽ log; không sửa CSV gốc.
    return np.maximum(np.asarray(values, dtype=float), np.finfo(float).tiny)


def audit_records(root, rows):
    """Chẩn đoán hậu kiểm riêng, không cộng vào timing/call counts solve."""
    problems = {}
    statuses = {}
    checked = 0
    for r in rows:
        statuses[r["stop_reason"]] = statuses.get(r["stop_reason"], 0)+1
        folder = root/"runs"/r["configuration_id"]
        assert (root/r["history_path"]).is_file()
        repeats = pd.read_csv(folder/"timing_repeats.csv")
        assert len(repeats) == 3 and repeats.iterations.eq(r["iterations"]).all()
        assert np.isclose(repeats.wall_seconds.median(), r["wall_seconds"], rtol=1e-12)
        assert np.isclose(repeats.cpu_seconds.median(), r["cpu_seconds"], rtol=1e-12)
        assert r["n_B_total"] == r["n_B"]+r["n_B_stopping"]+r["n_B_diagnostic"]
        assert r["n_prox_total"] == r["n_prox"]+r["n_prox_stopping"]+r["n_prox_diagnostic"]
        if r["status"] == "computational_error":
            continue
        assert r["gamma_ref"] == 1/r["L"]
        assert r["n_B_stopping"] == r["n_prox_stopping"] == r["iterations"]+1
        assert r["n_B_diagnostic"] == r["n_prox_diagnostic"] == 0
        expected_B = r["iterations"] if r["algorithm"] == "FBM" else r["n_prox"]+r["iterations"] if r["algorithm"] == "Tseng_LS" else 2*r["iterations"]
        assert r["n_B"] == expected_B
        if r["stop_met"]:
            assert r["r_vi"] < 1e-5 and r["stop_reason"] == "case_3_tolerance"
        else:
            assert r["iterations"] == 10000 and r["stop_reason"] == "max_iter"
        if r["algorithm"].startswith("IRFBSM"):
            assert 0 < r["gamma_final"] <= r["gamma_init"]
        p = problems.setdefault(r["problem_id"], make_problem(r["family"], r["dimension"], r["condition"], r["seed"]))
        x = np.load(folder/"solution.npz")["x"]
        residual = np.linalg.norm(x-p.prox(x-p.B(x)/p.L, 1/p.L))
        assert np.isclose(residual, r["r_vi"], rtol=1e-12, atol=1e-14)
        assert np.isclose(np.linalg.norm(x-p.x_star), r["reference_error"], rtol=1e-12, atol=1e-14)
        checked += 1
    manifest = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["solver_sha256"].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
    save_json(root/"audit.json", dict(configurations=len(rows), final_residuals_rechecked=checked,
              postprocessing_n_B=checked, postprocessing_n_prox=checked, statuses=statuses,
              solver_hashes_unchanged=True, diagnostics_excluded_from_timing=True))


def plot_convergence(root, evaluation):
    for family in ("linear", "l1"):
        # Quy tắc chọn công bố trước: N50, condition100, seed101, role main.
        selected = [r for r in evaluation if r["family"] == family and r["dimension"] == 50
                    and r["condition"] == 100 and r["seed"] == 101 and r["role"] == "main"]
        traces = {r["algorithm"]: (r, pd.read_csv(root/r["history_path"])) for r in selected}
        for name, xkey, ykey, xlabel, ylabel in [
            ("residual_iteration", "iteration", "r_vi", "Vòng lặp", "Phần dư VIP"),
            ("residual_cpu", "cpu_seconds", "r_vi", "CPU time của lượt history (s)", "Phần dư VIP"),
            ("error_iteration", "iteration", "reference_error", "Vòng lặp", "Sai số nghiệm (chuẩn 2)"),
        ]:
            fig, ax = plt.subplots(figsize=(9, 5))
            for algorithm in MAIN_ORDER:
                row, data = traces[algorithm]
                label = algorithm+(" [max_iter]" if not row["stop_met"] else "")
                ax.plot(data[xkey], positive_for_plot(data[ykey]), label=label, linewidth=1.2)
            ax.set_yscale("log")
            if ykey == "r_vi":
                ax.axhline(1e-5, color="gray", linestyle="--", label="tol=1e-5")
            ax.set(xlabel=xlabel, ylabel=ylabel, title=f"{family}: N=50, κ=100, seed=101; đủ 7 phương pháp")
            ax.grid(alpha=.25); ax.legend(fontsize=8)
            export_figure(root, family+"_"+name, fig)
        fig, ax = plt.subplots(figsize=(9, 5))
        for row in evaluation:
            if (row["family"], row["dimension"], row["condition"], row["seed"]) != (family, 50, 100, 101):
                continue
            if row["algorithm"] not in ("IRFBSM", "IRFBSM_relaxed_mu"):
                continue
            data = pd.read_csv(root/row["history_path"])
            ax.plot(data.iteration, data.gamma_next*row["L"], label=f'{row["algorithm"]}, γ0L={row["gamma_multiplier"]:g}')
        ax.set_yscale("log"); ax.set(xlabel="Vòng lặp", ylabel="γ_next × L", title=f"{family}: lịch sử bước, N=50, κ=100, seed=101")
        ax.grid(alpha=.25); ax.legend(fontsize=8)
        export_figure(root, family+"_gamma_history", fig)


def plot_sensitivity(root, development):
    df = pd.DataFrame(development)
    df = df[df.algorithm == "IRFBSM_relaxed_mu"]
    # Hiển thị condition100 để không gộp bài toán có độ khó khác nhau;
    # bảng CSV vẫn chứa toàn bộ conditions/seeds và cả thất bại.
    for axis in ("c", "p"):
        fig, axes = plt.subplots(2, 3, figsize=(14, 7), sharex=True)
        for row_index, family in enumerate(("linear", "l1")):
            for col, gamma in enumerate((.05, 1., 5.)):
                ax = axes[row_index, col]
                subset = df[(df.family == family) & (df.condition == 100) & (df.gamma_multiplier == gamma)]
                curves = [(2., subset[subset.p == 2.])] if axis == "c" else [(c, subset[subset.c == c]) for c in (.5, 2.)]
                for value, curve in curves:
                    grouped = curve.groupby(axis).agg(iterations=("iterations", "median"), success=("stop_met", "mean"))
                    label = f"p={value:g}" if axis == "c" else f"c={value:g}"
                    ax.plot(grouped.index, grouped.iterations, marker="o", label=label)
                    failed = grouped[grouped.success < 1]
                    ax.scatter(failed.index, failed.iterations, marker="x", color="red", s=70)
                ax.set(xlabel=axis, ylabel="Median số vòng (gồm max_iter)", title=f"{family}, γ0L={gamma:g}, κ=100")
                ax.grid(alpha=.25); ax.legend(fontsize=8)
        fig.suptitle("Tập phát triển N=50; dấu ×: ít nhất một seed chưa đạt ngưỡng", fontsize=12)
        export_figure(root, "iterations_by_"+axis, fig)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for ax, family in zip(axes, ("linear", "l1")):
        sub = df[(df.family == family) & (df.condition == 100) & (df.gamma_multiplier == 1.) & df.c.isin([.5, 2.])]
        matrix = sub.pivot_table(index="c", columns="p", values="iterations", aggfunc="median")
        handle = ax.imshow(matrix.to_numpy(), aspect="auto", cmap="viridis")
        ax.set_xticks(range(len(matrix.columns)), [f"{v:g}" for v in matrix.columns])
        ax.set_yticks(range(len(matrix.index)), [f"{v:g}" for v in matrix.index])
        ax.set(xlabel="p", ylabel="c", title=family+": median số vòng, γ0L=1, κ=100")
        for i in range(len(matrix.index)):
            for j in range(len(matrix.columns)):
                ax.text(j, i, f"{matrix.iloc[i,j]:.0f}", ha="center", va="center", color="white")
        fig.colorbar(handle, ax=ax, label="Số vòng")
    export_figure(root, "cp_heatmap", fig)


def plot_comparisons(root, main, paired):
    table = aggregate(main, ["algorithm"]).set_index("algorithm").loc[MAIN_ORDER]
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    for ax, key, label in zip(axes, ("median_iterations", "median_wall_seconds", "median_cpu_seconds"),
                              ("Median số vòng", "Median wall time (s)", "Median CPU time (s)")):
        ax.bar(range(len(table)), table[key])
        ax.set_yscale("log")
        for i, value in enumerate(table[key]):
            ax.text(i, value*1.06, f"{value:.3g}", ha="center", fontsize=7)
        ax.set_xticks(range(len(table)), table.index, rotation=45, ha="right", fontsize=8)
        ax.set_ylabel(label); ax.grid(axis="y", alpha=.2)
    fig.suptitle("Tập đánh giá, cấu hình main; trục log, gồm cả các lần hết max_iter")
    export_figure(root, "seven_algorithms", fig)
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(table.index, table.success_rate*100)
    ax.set(ylim=(0, 110), ylabel="Tỷ lệ đạt ngưỡng (%)", title="Tỷ lệ đạt r_VIP < 1e-5, 32 bài toán mỗi phương pháp")
    ax.tick_params(axis="x", labelrotation=40)
    for i, (_, row) in enumerate(table.iterrows()):
        ax.text(i, row.success_rate*100+2, f'{int(row.reached)}/{int(row.cases)}', ha="center", fontsize=8)
    export_figure(root, "success_rates", fig)
    stats = pd.DataFrame(pair_stats(paired, ["family", "gamma_multiplier"]))
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    for ax, family in zip(axes, ("linear", "l1")):
        s = stats[stats.family == family].sort_values("gamma_multiplier")
        ax.plot(s.gamma_multiplier, s.median_iteration_reduction_pct, marker="o")
        for _, row in s.iterrows():
            ax.annotate(f'n={int(row.paired_valid)}/{int(row.cases)}', (row.gamma_multiplier, row.median_iteration_reduction_pct), xytext=(2, 8), textcoords="offset points", fontsize=8)
        ax.axhline(0, color="gray", linestyle="--")
        ax.set_xscale("log"); ax.set(xlabel="γ0 × L", ylabel="Median giảm số vòng (%)", title=family+": các cặp cùng đạt ngưỡng")
        ax.grid(alpha=.25)
    export_figure(root, "gamma_initial_effect", fig)


def analyze(root):
    assert (root/"evaluation_complete.json").exists(), "Không phân tích khi evaluation chưa hoàn tất"
    selection = json.loads((root/"selection.json").read_text(encoding="utf-8"))
    frozen = json.loads((root/"evaluation_selection_frozen.json").read_text(encoding="utf-8"))
    assert selection == frozen, "Lựa chọn đã thay đổi sau khi mở evaluation"
    rows = all_records(root)
    development = [r for r in rows if r["phase"] == "development"]
    evaluation = [r for r in rows if r["phase"] == "evaluation"]
    main = [r for r in evaluation if r["role"] == "main"]
    assert len(development) == 336 and len(evaluation) == 384 and len(main) == 224
    audit_records(root, rows)
    (root/"tables").mkdir(exist_ok=True); (root/"figures").mkdir(exist_ok=True)
    minimum_fields = ("run_id,dataset,window_id,train_start,train_end,test_start,test_end,algorithm,stop_case,seed,"
                      "lambda_reg,gamma_init,gamma_final,mu,theta,alpha,c,p,iterations,stop_met,stop_reason,"
                      "wall_seconds,cpu_seconds,n_B,n_prox,r_x,r_feas,r_vi,objective,objective_gap,"
                      "n_active,n_short,negative_exposure,status,error_message").split(",")
    export_rows = [dict(dict.fromkeys(minimum_fields), **r) for r in rows]
    config = json.loads((root/"config.json").read_text(encoding="utf-8"))
    for r in export_rows:
        r.update(dataset="synthetic_"+r["family"], stop_case=3)
        if r["algorithm"] == "RFBSM":
            r.update(mu=config["irfbsm"]["mu"], theta=config["irfbsm"]["theta"])
        elif r["algorithm"] == "Tseng_LS":
            r["mu"] = config["line_search"]["mu"]
        elif r["algorithm"] == "SA_IFB":
            r["mu_step"] = config["sa_ifb"]["mu_step"]
    write_csv(root/"summary.csv", export_rows)
    write_csv(root/"failures.csv", [r for r in rows if not r["stop_met"]])
    config = json.loads((root/"config.json").read_text(encoding="utf-8"))
    domain = []
    for c, p in sorted({(r["c"], r["p"]) for r in development if r["algorithm"] == "IRFBSM_relaxed_mu"}):
        domain.append(dict(c=c, p=p, **parameter_group(**config["irfbsm"], c=c, p=p)))
    write_csv(root/"tables/parameter_domain.csv", domain)
    aggregate(main, ["algorithm"]).to_csv(root/"tables/seven_algorithms.csv", index=False, encoding="utf-8")
    aggregate(main, ["family", "dimension", "condition", "algorithm"]).to_csv(root/"tables/seven_algorithms_by_problem.csv", index=False, encoding="utf-8")
    aggregate([r for r in development if r["algorithm"] == "IRFBSM_relaxed_mu"],
              ["family", "condition", "gamma_multiplier", "c", "p"]).to_csv(root/"tables/sensitivity.csv", index=False, encoding="utf-8")
    paired = paired_comparisons(evaluation)
    tuned = paired_comparisons(evaluation, tuned=True)
    development_pairs = paired_comparisons(development)
    write_csv(root/"tables/development_comparisons.csv", development_pairs)
    write_csv(root/"tables/development_effects.csv", pair_stats(development_pairs, ["c", "p", "gamma_multiplier"]))
    write_csv(root/"tables/paired_comparisons.csv", paired)
    write_csv(root/"tables/tuned_comparisons.csv", tuned)
    grouped = pair_stats(paired, ["family", "condition", "gamma_multiplier"])
    write_csv(root/"tables/paired_summary.csv", grouped)
    write_csv(root/"tables/tuned_summary.csv", pair_stats(tuned, ["family"]))
    overall = pair_stats([dict(r, group="all") for r in paired], ["group"])[0]
    main_pairs = [r for r in paired if r["gamma_multiplier"] == 1.]
    main_stats = pair_stats([dict(r, group="main") for r in main_pairs], ["group"])[0]
    small = [r for r in paired if r["gamma_multiplier"] == .05]
    # Độc lập việc timing nhiễu: small gamma phải cho cùng nghiệm/iterate cuối/số vòng.
    small_equal = True
    small_history_equal = True
    lookup = {r["configuration_id"]: r for r in rows}
    for r in small:
        a = np.load(root/"runs"/r["candidate_id"]/"solution.npz")["x"]
        b = np.load(root/"runs"/r["baseline_id"]/"solution.npz")["x"]
        small_equal &= bool(np.array_equal(a, b) and r["original_iterations"] == r["relaxed_iterations"])
        arow, brow = lookup[r["candidate_id"]], lookup[r["baseline_id"]]
        assert arow["n_gamma_decreases"] == brow["n_gamma_decreases"] == 0
        acsv, bcsv = pd.read_csv(root/arow["history_path"]), pd.read_csv(root/brow["history_path"])
        columns = ["iteration", "r_x", "r_vi", "reference_error", "gamma_used", "gamma_next"]
        small_history_equal &= bool(acsv[columns].equals(bcsv[columns]))
    c_zero_checks = []
    dev_originals = {(r["problem_id"], r["gamma_multiplier"]): r for r in development if r["algorithm"] == "IRFBSM"}
    for r in development:
        if r["algorithm"] != "IRFBSM_relaxed_mu" or r["c"] != 0:
            continue
        original = dev_originals[(r["problem_id"], r["gamma_multiplier"])]
        for field in ("iterations", "r_vi", "stop_reason", "n_B_total", "n_prox_total"):
            assert r[field] == original[field], (r["configuration_id"], field)
        a, b = pd.read_csv(root/r["history_path"]), pd.read_csv(root/original["history_path"])
        columns = ["iteration", "r_x", "r_vi", "reference_error", "gamma_used", "gamma_next"]
        assert a[columns].equals(b[columns]), r["configuration_id"]
        c_zero_checks.append(dict(problem_id=r["problem_id"], gamma_multiplier=r["gamma_multiplier"],
                                 exact_history_match=True, iterations=r["iterations"], status=r["stop_reason"]))
    write_csv(root/"tables/c_zero_development.csv", c_zero_checks)
    save_json(root/"analysis.json", dict(candidate=selection["candidate"], tuned_original=selection["original_tuned"],
              overall_matched=overall, main_matched=main_stats,
              paired_by_gamma=pair_stats(paired, ["gamma_multiplier"]),
              small_gamma_final_exact=small_equal, small_gamma_history_exact=small_history_equal,
              small_gamma_pairs=len(small), development_c_zero_exact_cases=len(c_zero_checks),
              evaluation_failures=sum(not r["stop_met"] for r in evaluation),
              total_configurations=len(rows), timing_repeats_per_configuration=3,
              cpu_zero_configurations=sum(r["cpu_seconds"] == 0 for r in rows),
              wall_tie_fraction=WALL_TIE_FRACTION,
              selection_sha256=hashlib.sha256((root/"selection.json").read_bytes()).hexdigest()))
    plot_convergence(root, evaluation)
    plot_sensitivity(root, development)
    plot_comparisons(root, main, paired)
    print((root/"analysis.json").read_text(encoding="utf-8"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if Path(args.run_id).name != args.run_id:
        raise ValueError("run_id không hợp lệ")
    analyze(Path("results")/args.run_id)
