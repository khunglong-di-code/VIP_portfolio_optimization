"""GĐ2: sinh bảng T01–T05, T10–T13, hình H01–H04 và phân tích phụ từ kết quả đã chạy.

    .venv/bin/python -B -m new.src.report_gd2 --run-id gd2_YYYYMMDD

Chỉ đọc CSV trong new/results/<dataset>/<run_id>/; không chạy solver.
"""
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from new.src import metrics as mt
from new.src.portfolio import LABELS, SOLVER_IDS

ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "new"
TAB = NEW / "report_assets" / "tables"
FIG = NEW / "report_assets" / "figures"
STOP_LABEL = {"successive": "Sai số giữa hai xấp xỉ liên tiếp", "vip": "Phần dư VIP"}
PERIODS = [("1976-07", "1981-06"), ("1981-07", "1986-06"), ("1986-07", "1991-06"), ("1991-07", "1996-06"),
           ("1996-07", "2001-06"), ("2001-07", "2006-06"), ("1976-07", "2006-06")]
FIN = ("IRFBSM_relaxed_mu", "Brodie", "Naive")
CODES = {("FF48", "successive"): ("T02", "T03"), ("FF48", "vip"): ("T04", "T05"),
         ("FF100", "successive"): ("T10", "T11"), ("FF100", "vip"): ("T12", "T13")}
FIGS = {"FF48": ("H01", "H02"), "FF100": ("H03", "H04")}
STYLE = {"IRFBSM_relaxed_mu": dict(color="#1f5fbf", ls="-", lw=1.8, marker=None),
         "IRFBSM": dict(color="#d9480f", ls="--", lw=1.5, marker=None),
         "Brodie": dict(color="#2b8a3e", ls="-.", lw=1.5, marker=None),
         "Naive": dict(color="#868e96", ls="-", lw=1.2, marker=None),
         "FBM": dict(color="#7048e8", ls=":", lw=1.3, marker="o"),
         "Tseng": dict(color="#8d5524", ls=":", lw=1.3, marker="s"),
         "Tseng_LS": dict(color="#c2255c", ls=":", lw=1.3, marker="^"),
         "RFBSM": dict(color="#5c940d", ls=(0, (5, 1, 1, 1)), lw=1.3, marker="d")}


def period_label(a, b):
    return "Toàn kỳ " + f"{a[5:]}/{a[:4]}–{b[5:]}/{b[:4]}" if (a, b) == PERIODS[-1] else f"{a[5:]}/{a[:4]}–{b[5:]}/{b[:4]}"


def tex_escape(s):
    return str(s).replace("%", r"\%").replace("&", r"\&").replace("_", r"\_")


_GREEK = {"σ": r"\sigma", "γ": r"\gamma", "μ": r"\mu", "Δ": r"\Delta", "ε": r"\varepsilon",
          "θ": r"\theta", "α": r"\alpha", "β": r"\beta", "λ": r"\lambda"}
_SUP = {"⁻": "-", "⁰": "0", "¹": "1", "²": "2", "³": "3", "⁴": "4", "⁵": "5",
        "⁶": "6", "⁷": "7", "⁸": "8", "⁹": "9"}
_SUB = {"₀": "0", "₁": "1", "₂": "2", "₃": "3"}
_MATH = {"‖": r"\|", "−": "-", "·": r"\cdot ", "×": r"\times ", "½": r"\tfrac{1}{2}"}
_TEXT = {"–": "--", "—": "---", "’": "'"}
_ACCENT = {"̃": r"\tilde", "̄": r"\bar"}


def _math_base(ch):
    return _GREEK.get(ch, ch)


def tex_unicode(text):
    """Đổi ký hiệu Unicode sang lệnh LaTeX thuần để biên dịch được bằng pdfLaTeX
    (chữ tiếng Việt giữ nguyên). Idempotent trên văn bản đã chuyển."""
    text = text.replace("√12", r"\ensuremath{\sqrt{12}}")
    # chỉ số dưới đã escape: x\_{t+1}, r\_VIP, U\_Naive, γ\_cuối, x̃\_t (không đụng max\_iter)
    def sub(m):
        base = _math_base(m.group("b"))
        if m.group("a"):
            base = rf"{_ACCENT[m.group('a')]}{{{base}}}"
        if m.group("g") is not None:
            idx = m.group("g")
        else:
            w = m.group("w")
            idx = w if len(w) == 1 else rf"\text{{{w}}}"
        return rf"\ensuremath{{{base}_{{{idx}}}}}"
    greek = "".join(_GREEK)
    text = re.sub(rf"(?<![A-Za-z])(?P<b>[A-Za-z{greek}])(?P<a>[̃̄])?\\_"
                  r"(?:\{(?P<g>[^{}]*)\}|(?P<w>[^\W_]+))", sub, text)
    # mũ viết trần trong văn bản: (k+1)^1.1, 2^p; dấu so sánh
    text = re.sub(r"(?<![\\{])\^(?!\{)([0-9A-Za-z]+(?:\.[0-9]+)?)", r"\\ensuremath{^{\1}}", text)
    text = re.sub(r"(?<!\{)([<>])(?!\})", r"\\ensuremath{\1}", text)
    text = re.sub(r"([A-Za-z])([̃̄])",
                  lambda m: rf"\ensuremath{{{_ACCENT[m.group(2)]}{{{m.group(1)}}}}}", text)
    out, math = [], []

    def flush():
        if math:
            out.append(r"\ensuremath{" + "".join(math).rstrip() + "}")
            math.clear()
    i = 0
    while i < len(text):
        ch = text[i]
        if ch in _SUP or ch in _SUB:
            table, mark = (_SUP, "^") if ch in _SUP else (_SUB, "_")
            j = i
            while j < len(text) and text[j] in table:
                j += 1
            math.append(mark + "{" + "".join(table[c] for c in text[i:j]) + "}")
            i = j
            continue
        if ch in _GREEK:
            math.append(_GREEK[ch] + " ")
        elif ch in _MATH:
            math.append(_MATH[ch])
        else:
            flush()
            out.append(_TEXT.get(ch, ch))
        i += 1
    flush()
    return "".join(out)


def write_table(code, name, df, caption, note, col_format=None):
    TAB.mkdir(parents=True, exist_ok=True)
    df.to_csv(TAB / f"{code}_{name}.csv", index=False)
    cols = col_format or ("l" + "r" * (df.shape[1] - 1))
    lines = [r"\begin{table}[htbp]", r"\centering", r"\small", rf"\caption{{{tex_escape(caption)}}}",
             rf"\label{{tab:{code}}}", rf"\begin{{tabular}}{{{cols}}}", r"\toprule",
             " & ".join(tex_escape(c) for c in df.columns) + r" \\", r"\midrule"]
    for _, r in df.iterrows():
        if str(r.iloc[0]).startswith("Toàn kỳ"):
            lines.append(r"\midrule")
        lines.append(" & ".join(tex_escape(v) for v in r.values) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    if note:
        lines.append(rf"\par\smallskip\parbox{{\linewidth}}{{\footnotesize {tex_escape(note)}}}")
    lines.append(r"\end{table}")
    (TAB / f"{code}_{name}.tex").write_text(tex_unicode("\n".join(lines)) + "\n", encoding="utf-8")


def series(R, m, s):
    sid = s if m in SOLVER_IDS else {"Brodie": "lars_exact", "Naive": "none", "Reference": "ref"}[m]
    g = R[(R.method_id == m) & (R.stop_id == sid)].sort_values("date")
    return g.set_index("date")["return_gross"]


def oos_table(R, s):
    rows = []
    for a, b in PERIODS:
        row = {"Giai đoạn": period_label(a, b)}
        for m in FIN:
            x = series(R, m, s)
            x = x[(x.index >= a) & (x.index <= b)]
            if len(x) != (360 if (a, b) == PERIODS[-1] else 60):
                raise ValueError(f"{m} {a}-{b}: {len(x)} tháng")
            p = mt.performance(x.values)
            lab = LABELS[m]
            row[f"{lab} m(%)"] = f"{100 * p['m']:.2f}"
            row[f"{lab} σ(%)"] = f"{100 * p['sigma']:.2f}"
            row[f"{lab} m/σ"] = f"{p['sharpe']:.3f}"
        rows.append(row)
    return pd.DataFrame(rows)


def compute_table(runs, s, ds):
    rows = []
    for m in SOLVER_IDS:
        g = runs[(runs.method_id == m) & (runs.stop_id == s)]
        rows.append({"Phương pháp": LABELS[m], "Số vòng TB": f"{g.iterations.mean():.1f}",
                     "CPU TB (s)": f"{g.cpu_seconds.mean():.4f}",
                     "Đạt dừng/30": int(g.stop_met.sum()), "Đạt tối ưu/30": int(g.optimal_verified.sum()),
                     "max_iter": int(g.max_iter_hit.sum()),
                     "Lỗi": int((g.status.astype(str) == "computational_error").sum()),
                     "r_VIP TV": f"{g.residual_vip.median():.2e}"})
    return pd.DataFrame(rows)


def paired(runs, ds):
    out = []
    for s in ("successive", "vip"):
        a = runs[(runs.method_id == "IRFBSM") & (runs.stop_id == s)].set_index("window_id")
        b = runs[(runs.method_id == "IRFBSM_relaxed_mu") & (runs.stop_id == s)].set_index("window_id")
        for metric in ("iterations", "cpu_seconds", "n_B_total", "n_prox_total"):
            red = 100 * (a[metric] - b[metric]) / a[metric]
            tie = (a[metric] == b[metric]) if metric != "cpu_seconds" else (red.abs() <= 5)
            out.append(dict(dataset=ds, stop_id=s, metric=metric, n=len(red), mean_pct=red.mean(),
                            median_pct=red.median(), min_pct=red.min(), max_pct=red.max(),
                            wins=int(((red > 0) & ~tie).sum()), ties=int(tie.sum()), losses=int(((red < 0) & ~tie).sum()),
                            tie_rule="equal" if metric != "cpu_seconds" else "|reduction| <= 5%",
                            both_optimal=int((a.optimal_verified & b.optimal_verified).sum())))
    return pd.DataFrame(out)


def quality(runs):
    g = runs[runs.method_id.isin(SOLVER_IDS)].groupby(["stop_id", "method_id"])
    q = g.agg(stop_met=("stop_met", "sum"), optimal=("optimal_verified", "sum"), feasible=("feasible", "sum"),
              max_iter=("max_iter_hit", "sum"), r_vip_median=("residual_vip", "median"), r_vip_max=("residual_vip", "max"),
              r_feas_max=("residual_feas", "max"), gap_median=("objective_gap", "median"),
              gap_max=("objective_gap", "max"), gap_used_max=("objective_gap_used", "max"),
              kkt_stat_used_max=("kkt_stationarity_used", "max"), kkt_dual_used_max=("kkt_dual_used", "max"),
              dist_ref_median=("distance_ref", "median"), dist_ref_max=("distance_ref", "max"),
              proj_corr_max=("projection_correction", "max"), n_active_mean=("n_active", "mean")).reset_index()
    return q


def oos_all(R):
    rows = []
    for (m, s), g in R.groupby(["method_id", "stop_id"]):
        p = mt.performance(g.sort_values("date").return_gross.values)
        rows.append(dict(method_id=m, stop_id=s, label=LABELS.get(m, "Nghiệm tham chiếu"), **p))
    return pd.DataFrame(rows)


def tolerance_effect(W, R):
    """Ảnh hưởng dung sai: khoảng cách trọng số tới tham chiếu và chênh lệch m/σ so với danh mục tham chiếu."""
    ref = mt.performance(series(R, "Reference", None).values)["sharpe"]
    rows = []
    for (m, s), g in W[W.method_id.isin(SOLVER_IDS + ("Brodie",))].groupby(["method_id", "stop_id"]):
        d = g.assign(d=(g.weight_used - g.weight_reference).abs()).groupby("window_id").d
        sh = mt.performance(series(R, m, s).values)["sharpe"]
        rows.append(dict(method_id=m, stop_id=s, max_abs_weight_diff=d.max().max(), median_l1=d.sum().median(),
                         max_l1=d.sum().max(), sharpe=sh, sharpe_reference=ref, sharpe_minus_reference=sh - ref))
    return pd.DataFrame(rows)


def kkt_support(W, ds, config):
    """KKT tương đối của trọng số dùng theo ngưỡng support (1e-9 mặc định, 1e-6, 1e-5).

    Nghiệm xấp xỉ có trọng số dương rất nhỏ trên tài sản lẽ ra bằng 0; với ngưỡng 1e-9 các tài sản
    này bị tính vào support nên phần dư dừng tương đối lớn dù objective gap rất nhỏ.
    """
    from experiments.reference_solver import kkt_certificate
    from new.src import rolling as rl
    returns, mask, _ = rl.load(ds, ROOT)
    rows = []
    for w in rl.windows(config["rolling"]):
        wd = rl.slice_window(returns, mask, ds, w)
        R = wd.R_train
        mu = R.mean(axis=0); rho = float(mu.mean())
        g = W[W.window_id == w.window_id]
        for (m, s), gg in g.groupby(["method_id", "stop_id"]):
            if m == "Naive":
                continue
            x = gg.set_index("asset").loc[wd.assets, "weight_used"].to_numpy()
            row = dict(window_id=w.window_id, method_id=m, stop_id=s,
                       n_tiny_positive=int(((x > 0) & (x <= 1e-5)).sum()))
            for t in (1e-9, 1e-6, 1e-5):
                k = kkt_certificate(x, R, mu, rho, support_tol=t)
                row[f"stat_{t:.0e}"] = k["stationarity"]
                row[f"dual_{t:.0e}"] = k["dual_feasibility"]
            rows.append(row)
    return pd.DataFrame(rows)


def setup_mpl():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.labelsize": 10, "legend.fontsize": 8.5, "xtick.labelsize": 9,
                         "ytick.labelsize": 9, "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    return plt


def fig_assets(plt, W, ds, code, run):
    methods = ("IRFBSM_relaxed_mu", "IRFBSM", "Brodie")
    rows = []
    for m in methods:
        s = "successive" if m in SOLVER_IDS else "lars_exact"
        g = W[(W.method_id == m) & (W.stop_id == s)]
        cnt = g.assign(a=g.weight_used.abs() > 1e-5).groupby("window_id").a.sum()
        for wid, v in cnt.items():
            rows.append(dict(method_id=m, label=LABELS[m], window_id=wid, year=1975 + int(wid[1:]), n_active=int(v)))
    df = pd.DataFrame(rows).sort_values(["method_id", "year"])
    FIG.mkdir(parents=True, exist_ok=True)
    df.to_csv(FIG / f"{code}_{ds}_successive_assets.csv", index=False)
    fig, ax = plt.subplots(figsize=(6.3, 3.4))
    for m in methods:
        d = df[df.method_id == m]
        st = STYLE[m]
        ax.plot(d.year, d.n_active, color=st["color"], ls=st["ls"], lw=st["lw"], marker="o" if m == "IRFBSM_relaxed_mu" else ("s" if m == "IRFBSM" else "^"),
                ms=3.5, label=LABELS[m])
        ax.axhline(d.n_active.mean(), color=st["color"], ls="--", lw=0.9, alpha=0.8)
    ax.set_xlabel("Năm bắt đầu kỳ kiểm thử (tháng 7)")
    ax.set_ylabel("Số tài sản được phân bổ vốn")
    ax.set_xticks([1976, 1981, 1986, 1991, 1996, 2001, 2005])
    ax.set_ylim(0, max(df.n_active.max() + 2, 5))
    ax.yaxis.get_major_locator().set_params(integer=True)
    ax.grid(True, ls=":", alpha=0.5)
    ax.legend(loc="upper left", ncol=3, frameon=False)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"{code}_{ds}_successive_assets.{ext}", dpi=300)
    plt.close(fig)
    return df


def fig_residual(plt, H, ds, code):
    FIG.mkdir(parents=True, exist_ok=True)
    H.to_csv(FIG / f"{code}_{ds}_vip_residual.csv", index=False)
    fig, ax = plt.subplots(figsize=(6.3, 3.6))
    order = ("IRFBSM_relaxed_mu", "IRFBSM", "RFBSM", "FBM", "Tseng", "Tseng_LS")
    for m in order:
        d = H[H.method_id == m].sort_values("k")
        d = d[d.k >= 1]
        st = STYLE[m]
        y = d.residual_vip.where(d.residual_vip > 0)
        ax.semilogy(d.k, y, color=st["color"], ls=st["ls"], lw=st["lw"], marker=st["marker"],
                    markevery=max(len(d) // 8, 1), ms=3.5, label=LABELS[m])
    ax.axhline(1e-5, color="black", ls="--", lw=0.9)
    ax.text(ax.get_xlim()[1], 1e-5, r" $10^{-5}$", va="center", ha="left", fontsize=8.5)
    ax.set_xlabel("Số vòng lặp")
    ax.set_ylabel("Phần dư VIP")
    ax.grid(True, which="major", ls=":", alpha=0.5)
    ax.legend(loc="upper right", ncol=2, frameon=False)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(FIG / f"{code}_{ds}_vip_residual.{ext}", dpi=300)
    plt.close(fig)


def t01(config):
    sp = config["solver_params"]
    ir, rm, ls = sp["irfbsm"], sp["relaxed_mu"], sp["line_search"]
    rows = [("FBM", "—", "γ = 1,99/L (cố định)"),
            ("MFBSM-Tseng", "—", "γ = 0,99/L (cố định)"),
            ("MFBSM-Tseng-LS", f"μ = {ls['mu']}, β = {ls['beta']}, tối đa {ls['max_backtracks']} lần giảm", "σ = 5/L (thử mỗi vòng)"),
            ("RFBSM", f"θ = {ir['theta']}, μ = {ir['mu']}", "γ₀ = 1/L, thích nghi"),
            ("IRFBSM", f"θ = {ir['theta']}, μ = {ir['mu']}, α = {ir['alpha']}", "γ₀ = 1/L, thích nghi"),
            ("IRMFBFM nới lỏng", f"θ = {ir['theta']}, μ = {ir['mu']}, α = {ir['alpha']}, μ_k = {rm['c']}/(k+1)^{rm['p']}", "γ₀ = 1/L, thích nghi"),
            ("Brodie’s Alg.", "LARS có ràng buộc, điểm gãy khả thi w_pos", "—"),
            ("Naive (1/N)", "x = 1/N", "—")]
    df = pd.DataFrame(rows, columns=["Phương pháp", "Tham số", "Cỡ bước"])
    df["Khởi tạo"] = ["x⁻¹ = x⁰ = 1/N"] * 6 + ["—", "—"]
    df["Giới hạn vòng"] = [f"{sp['max_iter']}"] * 6 + ["—", "—"]
    write_table("T01", "tham_so", df, "Thiết lập tham số của các thuật toán",
                "L = (2/T)‖R‖²₂ tính trên dữ liệu huấn luyện của từng cửa sổ; λ = 10⁻³ cố định; hai tiêu chuẩn dừng với ε = 10⁻⁵; "
                "phần dư VIP dùng γ = 1/L chung cho mọi thuật toán.", col_format="lllll")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args(argv)
    config = json.loads((NEW / "configs" / "experiment.json").read_text(encoding="utf-8"))
    plt = setup_mpl()
    t01(config)
    summary = {}
    for ds in ("FF48", "FF100"):
        base = NEW / "results" / ds / args.run_id
        if not (base / "complete.json").exists():
            raise SystemExit(f"{base} chưa hoàn tất.")
        runs = pd.read_csv(base / "runs.csv")
        R = pd.read_csv(base / "returns_oos.csv")
        W = pd.read_csv(base / "weights.csv.gz")
        H = pd.read_csv(base / "history.csv.gz")
        an = base / "analysis"
        an.mkdir(exist_ok=True)
        solver_runs = runs[runs.method_id.isin(SOLVER_IDS)]
        brod = runs[runs.method_id == "Brodie"]
        for s in ("successive", "vip"):
            to, tc = CODES[(ds, s)]
            write_table(to, f"{ds}_{s}_oos", oos_table(R, s),
                        f"Hiệu suất ngoài mẫu {ds} — {STOP_LABEL[s]}: lợi suất trung bình năm m (%), độ biến động năm σ (%) và tỷ số m/σ",
                        "Danh mục mục tiêu cập nhật cuối tháng 6, nắm giữ 12 tháng (buy-and-hold). Brodie’s Alg. (LARS, nghiệm chính xác) "
                        "và Naive không phụ thuộc tiêu chuẩn dừng nên giống nhau giữa hai bảng. m/σ không trừ lãi suất phi rủi ro.")
            ct = compute_table(solver_runs, s, ds)
            bp = brod.breakpoints
            write_table(tc, f"{ds}_{s}_compute", ct,
                        f"Số vòng lặp và thời gian CPU trung bình trên 30 cửa sổ, {ds} — {STOP_LABEL[s]}",
                        "CPU: trung vị 3 lần đo thời gian CPU của tiến trình; 4 tiến trình chạy đồng thời trên 4 nhân hiệu năng cao, "
                        "BLAS 1 luồng; số đo chỉ mang tính tham khảo. Đạt tối ưu: phần dư VIP tại nghiệm < 10⁻⁵. r_VIP TV: trung vị phần dư VIP. "
                        f"Brodie’s Alg. không có vòng lặp tương đương: {bp.min():.0f}–{bp.max():.0f} điểm gãy LARS, "
                        f"CPU TB {brod.cpu_seconds.mean():.4f} s, KKT đạt {int(brod.kkt_pass.sum())}/30.")
        P_ = paired(runs, ds); P_.to_csv(an / "paired_reduction.csv", index=False)
        Q = quality(runs); Q.to_csv(an / "quality.csv", index=False)
        O = oos_all(R); O.to_csv(an / "oos_all_methods.csv", index=False)
        T = tolerance_effect(W, R); T.to_csv(an / "tolerance_effect.csv", index=False)
        K = kkt_support(W, ds, config); K.to_csv(an / "kkt_support_sensitivity.csv", index=False)
        K.groupby(["stop_id", "method_id"]).agg(
            tiny_max=("n_tiny_positive", "max"),
            **{f"{c}_max": (c, "max") for c in K.columns if c.startswith(("stat_", "dual_"))}
        ).reset_index().to_csv(an / "kkt_support_summary.csv", index=False)
        brod[["window_id", "breakpoints", "cpu_seconds", "kkt_stationarity", "kkt_dual", "kkt_primal", "kkt_pass",
              "objective_gap", "distance_ref", "residual_vip", "n_active"]].to_csv(an / "brodie_kkt.csv", index=False)
        ref = pd.read_csv(base / "reference.csv"); win = pd.read_csv(base / "windows.csv")
        h1, h2 = FIGS[ds]
        A = fig_assets(plt, W, ds, h1, args.run_id)
        fig_residual(plt, H, ds, h2)
        summary[ds] = dict(
            n_solver_runs=int(len(solver_runs)), N_range=[int(win.N.min()), int(win.N.max())],
            rank_range=[int(win.rank_R.min()), int(win.rank_R.max())],
            full_rank_windows=int((win.rank_R == win.N).sum()),
            ref_kkt_max=float(ref.kkt_max_error.max()), ref_agreement_max=float(ref.solver_agreement_inf.max()),
            brodie_kkt_pass=int(brod.kkt_pass.sum()), brodie_kkt_max=float(brod[["kkt_stationarity", "kkt_dual", "kkt_primal"]].max().max()),
            leak_structural_all=bool(win.no_leakage_structural.all()),
            mean_active=A.groupby("method_id").n_active.mean().to_dict())
    (TAB / "gd2_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
