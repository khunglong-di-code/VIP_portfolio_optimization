"""Dữ liệu và cửa sổ trượt cho đợt NEW (D1: universe chỉ từ train).

Tái sử dụng loader/cửa sổ đã kiểm chứng ở experiments/; không sửa chúng.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

from experiments.portfolio_data import load_dataset
from experiments.rolling_window import make_windows


def windows(rolling):
    return make_windows(rolling["first_train"], rolling["last_test"], rolling["train_months"],
                        rolling["test_months"], rolling["stride"])


@dataclass
class WindowData:
    dataset: str
    window_id: str
    train_start: str
    train_end: str
    test_start: str
    test_end: str
    assets_all: list          # toàn bộ cột của bộ dữ liệu, giữ thứ tự gốc
    assets: list              # universe của cửa sổ (D1)
    excluded: list            # tài sản bị loại vì có sentinel trong train
    R_train: np.ndarray       # T x N (chỉ universe)
    R_test: np.ndarray        # 12 x N (chỉ universe; sentinel test đã điền 0)
    test_months: list
    sentinel_train_all: int   # tổng ô sentinel trong train trên mọi tài sản
    sentinel_test_used: int   # ô sentinel trong test thuộc universe (điền 0)


def load(name, root):
    return load_dataset(name, root=root)


def slice_window(returns, mask, dataset, w):
    """D1: tài sản có bất kỳ sentinel nào trong 60 tháng train bị loại; chỉ dùng mask train.

    Dữ liệu test chỉ được cắt ra sau khi universe đã chốt; sentinel test của tài sản giữ lại
    đã được điền 0 bởi loader (đổi đơn vị một lần ở loader).
    """
    tr = pd.period_range(w.train_start, w.train_end, freq="M")
    te = pd.period_range(w.test_start, w.test_end, freq="M")
    if tr[-1] >= te[0] or len(tr) != 60 or len(te) != 12:
        raise ValueError(f"{w.window_id}: lịch train/test sai.")
    for p in tr.append(te):
        if p not in returns.index:
            raise ValueError(f"{w.window_id}: thiếu tháng {p}.")
    m_tr = mask.loc[tr]
    bad = m_tr.any(axis=0)
    assets = [c for c in returns.columns if not bad[c]]
    excluded = [c for c in returns.columns if bad[c]]
    return WindowData(dataset, w.window_id, w.train_start, w.train_end, w.test_start, w.test_end,
                      list(returns.columns), assets, excluded,
                      returns.loc[tr, assets].to_numpy(copy=True), returns.loc[te, assets].to_numpy(copy=True),
                      [str(p) for p in te], int(m_tr.values.sum()), int(mask.loc[te, assets].values.sum()))
