"""Bài toán (1.9) không bán khống và adapter solver cho đợt NEW.

Tái sử dụng PortfolioProblem (P_C chính xác), StoppingCriteria, bộ giải tham chiếu và
Brodie LARS cũ; chỉ ánh xạ hai tiêu chuẩn dừng mới:
    successive -> case 1 cũ: ||x^{k+1}-x^k|| < tol (k=0 không dừng vì r_x chưa xác định)
    vip        -> case 3 cũ: ||x - P_C(x - B(x)/L)|| + r_feas(x) < tol
"""
import importlib
import inspect
from time import perf_counter, process_time

import numpy as np

from experiments.benchmark_vi import SOLVERS
from experiments.brodie_lars import brodie_wpos, kkt_nonneg
from experiments.reference_solver import kkt_certificate, reference_solution
from portfolio_model import PortfolioProblem
from stopping_criteria import StoppingCriteria, fixed_point_residual, make_portfolio_feasibility, portfolio_feasibility

STOP_CASE = {"successive": 1, "vip": 3}
LABELS = {"FBM": "FBM", "Tseng": "MFBSM-Tseng", "Tseng_LS": "MFBSM-Tseng-LS", "RFBSM": "RFBSM",
          "IRFBSM": "IRFBSM", "IRFBSM_relaxed_mu": "IRMFBFM nới lỏng",
          "Brodie": "Brodie’s Alg.", "Naive": "Naive (1/N)"}
SOLVER_IDS = ("FBM", "Tseng", "Tseng_LS", "RFBSM", "IRFBSM", "IRFBSM_relaxed_mu")


def problem(R_train, params):
    return PortfolioProblem(R_train, lambda_reg=params["lambda_reg"])


def call_solver(P, method, stop_id, params, *, record_history=False, iter_list=(), overrides=None):
    """Một lần giải; trả về (result, gamma0). overrides chỉ dùng cho kiểm tra (vd c=0)."""
    module, name = SOLVERS[method]
    fn = getattr(importlib.import_module(module), name)
    gamma0 = params["step_multiplier"][method] / P.L
    crit = StoppingCriteria(case=STOP_CASE[stop_id], gamma_ref=1.0 / P.L,
                            feasibility=make_portfolio_feasibility(P.mean_returns, P.rho, no_short=True),
                            tol=params["tol"], strict=params["strict"], check_initial=True,
                            record_history=record_history, final_diagnostics=True)
    kw = dict(x0=P.x_equal, B=P.B, prox=P.prox, gamma=gamma0, max_iter=params["max_iter"],
              stopping=crit, iter_list=iter_list)
    if "x_minus1" in inspect.signature(fn).parameters:
        kw["x_minus1"] = P.x_equal
    if method == "RFBSM":
        kw.update(theta=params["irfbsm"]["theta"], mu=params["irfbsm"]["mu"])
    elif method in ("IRFBSM", "IRFBSM_relaxed_mu"):
        kw.update(params["irfbsm"])
        if method == "IRFBSM_relaxed_mu":
            kw.update(params["relaxed_mu"])
    elif method == "Tseng_LS":
        kw.update(params["line_search"])
    kw.update(overrides or {})
    return fn(**kw), gamma0


def point_diag(P, x, f_star):
    r_feas = portfolio_feasibility(x, P.mean_returns, P.rho, no_short=True)
    r_fp = fixed_point_residual(x, P.B, P.prox, 1.0 / P.L)
    return dict(r_feas=float(r_feas), r_vip=float(r_fp + r_feas), objective=P.objective(x),
                f=P.f(x), objective_gap=P.f(x) - f_star)


def run_solver(P, method, stop_id, params, ref, repeats):
    """Chạy `repeats` lần (đo CPU), kiểm tra tái lập, chiếu x_raw lên C (D6)."""
    cpus, walls, xs = [], [], []
    for _ in range(repeats):
        res, gamma0 = call_solver(P, method, stop_id, params)
        cpus.append(res["cpu_seconds"]), walls.append(res["elapsed_time"]), xs.append(res["x"])
    x_raw = res["x"]
    x_used = P.project(x_raw)
    f_star = ref["best"]["objective"]
    raw, used = point_diag(P, x_raw, f_star), point_diag(P, x_used, f_star)
    kkt = kkt_certificate(x_used, P.R, P.mean_returns, P.rho)
    tol = params["tol"]
    row = dict(method_id=method, method_label=LABELS[method], stop_id=stop_id,
               iterations=res["iterations"], cpu_seconds=float(np.median(cpus)), wall_seconds=float(np.median(walls)),
               cpu_seconds_all=cpus, reproducible=all(np.array_equal(xs[0], x) for x in xs[1:]),
               stop_met=bool(res.get("stop_met")), feasible=bool(raw["r_feas"] < tol),
               optimal_verified=bool(raw["r_vip"] < tol), max_iter_hit=bool(res["iterations"] >= params["max_iter"] and not res.get("stop_met")),
               status=res.get("status"), stop_reason=res.get("stop_reason"), error_message=res.get("error_message"),
               residual_successive=res.get("r_x"), residual_vip=raw["r_vip"], residual_feas=raw["r_feas"],
               residual_vip_used=used["r_vip"], residual_feas_used=used["r_feas"],
               objective=raw["objective"], objective_gap=raw["objective_gap"], objective_gap_used=used["objective_gap"],
               distance_ref=float(np.linalg.norm(x_used - ref["best"]["x"])),
               projection_correction=float(np.linalg.norm(x_used - x_raw)),
               kkt_stationarity_used=kkt["stationarity"], kkt_dual_used=kkt["dual_feasibility"],
               n_B=res.get("n_B"), n_prox=res.get("n_prox"), n_B_total=res.get("n_B_total"),
               n_prox_total=res.get("n_prox_total"), gamma_init=gamma0,
               gamma_final=res["gamma_next_history"].get(res["iterations"], gamma0), L=P.L)
    return row, x_raw, x_used


def run_brodie(R_train, P, ref, repeats):
    cpus, ws = [], []
    for _ in range(repeats):
        c0 = process_time()
        out = brodie_wpos(R_train)
        cpus.append(process_time() - c0), ws.append(out["w"])
    w = out["w"]
    k = kkt_nonneg(R_train, w)
    d = point_diag(P, w, ref["best"]["objective"])
    return dict(method_id="Brodie", method_label=LABELS["Brodie"], stop_id="lars_exact",
                breakpoints=out["breakpoints"], cpu_seconds=float(np.median(cpus)), cpu_seconds_all=cpus,
                reproducible=all(np.array_equal(ws[0], x) for x in ws[1:]),
                residual_vip=d["r_vip"], residual_feas=d["r_feas"], objective=d["objective"],
                objective_gap=d["objective_gap"], distance_ref=float(np.linalg.norm(w - ref["best"]["x"])),
                kkt_stationarity=k["stationarity"], kkt_dual=k["dual_feas"], kkt_primal=k["primal"],
                min_weight=float(w.min())), w


def reference(P):
    t0 = perf_counter()
    ref = reference_solution(P.R, P.mean_returns, P.rho)
    ref["seconds"] = perf_counter() - t0
    return ref
