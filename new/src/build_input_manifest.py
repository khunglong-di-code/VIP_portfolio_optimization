"""GĐ1 (new): ghi manifest đầu vào chỉ đọc cho FF48/FF100.

Chạy từ gốc repository:
    .venv/bin/python -B new/src/build_input_manifest.py
Không sửa file gốc trong Data/; chỉ ghi new/data/input_manifest.json.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from experiments.portfolio_data import load_dataset  # noqa: E402  (tái sử dụng loader đã kiểm chứng)
from experiments.rolling_window import make_windows, slice_window  # noqa: E402


def main():
    windows = make_windows("1971-07", "2006-06", 60, 12, 12)
    out = {"stage": "new-GD1", "note": "Read-only manifest; sentinel -99.99/-999/NaN detected by experiments.portfolio_data._missing_mask. Policy pending approval in GD1.", "datasets": {}}
    for name in ("FF48", "FF100"):
        R, mask, info = load_dataset(name, root=ROOT)
        per_window = []
        for w in windows:
            s = slice_window(R, w, mask)
            tr = mask.loc[w.train_start:w.train_end]
            te = mask.loc[w.test_start:w.test_end]
            per_window.append(dict(
                window_id=w.window_id, train_start=w.train_start, train_end=w.train_end,
                test_start=w.test_start, test_end=w.test_end,
                sentinel_train=s["filled_train"], sentinel_test=s["filled_test"],
                assets_sentinel_train=[c for c in mask.columns if tr[c].any()],
                assets_sentinel_test=[c for c in mask.columns if te[c].any()],
            ))
        study = mask.loc["1971-07":"2006-06"]
        info.update(
            source="Kenneth French Data Library (file snapshot in Data/, not re-downloaded)",
            return_type="value-weighted, monthly (per file name; AVG Value Weighted)",
            n_months_study=int(len(study)),
            sentinel_cells_study=int(study.values.sum()),
            sentinel_by_asset_study={c: int(v) for c, v in study.sum().items() if v},
            negative_100_not_sentinel=True,
            windows=per_window,
        )
        out["datasets"][name] = info
    dst = ROOT / "new" / "data" / "input_manifest.json"
    dst.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(dst)


if __name__ == "__main__":
    main()
