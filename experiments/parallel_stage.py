"""Chạy song song runner GĐ6/GĐ7 theo cửa sổ (mỗi worker một nhóm cửa sổ riêng).

    python -B -m experiments.parallel_stage --config configs/stage_07.json --run-id stage07_ff100_YYYYMMDD --workers 10

- Không sửa runner: dùng lại `prepare` (kiểm tra hash như --resume), `run_window`, `export`.
- Mỗi cửa sổ chỉ thuộc đúng một worker -> không ghi chồng checkpoint. Cấu hình đã có
  row.json được bỏ qua; có thể chạy lại lệnh này để tiếp tục sau gián đoạn.
- LƯU Ý: thời gian đo khi chạy song song chịu nhiễu tranh chấp tài nguyên; không so
  sánh trực tiếp với thời gian đo tuần tự. Số vòng lặp/trạng thái/kết quả không đổi.
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


def worker(args):
    config_path, run_id, window_ids, log_path = args
    from experiments import portfolio_stage6 as s6
    from experiments.portfolio_data import load_dataset
    from experiments.rolling_window import make_windows
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    root = Path("results") / run_id
    s6.prepare(root, config, config_path, resume=True)  # dừng nếu hash khác manifest
    windows = [w for w in make_windows() if w.window_id in window_ids]
    with open(log_path, "a", encoding="utf-8") as log:
        for ds in config["datasets"]:
            returns, mask, _ = load_dataset(ds)
            for w in windows:
                s6.run_window(root, config, ds, w, returns, mask, log=lambda m: (log.write(m + "\n"), log.flush()))
                log.write(f"[window-done] {ds} {w.window_id}\n")
                log.flush()
    return window_ids


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--log-dir", default=None)
    args = ap.parse_args(argv)
    from experiments import portfolio_stage6 as s6
    from experiments.portfolio_data import load_dataset
    from experiments.rolling_window import make_windows
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    root = Path("results") / args.run_id
    s6.prepare(root, config, args.config, resume=root.exists())
    windows = make_windows()
    # Chia vòng tròn theo thứ tự cửa sổ để cân bằng tải (cửa sổ sau thường nặng hơn).
    groups = [[w.window_id for w in windows[i::args.workers]] for i in range(args.workers)]
    log_dir = Path(args.log_dir or root / "worker_logs")
    log_dir.mkdir(parents=True, exist_ok=True)
    jobs = [(args.config, args.run_id, g, str(log_dir / f"worker_{i:02d}.log")) for i, g in enumerate(groups) if g]
    with ProcessPoolExecutor(max_workers=len(jobs)) as ex:
        for done in ex.map(worker, jobs):
            print("[worker-done]", ",".join(done), flush=True)
    returns_by_ds = {ds: load_dataset(ds)[0] for ds in config["datasets"]}
    n, expected = s6.export(root, config, windows, returns_by_ds)
    print(f"[done] {n}/{expected} cấu hình", flush=True)


if __name__ == "__main__":
    main()
