"""Kiểm thử 9B: bảng LaTeX khớp CSV, CSV khớp nguồn gốc, đính chính 9A được áp dụng, đủ tệp."""
import json
import re
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "experiments")]
A = ROOT / "report_assets"
RES = ROOT / "results"


@unittest.skipUnless((A / "manifest.json").exists(), "9B chưa chạy")
class TestReportAssets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = json.loads((A / "manifest.json").read_text(encoding="utf-8"))["assets"]

    def test_counts_and_files(self):
        main_t = [x for x in self.m if x["kind"] == "table" and x["where"] == "main"]
        main_f = [x for x in self.m if x["kind"] == "figure" and x["where"] == "main"]
        self.assertEqual(len(main_t), 13); self.assertEqual(len(main_f), 12)
        for x in self.m:
            for f in x["files"]:
                self.assertTrue((A / f).exists(), f)
            for s in x["sources"]:
                self.assertTrue((ROOT / s).exists(), s)

    def test_tex_matches_csv(self):
        from stage9b_assets import fmt, tex_escape
        for x in (x for x in self.m if x["kind"] == "table"):
            base = A / "tables" / x["where"] / x["name"]
            specs = json.loads(Path(f"{base}.specs.json").read_text(encoding="utf-8"))
            df = pd.read_csv(f"{base}.csv", dtype=str, keep_default_na=False)
            for col in df.columns:
                if specs.get(col, "str") != "str":
                    df[col] = pd.to_numeric(df[col].replace("", np.nan))
            tex = Path(f"{base}.tex").read_text(encoding="utf-8")
            body = tex.split(r"\midrule")[1].split(r"\bottomrule")[0].strip().splitlines()
            self.assertEqual(len(body), len(df), x["name"])
            for line, (_, row) in zip(body, df.iterrows()):
                cells = [c.strip() for c in line.rstrip(" \\").split(" & ")]
                self.assertEqual(len(cells), len(df.columns), x["name"])
                for c, col in zip(cells, df.columns):
                    self.assertEqual(c, tex_escape(fmt(row[col], specs.get(col, "str"))), (x["name"], col))
            self.assertIn(r"\toprule", tex); self.assertIn(r"\bottomrule", tex)
            self.assertEqual(tex.count("{"), tex.count("}"), x["name"])

    def test_values_against_original_sources(self):
        t5 = pd.read_csv(A / "tables/main/T05_ghep_cap_IRFBSM.csv")
        for ds, run in [("FF48", "stage06_ff48_20261211"), ("FF100", "stage07_ff100_20261211")]:
            p = pd.read_csv(RES / run / "tables/table6_paired_by_window.csv")
            p = p[p.stop_run == "case3_1e-5"]
            r = t5[(t5["Dữ liệu"] == ds) & (t5.tol == "$10^{-5}$")].iloc[0]
            self.assertAlmostEqual(r["TB (%)"], p.iter_reduction_pct.mean(), places=10)
            self.assertAlmostEqual(r["TV (%)"], p.iter_reduction_pct.median(), places=10)
        self.assertEqual(round(t5.iloc[0]["TB (%)"], 2), 6.78); self.assertEqual(round(t5.iloc[2]["TB (%)"], 2), 6.03)
        t9 = pd.read_csv(A / "tables/main/T09_tai_chinh_FF48.csv")
        b = pd.read_csv(RES / "stage08b_benchmarks_20261211/tables/table1_financial_all.csv")
        self.assertAlmostEqual(t9.iloc[0]["m/$\\sigma$"], b[(b.dataset == "FF48") & (b.strategy == "reference")].sharpe_m_over_sigma.iloc[0])
        t4 = pd.read_csv(A / "tables/main/T04_hieu_nang_FF100.csv")
        self.assertNotIn("Wall TB (s)", t4.columns)  # không đưa timing FF100 vào bảng chính
        t3 = pd.read_csv(A / "tables/main/T03_hieu_nang_FF48.csv")
        irf = t3[t3["Thuật toán"] == "IRFBSM"].iloc[0]
        r = pd.read_csv(RES / "stage06_ff48_20261211/runs.csv")
        r = r[(r.stop_run == "case3_1e-5") & (r.algorithm == "IRFBSM")]
        self.assertAlmostEqual(irf["$n_B$ chính TB"] / irf["Vòng TB ($10^{-5}$)"], 2.0)
        self.assertAlmostEqual(irf["$n_B$ chính TB"], r.n_B.mean())
        self.assertAlmostEqual(irf["$n_{prox}$ chính TB"], r.n_prox.mean())

    def test_errata_applied(self):
        text = "\n".join(p.read_text(encoding="utf-8") for p in A.rglob("*") if p.suffix in (".tex", ".md"))
        self.assertNotIn("1.33 prox", text)
        self.assertNotIn("(c·τ)²", text)
        self.assertIn("đổi thứ hạng trên FF100 ở 50 bps", text)
        for f in (A / "tables" / "main").glob("*.csv"):
            self.assertNotIn("SA_IFB", f.read_text(encoding="utf-8")); self.assertNotIn("SA-IFB", f.read_text(encoding="utf-8"))
        c = pd.read_csv(A / "tables/main/T12_chi_phi_giao_dich.csv")
        ff100 = c[c["Dữ liệu"] == "FF100"].set_index("Chiến lược")
        self.assertGreater(ff100.loc["GMV", "m/$\\sigma$ 0"], ff100.loc["S-GMV", "m/$\\sigma$ 0"])
        self.assertLess(ff100.loc["GMV", "50 bps"], ff100.loc["S-GMV", "50 bps"])

    def test_png_dpi(self):
        from PIL import Image
        for f in A.glob("figures/*/*.png"):
            self.assertGreaterEqual(round(Image.open(f).info["dpi"][0]), 300, f.name)
        self.assertEqual(len(list(A.glob("figures/*/*.pdf"))), len(list(A.glob("figures/*/*.png"))))


if __name__ == "__main__":
    unittest.main()
