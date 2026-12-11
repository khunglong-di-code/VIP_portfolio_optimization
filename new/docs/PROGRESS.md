# PROGRESS — đợt NEW

| GĐ | Nội dung | Trạng thái |
|---|---|---|
| 1 | Chuẩn hóa, thiết lập, pilot W01 | Người dùng phê duyệt (2026-12-12) |
| 2 | Thực nghiệm chính FF48, FF100 | Người dùng phê duyệt (2026-12-12) |
| 3 | Kiểm định, kinh tế, độ nhạy | Người dùng phê duyệt có điều kiện (2026-12-12; JK–Memmel BLOCKED) |
| 4 | Viết Chương 3 | REVIEW (bản thảo) |

## GĐ1 — 2026-12-12
- Tạo `new/` (khung), sao chép kế hoạch, `configs/experiment.json` (nháp, khóa PENDING:Dk), `src/build_input_manifest.py`, `data/input_manifest.json`.
- Chẩn đoán: J_{γA}=P_C chính xác (P_C∘prox của Sơn lệch 4.8e−3); run GĐ6–7 cũ khớp giao thức; Naive của Sơn không tái lập được trên dữ liệu hiện có; utility Sơn = m_p−σ_p² theo giai đoạn, toàn kỳ = TB 6 giai đoạn; FF100 điền 0 nhận tới 45% tỷ trọng (9/30 cửa sổ, gồm W30); thiếu PDF JK/Memmel; máy lai P/E-core.
- Quyết định chờ duyệt: D1–D12 trong `docs/stage_01.md` mục 5.
- Lệnh: `.venv/bin/python -B new/src/build_input_manifest.py`. Chưa chạy solver/pilot.
- D1–D12 được người dùng duyệt theo khuyến nghị (2026-12-12); ghi vào `configs/experiment.json` (thêm `solver_params`).
- Pilot W01: `results/pilot/pilot_W01_20261212/`. 24/24 lượt stop_met; `vip` 12/12 tối ưu; `successive` chỉ FBM tối ưu. c=0 trùng IRFBSM từng iterate; số vòng FF48 trùng GĐ6 (12/12); không rò rỉ; Brodie KKT ≤3.3e−13. Test mới 10 pass.
- Lệnh: `OPENBLAS_NUM_THREADS=1 .venv/bin/python -B -m new.src.pilot --run-id <mới>`; `.venv/bin/python -B -m unittest discover -s new/tests -t . -v`.

## GĐ2 — 2026-12-12
- Run `results/{FF48,FF100}/gd2_20261212/`: 720/720 stop_met, 0 max_iter/lỗi; vip 360/360 tối ưu; successive chỉ FBM (+1 IRFBSM FF100). Brodie KKT 60/60. FF48 số vòng trùng GĐ6 360/360. Không rò rỉ; đủ 360 tháng.
- IRMFBFM nới lỏng vs IRFBSM: giảm vòng TB 5.2/6.8% (FF48 succ/vip, 30/0/0), 3.7/5.9% (FF100, 29/0/1, thua W6).
- Bảng T01–T05, T10–T13; hình H01–H04 (`report_assets/`). Chi tiết `docs/stage_02.md`. Test 195 cũ + 10 mới pass.
- Lệnh: `.venv/bin/python -B -m new.src.run_main --run-id <mới> --workers 4`; `.venv/bin/python -B -m new.src.report_gd2 --run-id <run>`.

## GĐ3 — 2026-12-12
- Không chạy lại 720 lượt GĐ2. Cấu hình `configs/gd3.json` (experiment.json giữ nguyên). Turnover chính = giao dịch có trôi giá (chỉ dẫn GĐ3); VQ mục tiêu (3.1) báo song song.
- LW Boot-TS (đã đối chiếu WP320): 8/8 cặp p=0.30–0.94, không bác bỏ H0. JK–Memmel BLOCKED (thiếu PDF).
- VQ TB: FF48 32.3% (Naive 5.9%), FF100 55.1% (Naive 4.5%). U toàn kỳ mô hình < Naive: FF48 −9.0%/−10.1%, FF100 −1.3%/−3.1% (gross/net).
- Độ nhạy 420 lượt (300 mới): vòng giảm theo c (c=1: −11.4%/−10.3%), lợi ích mất dần khi p tăng (p=3: ~0.1%); tất cả tối ưu; nhóm A. γ ổn định sau ≤10 vòng.
- Bảng T06–T09, T14–T19, S01–S02; hình H05–H06. Test 195 + 20 pass. Chi tiết `docs/stage_03.md`.

## GĐ4 — 2026-12-12 (REVIEW)
- Bản thảo `report_assets/chapter3.tex` (chỉ nội dung chương; `\input{tables/...}`, `figures/*.pdf`, nhãn tab:T01–T19, S01–S02, fig:H01–H06) và `report_assets/chapter3.md` (sinh từ .tex, bảng lấy từ CSV, hình PNG). Không chạy thực nghiệm mới.
- JK–Memmel: vẫn BLOCKED (không có PDF trong `reference/`); chương có ô đánh dấu [CHỜ BỔ SUNG]. Mô tả LW tách phương pháp gốc với điều chỉnh cài đặt (chặn giá trị kỳ dị VAR(1) ở 0,97; lợi suất thô; K=1000).
- Ghi chú bảng T03/T05/T11/T13: bỏ chi tiết mã/máy (process_time, tên CPU) trong `src/report_gd2.py` và trong 4 file .tex tương ứng (thay chuỗi, không chạy lại báo cáo GĐ2). Không nhắc tên tác giả đồ án tham chiếu trong chương.
- Chưa biên dịch LaTeX (máy không có TeX); bảng chứa ký tự Unicode cần XeLaTeX/LuaLaTeX.
