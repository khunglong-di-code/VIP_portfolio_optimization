# Đề xuất GĐ10 — Brodie's Alg. và kiểm định Ledoit–Wolf (2008) — CHỜ DUYỆT

Chưa lập trình, chưa chạy. Nguồn đã đọc trực tiếp:
- `reference/DATN_NguyenTheSon.pdf`: Chương 3, tr. 41–42 (thiết lập), Bảng 3.7 và 3.19.
- `reference/Brodie2009_arXiv0708.0046v3.pdf`: bản arXiv v3, tải từ arxiv.org. Bản PNAS 2009 không có trong máy.
- `reference/LedoitWolf2008_IEW_WP320.pdf`: working paper IEW No. 320, bản trước khi in trên JEF 2008.

## 1. Kết quả đối chiếu tài liệu

### 1.1 Mô hình của Brodie
Brodie dùng mô hình (2)–(4):

min ‖ρ1_T − Rw‖² + τ‖w‖₁, với ràng buộc w'μ̂ = ρ và w'1 = 1.

- Mô hình **không có ràng buộc w ≥ 0**.
- Hệ số 1/T được gộp vào τ. Đổi sang ký hiệu của Sơn: τ = T·λ.
- ρ được lấy bằng lợi suất 1/N của 5 năm trước, giống quy ước của chúng ta.

### 1.2 Quan hệ giữa ℓ1 và không bán khống
Brodie (5) chứng minh rằng dưới ràng buộc 1'w = 1:

τ‖w‖₁ = 2τ Σ_{w_i<0} |w_i| + τ

Tức là chuẩn ℓ1 **tương đương một phạt vị thế bán khống**. Hệ quả:
- Khi thêm ràng buộc w ≥ 0, ℓ1 trở thành hằng số. Đây là trường hợp của mô hình (1.9) đang dùng.
- Nghiệm không bán khống w_pos là nghiệm của (2) với mọi τ ≥ τ₀. Nó trùng với nghiệm Markowitz không bán khống, cũng chính là bài toán Our Alg. đang giải.

**Hệ quả quan trọng:** nếu áp đặt x ≥ 0 cho Brodie như Sơn mô tả ("tất cả các phương pháp đều được giải trên cùng một tập ràng buộc"), Brodie's Alg. sẽ cho **cùng danh mục** với Our Alg., chỉ khác ở sai số dung sai. Khi đó việc chọn λ không còn tác dụng, và so sánh tài chính trở nên vô nghĩa.

### 1.3 Thuật toán
Phụ lục của Brodie mô tả LARS/homotopy có ràng buộc A w = a, với A = [1'; μ̂'] và a = [1; ρ]:
- **Giai đoạn ε, hệ (16):** tìm điểm gãy đầu tiên τ₀ trên tập khả thi.
- **Giai đoạn nhân tử Lagrange, hệ (17)–(20):** đi từ điểm gãy này sang điểm gãy khác. Tại mỗi điểm gãy, giải

  [R_J'R_J  A_J'; A_J  0] · [u_J; s] = [sgn(b̃_J); 0]

  với b̃ = R'(y − Rw) + A'λ.
- Nghiệm là hàm tuyến tính từng khúc theo τ. Vì vậy một lần chạy cho nghiệm **chính xác** tại mọi τ trên lưới.

### 1.4 Cách chọn tham số
- **Brodie** không chọn τ theo Sharpe. Tác giả chọn theo tiêu chí trên tập huấn luyện:
  - w_pos;
  - đúng K tài sản;
  - hoặc một khoảng K, lấy nghiệm có objective (1) nhỏ nhất, hòa thì lấy nghiệm có ‖·‖₁ nhỏ nhất.
- **Sơn** chọn λ trong 20 giá trị logspace trên [1e-4, 5], "tối đa Sharpe trên dữ liệu trong mẫu". Sơn không nêu chi tiết cách chia validation.

**Rủi ro:** nếu tối đa m/σ trên chính 60 tháng dùng để fit, λ nhỏ cho phương sai trong mẫu nhỏ hơn. Khi đó tiêu chí gần như luôn chọn λ nhỏ nhất, tức là quá khớp.

### 1.5 Ledoit–Wolf 2008, phương pháp Boot-TS
Kiểm định so sánh Δ = SR_i − SR_n. Đặt v = (μ_i, μ_n, γ_i, γ_n), trong đó γ là moment bậc hai không quy tâm.
- **Hàm và sai số chuẩn:**
  - f(a,b,c,d) = a/√(c−a²) − b/√(d−b²), công thức (2).
  - s(Δ̂) = √(∇f' Ψ̂ ∇f / T), công thức (5).
- **Ψ̂ cho dữ liệu gốc:** dùng kernel QS có tiền làm trắng (Andrews–Monahan 1992), có hệ số hiệu chỉnh T/(T−4).
- **Bootstrap:** dùng circular block bootstrap (Politis–Romano 1992) trên các cặp lợi suất, với khối cố định b.
  - Ψ̂* tính từ trung bình khối: ζ_j = b^{-1/2} Σ y*, Ψ̂* = (1/l) Σ ζζ'.
  - Thống kê bootstrap: d̃* = |Δ̂* − Δ̂| / s(Δ̂*).
  - p-value theo công thức (9): PV = (#{d̃* ≥ d} + 1)/(M + 1), với d = |Δ̂|/s(Δ̂).
  - Khoảng tin cậy theo công thức (7): Δ̂ ± z*_{|·|,1−α} · s(Δ̂).
- **Chọn b theo Algorithm 3.1:**
  - Fit VAR(1), rồi tạo K chuỗi giả bằng stationary bootstrap (Politis–Romano 1994) trên phần dư, khối trung bình 5.
  - Thử b ∈ {1, 2, 4, 6, 8, 10}.
  - Chọn b có độ phủ ước lượng ĝ(b) gần 1 − α nhất.
- **Tham số do tác giả khuyến nghị:** M = 4999 cho ứng dụng. K = 5000 là đủ, tối thiểu K = 1000.
- **Khác biệt với phương pháp hiện tại của chúng ta:**
  - Bootstrap 8C hiện tại không chuẩn hóa (không studentized), dùng b = 12 cố định và không có Ψ̂ HAC. Vì vậy nó **không phải** kiểm định LW.
  - LW dùng lợi suất vượt lãi suất phi rủi ro. Dữ liệu của chúng ta không có R_f, nên kiểm định sẽ chạy trên lợi suất thô, nhất quán với m/σ. Điều này cần ghi rõ.

## 2. Phương án đề xuất

### 2.1 Brodie's Alg. (khuyến nghị phương án B1)
| | B1 (khuyến nghị) | B2 (như Sơn mô tả) |
|---|---|---|
| Mô hình | Brodie gốc (2)–(4): ℓ1 và 2 đẳng thức, **cho phép bán khống** | (2)–(4) và x ≥ 0 |
| Hệ quả | Khác mô hình Our Alg.; λ có tác dụng thật (phạt bán khống) | Trùng danh mục Our Alg.; λ vô hiệu |
| Báo cáo | Ghi rõ hai phương pháp giải hai mô hình khác nhau | Chỉ dùng làm kiểm tra chéo |

**Triển khai B1** gồm module mới `experiments/brodie_lars.py`:
- **Đường nghiệm:** LARS có ràng buộc theo hệ (20) của Brodie, trên toàn đường τ.
- **Khởi tạo:** thay giai đoạn ε, hệ (16), bằng nghiệm chính xác tại τ_max = T·5 tính bằng CLARABEL. Từ nghiệm này lấy tập active J và nhân tử λ, rồi chạy homotopy giảm τ.
  - Lý do: cách này tránh số học bậc nhất theo ε nhưng vẫn cho cùng đường nghiệm.
  - Điểm khác với nguồn này sẽ được ghi rõ.
- **Lưới tham số:** 20 giá trị λ = logspace(−4, log10 5) như Sơn, với τ = Tλ. Nghiệm tại mỗi điểm lưới lấy bằng nội suy tuyến tính giữa hai điểm gãy, nên là nghiệm chính xác.
- **Kiểm chứng:**
  - Tại mọi điểm lưới: so với CLARABEL qua KKT, objective và tính khả thi.
  - Với λ ≥ λ₀: kiểm tra nghiệm trùng với nghiệm không bán khống tham chiếu của GĐ6–7.
  - Xử lý tie và suy biến bằng ngưỡng 1e-12, kèm kiểm tra KKT dự phòng.

**Chọn λ** dùng cùng lưới 20 giá trị; dữ liệu test không được dùng:
- **L1 (khuyến nghị):** validation theo thời gian trong 60 tháng train.
  - Fit trên 48 tháng đầu, đánh giá m/σ trên 12 tháng cuối, chọn λ*.
  - Sau đó fit lại trên đủ 60 tháng.
  - Đây là quy trình AGENTS mục 10 đã đề xuất.
- **L2 (tái lập đúng chữ của Sơn):** chọn λ tối đa m/σ trong mẫu 60 tháng.
  - Dự kiến gần như luôn chọn λ = 1e-4.
  - Báo cáo như độ nhạy, không phải kết quả chính.

**Hòa:** chọn λ lớn hơn, tức là ít bán khống hơn.

**Thông tin ghi lại** cho mỗi cửa sổ: λ*, số active, số short, tổng exposure âm, KKT.

### 2.2 Our Alg. và Naive
- **Our Alg.** = IRFBSM cải tiến (c = .5, p = 1.1), Case 3, tol 1e-5. Dùng **lại trọng số chính thức GĐ6–7**, không chạy lại.
- **Naive** = 1/N đã có sẵn.
- **Phạm vi:** chỉ FF48 và FF100, 30 cửa sổ, cùng quy ước đã duyệt:
  - lợi suất R_test·x, tái cân bằng hàng tháng;
  - m, σ, m/σ;
  - số active, wealth, turnover mục tiêu và giao dịch;
  - chi phí 0/10/25/50 bps.
- **Mở rộng cho Brodie** (có vị thế âm): turnover và chi phí tính trên L1 đầy đủ của cả vị thế âm.

### 2.3 Kiểm định
- **Cặp so sánh:** Our vs Brodie, Our vs Naive. Tổng 2 cặp × 2 dataset = 4 kiểm định.
- **JK–Memmel:** dùng lại hàm 8C, giữ nguyên công thức.
- **LW 2008 Boot-TS**, module mới `experiments/ledoit_wolf_2008.py`, viết bằng numpy/scipy vì máy không có statsmodels:
  - Ψ̂ dùng kernel QS có tiền làm trắng VAR(1), băng thông tự động Andrews (1991) với xấp xỉ AR(1), và hệ số T/(T−4).
  - Bootstrap studentized với Ψ̂* tính từ khối.
  - M = 4999, p-value theo (9), CI theo (7).
  - Chọn b theo Algorithm 3.1: VAR(1) và stationary bootstrap phần dư (khối trung bình 5), b ∈ {1, 2, 4, 6, 8, 10}, α = .05.
  - Đề xuất K = 1000 (mức tối thiểu tác giả cho phép) và M = 499 trong vòng hiệu chỉnh (như mô phỏng của LW), để giới hạn khoảng 3·10⁶ thống kê mỗi cặp.
  - Seed 20261211.
- **Unit test:**
  - ∇f khớp với sai phân hữu hạn.
  - Với b = 1, Ψ̂* bằng hiệp phương sai mẫu (chú thích 7 của LW).
  - Kiểm tra mô phỏng nhỏ dưới H0 (chuỗi i.i.d. giống nhau), tỷ lệ bác bỏ xấp xỉ α.
- **Đa kiểm định:** báo cáo p thô, kèm Holm trên 4 kiểm định của mỗi phương pháp.
- **Bootstrap khối cũ của 8C:** giữ trong lịch sử, không trình bày trong chương.

### 2.4 Sau khi chạy, cập nhật chương (chỉ khi được duyệt tiếp)
- **Loại khỏi chương và phụ lục:** GMV/IVP/S-GMV, ví dụ số tổng hợp (3.1), Case 2.
- **Giữ:** bảng hiệu năng 6 thuật toán, gồm Case 1 và Case 3.
- **Thêm:** các bảng OOS, wealth, turnover, chi phí và kiểm định cho ba phương pháp Our / Brodie / Naive.
- **Không xóa:** code và kết quả lịch sử.

## 3. Quyết định cần duyệt
1. Phương án mô hình Brodie: B1, cho phép bán khống (khuyến nghị), hay B2, có x ≥ 0 và trùng Our Alg.
2. Cách chọn λ: L1, validation 48/12 rồi fit lại (khuyến nghị), hay L2, Sharpe trong mẫu như Sơn. Hoặc chạy cả hai, với L2 làm độ nhạy.
3. Khởi tạo LARS bằng nghiệm QP tại τ_max thay cho giai đoạn ε.
4. LW: K = 1000, M_calib = 499, M = 4999, dùng lợi suất thô thay cho lợi suất vượt R_f.
5. Ước tính chi phí chạy: LARS khoảng vài giây mỗi cửa sổ; LW khoảng vài phút mỗi cặp. Tất cả chạy với ≤ 10 worker.

---
# Phụ lục: Đánh giá khả thi phương án B2 (người dùng chọn B2) — CHỜ DUYỆT

## A. Lập luận toán học
Bài toán B2 là P+: min Q(w) + τ‖w‖₁, với Aw = a và w ≥ 0, trong đó Q(w) = ‖ρ1 − Rw‖².
- Trên tập khả thi, ‖w‖₁ = 1, nên nghiệm không phụ thuộc τ.
- Vì vậy **đường homotopy theo τ suy biến thành một điểm**. Áp ràng buộc w ≥ 0 trực tiếp vào LARS (chạy đường theo τ) không có ý nghĩa.

Hướng triển khai **đúng với nguồn** là chiến lược w_pos của Brodie (mục 3 và mục 4.1):
- Brodie viết (5): ‖w‖₁ = 2Σ_{w_i<0}|w_i| + 1 dưới ràng buộc 1'w = 1. Đây là **phạt chính xác (exact penalty)** cho ràng buộc w ≥ 0.
- Gọi ν là nhân tử KKT của w ≥ 0 trong P+. Với mọi τ ≥ τ₀ := ‖ν‖_∞/2, nghiệm của bài toán Brodie (2)–(4) không ràng buộc dấu trùng nghiệm của P+.
  - Brodie phát biểu: "minimizer of (2)… for all τ larger than some critical value τ₀".
  - Brodie nói thêm rằng nghiệm này đạt được tại **điểm gãy có ràng buộc đầu tiên** w̃(τ₀) của LARS có ràng buộc: w̃(τ > τ₀) = w̃(τ₀).
- Do đó **Brodie's Alg. (B2) = thuật toán LARS có ràng buộc của Brodie, chạy giai đoạn ε, hệ (11)–(16), đến điểm gãy khả thi đầu tiên, và trả về w_pos.**
  - Không cần sửa công thức. Ràng buộc w ≥ 0 được đảm bảo nhờ tính chất phạt chính xác, không áp đặt từ ngoài.
  - Vẫn ghi rõ đây là "Brodie's Alg., quy tắc chọn w_pos (danh mục không bán khống)". Chỉ ghi "biến thể" nếu phải dùng phương án dự phòng ở mục C.
- Không dùng QP solver trong thuật toán. CLARABEL/SLSQP (nghiệm tham chiếu GĐ6–7) **chỉ dùng để kiểm chứng**.
- Bỏ đề xuất cũ "khởi tạo bằng QP tại τ_max", vì nó vi phạm yêu cầu của anh/chị.

## B. Triển khai `experiments/brodie_lars.py`
- **Số học bậc nhất theo ε:** mỗi đại lượng là cặp (giá trị bậc 0, giá trị bậc 1), so sánh theo thứ tự từ điển, có ngưỡng tương đối.
- **Mỗi điểm gãy:**
  - Tập J là các chỉ số đạt max |A'(a−Aw⁰) + ε(−A'Aw¹ + R'(y−Rw⁰))|.
  - Giải hệ (16), tính bước γ.
  - Dừng khi τ⁽⁰⁾ = 0, tức là tại điểm khả thi đầu tiên.
- **Chuẩn hóa:** dùng y = ρ1, R là dữ liệu train. Đặt R̃ = R/√T, nên τ khớp với λ của Sơn; nghiệm không đổi.
- **Kiểm tra sau khi chạy:**
  - w ≥ −1e-12, |Aw − a| ≤ 1e-10;
  - KKT của P+ với nhân tử suy ra từ tập active;
  - ‖w − x_ref‖ và chênh lệch objective so với nghiệm tham chiếu đã duyệt.
- **Đếm:** số điểm gãy, kích thước hệ tuyến tính, thời gian.
- **Unit test:**
  - Ví dụ nhỏ có nghiệm tay.
  - Bài toán không ràng buộc dấu, với τ lớn, cho nghiệm không âm.
  - Kiểm tra chéo trên W1 FF48 và FF100.

## C. Rủi ro và cách xử lý
1. **Suy biến ở bậc 0:** A chỉ có 2 hàng, nên nhiều chỉ số hòa nhau. Bậc 1 dùng để phá hòa.
   - Brodie cũng lưu ý trường hợp nhiều thành phần cùng vào tập active, phải chọn đúng.
   - Nếu vẫn hòa, chọn thành phần vào theo nguyên tắc chọn chỉ số nhỏ nhất (kiểu quy tắc Bland), rồi kiểm tra KKT.
2. **R'R suy biến ở FF100** (rank 60 < 100): hệ (16) chỉ dùng các cột của J, và |J| ≤ 60 khi hệ khả nghịch. GĐ7 đã xác nhận nghiệm duy nhất ở cả 30 cửa sổ.
3. **Phương án dự phòng (cần duyệt riêng):** nếu giai đoạn ε thất bại ở một cửa sổ (KKT > 1e-8), **không thay bằng QP**.
   - Thay vào đó dùng **biến thể Brodie có ràng buộc không bán khống**: homotopy theo hệ (20), tập active có thêm điều kiện w_i ≥ 0.
   - Cửa sổ đó được ghi nhãn biến thể, kèm lý do.
4. **Thời gian:** ước lượng tối đa vài trăm điểm gãy, mỗi điểm giải hệ ≤ 62×62. Chi phí không đáng kể.

## D. Kết quả dự kiến và kiểm định suy biến
Đo thử trên dữ liệu đã có, chỉ đọc, không chạy solver. Our Alg. (Case 3 tol 1e-5) so với nghiệm tham chiếu chính xác:

| | max‖Δx‖₁ theo cửa sổ | max\|Δr\| tháng | m/σ Our | m/σ ref | JK z (p) | tương quan |
|---|---|---|---|---|---|---|
| FF48 | 0.0103 | 3.2e-4 | 1.02172 | 1.02181 | −0.23 (0.82) | 0.999998 |
| FF100 | 0.0469 | 1.2e-3 | 1.05813 | 1.05787 | 0.21 (0.84) | 0.99998 |

- Nếu Brodie khớp nghiệm chính xác, hai chuỗi lợi suất **gần trùng nhưng không trùng**. Chênh lệch chỉ do dung sai 1e-5 của Our Alg.
- Kiểm định JK vẫn tính được, cho p khoảng 0.8.
- **Quy tắc xử lý suy biến**, cố định trước khi chạy:
  - (i) Nếu max_t |r_our − r_brodie| ≤ 1e-12 hoặc Δ̂ = s(Δ̂) = 0: ghi "**hai chuỗi trùng nhau — không thực hiện kiểm định**", p = NA, không gán p tùy ý.
  - (ii) Nếu chuỗi khác nhau nhưng tương quan ≥ 0.9999 (ví dụ trên): vẫn báo p của JK và LW. Kèm chú thích rằng khác biệt bắt nguồn từ sai số tối ưu của hai bộ giải trên **cùng một bài toán**, không phải khác biệt phương pháp danh mục.
  - (iii) LW: nếu s(Δ̂*) = 0 ở một mẫu bootstrap, mẫu đó bị loại khỏi tử số và mẫu số của (9). Số mẫu bị loại được báo cáo. Nếu quá 1% mẫu bị loại, chuyển sang quy tắc (i).
- Our vs Naive không suy biến.
- Tham số LW giữ như đã đề xuất: K = 1000, M_calib = 499, M = 4999, α = .05, b ∈ {1,2,4,6,8,10}, seed 20261211, lợi suất thô.
