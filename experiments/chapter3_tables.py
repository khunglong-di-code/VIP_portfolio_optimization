"""Sinh bảng Chương 3 và phụ lục từ kết quả đã lưu."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from stage9b_assets import ALGS, NAME, render_tex  # noqa: E402

# Đánh số trong đồ án: Trường hợp 1 = Case 1 (r_x), Trường hợp 2 = Case 3 (r_VIP). Case 2 (chỉ khả thi) giữ trong kết quả
# gốc nhưng không trình bày trong Chương 3.
STOPNAME = {"case1_1e-5": "Trường hợp 1", "case3_1e-5": "Trường hợp 2"}
MAIN = ROOT / "report_assets" / "tables" / "main"
STRATEGIES = {"Our Alg.": "Our Alg.", "Brodie's Alg.": "Brodie's Alg.", "Naive": "Naive (1/N)"}
RES = ROOT / "results"
B2 = RES / "stage10_b2_final_20261211"
OUT = ROOT / "report_assets" / "tables" / "chapter3"
RUNS = {"FF48": RES / "stage06_ff48_20261211", "FF100": RES / "stage07_ff100_20261211"}
SOURCES = {}


def save(name, df, specs, caption, sources, notes=None):
    df.to_csv(OUT / f"{name}.csv", index=False)
    (OUT / f"{name}.tex").write_text(render_tex(df, specs, caption, f"tab:{name}", notes), encoding="utf-8")
    (OUT / f"{name}.specs.json").write_text(json.dumps(specs, ensure_ascii=False))
    SOURCES[name] = [str(Path(s).relative_to(ROOT)) for s in sources]


def per_case(ds):
    r = pd.read_csv(RUNS[ds] / "runs.csv")
    rows = []
    for st in ["case1_1e-5", "case3_1e-5"]:
        for a in ALGS:
            g = r[(r.stop_run == st) & (r.algorithm == a)]
            row = {"Tiêu chuẩn": STOPNAME[st], "Thuật toán": NAME[a], "Đạt chuẩn tối ưu": f"{int(g.official.sum())}/{len(g)}",
                   "Vòng TB": g.iterations.mean(), r"$n_B$ tổng TB": g.n_B_total.mean()}
            if ds == "FF48":
                row["CPU TB (s)"] = g.cpu_seconds_median.mean()
            row[r"$r_{VIP}$ max"] = g.r_vi_raw.max()
            rows.append(row)
    note = ("Trung bình trên 30 cửa sổ, ngưỡng $10^{-5}$. Trường hợp 1: $r_x<10^{-5}$; Trường hợp 2: $r_{\\mathrm{VIP}}<10^{-5}$. "
            "Đạt chuẩn tối ưu: $r_{\\mathrm{VIP}}<10^{-5}$ (đã gồm $r_{\\mathrm{feas}}$) tại nghiệm trả về. "
            "$n_B$ tổng gồm cả lời gọi dùng để kiểm tra dừng.")
    note += (" CPU: trung vị 3 lần đo, chạy tuần tự, một luồng tính toán." if ds == "FF48"
             else " Không báo thời gian trên FF100 (đo song song, chỉ mang tính tham khảo).")
    save(f"C0{1 if ds == 'FF48' else 2}_hieu_nang_theo_tieu_chuan_dung_{ds}", pd.DataFrame(rows),
         {"Vòng TB": "1", r"$n_B$ tổng TB": "1", "CPU TB (s)": "3", r"$r_{VIP}$ max": "sci"},
         (f"Số vòng lặp, chi phí toán tử, thời gian CPU và phần dư theo hai tiêu chuẩn dừng trên {ds}" if ds == "FF48"
          else f"Số vòng lặp, chi phí toán tử và phần dư theo hai tiêu chuẩn dừng trên {ds}"),
         [RUNS[ds] / "runs.csv"], note)


def b2_csv(name, ds):
    table = pd.read_csv(B2 / name)
    return table[table.dataset == ds].copy()


def periods(ds, idx):
    src = "oos_monthly.csv"
    r = b2_csv(src, ds)
    r = r[r.cost_bps == 0]
    bounds = [(f"{y}-07", f"{y + 5}-06") for y in range(1976, 2006, 5)] + [("1976-07", "2006-06")]
    rows = []
    for start, end in bounds:
        row = {"Giai đoạn": f"{start[5:]}/{start[2:4]}--{end[5:]}/{end[2:4]}"}
        for method, label in zip(STRATEGIES, ("Our", "Brodie", "Naive")):
            series = r.loc[(r.strategy == method) & r.month.between(start, end), "gross_return"]
            assert len(series) == (360 if (start, end) == bounds[-1] else 60)
            m, vol = 1200 * series.mean(), 100 * np.sqrt(12) * series.std(ddof=1)
            row.update({rf"{label} $m$": m, rf"{label} $\sigma$": vol, rf"{label} $m/\sigma$": m / vol})
        rows.append(row)
    save(f"C{idx:02d}_tai_chinh_theo_giai_doan_{ds}", pd.DataFrame(rows),
         {k: "3" if k.endswith(r"$m/\sigma$") else "2" for k in rows[0] if k != "Giai đoạn"},
         rf"Hiệu quả ngoài mẫu theo giai đoạn 5 năm trên {ds}: $m$ (\%), $\sigma$ (\%) và $m/\sigma$",
         [B2 / src], "Các chỉ tiêu tính từ lợi suất tháng trước phí giao dịch.")


def main_csv(name):
    return pd.read_csv(MAIN / f"{name}.csv")


def parameters():
    t = main_csv("T01_tham_so_thuat_toan").drop(columns=["Ví dụ số tổng hợp"])
    t = t.rename(columns={"Danh mục (FF48, FF100)": "Tham số (FF48, FF100)"})
    save("C00_tham_so_thuat_toan", t, {}, "Tham số của sáu thuật toán trong thực nghiệm trên FF48 và FF100",
         [MAIN / "T01_tham_so_thuat_toan.csv"],
         "$L$ là hằng số Lipschitz của $B$. Mọi thuật toán khởi tạo tại $x_0=x_{-1}=\\frac1N\\mathbf 1$; tối đa $10^5$ vòng lặp. "
         "$c$, $p$ được chọn qua khảo sát sơ bộ trên các bài toán thử nghiệm riêng biệt, trước khi đánh giá trên dữ liệu tài chính. "
         "Nhóm A: điều kiện tham số của Cholamjiak, Hiếu, Cho (2021) vẫn thỏa khi thay $\\mu$ bằng cận trên $\\mu+c/2^p$; "
         "đây không phải chứng minh hội tụ cho biến thể.")


def paired(ds, idx):
    t = main_csv("T05_ghep_cap_IRFBSM")
    t = t[t["Dữ liệu"] == ds].drop(columns=["Dữ liệu"]).rename(columns={"tol": "Ngưỡng $\\varepsilon$", "Cặp": "Số cửa sổ"})
    note = ("Phần trăm giảm $=100(k_{\\text{gốc}}-k_{\\text{cải tiến}})/k_{\\text{gốc}}$ theo từng cửa sổ, Trường hợp 2; chỉ tính các cặp mà cả hai thuật toán "
            "đạt chuẩn tối ưu. TB: trung bình, TV: trung vị, ĐLC: độ lệch chuẩn; T/H/T: số cửa sổ thắng/hòa/thua theo số vòng lặp. "
            "Các cửa sổ có dữ liệu ước lượng chồng lấn nên không phải các quan sát độc lập.")
    if ds == "FF48":
        note += " Thời gian đo tuần tự tại $10^{-5}$: giảm trung bình 6.19\\%, trung vị 5.54\\%."
    save(f"C{idx:02d}_ghep_cap_IRFBSM_{ds}", t, {"Số cửa sổ": "int", "TB (%)": "pct", "TV (%)": "pct", "ĐLC (%)": "pct",
                                               "Min (%)": "pct", "Max (%)": "pct", r"$n_B$ tổng TV gốc": "1",
                                               r"$n_B$ tổng TV cải tiến": "1"},
         f"Phần trăm giảm số vòng lặp của IRFBSM cải tiến so với IRFBSM gốc trên {ds}", [MAIN / "T05_ghep_cap_IRFBSM.csv"], note)


def financial(ds, idx):
    src = "summary.csv"
    t = b2_csv(src, ds).set_index("strategy").loc[list(STRATEGIES)].reset_index()
    assert t.status.eq("ok").all() and t.n_months.eq(360).all()
    df = pd.DataFrame({
        "Phương pháp": t.strategy.map(STRATEGIES),
        r"$m$ (\%)": 100 * t.annual_return,
        r"$\sigma$ (\%)": 100 * t.annual_volatility,
        r"$m/\sigma$": t.sharpe_m_over_sigma,
        "Số tài sản TB": t.mean_n_active,
        "Herfindahl TB": t.mean_herfindahl,
        "Wealth": t.final_wealth,
    })
    save(f"C{idx:02d}_tai_chinh_{ds}", df,
         {r"$m$ (\%)": "3", r"$\sigma$ (\%)": "3", r"$m/\sigma$": "6",
          "Wealth": "2", "Số tài sản TB": "2", "Herfindahl TB": "3"},
         f"Hiệu quả ngoài mẫu trên {ds} (07/1976--06/2006, trước phí giao dịch)", [B2 / src],
         r"$m=12\bar r$, $\sigma=\sqrt{12}\,s_r$ và tỷ số $m/\sigma$ dùng lợi suất thô. "
         r"Số tài sản tính với $|x_i|>10^{-5}$.")


def tests(ds, idx):
    src = "tests.csv"
    t = b2_csv(src, ds).set_index("benchmark").loc[["Brodie's Alg.", "Naive"]].reset_index()
    df = pd.DataFrame({
        "Our Alg. so với": t.benchmark.map(STRATEGIES),
        r"$\hat\Delta_{\mathrm{LW}}$": t.lw_delta_annual,
        "$p$ JK--Memmel": t.jk_p_value,
        "$p$ LW": t.lw_p_value,
        "Khối LW": t.lw_block,
        "CI 95% LW": [f"[{lo:.6f}, {hi:.6f}]" for lo, hi in zip(t.lw_ci_low_annual, t.lw_ci_high_annual)],
        "$p$ Holm JK/LW": [f"{jk:.3f}/{lw:.3f}" for jk, lw in zip(t.jk_p_holm, t.lw_p_holm)],
    })
    save(f"C{idx:02d}_kiem_dinh_{ds}", df,
         {r"$\hat\Delta_{\mathrm{LW}}$": "6", "$p$ JK--Memmel": "4", "$p$ LW": "4", "Khối LW": "int"},
         rf"Kiểm định hai phía chênh lệch $m/\sigma$ trên {ds}", [B2 / src],
         r"$\hat\Delta_{\mathrm{LW}}$ và CI được năm hóa. Cỡ khối tính bằng tháng. "
         r"Hiệu chỉnh Holm trên bốn cặp của hai bộ dữ liệu, áp dụng riêng cho từng phương pháp.")


def costs(ds, idx):
    src = "cost_summary.csv"
    t = b2_csv(src, ds)
    summary = b2_csv("summary.csv", ds).set_index("strategy")
    rows = []
    for method, label in STRATEGIES.items():
        s = summary.loc[method]
        for scenario in t[t.strategy == method].itertuples():
            rows.append({
                "Phương pháp": label, "Phí (bps)": scenario.cost_bps,
                "Mục tiêu/năm": s.target_turnover_total / 30,
                "Giao dịch/năm": s.trading_turnover_total / 30,
                r"$m/\sigma$": scenario.sharpe_m_over_sigma, "Wealth": scenario.final_wealth,
            })
    save(f"C{idx:02d}_chi_phi_giao_dich_{ds}", pd.DataFrame(rows),
         {"Phí (bps)": "int", "Mục tiêu/năm": "3", "Giao dịch/năm": "3", r"$m/\sigma$": "4", "Wealth": "2"},
         f"Vòng quay và hiệu quả theo mức phí giao dịch giả định trên {ds}", [B2 / src, B2 / "summary.csv"],
         "Hai cột vòng quay dùng chuẩn L1 đầy đủ, lấy tổng chia 30 năm. Vòng quay giao dịch tính cả trôi giá. "
         "Tháng đầu không tính phí. 1 bps bằng 0.01 phần trăm.")


def brodie_checks():
    t = pd.read_csv(B2 / "window_checks.csv")
    rows = []
    for ds, g in t.groupby("dataset", sort=False):
        rows.append({"Dữ liệu": ds, "Đạt chuẩn": f"{g.status.eq('ok').sum()}/{len(g)}",
                     "Điểm gãy": f"{g.breakpoints.min()}--{g.breakpoints.max()}",
                     "KKT max": g[["stationarity", "dual_feas", "primal"]].max().max(),
                     r"$|f-f^*|$ max": g.objective_gap.abs().max(),
                     r"$\|x-x^*\|_1$ max": g.distance_l1.max()})
    save("A12_brodie_kiem_chung", pd.DataFrame(rows),
         {"KKT max": "sci", r"$|f-f^*|$ max": "sci", r"$\|x-x^*\|_1$ max": "sci"},
         "Kiểm chứng nghiệm Brodie theo cửa sổ", [B2 / "window_checks.csv"],
         "Sai số KKT tuyệt đối tính trên nghiệm Brodie và đối chiếu với nghiệm tham chiếu đã lưu.")


def appendix_captions():
    for name in ("A01_vong_theo_cua_so_FF48", "A02_vong_theo_cua_so_FF100", "A04_loi_goi_toan_tu"):
        src = MAIN.parent / "appendix" / f"{name}.tex"
        content = src.read_text(encoding="utf-8").replace("Case 3 tol 1e-5", r"Trường hợp 2, $10^{-5}$")
        (OUT / src.name).write_text(content.replace("Case 3", "Trường hợp 2"), encoding="utf-8")
        SOURCES[name] = [str(src.relative_to(ROOT))]


def sensitivity():
    t = main_csv("T08_do_nhay_c_p")
    save("C14_do_nhay_c_p", t, {}, "Trung vị phần trăm giảm số vòng lặp của IRFBSM cải tiến so với IRFBSM gốc theo $(c,p)$",
         [MAIN / "T08_do_nhay_c_p.csv"],
         "Năm cửa sổ xác định trước (W1, W8, W15, W22, W30), Trường hợp 2, ngưỡng $10^{-5}$; mọi lượt chạy đều đạt chuẩn tối ưu. "
         "Dấu $^*$: nhóm B (cận trên $\\mu+c/2^p\\ge1$ hoặc vi phạm điều kiện tham số), chỉ mang tính khảo sát. "
         "Cấu hình chính $c=0.5$, $p=1.1$ không được chọn lại từ bảng này.")
    t = main_csv("T07_so_sanh_tol")
    save("C15_so_sanh_nguong_sai_so", t, {r"Vòng TB $10^{-5}$": "1", r"Vòng TB $10^{-8}$": "1", r"$\max\|x_{5}-x_{8}\|_2$": "sci",
                                        r"Gap max $10^{-5}$": "sci", r"Gap max $10^{-8}$": "sci", r"$\Delta$ m/$\sigma$": "sci"},
         "So sánh hai ngưỡng sai số $10^{-5}$ và $10^{-8}$ (Trường hợp 2)", [MAIN / "T07_so_sanh_tol.csv"],
         "$x_5$, $x_8$: nghiệm tại hai ngưỡng trên cùng cửa sổ. Gap: $f(x)-f^*$ so với nghiệm tham chiếu độc lập. "
         "$\\Delta\\, m/\\sigma=(m/\\sigma)_{10^{-5}}-(m/\\sigma)_{10^{-8}}$ trên 360 tháng ngoài mẫu.")
    t = main_csv("T13_do_nhay_du_lieu_thieu_FF100")
    t = t.loc[t["Chiến lược"] == "Mô hình nghiên cứu"].drop(columns=["Chiến lược"])
    t = t.rename(columns={"Active TB loại thiếu": "Số tài sản TB loại thiếu"})
    save("C16_do_nhay_du_lieu_thieu_FF100", t, {"m/$\\sigma$ điền 0": "3", "m/$\\sigma$ loại thiếu": "3", "Wealth điền 0": "2",
                                               "Wealth loại thiếu": "2", "m/$\\sigma$ loại thiếu, 50 bps": "3",
                                               "Số tài sản TB loại thiếu": "2"},
         "Ảnh hưởng của cách xử lý dữ liệu thiếu đến kết quả trên FF100 (0 bps, trừ cột ghi chú)",
         [MAIN / "T13_do_nhay_du_lieu_thieu_FF100.csv"],
         "Loại thiếu: tại mỗi cửa sổ bỏ các tài sản có ô thiếu trong 60 tháng ước lượng (còn 96--100 tài sản); ô thiếu trong 12 tháng "
         "kiểm thử của tài sản còn giữ (W24, W25: 48 ô) vẫn ghi $0$. Hai cách xử lý tương ứng hai bài toán khác nhau.")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    per_case("FF48"); per_case("FF100"); periods("FF48", 3); periods("FF100", 4)
    parameters()
    paired("FF48", 6); paired("FF100", 7); financial("FF48", 8); financial("FF100", 9)
    tests("FF48", 10); tests("FF100", 11); costs("FF48", 12); costs("FF100", 13); sensitivity(); brodie_checks()
    appendix_captions()
    (OUT / "sources.json").write_text(json.dumps(SOURCES, indent=2, ensure_ascii=False))
    print(sorted(SOURCES))


if __name__ == "__main__":
    main()
