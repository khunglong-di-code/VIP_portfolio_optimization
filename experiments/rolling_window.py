"""Lịch rolling window theo Sơn: train 60 tháng, test 12 tháng, stride 12 tháng.

Dữ liệu đầu vào 1971-07..2006-06, OOS 1976-07..2006-06, 30 cửa sổ:
    W1:  train 1971-07..1976-06, test 1976-07..1977-06
    W30: train 2000-07..2005-06, test 2005-07..2006-06
Chỉ dùng tháng lịch thật; không tạo tháng giả. Dữ liệu test chỉ dùng để tính
lợi suất ngoài mẫu, không đi vào gradient, rho, L hay tham số thuật toán.
"""
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Window:
    window_id: str
    train_start: str
    train_end: str
    test_start: str
    test_end: str


def make_windows(first_train="1971-07", last_test="2006-06", train_months=60, test_months=12, stride=12):
    start = pd.Period(first_train, "M")
    last = pd.Period(last_test, "M")
    windows = []
    while True:
        tr_end = start + train_months - 1
        te_start, te_end = tr_end + 1, tr_end + test_months
        if te_end > last:
            break
        windows.append(Window(f"W{len(windows) + 1}", str(start), str(tr_end), str(te_start), str(te_end)))
        start = start + stride
    return windows


def slice_window(returns, w, missing_mask=None):
    """Cắt R_train/R_test; kiểm tra đủ tháng liên tiếp và train trước test."""
    tr_idx = pd.period_range(w.train_start, w.train_end, freq="M")
    te_idx = pd.period_range(w.test_start, w.test_end, freq="M")
    if tr_idx[-1] >= te_idx[0]:
        raise ValueError("Train phải kết thúc trước test.")
    missing = [p for p in tr_idx.append(te_idx) if p not in returns.index]
    if missing:
        raise ValueError(f"{w.window_id}: thiếu tháng {missing[:3]}.")
    out = dict(R_train=returns.loc[tr_idx].to_numpy(copy=True), R_test=returns.loc[te_idx].to_numpy(copy=True),
               train_months=[str(p) for p in tr_idx], test_months=[str(p) for p in te_idx])
    if missing_mask is not None:
        out["filled_train"] = int(missing_mask.loc[tr_idx].values.sum())
        out["filled_test"] = int(missing_mask.loc[te_idx].values.sum())
    return out
