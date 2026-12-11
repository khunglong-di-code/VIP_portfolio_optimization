"""Giai đoạn 6: checkpoint/resume, kiểm tra hash, ghép cặp và tổng hợp."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from experiments import portfolio_stage6 as s6
from experiments.analyze_stage6 import paired, performance_table
from experiments.portfolio_data import load_dataset
from experiments.rolling_window import make_windows

CONFIG_PATH = "configs/stage_06.json"


class CheckpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cfg = json.loads(Path(CONFIG_PATH).read_text(encoding="utf-8"))
        cfg.update(algorithms=["FBM", "IRFBSM"], timing_repeats=1, representative_windows=[])
        cfg["stopping_runs"] = [st for st in cfg["stopping_runs"] if st["name"] in ("case2_1e-5", "case3_1e-5")]
        cls.cfg = cfg
        cls.returns, cls.mask, _ = load_dataset("FF48")
        cls.w = make_windows()[0]

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp)

    def test_config_is_stage5_protocol_for_ff48(self):
        cfg = json.loads(Path(CONFIG_PATH).read_text(encoding="utf-8"))
        old = json.loads(Path("configs/stage_05.json").read_text(encoding="utf-8"))
        self.assertEqual(cfg["datasets"], ["FF48"])
        for key in ("algorithms", "steps", "irfbsm", "relaxed_mu", "line_search", "stopping_runs", "rolling",
                    "lambda_reg", "timing_repeats", "active_threshold"):
            self.assertEqual(cfg[key], old[key], key)
        self.assertEqual(len(cfg["algorithms"]) * len(cfg["stopping_runs"]) * cfg["rolling"]["n_windows"], 720)

    def test_resume_skips_done_and_refuses_overwrite(self):
        root = self.tmp / "run"
        s6.prepare(root, self.cfg, CONFIG_PATH, resume=False)
        s6.run_window(root, self.cfg, "FF48", self.w, self.returns, self.mask, log=lambda m: None)
        rows, refs = s6.collect(root)
        self.assertEqual(len(rows), 4)
        self.assertEqual(len(refs), 1)
        stamp = {p: p.stat().st_mtime_ns for p in (root / "runs").glob("*/row.json")}
        with patch("experiments.portfolio_stage6.run_one", side_effect=AssertionError("không được chạy lại")):
            done = s6.run_window(root, self.cfg, "FF48", self.w, self.returns, self.mask, log=lambda m: None)
        self.assertEqual(done, 4)
        self.assertEqual(stamp, {p: p.stat().st_mtime_ns for p in (root / "runs").glob("*/row.json")})
        with self.assertRaises(SystemExit):
            s6.prepare(root, self.cfg, CONFIG_PATH, resume=False)
        s6.prepare(root, self.cfg, CONFIG_PATH, resume=True)  # cùng hash: được resume

    def test_partial_checkpoint_resumes_only_missing(self):
        root = self.tmp / "partial"
        s6.prepare(root, self.cfg, CONFIG_PATH, resume=False)
        s6.run_window(root, self.cfg, "FF48", self.w, self.returns, self.mask, log=lambda m: None)
        victim = next((root / "runs").glob("*case3_1e-5_IRFBSM/row.json"))
        victim.unlink()  # mô phỏng gián đoạn trước khi ghi row.json
        calls = []
        real = s6.run_one
        with patch("experiments.portfolio_stage6.run_one", side_effect=lambda *a, **k: calls.append(a[2]) or real(*a, **k)):
            s6.run_window(root, self.cfg, "FF48", self.w, self.returns, self.mask, log=lambda m: None)
        self.assertEqual(calls, ["IRFBSM"])
        self.assertTrue(victim.exists())

    def test_hash_mismatch_blocks_resume(self):
        root = self.tmp / "hash"
        s6.prepare(root, self.cfg, CONFIG_PATH, resume=False)
        m = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
        m["fingerprint"]["code_sha256"]["portfolio_model.py"] = "0" * 64
        (root / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
        with self.assertRaises(SystemExit):
            s6.prepare(root, self.cfg, CONFIG_PATH, resume=True)
        with self.assertRaises(SystemExit):
            s6.prepare(self.tmp / "missing", self.cfg, CONFIG_PATH, resume=True)

    def test_export_reproducible_and_complete_flag(self):
        root = self.tmp / "export"
        s6.prepare(root, self.cfg, CONFIG_PATH, resume=False)
        s6.run_window(root, self.cfg, "FF48", self.w, self.returns, self.mask, log=lambda m: None)
        n, expected = s6.export(root, self.cfg, [self.w], {"FF48": self.returns})
        self.assertEqual((n, expected), (4, 4))
        first = (root / "runs.csv").read_bytes()
        s6.export(root, self.cfg, [self.w], {"FF48": self.returns})
        self.assertEqual(first, (root / "runs.csv").read_bytes())
        ret = pd.read_csv(root / "oos_returns.csv")
        self.assertEqual(ret.groupby(["stop_run", "algorithm"]).size().unique().tolist(), [12])
        z = np.load(root / "runs" / f"FF48_W1_case3_1e-5_FBM" / "arrays.npz")
        R_test = np.load(root / "windows" / "FF48_W1" / "reference.npz")["R_test"]
        np.testing.assert_allclose(z["oos_returns"], R_test @ z["x_portfolio"])


class AggregationTests(unittest.TestCase):
    def runs(self):
        rows = []
        for stop in ("case1_1e-5", "case2_1e-5", "case3_1e-5", "case3_1e-8"):
            for w, (it_o, it_r, off) in enumerate([(100, 90, True), (100, 100, True), (100, 120, True), (100, 50, False)], 1):
                for alg, it in (("IRFBSM", it_o), ("IRFBSM_relaxed_mu", it_r)):
                    rows.append(dict(stop_run=stop, window_id=f"W{w}", algorithm=alg, iterations=it,
                                     cpu_seconds_median=it / 100, wall_seconds_median=it / 100,
                                     official=off if alg == "IRFBSM_relaxed_mu" else True))
        return pd.DataFrame(rows)

    def test_paired_reduction_formula_and_win_tie_loss(self):
        pairs, summ = paired(self.runs(), tie_pct=5.0)
        s = summ[summ.stop_run == "case3_1e-5"].iloc[0]
        self.assertEqual((s.n_pairs, s.n_eligible), (4, 3))  # W4 không đủ điều kiện
        self.assertEqual((s.iter_win, s.iter_tie, s.iter_loss), (1, 1, 1))
        self.assertAlmostEqual(s.iter_mean, (10 + 0 - 20) / 3)
        self.assertAlmostEqual(s.iter_min, -20)
        p = pairs[(pairs.stop_run == "case3_1e-5") & (pairs.window_id == "W1")].iloc[0]
        self.assertAlmostEqual(p.iter_reduction_pct, 100 * (100 - 90) / 100)

    def test_performance_table_does_not_mix_stop_runs(self):
        rows = []
        for stop, it in (("case3_1e-5", 10), ("case3_1e-8", 1000)):
            for alg in ("FBM", "Tseng", "Tseng_LS", "RFBSM", "IRFBSM", "IRFBSM_relaxed_mu"):
                rows.append(dict(stop_run=stop, algorithm=alg, iterations=it, stop_met=True, official=True,
                                 zero_iteration_stop=False, status="stopped", cpu_seconds_median=1., wall_seconds_median=1.,
                                 n_B_total=1, n_prox_total=1, n_B=1, n_prox=1, r_vi_raw=0., r_feas_raw=0.,
                                 objective_gap_raw=0., objective_gap_portfolio=0., dist_to_ref=0.,
                                 projection_correction_norm=0., projection_seconds=0., r_feas_portfolio=0., r_vi_portfolio=0.))
        t = performance_table(pd.DataFrame(rows), "case3_1e-5")
        self.assertTrue((t.iter_mean == 10).all())
        self.assertTrue((t.n_windows == 1).all())


if __name__ == "__main__":
    unittest.main()
