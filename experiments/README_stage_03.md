# Tái lập Giai đoạn 3

Chỉ dùng VI tổng hợp, không đọc Data/. Không cần cài dependency mới.

Chạy từ repo, chọn run-id mới nếu muốn đo lại; checkpoint của run hoàn tất được giữ nguyên:

```powershell
$env:PYTHONIOENCODING='utf-8'
python -B -m experiments.benchmark_vi --run-id stage03_new_run --phase smoke
python -B -m experiments.benchmark_vi --run-id stage03_new_run --phase development
if (-not (Test-Path -LiteralPath results/stage03_new_run/evaluation_selection_frozen.json)) {
    Copy-Item -LiteralPath results/stage03_new_run/selection.json -Destination results/stage03_new_run/evaluation_selection_frozen.json
}
python -B -m experiments.benchmark_vi --run-id stage03_new_run --phase evaluation
python -B -m experiments.analyze_vi --run-id stage03_new_run
python -B -m unittest discover -s tests -v
```

Không ghi đè evaluation_selection_frozen.json nếu đã có. Việc sao chép diễn ra **trước** evaluation; analyzer kiểm tra lựa chọn không thay đổi. Runner kiểm tra config/hash solver và generator khi resume. Không chỉnh config của một run đã bắt đầu; dùng run-id khác để thay cấu hình.

## Cấu hình và mô hình

- `configs/stage_03.json`: cấu hình khóa trước smoke; seed phát triển 11/29 tách khỏi seed đánh giá 101/202. Smoke N10/50; lưới phát triển N50; đánh giá N10/50/100/500; condition 10/100.
- Tuyến tính: M,Q là ma trận chéo dương, phổ M+Q từ 1 đến κ, B(x)=Qx+b, giải hệ chéo để có x_star, prox giải hệ chéo I+gamma M.
- l1: T chéo, sigma1=.05, sigma2=.1; phổ T.T T+2sigma2 I từ 1 đến κ. Dựng z theo KKT, kiểm tra nghiệm giải tích soft(T.T z,sigma1)/(T.T T+2sigma2 I).
- Case 3: tol=1e-5, strict=True, max_iter=10000, check_initial=True, feasibility=None, gamma_ref=1/L chung mỗi bài toán. Không thay API/default solver.
- Mu=.5, theta=.8, alpha=.1; c-grid tại p=2; p-grid tại c=.5/2; gamma0 L=.05/1/5. FBM/Tseng cố định .9/L, LS sigma=5/L; SA giữ dãy lũy thừa mặc định .99/1.1/3.
- Mỗi cấu hình có một lượt history riêng và 3 lượt timing không observer. Median timing gồm chi phí dừng; lịch sử CPU/error dùng observer scoped quanh ResidualTracker.evaluate, không thêm B/prox hoặc đổi công thức. Solver vẫn lưu history mặc định đã được duyệt; chưa phải phiên timing loại hết overhead nội bộ.
- Trên development, chọn c,p theo tỷ lệ đạt ngưỡng, rồi median wall ratio ghép cặp, iteration ratio và tie-break công bố trong config. Baseline IRFBSM có đối chứng tune gamma riêng trên development. Không sử dụng kết quả evaluation để chọn lại.

## Output

`results/<run-id>/` chứa config/manifest, checkpoint từng run, dữ liệu tổng hợp NPZ, kiểm tra KKT/prox/gradient/L, selection đóng băng, summary CSV, từng timing repeat CSV, lịch sử CSV UTF-8 nén gzip, bảng và hình PNG/PDF. Đọc history bằng `pandas.read_csv(path)` hoặc `gzip.open(path,'rt',encoding='utf-8')`.

Không tính thắng khi thiếu độ chính xác. Bảng paired chỉ tính speedup khi cả hai đạt ngưỡng; failure/max_iter vẫn có dòng và đếm mẫu số. Wall win/tie/loss có biên ±5% để mô tả nhiễu, không phải kiểm định thống kê; iteration tie là bằng chính xác. CPU=0 ở ca ngắn được giữ nguyên, phép chia không xác định để trống. Các đồ thị CPU lấy từ lượt history có overhead riêng, không dùng làm số liệu median timing.

Hai họ đều chéo và B cocoercive; kết quả không đại diện VI không cocoercive hoặc ma trận dense/tương quan. Nhóm A chỉ thỏa kiểm tra điều kiện gốc ở cận trên mu_eff, không phải chứng minh hội tụ cho biến thể mới. Không chuyển sang portfolio hoặc Giai đoạn 4 từ script này.
