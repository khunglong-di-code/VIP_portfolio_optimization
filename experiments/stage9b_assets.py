"""Giai đoạn 9B — chuẩn hóa bảng (CSV + LaTeX booktabs) và hình (PDF vector + PNG 300 dpi) cho Đồ án 2.

Chỉ đọc kết quả đã có (GĐ3, 6, 7, 8B–8E, 9A); không chạy solver, không sửa results/.
    .venv/bin/python -B experiments/stage9b_assets.py
Đầu ra: report_assets/{tables,figures}/{main,appendix}, summaries/, manifest.json.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "report_assets"
S3, S6, S7 = RES / "stage03_20261211", RES / "stage06_ff48_20261211", RES / "stage07_ff100_20261211"
S8B, S8C, S8D, S8E, S9A = (RES / "stage08b_benchmarks_20261211", RES / "stage08c_tests_20261211",
                           RES / "stage08d_sensitivity_20261211", RES / "stage08e_missing_costs_20261211",
                           RES / "stage09a_review_20261211")
RUNS = {"FF48": S6, "FF100": S7}

ALGS = ["FBM", "Tseng", "Tseng_LS", "RFBSM", "IRFBSM", "IRFBSM_relaxed_mu"]
NAME = {"FBM": "FBM", "Tseng": "MFBSM-Tseng", "Tseng_LS": "MFBSM-Tseng-LS", "RFBSM": "RFBSM",
        "IRFBSM": "IRFBSM", "IRFBSM_relaxed_mu": "IRFBSM cải tiến"}
STRAT = ["reference", "EW", "GMV", "IVP", "S-GMV"]
SNAME = {"reference": "Mô hình nghiên cứu", "EW": "EW (1/N)", "GMV": "GMV", "IVP": "IVP", "S-GMV": "S-GMV"}
COLOR = {"FBM": "#1f77b4", "Tseng": "#9467bd", "Tseng_LS": "#8c564b", "RFBSM": "#d62728", "IRFBSM": "#ff7f0e",
         "IRFBSM_relaxed_mu": "#2ca02c", "reference": "#000000", "EW": "#7f7f7f", "GMV": "#17becf",
         "IVP": "#bcbd22", "S-GMV": "#e377c2"}
MARK = {"FBM": "o", "Tseng": "s", "Tseng_LS": "D", "RFBSM": "v", "IRFBSM": "^", "IRFBSM_relaxed_mu": "*"}
STOPNAME = {"case1_1e-5": "Case 1, $10^{-5}$", "case2_1e-5": "Case 2, $10^{-5}$",
            "case3_1e-5": "Case 3, $10^{-5}$", "case3_1e-8": "Case 3, $10^{-8}$"}

MANIFEST = []


# ------------------------------------------------------------------ LaTeX
def tex_escape(s):
    s = str(s)
    if "$" in s:  # đã là LaTeX
        return s
    for a, b in [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#")]:
        s = s.replace(a, b)
    return s


def fmt(v, spec):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "--"
    if spec == "int":
        return f"{int(round(v)):d}"
    if spec == "pct":
        return f"{v:.2f}"
    if spec == "sci":
        return f"{v:.1e}".replace("e-0", "e-").replace("e+0", "e+")
    if spec == "str":
        return str(v)
    return f"{v:.{int(spec)}f}"


def render_tex(df, specs, caption, label, notes=None):
    cols = list(df.columns)
    align = "".join("l" if specs.get(c, "str") == "str" else "r" for c in cols)
    lines = [r"\begin{table}[htbp]", r"\centering", r"\small", rf"\caption{{{caption}}}", rf"\label{{{label}}}",
             r"\resizebox{\linewidth}{!}{%" if len(cols) > 7 else "", rf"\begin{{tabular}}{{{align}}}", r"\toprule", " & ".join(tex_escape(c) for c in cols) + r" \\", r"\midrule"]
    for _, row in df.iterrows():
        lines.append(" & ".join(tex_escape(fmt(row[c], specs.get(c, "str"))) for c in cols) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}" + ("}" if len(cols) > 7 else "")]
    if notes:
        lines.append(rf"\par\smallskip\parbox{{0.95\linewidth}}{{\footnotesize {tex_escape(notes)}}}")
    lines.append(r"\end{table}")
    return "\n".join(l for l in lines if l) + "\n"


def table(name, df, specs, caption, sources, notes=None, where="main"):
    d = OUT / "tables" / where
    df.to_csv(d / f"{name}.csv", index=False)
    (d / f"{name}.tex").write_text(render_tex(df, specs, caption, f"tab:{name}", notes), encoding="utf-8")
    (d / f"{name}.specs.json").write_text(json.dumps(specs, ensure_ascii=False))
    MANIFEST.append(dict(kind="table", where=where, name=name, caption=caption, notes=notes,
                         files=[f"tables/{where}/{name}.csv", f"tables/{where}/{name}.tex"],
                         sources=[str(Path(s).relative_to(ROOT)) for s in sources]))


# ------------------------------------------------------------------ hình
def plt_():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
                         "legend.fontsize": 7.5, "xtick.labelsize": 8, "ytick.labelsize": 8, "pdf.fonttype": 42,
                         "axes.grid": True, "grid.alpha": 0.25, "savefig.bbox": "tight", "savefig.pad_inches": 0.05})
    return plt


def figure(fig, name, caption, sources, notes=None, where="main"):
    plt = plt_()
    for ext, kw in (("pdf", {}), ("png", {"dpi": 300})):
        fig.savefig(OUT / "figures" / where / f"{name}.{ext}", **kw)
    plt.close(fig)
    MANIFEST.append(dict(kind="figure", where=where, name=name, caption=caption, notes=notes,
                         files=[f"figures/{where}/{name}.pdf", f"figures/{where}/{name}.png"],
                         sources=[str(Path(s).relative_to(ROOT)) for s in sources]))


def runs(ds):
    return pd.read_csv(RUNS[ds] / "runs.csv")


# ================================================================== BẢNG CHÍNH
def t01_parameters():
    c7 = json.loads((S7 / "config.json").read_text())
    rows = [
        ("FBM", r"$\gamma=1.99/L$ (cố định)", "--", r"$\gamma=0.9/L$"),
        ("MFBSM-Tseng", r"$\gamma=0.99/L$ (cố định)", "--", r"$\gamma=0.9/L$"),
        ("MFBSM-Tseng-LS", r"$\sigma=5/L$, $\mu=0.9$, $\beta=0.5$, tối đa 60 lần lùi", "--", r"$\sigma=5/L$, như cột trái"),
        ("RFBSM", r"$\gamma_0=1/L$, $\mu=0.5$, $\theta=0.8$", "--", r"$\gamma_0=1/L$, như cột trái"),
        ("IRFBSM", r"$\gamma_0=1/L$, $\mu=0.5$, $\theta=0.8$, $\alpha=0.1$", "--", "như cột trái"),
        ("IRFBSM cải tiến", r"như IRFBSM; $\mu_k=c/(k+1)^p$, $c=0.5$, $p=1.1$",
         r"$\mu+\mu_k\le 0.733$ (nhóm A)", "như cột trái"),
    ]
    assert c7["irfbsm"] == {"mu": 0.5, "theta": 0.8, "alpha": 0.1} and c7["relaxed_mu"] == {"c": 0.5, "p": 1.1}
    df = pd.DataFrame(rows, columns=["Thuật toán", "Danh mục (FF48, FF100)", "Ghi chú", "Ví dụ số tổng hợp"])
    table("T01_tham_so_thuat_toan", df, {}, "Tham số thực nghiệm của sáu thuật toán",
          [S7 / "config.json", S3 / "config.json"],
          "L là hằng số Lipschitz của B. Dừng: Case 3, tol 1e-5 (chính) và 1e-8; tối đa 100000 vòng (danh mục), 10000 (ví dụ số). "
          "Nhóm A chỉ là thỏa điều kiện (21) khi thay mu bằng cận trên mu+c/2^p; không phải chứng minh hội tụ.")


def t02_synthetic():
    s = pd.read_csv(S3 / "summary.csv")
    e = s[(s.phase == "evaluation") & (s.role == "main") & s.algorithm.isin(ALGS)]
    rows = []
    for fam, famname in [("linear", "Tuyến tính SPD"), ("l1", r"Lasso chéo ($\ell_1$)")]:
        for a in ALGS:
            g = e[(e.family == fam) & (e.algorithm == a)]
            rows.append({"Bài toán": famname, "Thuật toán": NAME[a], "Đạt/tổng": f"{int(g.stop_met.sum())}/{len(g)}",
                         "Vòng (trung vị)": g.iterations.median(), r"$n_B$ chính": g.n_B.median(),
                         r"$n_{prox}$ chính": g.n_prox.median(), r"$n_B$ tổng": g.n_B_total.median(),
                         r"$n_{prox}$ tổng": g.n_prox_total.median(),
                         r"$r_{VIP}$ max": g.r_vi.max(), "Sai số nghiệm (trung vị)": g.reference_error.median()})
    df = pd.DataFrame(rows)
    table("T02_vi_du_so", df, {"Vòng (trung vị)": "1", r"$n_B$ chính": "1", r"$n_{prox}$ chính": "1",
                               r"$n_B$ tổng": "1", r"$n_{prox}$ tổng": "1", r"$r_{VIP}$ max": "sci",
                               "Sai số nghiệm (trung vị)": "sci"},
          "Kết quả hai họ ví dụ số tổng hợp (tập đánh giá, 16 bài toán mỗi họ)", [S3 / "summary.csv"],
          "Trung vị trên 16 bài toán mỗi họ (N = 10, 50, 100, 500; kappa = 10, 100; hai seed). n tổng gồm cả lời gọi cho kiểm tra dừng. "
          "Cỡ bước ví dụ số khác danh mục (Bảng T01).")


def perf_table(ds):
    t = pd.read_csv(RUNS[ds] / "tables" / "table4_performance_case3_1e-5.csv").set_index("algorithm")
    t8 = pd.read_csv(RUNS[ds] / "tables" / "table5_performance_case3_1e-8.csv").set_index("algorithm")
    rows = []
    for a in ALGS:
        r, r8 = t.loc[a], t8.loc[a]
        row = {"Thuật toán": NAME[a], "Đạt": f"{int(r.n_official)}/{int(r.n_windows)}",
               r"Vòng TB ($10^{-5}$)": r.iter_mean, r"Vòng TV ($10^{-5}$)": r.iter_median,
               r"$n_B$ chính TB": r.n_B_solver_mean, r"$n_{prox}$ chính TB": r.n_prox_solver_mean,
               r"$n_B$ tổng TB": r.n_B_total_mean, r"Vòng TB ($10^{-8}$)": r8.iter_mean,
               r"$r_{VIP}$ max": r.r_vi_raw_max}
        if ds == "FF48":
            row["Wall TB (s)"] = r.wall_mean
        rows.append(row)
    return pd.DataFrame(rows)


def t03_t04_perf():
    specs = {r"Vòng TB ($10^{-5}$)": "1", r"Vòng TV ($10^{-5}$)": "1", r"$n_B$ chính TB": "1",
             r"$n_{prox}$ chính TB": "1", r"$n_B$ tổng TB": "1", r"Vòng TB ($10^{-8}$)": "1",
             r"$r_{VIP}$ max": "sci", "Wall TB (s)": "3"}
    for ds, name in [("FF48", "T03_hieu_nang_FF48"), ("FF100", "T04_hieu_nang_FF100")]:
        note = ("TB: trung bình, TV: trung vị trên 30 cửa sổ, Case 3. n chính: lời gọi trong vòng lặp thuật toán; n tổng: "
                "kể cả kiểm tra dừng (Case 3 thêm 1 B + 1 prox mỗi vòng).")
        note += (" Wall time đo tuần tự, 1 luồng BLAS, trung vị 3 lần." if ds == "FF48" else
                 " Không đưa wall time: FF100 phần lớn đo song song 10 tiến trình, chỉ tham khảo (Phụ lục A08).")
        table(name, perf_table(ds), specs, f"So sánh hiệu năng sáu thuật toán trên {ds} (Case 3)",
              [RUNS[ds] / "tables" / "table4_performance_case3_1e-5.csv", RUNS[ds] / "tables" / "table5_performance_case3_1e-8.csv"], note)


def t05_paired():
    p = pd.read_csv(S8C / "tables" / "table3_irfbsm_relaxed_vs_original.csv")
    rows = []
    for r in p.itertuples():
        rows.append({"Dữ liệu": r.dataset, "tol": "$10^{-5}$" if r.stop_run.endswith("1e-5") else "$10^{-8}$",
                     "Cặp": r.n_pairs, "TB (%)": r.iter_red_mean, "TV (%)": r.iter_red_median, "ĐLC (%)": r.iter_red_std,
                     "Min (%)": r.iter_red_min, "Max (%)": r.iter_red_max, "T/H/T": f"{r.win}/{r.tie}/{r.loss}",
                     r"$n_B$ tổng TV gốc": r.nB_orig_median, r"$n_B$ tổng TV cải tiến": r.nB_relaxed_median})
    df = pd.DataFrame(rows)
    table("T05_ghep_cap_IRFBSM", df, {"Cặp": "int", "TB (%)": "pct", "TV (%)": "pct", "ĐLC (%)": "pct",
                                      "Min (%)": "pct", "Max (%)": "pct", r"$n_B$ tổng TV gốc": "1",
                                      r"$n_B$ tổng TV cải tiến": "1"},
          "So sánh ghép cặp IRFBSM cải tiến với IRFBSM gốc: phần trăm giảm số vòng lặp", [S8C / "tables" / "table3_irfbsm_relaxed_vs_original.csv"],
          "Phần trăm giảm = 100(vòng gốc - vòng cải tiến)/vòng gốc theo từng cửa sổ; chỉ cặp cả hai đạt chuẩn Case 3. "
          "T/H/T: thắng/hòa/thua theo số vòng. 30 cửa sổ có train chồng lấn, không phải quan sát độc lập. "
          "FF48 (đo tuần tự): wall giảm TB 6.19%, TV 5.54% tại 1e-5 (Bảng phụ lục A11).")


def t06_stopping():
    rows = []
    for ds in RUNS:
        r = runs(ds)
        for st in ["case1_1e-5", "case2_1e-5", "case3_1e-5", "case3_1e-8"]:
            g = r[r.stop_run == st]
            rows.append({"Dữ liệu": ds, "Tiêu chuẩn": STOPNAME[st], "Lượt": len(g), "Đạt chuẩn tối ưu": int(g.official.sum()),
                         "Dừng 0 vòng": int(g.zero_iteration_stop.sum()), "Vòng TV": g.iterations.median(),
                         r"$r_{VIP}$ max": g.r_vi_raw.max(), r"$r_{feas}$ max": g.r_feas_raw.max()})
    table("T06_ba_tieu_chuan_dung", pd.DataFrame(rows), {"Lượt": "int", "Đạt chuẩn tối ưu": "int", "Dừng 0 vòng": "int",
                                                        "Vòng TV": "1", r"$r_{VIP}$ max": "sci", r"$r_{feas}$ max": "sci"},
          "So sánh ba tiêu chuẩn dừng (6 thuật toán x 30 cửa sổ mỗi dòng)", [S6 / "runs.csv", S7 / "runs.csv"],
          "Đạt chuẩn tối ưu: dừng và r_VIP + r_feas < tol tại x trả về. Case 2 dừng ngay tại x0 = 1/N (khả thi) nên không là nghiệm tối ưu. "
          "Case 1 chỉ FBM đạt chuẩn tối ưu.")


def t07_tol():
    rows = []
    for ds in RUNS:
        t = pd.read_csv(RUNS[ds] / "tables" / "table9_tol_comparison.csv").set_index("algorithm")
        for a in ALGS:
            r = t.loc[a]
            rows.append({"Dữ liệu": ds, "Thuật toán": NAME[a], r"Vòng TB $10^{-5}$": r.iterations_1e5_mean,
                         r"Vòng TB $10^{-8}$": r.iterations_1e8_mean, r"$\max\|x_{5}-x_{8}\|_2$": r.weight_diff_l2_max,
                         r"Gap max $10^{-5}$": r.objective_gap_1e5_max, r"Gap max $10^{-8}$": r.objective_gap_1e8_max,
                         r"$\Delta$ m/$\sigma$": r.sharpe_diff})
    table("T07_so_sanh_tol", pd.DataFrame(rows), {r"Vòng TB $10^{-5}$": "1", r"Vòng TB $10^{-8}$": "1",
                                                 r"$\max\|x_{5}-x_{8}\|_2$": "sci", r"Gap max $10^{-5}$": "sci",
                                                 r"Gap max $10^{-8}$": "sci", r"$\Delta$ m/$\sigma$": "sci"},
          "So sánh tol = 1e-5 và tol = 1e-8 (Case 3)", [S6 / "tables" / "table9_tol_comparison.csv", S7 / "tables" / "table9_tol_comparison.csv"],
          "Gap: f(x) - f* so với nghiệm tham chiếu độc lập. Delta m/sigma = m/sigma(1e-5) - m/sigma(1e-8) trên 360 tháng.")


def t08_cp():
    g = pd.read_csv(S8D / "tables" / "table3_c_p_summary.csv")
    rows = []
    for ds in ["FF48", "FF100"]:
        for c in sorted(g.c.unique()):
            row = {"Dữ liệu": ds, "$c$": f"{c:g}"}
            for p in sorted(g.p.unique()):
                r = g[(g.dataset == ds) & (g.c == c) & (g.p == p)].iloc[0]
                row[f"$p={p:g}$"] = f"{r.iter_red_median:.1f}" + ("$^*$" if r.parameter_group != "A" else "")
            rows.append(row)
    table("T08_do_nhay_c_p", pd.DataFrame(rows), {}, "Độ nhạy theo c, p: trung vị phần trăm giảm số vòng so với IRFBSM gốc",
          [S8D / "tables" / "table3_c_p_summary.csv"],
          "5 cửa sổ chọn trước (W1, W8, W15, W22, W30), Case 3 tol 1e-5; mọi lượt đạt chuẩn. * : nhóm B exploratory "
          "(cận trên mu + c/2^p >= 1 hoặc vi phạm (21)). Cấu hình chính thức c=0.5, p=1.1 không được chọn lại từ bảng này.")


def fin_table(ds, name):
    t = pd.read_csv(S8B / "tables" / "table1_financial_all.csv")
    t = t[t.dataset == ds].set_index("strategy")
    rows = []
    for k in STRAT + ALGS:
        r = t.loc[k]
        rows.append({"Chiến lược": SNAME.get(k, NAME.get(k)), "Lợi suất năm": r.annual_return, "Biến động năm": r.annual_volatility,
                     r"m/$\sigma$": r.sharpe_m_over_sigma, "Wealth": r.final_wealth, "Số TS active TB": r.mean_n_active,
                     "HHI TB": r.mean_herfindahl, "Turnover GD/năm": r.annual_trading_turnover})
    table(name, pd.DataFrame(rows), {"Lợi suất năm": "4", "Biến động năm": "4", r"m/$\sigma$": "3", "Wealth": "2",
                                     "Số TS active TB": "2", "HHI TB": "3", "Turnover GD/năm": "3"},
          f"Hiệu quả tài chính ngoài mẫu trên {ds} (07/1976--06/2006, 360 tháng, chưa tính phí)",
          [S8B / "tables" / "table1_financial_all.csv"],
          "m/sigma = 12 mean / (sqrt(12) std), không trừ lãi suất phi rủi ro. Sáu dòng thuật toán (Case 3, 1e-5) cùng giải mô hình nghiên cứu, "
          "không phải sáu chiến lược độc lập. Active: |x_i| > 1e-5. Turnover giao dịch: L1 đầy đủ, có trôi giá.")


def t11_tests():
    t = pd.read_csv(S8C / "tables" / "table1_sharpe_tests.csv")
    df = pd.DataFrame({"Dữ liệu": t.dataset, "So với": t.benchmark, r"$\Delta$ m/$\sigma$": t["diff"],
                       "CI 95% dưới": t.ci_low, "CI 95% trên": t.ci_high, "p bootstrap": t.p_value,
                       "p Holm (8)": t.p_holm_all8, "p JK--Memmel": t.jkm_p_value})
    table("T11_kiem_dinh_m_sigma", df, {r"$\Delta$ m/$\sigma$": "3", "CI 95% dưới": "3", "CI 95% trên": "3",
                                        "p bootstrap": "3", "p Holm (8)": "3", "p JK--Memmel": "3"},
          "Kiểm định chênh lệch m/sigma giữa mô hình nghiên cứu và bốn benchmark", [S8C / "tables" / "table1_sharpe_tests.csv"],
          "Delta = m/sigma(mô hình nghiên cứu) - m/sigma(benchmark). Bootstrap khối tròn ghép cặp, khối 12 tháng, 10000 lượt, "
          "seed 20261211; Holm trên 8 kiểm định. JK--Memmel giả thiết i.i.d. chuẩn. Không có chênh lệch ý nghĩa ở mức 5%.")


def t12_costs():
    T = pd.read_csv(S8E / "tables" / "table1_costs.csv")
    T = T[T.policy == "fill_zero"]
    rows = []
    for ds in ["FF48", "FF100"]:
        for k in STRAT:
            g = T[(T.dataset == ds) & (T.strategy == k)].set_index("cost_bps")
            rows.append({"Dữ liệu": ds, "Chiến lược": SNAME[k], "m/$\\sigma$ 0": g.loc[0, "msr_net"],
                         "10 bps": g.loc[10, "msr_net"], "25 bps": g.loc[25, "msr_net"], "50 bps": g.loc[50, "msr_net"],
                         "Wealth 0": g.loc[0, "net_wealth"], "Wealth 50 bps": g.loc[50, "net_wealth"],
                         "Giảm wealth (%)": g.loc[50, "wealth_drop_pct_vs_0"]})
    table("T12_chi_phi_giao_dich", pd.DataFrame(rows), {"m/$\\sigma$ 0": "3", "10 bps": "3", "25 bps": "3", "50 bps": "3",
                                                       "Wealth 0": "2", "Wealth 50 bps": "2", "Giảm wealth (%)": "pct"},
          "Hiệu quả tài chính sau chi phí giao dịch giả định", [S8E / "tables" / "table1_costs.csv"],
          "r_net = (1 - c tau)(1 + x.r) - 1, tau = ||x_t - w_pre||_1 (quy ước xấp xỉ, phí tính trên tài sản trước giao dịch; "
          "không tính phí mua ban đầu). Mức phí là giả định. Mô hình nghiên cứu luôn xếp thứ 3; GMV và S-GMV đổi thứ hạng trên FF100 ở 50 bps.")


def t13_missing():
    T = pd.read_csv(S8E / "tables" / "table1_costs.csv")
    T = T[T.dataset == "FF100"]
    rows = []
    for k in STRAT:
        g = T[T.strategy == k].set_index(["policy", "cost_bps"])
        rows.append({"Chiến lược": SNAME[k], "m/$\\sigma$ điền 0": g.loc[("fill_zero", 0), "msr_net"],
                     "m/$\\sigma$ loại thiếu": g.loc[("drop_missing_train", 0), "msr_net"],
                     "Wealth điền 0": g.loc[("fill_zero", 0), "net_wealth"],
                     "Wealth loại thiếu": g.loc[("drop_missing_train", 0), "net_wealth"],
                     "m/$\\sigma$ loại thiếu, 50 bps": g.loc[("drop_missing_train", 50), "msr_net"],
                     "Active TB loại thiếu": g.loc[("drop_missing_train", 0), "mean_n_active"]})
    table("T13_do_nhay_du_lieu_thieu_FF100", pd.DataFrame(rows),
          {"m/$\\sigma$ điền 0": "3", "m/$\\sigma$ loại thiếu": "3", "Wealth điền 0": "2", "Wealth loại thiếu": "2",
           "m/$\\sigma$ loại thiếu, 50 bps": "3", "Active TB loại thiếu": "2"},
          "Độ nhạy của kết quả FF100 đối với chính sách dữ liệu thiếu (0 bps trừ cột ghi chú)", [S8E / "tables" / "table1_costs.csv",
                                                                                               S8E / "tables" / "table2_ff100_drop_universe.csv"],
          "Loại thiếu: bỏ tài sản có ô thiếu trong 60 tháng train (universe 96-100 tài sản); ô thiếu trong test của tài sản còn giữ "
          "(W24, W25: 48 ô) vẫn ghi 0. Mô hình nghiên cứu giải lại bằng bộ giải tham chiếu; hai chính sách là hai bài toán khác nhau.")


# ================================================================== PHỤ LỤC
def appendix_tables():
    for ds, tag in [("FF48", "A01"), ("FF100", "A02")]:
        r = runs(ds)
        r = r[r.stop_run == "case3_1e-5"].pivot(index="window_id", columns="algorithm", values="iterations")
        r = r.loc[sorted(r.index, key=lambda w: int(w[1:])), ALGS]
        r.columns = [NAME[a] for a in ALGS]
        table(f"{tag}_vong_theo_cua_so_{ds}", r.reset_index().rename(columns={"window_id": "Cửa sổ"}),
              {NAME[a]: "int" for a in ALGS}, f"Số vòng lặp theo cửa sổ, {ds}, Case 3 tol 1e-5", [RUNS[ds] / "runs.csv"], where="appendix")
    rows = []
    for ds in RUNS:
        for st in ["case1_1e-5", "case2_1e-5", "case3_1e-5", "case3_1e-8"]:
            t = pd.read_csv(RUNS[ds] / "tables" / {"case1_1e-5": "table2_performance_case1_1e-5.csv", "case2_1e-5": "table3_performance_case2_1e-5.csv",
                                                     "case3_1e-5": "table4_performance_case3_1e-5.csv", "case3_1e-8": "table5_performance_case3_1e-8.csv"}[st])
            for r in t.itertuples():
                rows.append({"Dữ liệu": ds, "Tiêu chuẩn": STOPNAME[st], "Thuật toán": NAME[r.algorithm], "Đạt": r.n_official,
                             "Vòng TB": r.iter_mean, "Vòng TV": r.iter_median, r"$r_{VIP}$ max": r.r_vi_raw_max,
                             "Gap max": r.objective_gap_raw_max, r"$\|x-x^*\|$ max": r.dist_to_ref_max})
    table("A03_tung_case_tung_tol", pd.DataFrame(rows), {"Đạt": "int", "Vòng TB": "1", "Vòng TV": "1", r"$r_{VIP}$ max": "sci",
                                                         "Gap max": "sci", r"$\|x-x^*\|$ max": "sci"},
          "Kết quả chi tiết theo tiêu chuẩn dừng và tol", [RUNS[d] / "tables" for d in RUNS], where="appendix")
    c = pd.read_csv(S9A / "table2_operator_calls_per_iteration.csv")
    c = c[c.stop_run.str.startswith("case3")]
    df = pd.DataFrame({"Dữ liệu": c.dataset, "Thuật toán": c.algorithm.map(NAME), "Tol": c.stop_run.str[-4:],
                       "B chính/vòng (min)": c.B_main_per_iter_min, "B chính/vòng (max)": c.B_main_per_iter_max,
                       "prox chính/vòng (max)": c.prox_main_per_iter_max, "B tổng/vòng (TV)": c.B_total_per_iter_median,
                       "prox tổng/vòng (TV)": c.prox_total_per_iter_median})
    table("A04_loi_goi_toan_tu", df, {k: "3" for k in df.columns[3:]}, "Số lời gọi toán tử trên mỗi vòng lặp (Case 3)",
          [S9A / "table2_operator_calls_per_iteration.csv"],
          "Chính: trong vòng lặp thuật toán. Tổng: cộng kiểm tra dừng (n_B_total - n_B = số vòng + 1). IRFBSM: 2 B + 1 prox chính; "
          "khoảng 3 B + 2 prox kể cả kiểm tra dừng.", where="appendix")
    rows = []
    for ds in RUNS:
        t = pd.read_csv(RUNS[ds] / "tables" / "table10_reference_checks.csv")
        rows.append({"Dữ liệu": ds, "Cửa sổ": len(t), "Hạng R (min-max)": f"{t.rank_R.min()}-{t.rank_R.max()}",
                     "KKT max": t.ref_kkt_max_error.max(), "Lệch 2 solver max": t.ref_solver_agreement_inf.max(),
                     "Lệch objective max": t.ref_objective_spread.max(), "Sai số gradient max": t.check_gradient_rel_error.max(),
                     "Khả thi phép chiếu max": t.check_projection_max_feas.max(), "CLARABEL/SLSQP": f"{(t.ref_solver == 'CLARABEL').sum()}/{(t.ref_solver == 'SLSQP').sum()}"})
    table("A05_kiem_chung_nghiem_tham_chieu", pd.DataFrame(rows), {"Cửa sổ": "int", "KKT max": "sci", "Lệch 2 solver max": "sci",
                                                                   "Lệch objective max": "sci", "Sai số gradient max": "sci",
                                                                   "Khả thi phép chiếu max": "sci"},
          "Kiểm chứng nghiệm tham chiếu độc lập (CLARABEL + SLSQP) và KKT", [RUNS[d] / "tables" / "table10_reference_checks.csv" for d in RUNS],
          where="appendix")
    d = pd.read_csv(S8D / "tables" / "table3_c_p_summary.csv")
    df = pd.DataFrame({"Dữ liệu": d.dataset, "$c$": d.c, "$p$": d.p, "Nhóm": d.parameter_group.str.replace("_exploratory", ""),
                       r"$\mu_{eff}$ cận trên": d.mu_eff_upper, "Tỷ lệ đạt": d.official_rate, "Vòng TV": d.iter_median,
                       "Giảm TB (%)": d.iter_red_mean, "Giảm TV (%)": d.iter_red_median, "Min (%)": d.iter_red_min,
                       "Max (%)": d.iter_red_max, "Cửa sổ tăng vòng": d.n_worse})
    table("A06_luoi_c_p_day_du", df, {"$c$": "2", "$p$": "1", r"$\mu_{eff}$ cận trên": "3", "Tỷ lệ đạt": "2", "Vòng TV": "1",
                                      "Giảm TB (%)": "pct", "Giảm TV (%)": "pct", "Min (%)": "pct", "Max (%)": "pct",
                                      "Cửa sổ tăng vòng": "int"},
          "Toàn bộ lưới c, p (5 cửa sổ mỗi ô)", [S8D / "tables" / "table3_c_p_summary.csv"], where="appendix")
    rows = []
    for ds in RUNS:
        r = runs(ds)
        g = r[r.stop_run.isin(["case1_1e-5", "case2_1e-5"]) & ~r.official]
        for (st, a), h in g.groupby(["stop_run", "algorithm"]):
            rows.append({"Dữ liệu": ds, "Tiêu chuẩn": STOPNAME[st], "Thuật toán": NAME[a], "Số lượt chưa tối ưu": len(h),
                         "Vòng TV": h.iterations.median(), r"$r_{VIP}$ TV": h.r_vi_raw.median(), r"$r_{VIP}$ max": h.r_vi_raw.max()})
    table("A07_dung_som", pd.DataFrame(rows), {"Số lượt chưa tối ưu": "int", "Vòng TV": "1", r"$r_{VIP}$ TV": "sci", r"$r_{VIP}$ max": "sci"},
          "Các trường hợp dừng sớm (đạt tiêu chuẩn dừng nhưng chưa đạt chuẩn tối ưu)", [S6 / "runs.csv", S7 / "runs.csv"], where="appendix")
    t = pd.read_csv(S7 / "tables" / "table4_performance_case3_1e-5.csv").set_index("algorithm")
    t8 = pd.read_csv(S7 / "tables" / "table5_performance_case3_1e-8.csv").set_index("algorithm")
    df = pd.DataFrame([{"Thuật toán": NAME[a], r"Wall TB $10^{-5}$ (s)": t.loc[a, "wall_mean"], r"CPU TB $10^{-5}$ (s)": t.loc[a, "cpu_mean"],
                        r"Wall TB $10^{-8}$ (s)": t8.loc[a, "wall_mean"]} for a in ALGS])
    table("A08_timing_FF100_tham_khao", df, {c: "3" for c in df.columns[1:]}, "Thời gian FF100 (chỉ tham khảo)",
          [S7 / "tables" / "table4_performance_case3_1e-5.csv", S7 / "tables" / "table5_performance_case3_1e-8.csv"],
          "W1-W3 và phần lớn W4 đo tuần tự; W5-W30 đo với 10 tiến trình song song, mỗi vòng chậm khoảng 2 lần và nhiễu lớn. "
          "Không dùng làm bằng chứng về tốc độ, không so sánh trực tiếp với FF48.", where="appendix")
    s = pd.read_csv(S9A / "table4_sentinel_reconciliation_ff100.csv")
    s = s[(s.filled_train > 0) | (s.filled_test > 0)]
    df = pd.DataFrame({"Cửa sổ": s.window_id, "Ô điền train": s.filled_train, "Ô điền test": s.filled_test,
                       "Tài sản thiếu (train)": s.assets_filled_train.fillna("--"), "Universe loại thiếu": s.n_universe,
                       "Ô test ghi 0 trong universe": s.test_filled_cells_in_universe})
    table("A09_sentinel_universe_FF100", df, {"Ô điền train": "int", "Ô điền test": "int", "Universe loại thiếu": "int",
                                              "Ô test ghi 0 trong universe": "int"},
          "Ô sentinel FF100 theo cửa sổ và universe khi loại tài sản thiếu (W8-W23 không có ô thiếu)",
          [S9A / "table4_sentinel_reconciliation_ff100.csv"], where="appendix")
    b = pd.read_csv(S8C / "tables" / "table2_block_sensitivity.csv")
    df = pd.DataFrame({"Dữ liệu": b.dataset, "So với": b.benchmark, "Khối": b.block, r"$\Delta$ m/$\sigma$": b["diff"],
                       "CI dưới": b.ci_low, "CI trên": b.ci_high, "p": b.p_value})
    table("A10_do_dai_khoi_bootstrap", df, {"Khối": "int", r"$\Delta$ m/$\sigma$": "3", "CI dưới": "3", "CI trên": "3", "p": "3"},
          "Độ nhạy kiểm định bootstrap theo độ dài khối", [S8C / "tables" / "table2_block_sensitivity.csv"], where="appendix")
    rows = []
    for ds in RUNS:
        p = pd.read_csv(RUNS[ds] / "tables" / "table6_paired_by_window.csv")
        p = p[p.stop_run == "case3_1e-5"]
        for r in p.itertuples():
            row = {"Dữ liệu": ds, "Cửa sổ": r.window_id, "Vòng gốc": r.iterations_original, "Vòng cải tiến": r.iterations_relaxed,
                   "Giảm vòng (%)": r.iter_reduction_pct}
            row["Giảm wall (%)"] = r.wall_reduction_pct if ds == "FF48" else np.nan
            rows.append(row)
    table("A11_ghep_cap_theo_cua_so", pd.DataFrame(rows), {"Vòng gốc": "int", "Vòng cải tiến": "int", "Giảm vòng (%)": "pct",
                                                           "Giảm wall (%)": "pct"},
          "Ghép cặp IRFBSM cải tiến - IRFBSM gốc theo cửa sổ (Case 3, 1e-5)",
          [S6 / "tables" / "table6_paired_by_window.csv", S7 / "tables" / "table6_paired_by_window.csv"],
          "Wall chỉ báo cho FF48 (đo tuần tự).", where="appendix")


# ================================================================== HÌNH
def figures():
    plt = plt_()
    s = pd.read_csv(S3 / "summary.csv")
    e = s[(s.phase == "evaluation") & (s.role == "main") & s.algorithm.isin(ALGS) & (s.dimension == 50)
          & (s.condition == 100) & (s.seed == 101)]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.8), sharey=True)
    for ax, (fam, title) in zip(axes, [("linear", "Tuyến tính SPD"), ("l1", r"Lasso chéo ($\ell_1$)")]):
        for a in ALGS:
            r = e[(e.family == fam) & (e.algorithm == a)].iloc[0]
            h = pd.read_csv(S3 / r.history_path.replace("\\", "/"))
            ax.plot(h.iteration, np.maximum(h.r_vi, 1e-300), color=COLOR[a], lw=1.1, label=NAME[a])
        ax.axhline(1e-5, color="gray", ls="--", lw=0.8)
        ax.set_yscale("log"); ax.set_xscale("log"); ax.set_xlabel("Vòng lặp $k$"); ax.set_title(f"{title}, $N=50$, $\\kappa=100$")
    axes[0].set_ylabel(r"Phần dư $r_{VIP}$")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.13), frameon=False)
    figure(fig, "H01_phan_du_vi_du_so", "Phần dư VIP theo số vòng lặp trên hai ví dụ số (N=50, kappa=100, seed 101, chọn trước)",
           [S3 / "summary.csv", S3 / "runs"], "Bài toán đại diện chọn trước từ GĐ3; đường ngang: tol = 1e-5.")

    for ds, name in [("FF48", "H02_so_vong_FF48"), ("FF100", "H03_so_vong_FF100")]:
        r = runs(ds)
        fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9), sharey=False)
        for ax, st in zip(axes, ["case3_1e-5", "case3_1e-8"]):
            data = [r[(r.stop_run == st) & (r.algorithm == a)].iterations.values for a in ALGS]
            bp = ax.boxplot(data, patch_artist=True, widths=0.6, medianprops=dict(color="black"))
            for patch, a in zip(bp["boxes"], ALGS):
                patch.set_facecolor(COLOR[a]); patch.set_alpha(0.6)
            ax.set_xticks(range(1, 7), [NAME[a] for a in ALGS], rotation=35, ha="right")
            ax.set_title(f"{ds}, Case 3, tol $=10^{{{st[-2:]}}}$")
        axes[0].set_ylabel("Số vòng lặp (30 cửa sổ)"); fig.subplots_adjust(wspace=0.28)
        figure(fig, name, f"Phân bố số vòng lặp của sáu thuật toán trên 30 cửa sổ {ds}", [RUNS[ds] / "runs.csv"])

    for ds, name in [("FF48", "H04_giam_vong_FF48"), ("FF100", "H05_giam_vong_FF100")]:
        p = pd.read_csv(RUNS[ds] / "tables" / "table6_paired_by_window.csv")
        fig, ax = plt.subplots(figsize=(6.5, 2.6))
        for st, mk, col in [("case3_1e-5", "o", "#2ca02c"), ("case3_1e-8", "s", "#98df8a")]:
            q = p[p.stop_run == st].copy()
            q["w"] = q.window_id.str[1:].astype(int)
            q = q.sort_values("w")
            ax.plot(q.w, q.iter_reduction_pct, marker=mk, ms=3.5, color=col, label=f"tol $=10^{{{st[-2:]}}}$ (TB {q.iter_reduction_pct.mean():.2f}%, TV {q.iter_reduction_pct.median():.2f}%)")
        ax.axhline(0, color="k", lw=0.8)
        ax.set_xlabel("Cửa sổ"); ax.set_ylabel("Giảm số vòng (%)"); ax.set_xticks(range(1, 31, 2))
        ax.set_title(f"{ds}: IRFBSM cải tiến so với IRFBSM gốc"); ax.legend()
        figure(fig, name, f"Phần trăm giảm số vòng lặp của IRFBSM cải tiến so với IRFBSM gốc qua 30 cửa sổ {ds}",
               [RUNS[ds] / "tables" / "table6_paired_by_window.csv"], "Đủ 30 cửa sổ, không lọc.")

    fig, axes = plt.subplots(2, 3, figsize=(6.5, 4.2), sharex=True, sharey=True)
    for i, ds in enumerate(["FF48", "FF100"]):
        h = pd.read_csv(RUNS[ds] / "history_representative.csv.gz")
        for j, w in enumerate(["W1", "W15", "W30"]):
            ax = axes[i, j]
            for a in ["RFBSM", "IRFBSM", "IRFBSM_relaxed_mu"]:
                g = h[(h.window_id == w) & (h.algorithm == a)].dropna(subset=["gamma_next"])
                ax.plot(g.k, g.gamma_next * g.L, color=COLOR[a], lw=1.1, label=NAME[a])
            ax.set_xscale("log"); ax.set_title(f"{ds} {w}")
            if j == 0:
                ax.set_ylabel(r"$\gamma_k L$")
            if i == 1:
                ax.set_xlabel("Vòng lặp $k$")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.06), frameon=False)
    figure(fig, "H06_lich_su_gamma", "Lịch sử cỡ bước gamma_k (nhân L) của các thuật toán bước thích nghi, cửa sổ đại diện W1, W15, W30",
           [S6 / "history_representative.csv.gz", S7 / "history_representative.csv.gz"], "W1, W15, W30 chọn trước từ GĐ6.")

    g = pd.read_csv(S8D / "tables" / "table3_c_p_summary.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9))
    for ax, ds in zip(axes, ["FF48", "FF100"]):
        M = g[g.dataset == ds].pivot(index="c", columns="p", values="iter_red_median")
        im = ax.imshow(M.values, cmap="RdBu", vmin=-25, vmax=25, aspect="auto")
        ax.set_xticks(range(M.shape[1]), [f"{v:g}" for v in M.columns]); ax.set_yticks(range(M.shape[0]), [f"{v:g}" for v in M.index])
        ax.grid(False)
        for a in range(M.shape[0]):
            for b in range(M.shape[1]):
                grp = g[(g.dataset == ds) & (g.c == M.index[a]) & (g.p == M.columns[b])].parameter_group.iloc[0]
                ax.text(b, a, f"{M.values[a, b]:.1f}" + ("*" if grp != "A" else ""), ha="center", va="center", fontsize=7)
        ax.set_xlabel("$p$"); ax.set_ylabel("$c$"); ax.set_title(ds)
    fig.colorbar(im, ax=axes, label="Trung vị giảm số vòng (%)", shrink=0.9)
    figure(fig, "H07_heatmap_c_p", "Heatmap độ nhạy c, p: trung vị phần trăm giảm số vòng so với IRFBSM gốc",
           [S8D / "tables" / "table3_c_p_summary.csv"], "* nhóm B exploratory. Thang màu đối xứng quanh 0.")

    R = pd.read_csv(S8B / "oos_returns.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9), sharey=True)
    for ax, ds in zip(axes, ["FF48", "FF100"]):
        for k in STRAT:
            r = R[(R.dataset == ds) & (R.strategy == k)]
            ax.plot(pd.PeriodIndex(r.month, freq="M").to_timestamp(), np.cumprod(1 + r.oos_return.values), color=COLOR[k],
                    lw=1.6 if k == "reference" else 1.0, label=SNAME[k])
        ax.set_yscale("log"); ax.set_title(ds)
    axes[0].set_ylabel("Wealth tích lũy (khởi đầu 1, log)"); axes[0].legend()
    figure(fig, "H08_wealth", "Wealth tích lũy ngoài mẫu 07/1976-06/2006 của mô hình nghiên cứu và bốn benchmark (chưa tính phí)",
           [S8B / "oos_returns.csv"])

    t = pd.read_csv(S8B / "tables" / "table1_financial_all.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9))
    for ax, ds in zip(axes, ["FF48", "FF100"]):
        for k in STRAT:
            r = t[(t.dataset == ds) & (t.strategy == k)].iloc[0]
            ax.scatter(r.annual_volatility, r.annual_return, color=COLOR[k], s=30, label=SNAME[k], zorder=3)
        ax.set_xlabel("Biến động năm"); ax.set_title(ds)
    axes[0].set_ylabel("Lợi suất năm"); axes[0].legend(fontsize=7)
    figure(fig, "H09_risk_return", "Biểu đồ lợi suất - rủi ro (năm hóa, 360 tháng ngoài mẫu)", [S8B / "tables" / "table1_financial_all.csv"],
           "Sáu thuật toán trùng điểm mô hình nghiên cứu nên không vẽ riêng.")

    T = pd.read_csv(S8C / "tables" / "table1_sharpe_tests.csv")
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    ylab = []
    for i, r in enumerate(T.itertuples()):
        ax.errorbar(r.diff, i, xerr=[[r.diff - r.ci_low], [r.ci_high - r.diff]], fmt="o", color=COLOR[r.benchmark], capsize=3)
        ylab.append(f"{r.dataset}: NC − {r.benchmark} (p={r.p_value:.2f})")
    ax.axvline(0, color="k", lw=0.8); ax.set_yticks(range(len(T)), ylab); ax.invert_yaxis()
    ax.set_xlabel(r"$\Delta$ m/$\sigma$ năm hóa và CI 95% (bootstrap khối 12 tháng)")
    figure(fig, "H10_CI_chenh_lech_m_sigma", "Chênh lệch m/sigma giữa mô hình nghiên cứu (NC) và bốn benchmark, khoảng tin cậy 95%",
           [S8C / "tables" / "table1_sharpe_tests.csv"], "p chưa hiệu chỉnh; sau Holm đều bằng 1.")

    C = pd.read_csv(S8E / "tables" / "table1_costs.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.8))
    for ax, ds in zip(axes, ["FF48", "FF100"]):
        for k in STRAT:
            g2 = C[(C.dataset == ds) & (C.policy == "fill_zero") & (C.strategy == k)]
            ax.plot(g2.cost_bps, g2.msr_net, marker="o", ms=3, color=COLOR[k], lw=1.6 if k == "reference" else 1.0, label=SNAME[k])
        ax.set_xlabel("Chi phí giao dịch (bps)"); ax.set_title(ds); ax.set_xticks([0, 10, 25, 50])
    axes[0].set_ylabel(r"m/$\sigma$ sau phí"); axes[1].legend(fontsize=7)
    figure(fig, "H11_chi_phi_giao_dich", "Ảnh hưởng của chi phí giao dịch giả định lên m/sigma", [S8E / "tables" / "table1_costs.csv"],
           "Quy ước xấp xỉ r_net = (1 - c tau)(1 + x.r) - 1.")

    C2 = C[(C.dataset == "FF100") & (C.cost_bps == 0)]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.7))
    x = np.arange(len(STRAT))
    for ax, col, lab in [(axes[0], "msr_net", r"m/$\sigma$"), (axes[1], "net_wealth", "Wealth cuối kỳ")]:
        for j, (pol, polname, hatch) in enumerate([("fill_zero", "Điền 0", ""), ("drop_missing_train", "Loại thiếu (train)", "//")]):
            v = [C2[(C2.policy == pol) & (C2.strategy == k)][col].iloc[0] for k in STRAT]
            ax.bar(x + (j - 0.5) * 0.38, v, 0.38, color=[COLOR[k] for k in STRAT], hatch=hatch, edgecolor="k", lw=0.4,
                   label=polname)
        ax.set_xticks(x, [SNAME[k] for k in STRAT], rotation=30, ha="right"); ax.set_ylabel(lab)
    from matplotlib.patches import Patch
    fig.legend(handles=[Patch(facecolor="white", edgecolor="k", label="Điền 0"),
                        Patch(facecolor="white", edgecolor="k", hatch="//", label="Loại tài sản thiếu trong train")],
               loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.08), frameon=False)
    figure(fig, "H12_chinh_sach_du_lieu_thieu", "FF100: ảnh hưởng của chính sách dữ liệu thiếu (0 bps)", [S8E / "tables" / "table1_costs.csv"],
           "Cột trơn: điền 0; cột gạch: loại tài sản có ô thiếu trong train.")

    # phụ lục
    fig, axes = plt.subplots(2, 3, figsize=(6.5, 4.2), sharey=True)
    for i, ds in enumerate(["FF48", "FF100"]):
        h = pd.read_csv(RUNS[ds] / "history_representative.csv.gz")
        for j, w in enumerate(["W1", "W15", "W30"]):
            ax = axes[i, j]
            for a in ALGS:
                g2 = h[(h.window_id == w) & (h.algorithm == a)]
                ax.plot(g2.k, np.maximum(g2.r_vi, 1e-300), color=COLOR[a], lw=0.9, label=NAME[a])
            ax.axhline(1e-8, color="gray", ls="--", lw=0.7); ax.set_yscale("log"); ax.set_xscale("log"); ax.set_title(f"{ds} {w}")
            if i == 1:
                ax.set_xlabel("Vòng lặp $k$")
        axes[i, 0].set_ylabel(r"$r_{VIP}$")
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.06), frameon=False)
    figure(fig, "PH01_phan_du_danh_muc", "Phần dư VIP theo số vòng lặp trên ba cửa sổ đại diện (Case 3, tol 1e-8)",
           [S6 / "history_representative.csv.gz", S7 / "history_representative.csv.gz"], where="appendix")
    b = pd.read_csv(S8C / "tables" / "table2_block_sensitivity.csv")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.8), sharey=True)
    for ax, ds in zip(axes, ["FF48", "FF100"]):
        for k in ["EW", "GMV", "IVP", "S-GMV"]:
            q = b[(b.dataset == ds) & (b.benchmark == k)]
            ax.plot(q.block, q.p_value, marker="o", ms=3, color=COLOR[k], label=f"NC − {k}")
        ax.axhline(0.05, color="r", ls="--", lw=0.8); ax.set_xscale("log"); ax.set_xticks([1, 3, 6, 12, 24], ["1", "3", "6", "12", "24"])
        ax.set_xlabel("Độ dài khối (tháng)"); ax.set_title(ds)
    axes[0].set_ylabel("p-value bootstrap (chưa hiệu chỉnh)"); axes[1].legend(fontsize=7)
    figure(fig, "PH02_do_dai_khoi", "Độ nhạy p-value theo độ dài khối bootstrap", [S8C / "tables" / "table2_block_sensitivity.csv"],
           "Đường đỏ: mức 5%.", where="appendix")
    P = pd.read_csv(S8E / "net_returns.csv.gz")
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9), sharey=True)
    for ax, ds in zip(axes, ["FF48", "FF100"]):
        for k in STRAT:
            for c, ls in [(0, ":"), (50, "-")]:
                q = P[(P.dataset == ds) & (P.policy == "fill_zero") & (P.strategy == k) & (P.cost_bps == c)]
                ax.plot(pd.PeriodIndex(q.month, freq="M").to_timestamp(), np.cumprod(1 + q.net_return.values), ls=ls,
                        color=COLOR[k], lw=1.0, label=f"{SNAME[k]}" if c == 50 else None)
        ax.set_yscale("log"); ax.set_title(f"{ds} (chấm: 0 bps, liền: 50 bps)")
    axes[0].set_ylabel("Wealth ròng (log)"); axes[0].legend(fontsize=6.5)
    figure(fig, "PH03_wealth_rong", "Wealth ròng theo thời gian ở 0 và 50 bps", [S8E / "net_returns.csv.gz"], where="appendix")


# ================================================================== tóm tắt
def summaries():
    p = pd.read_csv(S8C / "tables" / "table3_irfbsm_relaxed_vs_original.csv").set_index(["dataset", "stop_run"])
    t8 = pd.read_csv(S8C / "tables" / "table1_sharpe_tests.csv")
    fin = pd.read_csv(S8B / "tables" / "table1_financial_all.csv").set_index(["dataset", "strategy"])
    c = pd.read_csv(S8E / "tables" / "table1_costs.csv").set_index(["dataset", "policy", "strategy", "cost_bps"])
    f = lambda ds, st: p.loc[(ds, st)]
    lines = ["# Kết quả chính (sinh tự động từ CSV; mỗi dòng có nguồn)", "",
             "## Hiệu năng thuật toán", ""]
    for ds in ["FF48", "FF100"]:
        for st in ["case3_1e-5", "case3_1e-8"]:
            r = f(ds, st)
            lines.append(f"- {ds}, {st}: IRFBSM cải tiến giảm số vòng so với IRFBSM gốc trung bình {r.iter_red_mean:.2f}%, "
                         f"trung vị {r.iter_red_median:.2f}% (min {r.iter_red_min:.2f}%, max {r.iter_red_max:.2f}%), thắng/hòa/thua "
                         f"{r.win}/{r.tie}/{r.loss}. Nguồn: T05, `results/stage08c_tests_20261211/tables/table3_irfbsm_relaxed_vs_original.csv`.")
    lines += ["- IRFBSM và IRFBSM cải tiến: 2 B + 1 prox chính mỗi vòng; khoảng 3 B + 2 prox kể cả kiểm tra dừng Case 3. Nguồn: A04.",
              "- FBM có ít vòng lặp nhất trong sáu thuật toán trên cả FF48 và FF100; IRFBSM cải tiến không phải thuật toán nhanh nhất. Nguồn: T03, T04.",
              "- Case 3 đạt chuẩn tối ưu 180/180 ở mỗi tol trên mỗi bộ dữ liệu; Case 2 dừng tại x0 (0 vòng), Case 1 chỉ FBM đạt chuẩn tối ưu. Nguồn: T06.",
              "- FF48 wall time (đo tuần tự): giảm trung bình 6.19%, trung vị 5.54% (tol 1e-5). FF100 timing chỉ tham khảo (đo song song). Nguồn: A08, A11.",
              "- Độ nhạy c, p: c lớn hơn hoặc p nhỏ hơn cho giảm vòng nhiều hơn; p >= 2 có cửa sổ tăng vòng; mức giảm lớn nhất thuộc nhóm B. Nguồn: T08, A06.",
              "", "## Hiệu quả tài chính (m/sigma không trừ lãi suất phi rủi ro)", ""]
    for ds in ["FF48", "FF100"]:
        lines.append(f"- {ds}: " + "; ".join(f"{SNAME[k]} {fin.loc[(ds, k), 'sharpe_m_over_sigma']:.3f}" for k in STRAT)
                     + f". Wealth mô hình nghiên cứu {fin.loc[(ds, 'reference'), 'final_wealth']:.2f} (thấp nhất trong 5 chiến lược). Nguồn: T09/T10.")
    lines += [f"- Không có chênh lệch m/sigma nào có ý nghĩa 5% (p bootstrap {t8.p_value.min():.2f}–{t8.p_value.max():.2f}, Holm = 1). Nguồn: T11.",
              f"- Sau phí 50 bps: mô hình nghiên cứu m/sigma {c.loc[('FF48', 'fill_zero', 'reference', 50), 'msr_net']:.3f} (FF48), "
              f"{c.loc[('FF100', 'fill_zero', 'reference', 50), 'msr_net']:.3f} (FF100); luôn xếp thứ 3. GMV và S-GMV đổi chỗ trên FF100 ở 50 bps. Nguồn: T12.",
              f"- FF100 loại tài sản thiếu: m/sigma mô hình nghiên cứu {c.loc[('FF100', 'fill_zero', 'reference', 0), 'msr_net']:.3f} → "
              f"{c.loc[('FF100', 'drop_missing_train', 'reference', 0), 'msr_net']:.3f}; GMV {c.loc[('FF100', 'fill_zero', 'GMV', 0), 'msr_net']:.3f} → "
              f"{c.loc[('FF100', 'drop_missing_train', 'GMV', 0), 'msr_net']:.3f}. Nguồn: T13.",
              "", "## Giới hạn diễn giải", "",
              "- Chưa có chứng minh hội tụ cho IRFBSM cải tiến; đạt chuẩn chỉ là bằng chứng thực nghiệm.",
              "- ||x||_1 = 1 trên tập khả thi, nên chuẩn l1 không tạo tính thưa trong mô hình hiện tại.",
              "- Công thức chi phí giao dịch là quy ước xấp xỉ; mức phí là giả định.",
              "- Các tài liệu Ledoit–Wolf, Jobson–Korkie, Memmel, DeMiguel và bootstrap khối chưa có trong project."]
    (OUT / "summaries" / "key_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    place = {"T01": "Thiết kế thực nghiệm", "T02": "Ví dụ số", "T03": "Hiệu năng tính toán", "T04": "Hiệu năng tính toán",
             "T05": "Hiệu năng tính toán", "T06": "Thiết kế/hiệu năng", "T07": "Hiệu năng tính toán", "T08": "Ảnh hưởng tham số nới lỏng",
             "T09": "Hiệu quả tài chính", "T10": "Hiệu quả tài chính", "T11": "Kiểm định thống kê", "T12": "Độ nhạy chi phí",
             "T13": "Độ nhạy dữ liệu thiếu", "H01": "Ví dụ số", "H02": "Hiệu năng tính toán", "H03": "Hiệu năng tính toán",
             "H04": "Hiệu năng tính toán", "H05": "Hiệu năng tính toán", "H06": "Hiệu năng tính toán", "H07": "Ảnh hưởng tham số nới lỏng",
             "H08": "Hiệu quả tài chính", "H09": "Hiệu quả tài chính", "H10": "Kiểm định thống kê", "H11": "Độ nhạy chi phí",
             "H12": "Độ nhạy dữ liệu thiếu"}
    idx = ["# Danh mục bảng và hình", "", "| Mã | Loại | Nội dung | File | Nguồn | Vị trí đề xuất | Lưu ý diễn giải |", "|---|---|---|---|---|---|---|"]
    for m in MANIFEST:
        code = m["name"].split("_")[0]
        idx.append(f"| {code} | {'Bảng' if m['kind'] == 'table' else 'Hình'} ({'chính' if m['where'] == 'main' else 'phụ lục'}) | {m['caption']} | "
                   f"`{m['files'][0]}` | {', '.join('`' + s + '`' for s in m['sources'])} | {place.get(code, 'Phụ lục')} | {m['notes'] or ''} |")
    (OUT / "summaries" / "table_figure_index.md").write_text("\n".join(idx) + "\n", encoding="utf-8")


def sha(p):
    p = Path(p)
    if p.is_dir():
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    for sub in ["tables/main", "tables/appendix", "figures/main", "figures/appendix", "summaries"]:
        (OUT / sub).mkdir(parents=True, exist_ok=True)
    t01_parameters(); t02_synthetic(); t03_t04_perf(); t05_paired(); t06_stopping(); t07_tol(); t08_cp()
    fin_table("FF48", "T09_tai_chinh_FF48"); fin_table("FF100", "T10_tai_chinh_FF100")
    t11_tests(); t12_costs(); t13_missing(); appendix_tables(); figures(); summaries()
    for m in MANIFEST:
        m["source_sha256"] = {s: sha(ROOT / s) for s in m["sources"]}
    (OUT / "manifest.json").write_text(json.dumps(dict(stage="9B", generator="experiments/stage9b_assets.py",
                                                       generator_sha256=sha(__file__), assets=MANIFEST),
                                                  indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"{sum(m['kind'] == 'table' and m['where'] == 'main' for m in MANIFEST)} bảng chính, "
          f"{sum(m['kind'] == 'figure' and m['where'] == 'main' for m in MANIFEST)} hình chính, "
          f"{sum(m['where'] == 'appendix' for m in MANIFEST)} phụ lục")


if __name__ == "__main__":
    main()
