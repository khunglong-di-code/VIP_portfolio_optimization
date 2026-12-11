"""Đọc, làm sạch và lập manifest dữ liệu Fama–French tháng (Giai đoạn 4).

Chính sách đã duyệt (2026-12-11): mã thiếu -99.99/-999/NaN được điền 0 (lợi suất
0%) trước khi chia 100; giữ nguyên universe. Không sửa file gốc. Mọi ô đã điền
được đếm theo cột và ghi vào manifest.
"""
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

DATASETS = {
    "FF10": ("Data/FF10_AVG_Value_Weighted_Returns_Monthly.xlsx", 10),
    "FF48": ("Data/FF48_AVG_Value_Weighted_Returns_Monthly.xlsx", 48),
    "FF100": ("Data/FF100_AVG_Value_Weighted_Returns_Monthly.xlsx", 100),
}
SENTINELS = (-99.99, -999.0)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _missing_mask(values):
    mask = ~np.isfinite(values)
    for s in SENTINELS:
        mask |= np.isclose(values, s, rtol=0, atol=1e-9)
    return mask


def load_dataset(name, root="."):
    """Trả về (returns_decimal DataFrame index=tháng, missing_mask DataFrame, info)."""
    rel, n_assets = DATASETS[name]
    path = Path(root) / rel
    raw = pd.read_excel(path)
    if raw.shape[1] != n_assets + 1:
        raise ValueError(f"{name}: cần {n_assets}+1 cột, có {raw.shape[1]}.")
    dates = pd.to_datetime(raw.iloc[:, 0].astype(int).astype(str), format="%Y%m").dt.to_period("M")
    if dates.duplicated().any():
        raise ValueError(f"{name}: tháng trùng lặp.")
    if not dates.is_monotonic_increasing:
        raise ValueError(f"{name}: tháng không tăng dần.")
    expected = pd.period_range(dates.iloc[0], dates.iloc[-1], freq="M")
    if len(expected) != len(dates):
        raise ValueError(f"{name}: thiếu tháng trong chuỗi thời gian.")
    columns = [str(c).strip() for c in raw.columns[1:]]
    if len(set(columns)) != len(columns):
        raise ValueError(f"{name}: tên tài sản trùng lặp.")
    values = raw.iloc[:, 1:].to_numpy(dtype=float)
    missing = _missing_mask(values)
    observed = values[~missing]
    if observed.size and (observed.min() < -100 or np.abs(observed).max() > 1000):
        raise ValueError(f"{name}: giá trị ngoài miền lợi suất % hợp lệ.")
    filled = np.where(missing, 0.0, values) / 100.0  # % -> decimal đúng một lần
    returns = pd.DataFrame(filled, index=pd.PeriodIndex(dates, freq="M"), columns=columns)
    mask = pd.DataFrame(missing, index=returns.index, columns=columns)
    info = dict(dataset=name, path=rel, sha256=sha256(path), n_assets=n_assets,
                first_month=str(returns.index[0]), last_month=str(returns.index[-1]),
                n_months=len(returns), unit_source="percent", unit_used="decimal (/100 once)",
                missing_policy="fill_zero (approved 2026-12-11)",
                missing_cells_total=int(missing.sum()))
    return returns, mask, info


def missing_summary(mask, start, end):
    """Số ô đã điền 0 theo cột trong [start, end] (tháng, bao gồm hai đầu)."""
    sub = mask.loc[pd.Period(start, "M"):pd.Period(end, "M")]
    per_col = sub.sum()
    per_col = per_col[per_col > 0]
    return dict(start=start, end=end, cells=int(sub.values.sum()),
                columns={k: int(v) for k, v in per_col.items()})


def window(returns, train_start, train_end, test_start=None, test_end=None):
    """Cắt cửa sổ theo tháng lịch; kiểm tra số tháng liên tiếp, không chồng lấn."""
    tr = returns.loc[pd.Period(train_start, "M"):pd.Period(train_end, "M")]
    expected = len(pd.period_range(train_start, train_end, freq="M"))
    if len(tr) != expected:
        raise ValueError("Cửa sổ train thiếu tháng.")
    out = dict(R_train=tr.to_numpy(), train_months=[str(p) for p in tr.index])
    if test_start is not None:
        if pd.Period(test_start, "M") <= pd.Period(train_end, "M"):
            raise ValueError("test_start phải sau train_end.")
        te = returns.loc[pd.Period(test_start, "M"):pd.Period(test_end, "M")]
        if len(te) != len(pd.period_range(test_start, test_end, freq="M")):
            raise ValueError("Cửa sổ test thiếu tháng.")
        out.update(R_test=te.to_numpy(), test_months=[str(p) for p in te.index])
    return out
