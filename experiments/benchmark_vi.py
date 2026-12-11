"""Runner GĐ3: checkpoint từng cấu hình, không sửa solver đã duyệt.

Chạy: python -B -m experiments.benchmark_vi --run-id stage03_... --phase smoke
"""
import os
for _name in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_name] = "1"
os.environ["MPLBACKEND"] = "Agg"

import argparse
import csv
import gzip
import hashlib
import importlib
import inspect
import itertools
import json
from pathlib import Path
import platform
import statistics
import sys
from time import perf_counter, process_time
from unittest.mock import patch

import numpy as np

from experiments.synthetic_problems import make_problem, validate_problem
from stopping_criteria import ResidualTracker, StoppingCriteria


SOLVERS = {
    "FBM": ("FBM", "fbm"), "Tseng": ("MFBSM_Tseng", "mfbm_tseng"),
    "Tseng_LS": ("MFBSM_Tseng_LS", "mfbm_tseng_linesearch"),
    "RFBSM": ("RMFBSM", "rmfbsm"), "IRFBSM": ("IRFBSM", "irfbsm"),
    "SA_IFB": ("SA_IFB", "sa_ifb"),
    "IRFBSM_relaxed_mu": ("IRFBSM_relaxed_mu", "irfbsm_relaxed_mu"),
    "IRFBSM_tuned": ("IRFBSM", "irfbsm"),
}


def clean(value):
    if isinstance(value, dict):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [clean(v) for v in value]
    if isinstance(value, np.ndarray):
        return clean(value.tolist())
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        return float(value) if np.isfinite(value) else None
    return value


def save_json(path, data):
    path.write_text(json.dumps(clean(data), indent=2, ensure_ascii=False, allow_nan=False)+"\n", encoding="utf-8")


def write_csv(path, rows):
    rows = list(rows)
    if not rows:
        return
    keys = list(dict.fromkeys(k for row in rows for k in row))
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow(clean(row))


def parameter_group(mu, theta, alpha, c, p):
    upper = mu+c/2**p
    bound = alpha*(1+alpha)/(1-alpha)**2
    C = theta*(1-upper**2)/(2-theta+upper*theta)**2+(1-theta)/theta
    return dict(mu_eff_upper=upper, mu_eff_always_below_one=upper < 1,
                parameter_group="A" if upper < 1 and C > bound else "B_exploratory",
                convergence_guaranteed=False)


def solver_arguments(problem, spec, config, *, history=False, all_iterates=False):
    function = getattr(importlib.import_module(SOLVERS[spec["algorithm"]][0]), SOLVERS[spec["algorithm"]][1])
    gamma = spec["gamma_multiplier"]/problem.L
    criteria = StoppingCriteria(case=3, gamma_ref=1/problem.L, tol=config["stopping"]["tol"],
                               strict=True, check_initial=True, feasibility=None,
                               record_history=history, final_diagnostics=True)
    kw = dict(x0=problem.x0.copy(), B=problem.B, prox=problem.prox, gamma=gamma,
              max_iter=config["stopping"]["max_iter"], stopping=criteria,
              iter_list=range(config["stopping"]["max_iter"]+1) if all_iterates else ())
    parameters = inspect.signature(function).parameters
    if "x_minus1" in parameters:
        kw["x_minus1"] = problem.x0.copy()
    if "x1" in parameters:
        kw["x1"] = problem.x0.copy()
    if spec["algorithm"] == "RFBSM":
        kw.update(theta=config["irfbsm"]["theta"], mu=config["irfbsm"]["mu"])
    elif spec["algorithm"].startswith("IRFBSM"):
        kw.update(config["irfbsm"])
        if spec["algorithm"] == "IRFBSM_relaxed_mu":
            kw.update(c=spec["c"], p=spec["p"])
    elif spec["algorithm"] == "Tseng_LS":
        kw.update({k: v for k, v in config["line_search"].items() if k != "gamma_multiplier"})
    elif spec["algorithm"] == "SA_IFB":
        kw.update(config["sa_ifb"])
    return function, kw


def solve(problem, spec, config, *, history=False):
    function, kw = solver_arguments(problem, spec, config, history=history)
    samples = []
    if history:
        # Observer chỉ cho lượt history riêng: gọi evaluate gốc đúng một lần,
        # đo CPU sau kiểm tra dừng, không đổi phép lặp hoặc thêm lời gọi B/prox.
        original = ResidualTracker.evaluate
        started_wall, started_cpu = perf_counter(), process_time()
        def observe(tracker, k, x, r_x):
            met = original(tracker, k, x, r_x)
            error = float(np.linalg.norm(x-problem.x_star))
            gap = problem.objective_gap(x)
            samples.append(dict(iteration=k, r_x=r_x, r_vi=tracker.values["r_vi"],
                                reference_error=error, objective_gap=gap,
                                cpu_seconds=process_time()-started_cpu,
                                wall_seconds=perf_counter()-started_wall))
            return met
        with patch.object(ResidualTracker, "evaluate", observe):
            result = function(**kw)
        for row in samples:
            k = row["iteration"]
            row["gamma_used"] = result["gamma_used_history"].get(k)
            row["gamma_next"] = result["gamma_next_history"].get(k, kw["gamma"] if k == 0 else None)
            row["mu_k"] = result.get("mu_k_history", {}).get(k)
            row["mu_eff"] = result.get("mu_history", {}).get(k)
            if spec["algorithm"] in ("IRFBSM", "IRFBSM_tuned") and k > 0:
                row["mu_k"], row["mu_eff"] = 0.0, config["irfbsm"]["mu"]
    else:
        start_wall, start_cpu = perf_counter(), process_time()
        result = function(**kw)
        result["outer_wall_seconds"] = perf_counter()-start_wall
        result["outer_cpu_seconds"] = process_time()-start_cpu
    return result, samples


def assert_equivalent(left, right):
    for key in ("iterations", "stop_reason", "stop_met", "converged", "r_vi", "n_B", "n_prox",
                "n_B_stopping", "n_prox_stopping", "n_B_total", "n_prox_total"):
        assert left[key] == right[key], (key, left[key], right[key])
    np.testing.assert_array_equal(left["x"], right["x"])


def check_c_zero(problem, config):
    checks = []
    for multiplier in config["gamma_multipliers"]:
        spec = dict(algorithm="IRFBSM", gamma_multiplier=multiplier)
        f, kw = solver_arguments(problem, spec, config, history=True, all_iterates=True)
        baseline = f(**kw)
        relaxed_spec = dict(spec, algorithm="IRFBSM_relaxed_mu", c=0., p=2.)
        f, kw = solver_arguments(problem, relaxed_spec, config, history=True, all_iterates=True)
        relaxed = f(**kw)
        assert_equivalent(baseline, relaxed)
        for key in ("res", "residual_history", "gamma_history", "gamma_used_history", "gamma_next_history"):
            assert baseline[key].keys() == relaxed[key].keys()
            for k in baseline[key]:
                np.testing.assert_array_equal(baseline[key][k], relaxed[key][k])
        assert baseline["stopping_residual_history"] == relaxed["stopping_residual_history"]
        checks.append(dict(problem_id=problem.problem_id, gamma_multiplier=multiplier,
                           iterations=baseline["iterations"], stop_reason=baseline["stop_reason"], exact_match=True))
    return checks


def main_specs(config, c=.5, p=2.):
    specs = []
    for algorithm in SOLVERS:
        if algorithm == "IRFBSM_tuned":
            continue
        gamma_multiplier = config["fixed_step_multiplier"] if algorithm in ("FBM", "Tseng") else config["line_search"]["gamma_multiplier"] if algorithm == "Tseng_LS" else 1.
        spec = dict(algorithm=algorithm, gamma_multiplier=gamma_multiplier, role="main")
        if algorithm == "IRFBSM_relaxed_mu":
            spec.update(c=c, p=p)
        specs.append(spec)
    return specs


def development_specs(config):
    specs = []
    candidates = {(float(c), 2.) for c in config["c_grid"]}
    candidates.update((float(c), float(p)) for c in config["p_sweep_c"] for p in config["p_grid"])
    for gamma in config["gamma_multipliers"]:
        specs.append(dict(algorithm="IRFBSM", gamma_multiplier=gamma, role="development"))
        for c, p in sorted(candidates):
            specs.append(dict(algorithm="IRFBSM_relaxed_mu", gamma_multiplier=gamma,
                              c=c, p=p, role="development"))
    return specs


def spec_id(problem, phase, spec):
    payload = json.dumps(dict(problem=problem.problem_id, phase=phase, **spec), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def record_run(problem, phase, spec, config, root):
    identifier = spec_id(problem, phase, spec)
    folder = root/"runs"/identifier
    if (folder/"record.json").exists():
        return json.loads((folder/"record.json").read_text(encoding="utf-8"))
    folder.mkdir(parents=True, exist_ok=True)
    trace, samples = solve(problem, spec, config, history=True)
    repetitions = []
    # Lượt history đứng riêng và cũng làm warm-up, không dùng trong median.
    for repeat in range(config["timing_repeats"]):
        result, _ = solve(problem, spec, config)
        assert_equivalent(trace, result)
        repetitions.append(dict(repeat=repeat+1, wall_seconds=result["elapsed_time"],
                                cpu_seconds=result["cpu_seconds"], outer_wall_seconds=result["outer_wall_seconds"],
                                outer_cpu_seconds=result["outer_cpu_seconds"], iterations=result["iterations"],
                                r_vi=result["r_vi"], status=result["status"], stop_reason=result["stop_reason"]))
    gamma_initial = spec["gamma_multiplier"]/problem.L
    used = result["gamma_used_history"]
    next_steps = result["gamma_next_history"]
    residuals = [row["r_vi"] for row in samples if row["r_vi"] is not None]
    row = dict(run_id=root.name, configuration_id=identifier, phase=phase,
               problem_id=problem.problem_id, family=problem.family, dimension=problem.dimension,
               condition=problem.condition, seed=problem.seed, L=problem.L, gamma_ref=1/problem.L,
               **spec, iterations=result["iterations"], stop_met=result["stop_met"],
               stop_reason=result["stop_reason"], status=result["status"], error_message=result["error_message"],
               r_x=result["r_x"], r_vi=result["r_vi"], reference_error=float(np.linalg.norm(result["x"]-problem.x_star)),
               objective=problem.objective(result["x"]), objective_gap=problem.objective_gap(result["x"]),
               gamma_init=gamma_initial, gamma_final=next_steps.get(result["iterations"], gamma_initial),
               gamma_used_final=used.get(result["iterations"]),
               wall_seconds=statistics.median(r["wall_seconds"] for r in repetitions),
               cpu_seconds=statistics.median(r["cpu_seconds"] for r in repetitions),
               history_wall_seconds=trace["elapsed_time"], history_cpu_seconds=trace["cpu_seconds"],
               timing_repeats=config["timing_repeats"],
               residual_increases=int(np.sum(np.diff(residuals) > 0)),
               max_observed_residual=max(residuals, default=None),
               history_path=str((folder/"history.csv.gz").relative_to(root)),
               n_gamma_decreases=sum(next_steps[k] < used[k] for k in used))
    for key in ("n_B", "n_prox", "n_B_stopping", "n_prox_stopping", "n_B_diagnostic", "n_prox_diagnostic", "n_B_total", "n_prox_total"):
        row[key] = result[key]
    if spec["algorithm"].startswith("IRFBSM"):
        row.update(config["irfbsm"])
        row.update(parameter_group(**config["irfbsm"], c=spec.get("c", 0.), p=spec.get("p", 2.)))
        if spec["algorithm"] != "IRFBSM_relaxed_mu":
            row["convergence_guaranteed"] = None  # cờ này chỉ dành cho biến thể nghiên cứu
    write_csv(folder/"history.csv.gz", samples)
    write_csv(folder/"timing_repeats.csv", repetitions)
    np.savez_compressed(folder/"solution.npz", x=result["x"])
    save_json(folder/"record.json", row)  # checkpoint cuối cùng, chỉ đánh dấu khi đủ output
    return row


def all_records(root, phase=None):
    rows = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root/"runs").glob("*/record.json"))]
    return [r for r in rows if phase is None or r["phase"] == phase]


def select_candidates(root):
    rows = all_records(root, "development")
    baseline = {(r["problem_id"], r["gamma_multiplier"]): r for r in rows if r["algorithm"] == "IRFBSM"}
    grouped = {}
    for r in rows:
        if r["algorithm"] == "IRFBSM_relaxed_mu" and r["c"] > 0:
            grouped.setdefault((r["c"], r["p"]), []).append(r)
    rankings = []
    for (c, p), group in grouped.items():
        pairs = [(r, baseline[(r["problem_id"], r["gamma_multiplier"])]) for r in group]
        valid = [(a, b) for a, b in pairs if a["stop_met"] and b["stop_met"]]
        rankings.append(dict(c=c, p=p, cases=len(group), success_rate=np.mean([r["stop_met"] for r in group]),
                             paired_valid=len(valid), median_wall_ratio=statistics.median(a["wall_seconds"]/b["wall_seconds"] for a,b in valid) if valid else float("inf"),
                             median_iteration_ratio=statistics.median(a["iterations"]/b["iterations"] for a,b in valid) if valid else float("inf")))
    rankings.sort(key=lambda r: (-r["success_rate"], r["median_wall_ratio"], r["median_iteration_ratio"], r["c"], r["p"]))
    gamma_rank = []
    for gamma in sorted({r["gamma_multiplier"] for r in baseline.values()}):
        group = [r for r in baseline.values() if r["gamma_multiplier"] == gamma]
        gamma_rank.append(dict(gamma_multiplier=gamma, success_rate=np.mean([r["stop_met"] for r in group]),
                               median_wall_seconds=statistics.median(r["wall_seconds"] for r in group)))
    gamma_rank.sort(key=lambda r: (-r["success_rate"], r["median_wall_seconds"], r["gamma_multiplier"]))
    selection = dict(candidate=rankings[0], original_tuned=gamma_rank[0], candidate_rankings=rankings,
                     original_gamma_rankings=gamma_rank, source_phase="development", evaluation_not_used=True)
    save_json(root/"selection.json", selection)
    write_csv(root/"candidate_rankings.csv", rankings)
    return selection


def prepare_root(run_id, config_path):
    if not run_id or Path(run_id).name != run_id or any(s in run_id for s in ("/", "\\", ":")):
        raise ValueError("run_id phải là tên thư mục đơn.")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    assert config["blas_threads"] == 1 and config["timing_repeats"] >= 3
    assert not set(config["development"]["seeds"]) & set(config["evaluation"]["seeds"])
    assert config["stopping"] == dict(case=3, tol=1e-5, strict=True, max_iter=10000, check_initial=True, feasibility=None)
    root = Path("results")/run_id
    root.mkdir(parents=True, exist_ok=True)
    config_file = root/"config.json"
    if config_file.exists():
        assert json.loads(config_file.read_text(encoding="utf-8")) == config, "Không ghi đè run khác cấu hình"
        manifest = json.loads((root/"manifest.json").read_text(encoding="utf-8"))
        for name, expected in manifest["solver_sha256"].items():
            assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
        for name, expected in manifest["generator_sha256"].items():
            assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == expected, name
    else:
        save_json(config_file, config)
        sources = [Path(pair[0]+".py") for pair in SOLVERS.values()]
        sources += [Path("common_libs.py"), Path("stopping_criteria.py")]
        manifest = dict(python=sys.version, executable=sys.executable, numpy=np.__version__, platform=platform.platform(),
                        processor=platform.processor(), threads={k: os.environ.get(k) for k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS")},
                        solver_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in set(sources)},
                        generator_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in
                                          (Path(__file__), Path("experiments/synthetic_problems.py"))},
                        config_sha256=hashlib.sha256(config_path.read_bytes()).hexdigest(), precision="float64",
                        history_observer="Scoped ResidualTracker.evaluate wrapper; unchanged calls/formulas; separate from timing repeats",
                        scope="Only synthetic diagonal families; no financial data")
        save_json(root/"manifest.json", manifest)
    (root/"runs").mkdir(exist_ok=True)
    (root/"problems").mkdir(exist_ok=True)
    return root, config


def run_phase(root, config, phase):
    if (root/(phase+"_complete.json")).exists():
        if phase == "development" and not (root/"selection.json").exists():
            select_candidates(root)
        print(f"Phase {phase} đã hoàn thành; giữ nguyên checkpoint.", flush=True)
        return
    if phase == "development":
        assert (root/"smoke_complete.json").exists(), "Cần smoke trước"
    if phase == "evaluation":
        assert (root/"development_complete.json").exists(), "Cần development trước"
        assert (root/"selection.json").exists(), "Cần chốt lựa chọn trước evaluation"
        selection = json.loads((root/"selection.json").read_text(encoding="utf-8"))
    section = config[phase]
    cases = list(itertools.product(config["families"], section["dimensions"], section.get("conditions", config["conditions"]), section["seeds"]))
    started = perf_counter()
    c_zero_rows = []
    total_runs = 0
    for family, n, condition, seed in cases:
        setup_start = perf_counter()
        problem = make_problem(family, n, condition, seed, **config["l1"])
        checks = validate_problem(problem)
        checks["setup_wall_seconds"] = perf_counter()-setup_start
        save_json(root/"problems"/(problem.problem_id+".json"), checks)
        if not (root/"problems"/(problem.problem_id+".npz")).exists():
            np.savez_compressed(root/"problems"/(problem.problem_id+".npz"), q=problem.q, m=problem.m, b=problem.b,
                                t=problem.t, z=problem.z, x0=problem.x0, x_star=problem.x_star)
        if phase == "smoke":
            c_zero_rows.extend(check_c_zero(problem, config))
            specs = main_specs(config)
        elif phase == "development":
            specs = development_specs(config)
        else:
            specs = main_specs(config, selection["candidate"]["c"], selection["candidate"]["p"])
            for gamma in config["gamma_multipliers"]:
                if gamma == 1:
                    continue
                specs += [dict(algorithm="IRFBSM", gamma_multiplier=gamma, role="gamma_sensitivity"),
                          dict(algorithm="IRFBSM_relaxed_mu", gamma_multiplier=gamma,
                               c=selection["candidate"]["c"], p=selection["candidate"]["p"], role="gamma_sensitivity")]
            specs.append(dict(algorithm="IRFBSM_tuned", gamma_multiplier=selection["original_tuned"]["gamma_multiplier"], role="tuned_auxiliary"))
        # Thứ tự hoán vị tái lập, dùng chung x0; tránh luôn đo baseline trước.
        rng = np.random.default_rng(seed+n+int(condition))
        for index in rng.permutation(len(specs)):
            spec = specs[index]
            row = record_run(problem, phase, spec, config, root)
            total_runs += 1
            print(json.dumps(dict(phase=phase, problem=problem.problem_id, algorithm=row["algorithm"],
                                  gamma=row["gamma_multiplier"], c=spec.get("c"), p=spec.get("p"),
                                  iterations=row["iterations"], status=row["status"], wall=row["wall_seconds"])), flush=True)
    if c_zero_rows:
        write_csv(root/"c_zero_regression.csv", c_zero_rows)
    write_csv(root/"summary.csv", all_records(root))
    write_csv(root/"problem_checks.csv", [json.loads(p.read_text(encoding="utf-8")) for p in sorted((root/"problems").glob("*.json"))])
    save_json(root/(phase+"_complete.json"), dict(phase=phase, configurations=total_runs, problem_cases=len(cases), elapsed_wall_seconds=perf_counter()-started))
    if phase == "development":
        print(json.dumps(clean(select_candidates(root))), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("configs/stage_03.json"))
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--phase", choices=("smoke", "development", "evaluation"), required=True)
    args = parser.parse_args()
    root, config = prepare_root(args.run_id, args.config)
    run_phase(root, config, args.phase)


if __name__ == "__main__":
    main()
