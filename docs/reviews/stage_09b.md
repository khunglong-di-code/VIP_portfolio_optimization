# Giai đoạn 9B — Chuẩn hóa bảng và hình

Trạng thái: **REVIEW**. Generator `experiments/stage9b_assets.py` → `report_assets/` (3.2 MB). Không chạy solver, không sửa `results/`.

## 1. Đầu ra
- Bảng chính 13 (T01 tham số; T02 ví dụ số; T03/T04 hiệu năng FF48/FF100; T05 ghép cặp; T06 ba tiêu chuẩn dừng; T07 hai mức tol; T08 c,p; T09/T10 tài chính; T11 kiểm định; T12 chi phí; T13 dữ liệu thiếu), mỗi bảng CSV + TeX.
- Hình chính 12 (H01 phần dư ví dụ số; H02/H03 số vòng; H04/H05 % giảm vòng 30 cửa sổ; H06 gamma; H07 heatmap c,p; H08 wealth; H09 risk–return; H10 CI Δm/σ; H11 chi phí; H12 dữ liệu thiếu), PDF + PNG 300 dpi.
- Phụ lục: 11 bảng (A01–A02 vòng theo cửa sổ; A03 từng case/tol; A04 lời gọi toán tử; A05 KKT/tham chiếu; A06 lưới c,p; A07 dừng sớm; A08 timing FF100 có chú thích; A09 sentinel/universe; A10 độ dài khối; A11 ghép cặp theo cửa sổ) + 3 hình (PH01 phần dư danh mục; PH02 p theo độ dài khối; PH03 wealth ròng).
- `summaries/key_results.md`, `summaries/table_figure_index.md`, `README.md`, `manifest.json` (nguồn + SHA-256).

## 2. Quy ước và đính chính áp dụng
- Tên thống nhất; SA-IFB không có trong bảng/hình. Ví dụ số GĐ3 dùng bước khác danh mục (ghi trong T01).
- Bảng hiệu năng tách n_B/n_prox chính và n_B tổng (kể cả kiểm tra dừng); IRFBSM 2 B + 1 prox chính, ≈3 B + 2 prox tổng (A04).
- T04 không có cột thời gian; timing FF100 chỉ ở A08 kèm chú thích. T05 tách TB/TV/ĐLC/min/max.
- T12 ghi GMV/S-GMV đổi thứ hạng ở FF100 50 bps; công thức phí ghi là quy ước xấp xỉ, không nêu cận sai số. m/σ ghi rõ không trừ lãi suất phi rủi ro; không khẳng định hội tụ lý thuyết hay tính thưa do ℓ1.
- Hình: cửa sổ đại diện W1/W15/W30 và bài toán ví dụ số chọn trước từ GĐ3/GĐ6; % giảm vẽ đủ 30 cửa sổ; heatmap thang màu đối xứng quanh 0.

## 3. Kiểm tra
- 191 test OK (186 cũ + 5 mới `tests/test_stage9b.py`), log `docs/reviews/stage_09b_tests.txt`: mọi ô TeX tái tạo đúng từ CSV (định dạng ghi trong specs); số cột/ngoặc/booktabs; giá trị chính đối chiếu trực tiếp nguồn gốc (T05 vs table6_paired_by_window, T09 vs 8B, n_B/n_prox T03 vs runs.csv); đính chính 9A có mặt; không SA-IFB; PNG ≥ 300 dpi, đủ PDF.
- Đã xem trực quan các hình H01, H02, H06, H10, H12 và sửa chồng nhãn/legend (legend ra ngoài, nhãn trục trùng).
- Chưa biên dịch LaTeX thật (máy không có TeX); cần kiểm tra lại khi chèn vào đồ án.

## 4. Vấn đề cần người dùng quyết định
- Gói tiếng Việt cho LaTeX (vietnam/babel hay XeLaTeX) và kích thước bảng rộng (đang dùng resizebox cho bảng > 7 cột).
- Giữ H02/H03 dạng boxplot hay chuyển thành bảng; có cần hình wealth riêng cho 6 thuật toán không (hiện không vẽ vì trùng nghiệm).
- Tài liệu còn thiếu như 9A mục 4.

ĐANG CHỜ DUYỆT PHẦN 9B. TÔI CHƯA TRIỂN KHAI PHẦN 9C.
