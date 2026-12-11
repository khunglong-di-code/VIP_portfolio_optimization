# Giai đoạn 10 — Cập nhật Chương 3 theo kết quả B2

**Trạng thái REVIEW · 2026-12-12**

## Phạm vi và nguồn

Theo yêu cầu của người dùng, cập nhật nội dung đồ án từ lượt B2 đã hoàn tất. Đối chiếu trực tiếp Brodie và cộng sự, mục 3, mục 4.1 và các hệ (11)–(16) trong phụ lục, cùng Chương 3 của Nguyễn Thế Sơn, đặc biệt tr. 41–42 và các bảng kiểm định của hai bộ dữ liệu. Dùng phương án w_pos đã duyệt. Chương 3 mô tả lưới 20 giá trị của Sơn và lý do đồ án giữ lambda cố định trong mô hình không bán khống. Chi tiết thuật toán, tham số kiểm định và chẩn đoán được lưu trong [báo cáo B2](stage_10_b2.md).

Phần hiệu năng giữ kết quả sáu thuật toán từ GĐ6–7 và hai tiêu chuẩn dừng của bản trước. Phần tài chính dùng ba danh mục Our Alg., Brodie’s Alg. và Naive (1/N) từ [lượt B2 chính](../../results/stage10_b2_final_20261211/), trên FF48 và FF100. Phần độ nhạy dữ liệu thiếu trình bày nghiệm tham chiếu của mô hình từ khảo sát đã có. Phần chính và phụ lục đang sử dụng đã loại bảng, hình, kiểm định và nhận xét về GMV, IVP, S-GMV. Ví dụ số tổng hợp và tiêu chuẩn chỉ dựa trên tính khả thi nằm trong lưu trữ lịch sử.

## Tài liệu và đầu ra

- Cập nhật [Chương 3 LaTeX](../../report_assets/chapter3.tex), [Chương 3 Markdown](../../report_assets/chapter3.md) và bộ 16 bảng, 8 hình được tham chiếu. Hình tài sản tích lũy và bảng tài chính dùng số liệu B2. Bảng năm năm và mọi mức phí 0/10/25/50 bps được dựng lại từ CSV.
- Nối [bản thảo chính](../../Báo_cáo_đồ_án_2/main.tex) vào chương nguồn thay cho bản chương cũ có thiết lập khác. Thêm [phụ lục](../../report_assets/chapter3_appendix.tex) với bảy bảng được chọn, có bảng KKT của Brodie. Đồng bộ giới thiệu và mục tài liệu tham khảo.
- Sửa ba script sinh bảng, hình và Markdown, cùng [README](../../report_assets/README.md) và danh sách nguồn bảng. Các solver, dữ liệu gốc, kết quả số và bộ tài nguyên 9B được giữ để tái lập lịch sử.

## Nghiệm thu

```bash
.venv/bin/python -B experiments/chapter3_tables.py
.venv/bin/python -B experiments/chapter3_figures.py
.venv/bin/python -B experiments/chapter3_markdown.py
.venv/bin/python -B -m unittest discover -s tests -p 'test_stage9b.py' -v
git diff --check
```

Năm kiểm thử tài nguyên đã qua, 0 fail/error/skip. Kiểm tra cấu trúc trên cây gồm 34 tệp LaTeX, trong đó 25 tệp thuộc chương và phụ lục, xác nhận đủ đường dẫn, nhãn, khóa trích dẫn và tám hình. Kiểm tra bảng tài chính, bảng thời kỳ, chi phí và kiểm định khớp CSV B2 trên cả FF48/FF100. Xác minh lại 250 hash nguồn của B2. Không chạy lại thí nghiệm sáu thuật toán. Máy thiếu trình biên dịch LaTeX nên chưa xác nhận bố cục PDF. Lệnh biên dịch trên môi trường có TeX và hỗ trợ tiếng Việt được ghi trong README.

Có thể duyệt bản nội dung và các bảng hiện hành từ Markdown, sau đó rà bố cục PDF khi có môi trường TeX.

ĐANG CHỜ DUYỆT BẢN CẬP NHẬT CHƯƠNG 3. Tôi chưa triển khai giai đoạn tiếp theo.
