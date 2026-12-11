"""Giai đoạn 9A — rà soát cuối (chỉ đọc output đã có, không chạy solver).

    .venv/bin/python -B experiments/stage9a_review.py
Ghi results/stage09a_review_20261211/: phân loại A/B tính lại, tỷ lệ lời gọi toán tử/vòng,
thứ hạng m/σ chính xác theo mức phí, đối chiếu ô sentinel GĐ7 vs 8E.
"""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "stage09a_review_20261211"
R = ROOT / "results"


def group(mu, theta, alpha, c, p):
    """Điều kiện (21) Cholamjiak–Hieu–Cho (2021), Algorithm 2, thay mu bằng cận trên mu + c/2^p (k=1).
    C(θ,μ) giảm theo μ trên (0,1) nên kiểm tại cận trên là trường hợp xấu nhất. Không phải chứng minh hội tụ."""
    u = mu + c / 2 ** p
    bound = alpha * (1 + alpha) / (1 - alpha) ** 2
    C = theta * (1 - u ** 2) / (2 - theta + u * theta) ** 2 + (1 - theta) / theta
    return dict(mu_eff_upper=u, cond_mu_below_1=u < 1, C_value=C, bound=bound, cond_C_gt_bound=C > bound,
                group_recomputed="A" if (u < 1 and C > bound) else "B_exploratory")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for src, path in [("GĐ3", R / "stage03_20261211/tables/parameter_domain.csv"),
                      ("GĐ8D", R / "stage08d_sensitivity_20261211/tables/table3_c_p_summary.csv")]:
        d = pd.read_csv(path).drop_duplicates(["c", "p"])
        for r in d.itertuples():
            g = group(0.5, 0.8, 0.1, r.c, r.p)
            rows.append(dict(source=src, c=r.c, p=r.p, group_stored=r.parameter_group, **g,
                             match=g["group_recomputed"] == r.parameter_group))
    G = pd.DataFrame(rows)
    G.to_csv(OUT / "table1_parameter_groups_recomputed.csv", index=False)

    calls = []
    for ds, run in [("FF48", "stage06_ff48_20261211"), ("FF100", "stage07_ff100_20261211")]:
        r = pd.read_csv(R / run / "runs.csv")
        r = r[r.iterations > 0]
        for (alg, stop), g in r.groupby(["algorithm", "stop_run"]):
            calls.append(dict(dataset=ds, algorithm=alg, stop_run=stop, n_runs=len(g),
                              B_main_per_iter_min=(g.n_B / g.iterations).min(), B_main_per_iter_max=(g.n_B / g.iterations).max(),
                              prox_main_per_iter_min=(g.n_prox / g.iterations).min(), prox_main_per_iter_max=(g.n_prox / g.iterations).max(),
                              B_total_per_iter_median=(g.n_B_total / g.iterations).median(),
                              prox_total_per_iter_median=(g.n_prox_total / g.iterations).median(),
                              extra_B_minus_iter_min=int((g.n_B_total - g.n_B - g.iterations).min()),
                              extra_B_minus_iter_max=int((g.n_B_total - g.n_B - g.iterations).max())))
    pd.DataFrame(calls).to_csv(OUT / "table2_operator_calls_per_iteration.csv", index=False)

    T = pd.read_csv(R / "stage08e_missing_costs_20261211/tables/table1_costs.csv")
    rank = []
    for (ds, pol, c), g in T.groupby(["dataset", "policy", "cost_bps"]):
        g = g.sort_values("msr_net", ascending=False)
        rank.append(dict(dataset=ds, policy=pol, cost_bps=c, ranking=" > ".join(g.strategy),
                         msr=" > ".join(f"{v:.4f}" for v in g.msr_net),
                         research_rank=int(list(g.strategy).index("reference")) + 1))
    pd.DataFrame(rank).to_csv(OUT / "table3_exact_msr_ranking_by_cost.csv", index=False)

    M = pd.read_csv(R / "stage07_ff100_20261211/tables/table11_missing_and_uniqueness.csv")
    U = pd.read_csv(R / "stage08e_missing_costs_20261211/tables/table2_ff100_drop_universe.csv")
    S = M.merge(U, on="window_id")[["window_id", "filled_train", "filled_test", "assets_filled_train",
                                     "assets_filled_test", "n_universe", "dropped", "test_filled_cells_in_universe"]]
    S["train_filled_in_universe"] = 0  # theo định nghĩa: tài sản có ô thiếu trong train bị loại
    S["test_filled_on_dropped_assets"] = S.filled_test - S.test_filled_cells_in_universe
    S.to_csv(OUT / "table4_sentinel_reconciliation_ff100.csv", index=False)
    (OUT / "complete.json").write_text(json.dumps(dict(stage="9A", complete=True,
                                                       group_mismatches=int((~G.match).sum())), indent=2))
    print(G.to_string()); print(pd.DataFrame(rank).to_string()); print(S.to_string())


if __name__ == "__main__":
    main()
