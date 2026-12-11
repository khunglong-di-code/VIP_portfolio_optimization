"""GĐ3: bảng T06–T09, T14–T19, hình H05–H06 và CSV kinh tế/độ nhạy (chỉ đọc kết quả).

    .venv/bin/python -B -m new.src.report_gd3 --run-id gd3_20261212

Nguồn: new/results/<FF48|FF100>/gd2_20261212 (checkpoint: trọng số, R_test), statistics/<run_id>,
sensitivity/<run_id>. Không chạy solver.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from new.src import economics as ec
from new.src import metrics as mt
from new.src.portfolio import LABELS, SOLVER_IDS
from new.src.report_gd2 import FIG, PERIODS, STYLE, period_label, setup_mpl, write_table
from new.src.run_sensitivity import param_condition

ROOT = Path(__file__).resolve().parents[2]
NEW = ROOT / "new"
STOP_LABEL = {"successive": "Sai số giữa hai xấp xỉ liên tiếp", "vip": "Phần dư VIP"}
CODES = {"FF48": dict(tests="T06", to="T07", u="T08", gain="T09"),
         "FF100": dict(tests="T14", to="T15", u="T16", gain="T17")}
ECON_METHODS = [("IRFBSM_relaxed_mu", "vip"), ("Brodie", "lars_exact"), ("Naive", "none")]


def method_name(m, s):
    lab = LABELS[m]
    return f"{lab} ({STOP_LABEL[s]})" if m in SOLVER_IDS else lab


def load_windows(ds, src):
    cks = sorted((NEW / "results" / ds / src / "checkpoints").glob("W*.json"), key=lambda p: int(p.stem[1:]))
    return [json.loads(p.read_text(encoding="utf-8")) for p in cks]


def economics_for(ds, src, gd3):
    """Turnover theo năm, kinh tế theo giai đoạn cho mọi (phương pháp, tiêu chuẩn)."""
    eco = gd3["economics"]
    exp = json.loads((NEW / "configs" / "experiment.json").read_text(encoding="utf-8"))
    gamma = float(exp["economics"]["gamma_risk"])
    W = load_windows(ds, src)
    assets_all = W[0]["assets_all"]
    keys = [k for k in W[0]["weights"] if k != "Reference|ref"]
    to_rows, per_rows = [], []
    for key in keys:
        m, s = key.split("|")
        targets, drifted, rets, dates, wins = {}, {}, [], [], []
        for d in W:
            wid = d["window"]["window_id"]
            x = pd.Series(0.0, index=assets_all)
            x[d["assets"]] = d["weights"][key]["used"]
            R_test = np.array(d["R_test"])
            targets[wid] = x
            xd = pd.Series(0.0, index=assets_all)
            xd[d["assets"]] = ec.drifted_end_weights(R_test, np.array(d["weights"][key]["used"]))
            drifted[wid] = xd
            rets += list(mt.buy_and_hold_returns(R_test, np.array(d["weights"][key]["used"])))
            dates += d["test_months"]
            wins += [wid] * len(d["test_months"])
        T = ec.turnover_series(pd.DataFrame(targets).T, pd.DataFrame(drifted).T)
        T.insert(0, "stop_id", s); T.insert(0, "method_id", m); T.insert(0, "dataset", ds)
        to_rows.append(T)
        to_by_window = T.set_index("window_id").to_trading
        E = ec.period_economics(rets, dates, wins, to_by_window, PERIODS, eco["fee"], gamma)
        E.insert(0, "stop_id", s); E.insert(0, "method_id", m); E.insert(0, "dataset", ds)
        per_rows.append(E)
    return pd.concat(to_rows, ignore_index=True), pd.concat(per_rows, ignore_index=True)


def tests_table(ds, tests):
    rows = []
    for s in ("successive", "vip"):
        for b in ("Brodie", "Naive"):
            r = tests[(tests.dataset == ds) & (tests.stop_id == s) & (tests.method_b == b)].iloc[0]
            p = r.p_lw
            rows.append({"Tiêu chuẩn dừng": STOP_LABEL[s], "So sánh": f"IRMFBFM nới lỏng vs {LABELS[b]}",
                         "m/σ đề xuất": f"{r.sharpe_a:.3f}", "m/σ đối chứng": f"{r.sharpe_b:.3f}",
                         "Chênh lệch": f"{r.delta:+.4f}", "p JK–Memmel": "BLOCKED",
                         "p LW": "—" if pd.isna(p) else f"{p:.3f}",
                         "Khối b": "—" if pd.isna(r.block_length) else int(r.block_length),
                         "Ý nghĩa": r.significance if isinstance(r.significance, str) and r.significance else "–"})
    return pd.DataFrame(rows)


def turnover_table(T):
    rows = []
    for m, s in [("IRFBSM_relaxed_mu", "vip"), ("IRFBSM_relaxed_mu", "successive"), ("Brodie", "lars_exact"), ("Naive", "none")]:
        g = T[(T.method_id == m) & (T.stop_id == s) & (T.kind == "rebalance")]
        rows.append({"Phương pháp": method_name(m, s), "VQ TB (%)": f"{100 * g.to_trading.mean():.2f}",
                     "Độ lệch chuẩn VQ (%)": f"{100 * g.to_trading.std(ddof=1):.2f}",
                     "VQ mục tiêu (3.1) TB (%)": f"{100 * g.to_target.mean():.2f}",
                     "Số lần tái cân bằng": len(g)})
    return pd.DataFrame(rows)


def utility_table(E):
    rows = []
    for i, (a, b) in enumerate(PERIODS):
        row = {"Giai đoạn": period_label(a, b)}
        for m, s in ECON_METHODS:
            e = E[(E.method_id == m) & (E.stop_id == s)].iloc[i]
            row[f"{LABELS[m]} U gross (%)"] = f"{100 * e.U_gross:.2f}"
            row[f"{LABELS[m]} U net (%)"] = f"{100 * e.U_net:.2f}"
        rows.append(row)
    return pd.DataFrame(rows)


def gain_table(E):
    full = E[E.period == f"{PERIODS[-1][0]}..{PERIODS[-1][1]}"].set_index(["method_id", "stop_id"])
    nv = full.loc[("Naive", "none")]
    rows = []
    for m, s in [("IRFBSM_relaxed_mu", "vip"), ("IRFBSM_relaxed_mu", "successive"), ("Brodie", "lars_exact")]:
        e = full.loc[(m, s)]
        gg, gn = ec.utility_gain(e.U_gross, nv.U_gross), ec.utility_gain(e.U_net, nv.U_net)
        rows.append({"Phương pháp": method_name(m, s),
                     "ΔU gross vs Naive (%)": "—" if gg is None else f"{gg:.2f}",
                     "ΔU net vs Naive (%)": "—" if gn is None else f"{gn:.2f}",
                     "U gross − U_N (điểm %)": f"{100 * (e.U_gross - nv.U_gross):+.2f}",
                     "U net − U_N (điểm %)": f"{100 * (e.U_net - nv.U_net):+.2f}"})
    return pd.DataFrame(rows)


def net_table(E):
    rows = []
    for i, (a, b) in enumerate(PERIODS):
        row = {"Giai đoạn": period_label(a, b)}
        for m, s in ECON_METHODS:
            e = E[(E.method_id == m) & (E.stop_id == s)].iloc[i]
            row[f"{LABELS[m]} m net (%)"] = f"{100 * e.m_net:.2f}"
            row[f"{LABELS[m]} m/σ net"] = f"{e.sharpe_net:.3f}"
        rows.append(row)
    return pd.DataFrame(rows)


def sensitivity_tables(S, gd2):
    """T18 (c) và T19 (p), số vòng/CPU TB, % giảm so với IRFBSM (ghép cặp), đạt chuẩn, nhóm tham số."""
    sens = json.loads((NEW / "configs" / "gd3.json").read_text(encoding="utf-8"))["sensitivity"]
    base = {}
    for ds, R in gd2.items():
        base[ds] = R[(R.method_id == "IRFBSM") & (R.stop_id == "vip")].set_index("window_id").iterations
    exp = json.loads((NEW / "configs" / "experiment.json").read_text(encoding="utf-8"))
    ir = exp["solver_params"]["irfbsm"]
    summ = []
    for (ds, c, p), g in S.groupby(["dataset", "c", "p"]):
        g = g.set_index("window_id")
        red = 100 * (base[ds] - g.iterations.reindex(base[ds].index)) / base[ds]
        cond = param_condition(ir["theta"], ir["mu"], ir["alpha"], c, p)
        summ.append(dict(dataset=ds, c=c, p=p, iterations_mean=g.iterations.mean(), iterations_median=g.iterations.median(),
                         cpu_mean=g.cpu_seconds.mean(), n_active_mean=g.n_active.mean(),
                         reduction_mean=red.mean(), reduction_median=red.median(), reduction_min=red.min(),
                         reduction_max=red.max(), wins=int((red > 0).sum()), ties=int((red == 0).sum()),
                         losses=int((red < 0).sum()), stop_met=int(g.stop_met.sum()), optimal=int(g.optimal_verified.sum()),
                         gamma_final_L_mean=g.gamma_final_times_L.mean(), gamma_changes_mean=g.n_gamma_changes.mean(),
                         last_change_max=int(g.last_gamma_change_k.max()), **cond))
    return pd.DataFrame(summ), sens


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    args = ap.parse_args(argv)
    gd3 = json.loads((NEW / "configs" / "gd3.json").read_text(encoding="utf-8"))
    src = gd3["source_run"].split()[0]
    eco_dir = NEW / "results" / "economics" / args.run_id
    eco_dir.mkdir(parents=True, exist_ok=True)  # chỉ chứa tệp suy ra, sinh lại tất định
    tests = pd.read_csv(NEW / "results" / "statistics" / args.run_id / "sharpe_tests.csv")
    tests["significance"] = tests["significance"].astype(object).where(tests["significance"].notna(), "")
    allT, allE = [], []
    for ds in ("FF48", "FF100"):
        cd = CODES[ds]
        write_table(cd["tests"], f"{ds}_sharpe_tests", tests_table(ds, tests),
                    f"Ý nghĩa thống kê về sự chênh lệch tỷ số m/σ ngoài mẫu trên {ds}",
                    "H0: hai tỷ số m/σ (lợi suất thô tháng, không trừ lãi suất phi rủi ro) bằng nhau; H1: khác nhau (hai phía). "
                    "LW: Ledoit–Wolf (2008) Boot-TS, bootstrap khối tròn ghép cặp studentized, cỡ khối chọn theo Algorithm 3.1 "
                    "(K=1000, M=499), p-value với M=4999; trong ước lượng HAC tiền làm trắng, giá trị kỳ dị của ma trận hệ số VAR(1) được chặn ở 0,97 (điều chỉnh của cài đặt, không nêu trong bài báo gốc). JK–Memmel: BLOCKED do thiếu tài liệu gốc. ** p<0,01; * p<0,05 (theo LW); "
                    "p thô, không hiệu chỉnh đa kiểm định. Không bác bỏ H0 không có nghĩa hai phương pháp tương đương. "
                    "Chênh lệch IRMFBFM nới lỏng – Brodie phản ánh dung sai dừng 10⁻⁵ khi giải cùng bài toán.")
        T, E = economics_for(ds, src, gd3)
        allT.append(T), allE.append(E)
        write_table(cd["to"], f"{ds}_turnover", turnover_table(T), f"Vòng quay danh mục trung bình trên {ds}",
                    "VQ = ½‖x_{t+1} − x̃_t‖₁, x̃_t là tỷ trọng sau 12 tháng trôi giá (buy-and-hold), tính trên 29 lần tái cân bằng "
                    "cuối tháng 6 (không tính lần mua ban đầu ½‖x₁‖₁ = 50%). VQ mục tiêu = ½‖x_{t+1} − x_t‖₁ (giữa hai danh mục mục tiêu, không tính trôi giá), chỉ để đối chiếu.")
        write_table(cd["u"], f"{ds}_utility", utility_table(E),
                    f"Độ thỏa dụng trung bình–phương sai ngoài mẫu trước và sau chi phí giao dịch trên {ds} (%)",
                    "U = m − (γ/2)σ², γ = 2, m = 12·r̄, σ = √12·s (ddof=1) trên 60 tháng của giai đoạn; dòng toàn kỳ là trung bình "
                    "6 giai đoạn. U net: m trừ phí 50 bps × tổng VQ giao dịch trong giai đoạn / số năm (tính cả mua ban đầu ở 07/1976); σ giữ nguyên. "
                    "IRMFBFM nới lỏng dùng nghiệm tiêu chuẩn Phần dư VIP.")
        write_table(cd["gain"], f"{ds}_utility_gain", gain_table(E),
                    f"Tỷ lệ cải thiện độ thỏa dụng so với Naive trên {ds}",
                    "ΔU = 100·(U − U_Naive)/U_Naive dựa trên dòng toàn kỳ; kèm chênh lệch tuyệt đối (điểm %).")
        write_table(f"S{'01' if ds == 'FF48' else '02'}", f"{ds}_net_performance", net_table(E),
                    f"Lợi suất năm và tỷ số m/σ sau chi phí giao dịch trên {ds} (bảng phụ)",
                    "m net = m − 0,005 × tổng VQ giao dịch trong giai đoạn / số năm; σ không đổi.")
    pd.concat(allT).to_csv(eco_dir / "turnover_by_year.csv", index=False)
    E = pd.concat(allE)
    E.to_csv(eco_dir / "utility_by_period.csv", index=False)
    # utility_gain.csv cho mọi phương pháp/tiêu chuẩn
    rows = []
    for ds in ("FF48", "FF100"):
        f = E[(E.dataset == ds) & (E.period == f"{PERIODS[-1][0]}..{PERIODS[-1][1]}")].set_index(["method_id", "stop_id"])
        nv = f.loc[("Naive", "none")]
        for (m, s), e in f.iterrows():
            rows.append(dict(dataset=ds, method_id=m, stop_id=s, U_gross=e.U_gross, U_net=e.U_net,
                             gain_gross_pct=ec.utility_gain(e.U_gross, nv.U_gross), gain_net_pct=ec.utility_gain(e.U_net, nv.U_net),
                             diff_gross=e.U_gross - nv.U_gross, diff_net=e.U_net - nv.U_net,
                             sharpe=e.sharpe, sharpe_net=e.sharpe_net, m=e.m, m_net=e.m_net))
    pd.DataFrame(rows).to_csv(eco_dir / "utility_gain.csv", index=False)

    # Độ nhạy
    sdir = NEW / "results" / "sensitivity" / args.run_id
    S = pd.read_csv(sdir / "runs.csv")
    ck = {p.stem: json.loads(p.read_text()) for p in (sdir / "checkpoints").glob("*.json")}
    sharpe = {}
    for (ds, c, p), g in S.groupby(["dataset", "c", "p"]):
        keys = [f"{ds}_{w}_c{c:g}_p{p:g}" for w in sorted(g.window_id, key=lambda w: int(w[1:]))]
        r = np.concatenate([ck[k]["oos"] for k in keys])
        sharpe[(ds, c, p)] = mt.performance(r)["sharpe"] if len(r) == 360 else None
    gd2 = {ds: pd.read_csv(NEW / "results" / ds / src / "runs.csv") for ds in ("FF48", "FF100")}
    summ, sens = sensitivity_tables(S, gd2)
    summ["sharpe"] = [sharpe[(r.dataset, r.c, r.p)] for r in summ.itertuples()]
    summ.to_csv(sdir / "summary.csv", index=False)
    summ[summ.p == sens["c_fixed_p"]].to_csv(sdir / "c_summary.csv", index=False)
    summ[summ.c == sens["p_fixed_c"]].to_csv(sdir / "p_summary.csv", index=False)
    S[S.p == sens["c_fixed_p"]].to_csv(sdir / "c_runs.csv", index=False)
    S[S.c == sens["p_fixed_c"]].to_csv(sdir / "p_runs.csv", index=False)
    for code, var, fixed, fv in (("T18", "c", "p", sens["c_fixed_p"]), ("T19", "p", "c", sens["p_fixed_c"])):
        sub = summ[summ[fixed] == fv].sort_values(["dataset", var], key=lambda s: s.map({"FF48": 0, "FF100": 1}) if s.name == "dataset" else s)
        tab = pd.DataFrame({"Bộ dữ liệu": sub.dataset, var: sub[var].map(lambda v: f"{v:g}"),
                            "Số vòng TB": sub.iterations_mean.map(lambda v: f"{v:.1f}"),
                            "Giảm so với IRFBSM TB (%)": sub.reduction_mean.map(lambda v: f"{v:.2f}"),
                            "Thắng/Hòa/Thua": [f"{a}/{b}/{c_}" for a, b, c_ in zip(sub.wins, sub.ties, sub.losses)],
                            "CPU TB (s)": sub.cpu_mean.map(lambda v: f"{v:.4f}"),
                            "Đạt tối ưu/30": sub.optimal, "Số tài sản TB": sub.n_active_mean.map(lambda v: f"{v:.2f}"),
                            "m/σ": sub.sharpe.map(lambda v: f"{v:.3f}"),
                            "γ_cuối·L TB": sub.gamma_final_L_mean.map(lambda v: f"{v:.3f}"),
                            "Nhóm": sub.group.map(lambda g: g[0])})
        name = "sensitivity_c" if var == "c" else "sensitivity_p"
        cap = ("Ảnh hưởng của tham số nới lỏng c đến hiệu năng thuật toán (p = 1,1)" if var == "c"
               else "Ảnh hưởng của tốc độ suy giảm p đến hiệu năng thuật toán (c = 0,5)")
        write_table(code, name, tab, cap,
                    "Tiêu chuẩn Phần dư VIP, ε = 10⁻⁵, 30 cửa sổ mỗi bộ. c = 0 trùng IRFBSM gốc. Giảm so với IRFBSM ghép cặp theo cửa sổ. "
                    "CPU: trung vị 3 lần đo, 4 tiến trình đồng thời (c=0 và c=0,5/p=1,1 lấy từ thực nghiệm chính, cùng giao thức), chỉ tham khảo. "
                    "Nhóm A: điều kiện tham số gốc vẫn thỏa khi thay μ bằng cận trên μ + c/2^p (không phải chứng minh hội tụ). "
                    "Cấu hình chính thức c = 0,5, p = 1,1 không được chọn lại.")
    plt = setup_mpl()
    for code, var, fixed, fv, xlabel in (("H05", "c", "p", sens["c_fixed_p"], "Mức nới lỏng c"),
                                         ("H06", "p", "c", sens["p_fixed_c"], "Tốc độ suy giảm p")):
        sub = summ[summ[fixed] == fv].sort_values(var)
        sub[["dataset", var, "iterations_mean", "reduction_mean", "optimal"]].to_csv(FIG / f"{code}_sensitivity_{var}.csv", index=False)
        fig, axes = plt.subplots(1, 2, figsize=(6.3, 2.9))
        for ax, ds in zip(axes, ("FF48", "FF100")):
            d = sub[sub.dataset == ds]
            ax.plot(d[var], d.iterations_mean, color=STYLE["IRFBSM_relaxed_mu"]["color"], marker="o", ms=4, lw=1.5,
                    label="IRMFBFM nới lỏng")
            it0 = gd2[ds][(gd2[ds].method_id == "IRFBSM") & (gd2[ds].stop_id == "vip")].iterations.mean()
            ax.axhline(it0, color=STYLE["IRFBSM"]["color"], ls="--", lw=1.1, label="IRFBSM (c = 0)")
            b = d[(d.c == 0.5) & (d.p == 1.1)]
            ax.plot(b[var], b.iterations_mean, ls="none", marker="o", ms=9, mfc="none", mec="black", mew=1.2,
                    label="Cấu hình cơ sở")
            ax.set_title(ds, fontsize=10)
            ax.set_xlabel(xlabel)
            ax.grid(True, ls=":", alpha=0.5)
            ax.set_xticks(list(d[var]), [f"{v:g}" for v in d[var]], fontsize=8.5)
        axes[0].set_ylabel("Số vòng lặp trung bình")
        axes[0].legend(frameon=False, fontsize=7.5, loc="lower left" if var == "c" else "lower right")
        fig.tight_layout()
        for ext in ("pdf", "png"):
            fig.savefig(FIG / f"{code}_sensitivity_{var}.{ext}", dpi=300)
        plt.close(fig)
    print(summ[["dataset", "c", "p", "iterations_mean", "reduction_mean", "reduction_min", "wins", "ties", "losses",
                "optimal", "cpu_mean", "sharpe", "gamma_final_L_mean", "last_change_max", "group"]].to_string())


if __name__ == "__main__":
    main()
