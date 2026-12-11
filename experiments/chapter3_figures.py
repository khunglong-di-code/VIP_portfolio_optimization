"""Sinh hình Chương 3 từ các kết quả đã lưu."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "experiments"))
from stage9b_assets import ALGS, COLOR, MARK, NAME, OUT, figure, plt_, runs  # noqa: E402


def iterations(plt):
    for ds, name in [("FF48", "F02_so_vong_FF48"), ("FF100", "F03_so_vong_FF100")]:
        r = runs(ds)
        fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.9), sharey=False)
        for ax, st in zip(axes, ["case3_1e-5", "case3_1e-8"]):  # Case 3 gốc = Trường hợp 2 trong đồ án
            data = [r[(r.stop_run == st) & (r.algorithm == a)].iterations.values for a in ALGS]
            bp = ax.boxplot(data, patch_artist=True, widths=0.6, medianprops=dict(color="black"))
            for patch, a in zip(bp["boxes"], ALGS):
                patch.set_facecolor(COLOR[a]); patch.set_alpha(0.6)
            ax.set_xticks(range(1, 7), [NAME[a] for a in ALGS], rotation=35, ha="right")
            ax.set_title(f"{ds}, Trường hợp 2, $\\varepsilon=10^{{{st[-2:]}}}$")
        axes[0].set_ylabel("Số vòng lặp (30 cửa sổ)"); fig.subplots_adjust(wspace=0.28)
        figure(fig, name, f"Phân bố số vòng lặp của sáu thuật toán trên 30 cửa sổ {ds} (Trường hợp 2)",
               [ROOT / "results" / ("stage06_ff48_20261211" if ds == "FF48" else "stage07_ff100_20261211") / "runs.csv"],
               where="chapter3")


def wealth(plt):
    src = ROOT / "results" / "stage10_b2_final_20261211" / "oos_monthly.csv"
    data = pd.read_csv(src)
    data = data[data.cost_bps == 0]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.8), sharey=True, layout="constrained")
    methods = [
        ("Our Alg.", "Our Alg.", "#2ca02c", "-"),
        ("Brodie's Alg.", "Brodie's Alg.", "#234a76", "--"),
        ("Naive", "Naive (1/N)", "#525252", ":"),
    ]
    for ds, ax in zip(("FF48", "FF100"), axes):
        for method, label, color, style in methods:
            g = data.loc[(data.dataset == ds) & (data.strategy == method)].sort_values("month")
            assert len(g) == 360
            ax.plot(pd.to_datetime(g.month), g.wealth, label=label, c=color, ls=style, lw=1.5)
        ax.set_title(ds)
        ax.set_yscale("log")
        ax.set_xlabel("Thời điểm")
    axes[0].set_ylabel("Tài sản tích lũy (thang log)")
    axes[1].legend(loc="upper left", frameon=False)
    figure(fig, "F08_wealth", "Tài sản tích lũy ngoài mẫu trước phí giao dịch", [src], where="chapter3")


def convergence_w30(plt):
    fig, axes = plt.subplots(1, 2, figsize=(7, 3.8), sharey=True, layout="constrained")
    labels = {**NAME, "IRFBSM": "IRFBSM gốc", "IRFBSM_relaxed_mu": "IRFBSM nới lỏng"}
    tolerance = 1e-5
    sources = []
    for dataset, ax in zip(("FF48", "FF100"), axes):
        run_name = {"FF48": "stage06_ff48_20261211", "FF100": "stage07_ff100_20261211"}[dataset]
        run_dir = ROOT / "results" / run_name
        history_path = run_dir / "history_representative.csv.gz"
        runs_path = run_dir / "runs.csv"
        sources.extend((history_path, runs_path))
        history = pd.read_csv(history_path)
        recorded_runs = pd.read_csv(runs_path)
        stop = recorded_runs.loc[
            (recorded_runs.window_id == "W30") & (recorded_runs.stop_run == "case3_1e-5")
        ].set_index("algorithm")

        for algorithm in ALGS:
            steps = history.loc[
                (history.window_id == "W30") & (history.algorithm == algorithm)
            ].sort_values("k")
            end = int(stop.loc[algorithm, "iterations"])
            first_hit = steps.loc[steps.r_vi < tolerance].iloc[0]
            if first_hit.k != end:
                raise ValueError(f"Vòng dừng {dataset} W30 không khớp lịch sử của {algorithm}.")
            steps = steps.loc[steps.k <= end]
            ax.semilogy(
                steps.k, steps.r_vi, label=f"{labels[algorithm]} ({end} vòng)",
                color=COLOR[algorithm], lw=1.5, marker=MARK[algorithm],
                markevery=max(1, end // 10), markersize=3.6, markerfacecolor="white",
            )
            ax.plot(first_hit.k, first_hit.r_vi, marker=MARK[algorithm],
                    color=COLOR[algorithm], markersize=4.6, zorder=3)
        ax.axhline(tolerance, color="#374151", linestyle="--", lw=1.05, label=r"Ngưỡng $10^{-5}$")
        ax.set(xlabel=r"Số vòng lặp $k$", title=f"{dataset} · W30")
        ax.grid(True, which="major", linestyle="--", alpha=0.35)
        ax.legend(loc="upper right")
    axes[0].set_ylabel(r"Phần dư VIP $r_{\mathrm{VIP}}(x_k)$")
    figure(fig, "F04_hoi_tu_W30", "Phần dư VIP tại cửa sổ cuối FF48 và FF100", sources, where="chapter3")


def missing(plt):
    src = OUT / "tables" / "chapter3" / "C16_do_nhay_du_lieu_thieu_FF100.csv"
    row = pd.read_csv(src).iloc[0]
    fig, axes = plt.subplots(1, 2, figsize=(6.5, 2.4), layout="constrained")
    for ax, prefix, label in zip(axes, ("m/$\\sigma$", "Wealth"), (r"$m/\sigma$", "Tài sản cuối kỳ")):
        values = [row[f"{prefix} {policy}"] for policy in ("điền 0", "loại thiếu")]
        bars = ax.bar(["Điền 0", "Loại thiếu trong train"], values, color=["#234a76", "#739788"])
        ax.bar_label(bars, fmt="%.3f" if prefix.startswith("m") else "%.2f", padding=3)
        ax.set_ylim(0, max(values) * 1.19)
        ax.set_ylabel(label)
    figure(fig, "F12_chinh_sach_du_lieu_thieu", "FF100: độ nhạy của nghiệm tham chiếu với dữ liệu thiếu",
           [src], where="chapter3")


def main():
    (OUT / "figures" / "chapter3").mkdir(parents=True, exist_ok=True)
    plt = plt_()
    iterations(plt)
    convergence_w30(plt)
    wealth(plt)
    missing(plt)


if __name__ == "__main__":
    main()
