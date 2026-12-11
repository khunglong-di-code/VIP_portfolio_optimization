# KẾ HOẠCH THỰC NGHIỆM ĐỒ ÁN 2 — NEW

## 0. Phạm vi và nguyên tắc

Tài liệu này là đặc tả triển khai cho Codex. Tham chiếu chính: `DATN_NguyenTheSon.pdf`, Chương 3 (trang in 40–58), mô hình (1.9), mục 1.2.3 và 2.2.1. Mục tiêu là tái lập giao thức và kiểu trình bày của Sơn, không ép kết quả số giống Sơn. Chỉ thay đổi những điểm cần thiết cho thuật toán nghiên cứu và những điều người dùng đã quyết định.

**Tên hiển thị thống nhất của thuật toán đề xuất: IRMFBFM nới lỏng.** Không dùng `Our Alg.` trong bảng, hình, caption hoặc nội dung đồ án. Tên kỹ thuật hiện tại `IRFBSM_relaxed_mu` có thể giữ trong code; ghi ánh xạ rõ ràng. Không đổi công thức vì đổi tên. Tên IRMFBFM nới lỏng là tên do người dùng lựa chọn; không tự suy diễn tên đầy đủ tiếng Anh.

Chỉ dùng FF48 và FF100. Không bán khống. Không đưa GMV, IVP, S-GMV, SA-IFB, ví dụ số tổng hợp, wealth, HHI, khảo sát dữ liệu thiếu hoặc tol=1e-8 vào đợt mới. Chỉ hai tiêu chuẩn dừng: **Sai số giữa hai xấp xỉ liên tiếp** và **Phần dư VIP**.

### 0.1. Cô lập đợt chạy mới

Toàn bộ code mới, dữ liệu đầu vào sao chép hoặc manifest tham chiếu chỉ đọc, cấu hình, test, log, kết quả, bảng, hình và chương thực nghiệm đều nằm trong `new/` ở gốc repository. Không sửa AGENTS.md gốc, code cũ, môi trường cũ hoặc kết quả lịch sử. Có thể đọc và sao chép module cũ vào `new/` khi cần; không ghi ngược. Tuân thủ chỉ dẫn AGENTS.md cấp trên nếu có. Không commit/push, cài dependency hoặc tải lại dữ liệu khi chưa được phép.

```text
new/
  AGENTS.md
  README.md
  configs/
    experiment.json
  data/
    input_manifest.json
  src/
    algorithms/
    portfolio.py
    rolling.py
    metrics.py
    statistics.py
  tests/
  results/
    pilot/
    FF48/
    FF100/
    statistics/
    economics/
    sensitivity/
  report_assets/
    tables/
    figures/
    chapter3.tex
    chapter3.md
    manifest.json
  docs/
    PROGRESS.md
    stage_01.md
    stage_02.md
    stage_03.md
    stage_04.md
  logs/
```

Đường dẫn trên là cấu trúc đích, không bắt buộc tạo module trùng chức năng. Dữ liệu và tài liệu gốc có thể đọc từ ngoài `new/`; mọi đầu ra phải ghi dưới `new/`. Không ghi đè run đã hoàn tất; dùng run-id và cấu hình hash. Cho phép tối đa 10 worker cho tác vụ độc lập, giới hạn BLAS/OpenMP một luồng/worker, checkpoint/resume. Không bắt buộc chạy lại toàn bộ tuần tự.

## 1. Thiết lập thực nghiệm

### 1.1. Dữ liệu và cửa sổ trượt

| Nội dung | Thiết lập |
|---|---|
| Nguồn | Kenneth French Data Library, ưu tiên đúng file hiện có |
| FF48 | 48 nhóm ngành |
| FF100 | 100 danh mục phân loại chéo quy mô và book-to-market; không gọi là 100 ngành |
| Tần suất | Lợi suất tháng |
| Dữ liệu cần dùng | 07/1971–06/2006 (420 tháng) |
| Huấn luyện | 60 tháng |
| Kiểm thử | 12 tháng kế tiếp |
| Bước trượt | 12 tháng |
| Cập nhật danh mục mục tiêu | Cuối tháng 6 hằng năm |
| Ngoài mẫu | 07/1976–06/2006, 360 tháng |
| Số cửa sổ | 30 mỗi bộ |

| Cửa sổ | Training | Testing |
|---|---|---|
| W01 | 07/1971–06/1976 | 07/1976–06/1977 |
| W02 | 07/1972–06/1977 | 07/1977–06/1978 |
| W30 | 07/2000–06/2005 | 07/2005–06/2006 |

Kiểm tra thứ tự tháng, tên cột, loại lợi suất (value/equal weighted), đơn vị phần trăm và chuyển về số thập phân đúng một lần. Ghi hash, tên file, loại dữ liệu, số ô sentinel theo từng cửa sổ. Chính sách cũ fill-zero đã được người dùng duyệt ở đợt cũ, nhưng không có bằng chứng Sơn dùng chính sách này; đề xuất giữ để nhất quán và xin xác nhận trong GĐ1. Không coi -100% là sentinel. Không dùng testing để chọn tài sản, tham số hoặc khởi tạo.

**Điểm cần chốt:** Sơn mô tả tái cân bằng hằng năm nhưng không nêu đầy đủ cách tính lợi suất tháng. Nếu không có code Sơn, đề xuất buy-and-hold trong 12 tháng, cập nhật trọng số theo giá, tái cân bằng cuối tháng 6; công thức lợi suất cố định trọng số hằng tháng là phương án khác, không được gọi là buy-and-hold. Trình bày hai phương án, xin duyệt một phương án trước khi chạy. Đối chiếu chuỗi Naive với bảng Sơn như kiểm tra chẩn đoán, không chỉnh dữ liệu để ép khớp.

### 1.2. Mô hình (1.9)

Với ma trận lợi suất training $R\in\mathbb R^{T\times N}$, $T=60$, đặt

$$\widehat\mu=R^\top\mathbf1_T/T,\qquad \rho=\widehat\mu^\top(\mathbf1_N/N).$$

$$\min_{x\in C} F(x)=\frac1T\|Rx-\rho\mathbf1_T\|_2^2+\lambda\|x\|_1,$$

$$C=\{x:\mathbf1_N^\top x=1,\ \widehat\mu^\top x=\rho,\ x\ge0\}.$$

Đặt $g(x)=\|Rx-\rho\mathbf1_T\|^2/T$, $h(x)=\lambda\|x\|_1+\iota_C(x)$, $A=\partial h$, $B=\nabla g$. Khi đó

$$B(x)=\frac2T R^\top(Rx-\rho\mathbf1_T),\qquad L=\frac2T\|R\|_2^2.$$

Trên C, $\|x\|_1=1$; do đó nghiệm tối ưu không phụ thuộc $\lambda$ và resolvent chính xác là $J_{\gamma A}=P_C$ cho mọi $\gamma>0$. Không tuyên bố chuẩn l1 trực tiếp tạo tính thưa. Mục 2.2.1 của Sơn viết $P_C\operatorname{prox}_{\gamma\lambda\|\cdot\|_1}$; phép hợp này không mặc nhiên bằng prox của tổng. Kiểm tra và báo cáo khác biệt, không sao chép công thức sai hoặc lặng lẽ thay toán tử. Giữ phép chiếu chính xác lên C đã kiểm chứng trong project cũ; đối chiếu với QP độc lập.

Nghiệm tham chiếu: tận dụng CVXPY/CLARABEL và SciPy/SLSQP hiện có, kiểm tra KKT, objective và feasibility; Sơn nêu quadprog ở phần môi trường, không đủ căn cứ để gọi OSQP là bộ giải của Sơn. Bộ giải tham chiếu không phải thuật toán đối chứng. Nếu cần đổi bộ giải, xin duyệt.

### 1.3. Các phương pháp

| Tên hiển thị | Vai trò |
|---|---|
| FBM | So sánh tính toán |
| MFBSM-Tseng | So sánh tính toán |
| MFBSM-Tseng-LS | So sánh tính toán |
| RFBSM | So sánh tính toán |
| IRFBSM | Thuật toán gốc, đối chứng trực tiếp |
| IRMFBFM nới lỏng | Thuật toán đề xuất |
| Brodie’s Alg. | Đối chứng danh mục, không bán khống |
| Naive (1/N) | Danh mục phân bổ đều, không có vòng lặp |

Brodie: đọc `Sparse and stable Markowitz portfolios.pdf` và Sơn trang in 41–42. Phải xác minh phương pháp LARS dưới ràng buộc không âm; nếu sửa thuật toán gốc, ghi rõ biến thể không bán khống. Không dùng một QP thông thường rồi đặt tên Brodie. Nếu cùng giải chính xác mô hình trên và nghiệm duy nhất, danh mục Brodie và IRMFBFM nới lỏng trùng nhau là kết quả hợp lệ. Nếu không triển khai được LARS có ràng buộc một cách có căn cứ, báo cáo blocker và dừng xin quyết định; không bịa kết quả.

Sơn không đưa Brodie vào bảng Case 3 (Bảng 3.5–3.6, 3.15–3.16). Với kế hoạch này, chỉ đưa Brodie vào bảng theo từng tiêu chuẩn dừng nếu có cách kiểm tra phù hợp và đã được duyệt; nếu không, ghi không áp dụng và so sánh danh mục Brodie tại nghiệm đạt chuẩn riêng, không gán số vòng hay thời gian giả.

### 1.4. Thuật toán và tham số

Công thức đề xuất giữ nguyên IRFBSM gốc, chỉ thay $\mu$ trong cập nhật cỡ bước bằng $\mu+\mu_k$:

$$w^k=x^k+\alpha(x^k-x^{k-1}),\quad y^k=J_{\gamma_k A}(w^k-\gamma_k B(w^k)),$$
$$x^{k+1}=(1-\theta)w^k+\theta y^k+\theta\gamma_k(B(w^k)-B(y^k)),$$
$$\gamma_{k+1}=\min\{\gamma_k,(\mu+\mu_k)\|w^k-y^k\|/\|B(w^k)-B(y^k)\|\}.$$

Nếu mẫu số bằng 0, giữ nguyên $\gamma_k$. Với code đánh chỉ số $k\ge1$, $\mu_k=c/(k+1)^p$, $c\ge0,p>1$. Nếu LaTeX bắt đầu $k=0$, dùng $c/(k+2)^p$ để khớp vòng đầu. IRFBSM gốc tương ứng $c=0$. Không clip tham số hoặc thay đổi công thức.

Điều kiện tham số gốc:
$$\frac{\theta(1-\mu^2)}{(2-\theta+\mu\theta)^2}+\frac{1-\theta}{\theta}>\frac{\alpha(1+\alpha)}{(1-\alpha)^2}.$$

Bảng tham số dự kiến từ đợt trước, xác nhận code ở GĐ1:

| Thuật toán | Tham số |
|---|---|
| FBM | $\gamma=1.99/L$ |
| MFBSM-Tseng | $\gamma=0.99/L$ |
| MFBSM-Tseng-LS | $\sigma=5/L,\mu=0.9,\beta=0.5$, tối đa 60 backtrack |
| RFBSM | $\gamma_0=1/L,\theta=0.8,\mu=0.5$ |
| IRFBSM | Như RFBSM, thêm $\alpha=0.1$ |
| IRMFBFM nới lỏng | Như IRFBSM, thêm $c=0.5,p=1.1$ |
| Brodie | Theo phương án có căn cứ được duyệt |

Khởi tạo dự kiến $x^{-1}=x^0=\mathbf1_N/N$; max_iter dự kiến 100000. Sơn không nêu đầy đủ các giá trị này cho bài toán hiện tại; không gán chúng cho Sơn. Không dùng cỡ bước SA-IFB của Sơn áp vào IRFBSM một cách máy móc. Giữ cùng khởi tạo và điều kiện đo cho các solver phù hợp. Chưa có chứng minh hội tụ của biến thể, không gọi điều kiện tham số gốc là định lý hội tụ cho biến thể.

### 1.5. Tham số lambda

Sơn dùng 20 giá trị log trên $[10^{-4},5]$, chọn theo Sharpe trong mẫu; khảo sát mở rộng $[10^{-6},10]$ (trang 42,54–56). Do $\|x\|_1=1$ trên C, đề xuất giữ $\lambda=10^{-3}$ như đợt cũ và không quét lưới vô nghĩa. GĐ1 trình bày bằng chứng toán học và kiểm tra nhỏ hai đầu lưới nếu cần; xin duyệt trước. Nếu người dùng yêu cầu tái lập lưới, ghi rõ đây là kiểm tra tính bất biến của nghiệm, không chọn lambda theo testing, không diễn giải chênh lệch do sai số dừng thành tác dụng điều chuẩn. Không vẽ phân phối lambda tối ưu khi lambda không nhận dạng được.

### 1.6. Chỉ hai tiêu chuẩn dừng

**Trường hợp 1 — Sai số giữa hai xấp xỉ liên tiếp**
$$\mathrm{TOL}^{(x)}_k=\|x^{k+1}-x^k\|_2<10^{-5}.$$
Kiểm tra sau khi có bước lặp thực sự, không dừng giả do $x^{-1}=x^0$. Không coi đạt tiêu chuẩn này là chứng nhận tối ưu.

**Trường hợp 2 — Phần dư VIP** (tương ứng Case 3 trong code cũ, không phải Case 2 cũ):
$$r_{\mathrm{feas}}(x)=|\widehat\mu^\top x-\rho|+|\mathbf1^\top x-1|+\|\min(x,0)\|_1,$$
$$\mathrm{TOL}^{(VIP)}_k=\|x^k-J_{\gamma A}(x^k-\gamma B(x^k))\|_2+r_{\mathrm{feas}}(x^k)<10^{-5}.$$
Đây là công thức phần dư VIP của Sơn (trang 42). Đề xuất $\gamma=1/L$ cố định chung cho mỗi cửa sổ để tránh lợi thế giả do cỡ bước nhỏ; Sơn không nêu giá trị cụ thể nên cần duyệt. Ghi rõ sử dụng phần dư tính khả thi như thành phần của VIP, **không** tạo tiêu chuẩn dừng thứ ba. Lưu mã `successive` và `vip` để tránh nhầm đánh số. Chỉ epsilon=1e-5.

Lưu riêng `stop_met`, `feasible`, `optimal_verified`, `max_iter`, lỗi. Nếu Case 1 dừng sớm nhưng chưa tối ưu, vẫn báo cáo kết quả dừng, đánh dấu chất lượng; không thay nghiệm bằng nghiệm tham chiếu. Nếu cần chiếu để tạo danh mục khả thi, lưu raw và projected, độ hiệu chỉnh, và chỉ sử dụng theo chính sách đã duyệt. Không âm thầm sửa nghiệm hoặc bỏ cửa sổ bất lợi.

## 2. Đầu vào, đầu ra và quy trình chạy

### 2.1. Đầu vào bắt buộc

- Hai file lợi suất tháng FF48, FF100 đã xác minh; manifest chứa đường dẫn nguồn, hash SHA-256, khoảng thời gian, đơn vị, kiểu lợi suất, quy ước sentinel.
- `new/configs/experiment.json`: cấu hình toàn bộ mô hình, thuật toán, tham số, hai tiêu chuẩn dừng, lịch rolling, chính sách giao dịch, seed thống kê và giới hạn worker. Không hardcode tham số khác với config.
- Tài liệu Sơn, Cholamjiak–Hieu–Cho (2021), Brodie et al. (2009), Jobson–Korkie (1981), Memmel (2003), Ledoit–Wolf (2008). Đọc nguồn thật; ghi phần chưa có, không tự tạo trích dẫn.
- Mã nguồn sáu thuật toán hiện có; bộ chiếu và bộ giải tham chiếu đã kiểm chứng. Chỉ bổ sung phần thực sự thiếu.

### 2.2. Quy trình trong từng cửa sổ

1. Cắt 60 tháng training và 12 tháng testing; xử lý sentinel theo chính sách được duyệt.
2. Tính $\widehat\mu$, $\rho$, $L$, tập $C$, khởi tạo và nghiệm tham chiếu chỉ từ training.
3. Chạy các thuật toán cho hai tiêu chuẩn dừng riêng biệt. Không dùng nghiệm của tiêu chuẩn này làm khởi tạo cho tiêu chuẩn kia trừ khi người dùng duyệt.
4. Chạy Brodie theo phương án đã duyệt. Tạo Naive $x=\mathbf1/N$ không qua solver.
5. Lưu nghiệm raw, phần dư, trạng thái, objective, khoảng cách nghiệm tham chiếu, thời gian CPU và lịch sử lặp. Nếu nghiệm không khả thi, áp dụng quy tắc đã duyệt và ghi nhận đầy đủ.
6. Tính chuỗi lợi suất testing theo cùng một quy ước giao dịch cho mọi phương pháp, không tối ưu lại trên testing.
7. Nối 30 đoạn testing đúng thứ tự để thu được chuỗi 360 tháng cho từng phương pháp và tiêu chuẩn dừng. Kiểm tra không trùng tháng hoặc thiếu tháng.

### 2.3. File kết quả chuẩn

| File (trong `new/results/<dataset>/<run_id>/`) | Nội dung |
|---|---|
| `config.json`, `complete.json` | Cấu hình thực tế, hash, trạng thái, môi trường |
| `windows.csv` | window_id, train_start/end, test_start/end, N, T, rho, L, số sentinel |
| `runs.csv` | dataset, window_id, method_id, method_label, stop_id, iterations, cpu_seconds, wall_seconds, stop_met, feasible, optimal_verified, status, residual_successive, residual_vip, residual_feas, objective, objective_gap, distance_ref, n_B, n_prox, n_B_total, n_prox_total |
| `weights.csv` | dataset, window_id, method_id, stop_id, asset, weight_raw, weight_used, weight_reference (nếu có) |
| `returns_oos.csv` | date, dataset, window_id, method_id, stop_id, return_gross, valid, chính sách tái cân bằng |
| `history.csv.gz` | dataset, window_id, method_id, stop_id, k, residual_vip, residual_successive, residual_feas, gamma_k; bắt buộc có W30 cho VIP |
| `reference.csv` | nghiệm tham chiếu, objective, KKT và kiểm tra khả thi theo cửa sổ |
| `timing_protocol.json` | cách đo, số worker, giới hạn luồng, phạm vi thời gian đo, thiết bị |

Các file có thể tách theo solver để resume; cuối run hợp nhất có kiểm tra khóa duy nhất. Mọi file thiếu do phương pháp không áp dụng phải có trạng thái giải thích; không điền 0 giả.

### 2.4. Thời gian tính toán

Đo CPU time của solver từ sau khi chuẩn bị dữ liệu và tham số đến khi đạt điều kiện dừng (bao gồm kiểm tra dừng và phép tính nội bộ). Không tính đọc CSV, vẽ hình, giải nghiệm tham chiếu vào thời gian solver. Nếu có tìm kiếm lambda, ghi riêng thời gian chọn tham số và tổng chi phí. Không so sánh số vòng lặp LARS với số vòng VIP như cùng một đơn vị công việc.

Cho phép tối đa 10 worker với các bài toán độc lập. Không tuyên bố ưu thế CPU/wall time nếu số đo chịu ảnh hưởng đáng kể bởi điều kiện đo không đồng nhất. Không yêu cầu chạy lại toàn bộ tuần tự. Nếu cần số đo chuẩn, đề xuất pilot ngắn trên tập cửa sổ xác định trước, xin duyệt; không biến pilot thành số trung bình của toàn bộ 30 cửa sổ. Ghi rõ điều kiện đo dưới bảng.

## 3. Chỉ tiêu tài chính và bảng kết quả

### 3.1. Chỉ tiêu chính

Với chuỗi lợi suất tháng ngoài mẫu $r_1,\dots,r_n$:

$$m=12\bar r,\qquad \sigma=\sqrt{12}\,s(r),\qquad S=m/\sigma.$$

Dùng độ lệch chuẩn mẫu (ddof=1), đây là quy ước đề xuất nhất quán với đợt cũ; Sơn nêu chỉ tiêu năm nhưng không chỉ rõ ddof. Báo cáo $m,\sigma$ theo %, $S$ không đơn vị. Không trừ lãi suất phi rủi ro vì dữ liệu hiện có không chứa chuỗi đó; ghi rõ Sharpe theo quy ước $m/\sigma$. Không lấy trung bình sáu Sharpe 5 năm để ra Sharpe toàn kỳ; tính lại trực tiếp từ 360 tháng.

Số tài sản được chọn tại mỗi kỳ: $n_t=\#\{i:|x_{t,i}|>10^{-5}\}$ (ngưỡng đề xuất từ đợt cũ, xác nhận trước khi chạy). Dùng trọng số thực sự được áp dụng, ghi ngưỡng dưới hình. Không gán tính thưa cho chuẩn l1 khi chuẩn này là hằng số trên C.

### 3.2. Danh sách bảng bắt buộc

Mỗi bảng xuất CSV nguồn và LaTeX (`.tex`, booktabs). Caption tiếng Việt, số thứ tự chính thức theo LaTeX; mã dưới đây dùng làm tên file ổn định. Chỉ đưa phương pháp có kết quả hợp lệ và giải thích ô không áp dụng. Mục tiêu bám sát bảng của Sơn, không mở rộng chỉ tiêu không cần thiết.

| Mã / tên file | Tên bảng | Đầu vào | Dòng/cột bắt buộc |
|---|---|---|---|
| T01 `T01_tham_so` | Thiết lập tham số của các thuật toán | config | Phương pháp, tham số, cỡ bước, khởi tạo, giới hạn vòng |
| T02 `T02_FF48_successive_oos` | Hiệu suất ngoài mẫu FF48 — Sai số giữa hai xấp xỉ liên tiếp | returns_oos FF48, successive | 7 dòng giai đoạn; mỗi phương pháp 3 cột m(%), sigma(%), m/sigma |
| T03 `T03_FF48_successive_compute` | Số vòng lặp và thời gian CPU trung bình FF48 — Sai số giữa hai xấp xỉ liên tiếp | runs FF48, successive | Phương pháp, số vòng TB, CPU TB(s), số đạt dừng/30; chú thích chất lượng nghiệm |
| T04 `T04_FF48_vip_oos` | Hiệu suất ngoài mẫu FF48 — Phần dư VIP | returns_oos FF48, vip | Như T02 |
| T05 `T05_FF48_vip_compute` | Số vòng lặp và thời gian CPU trung bình FF48 — Phần dư VIP | runs FF48, vip | Như T03 |
| T06 `T06_FF48_sharpe_tests` | Ý nghĩa thống kê về sự chênh lệch tỷ số Sharpe ngoài mẫu trên FF48 | returns_oos FF48, statistics | Tiêu chuẩn dừng, so sánh, Sharpe đề xuất, Sharpe đối chứng, chênh lệch, JK p, LW p, ý nghĩa |
| T07 `T07_FF48_turnover` | Vòng quay danh mục trung bình trên FF48 | weights FF48 | Phương pháp, vòng quay TB(%), độ lệch chuẩn VQ(%) |
| T08 `T08_FF48_utility` | Độ thỏa dụng trung bình–phương sai trước và sau phí trên FF48 | returns_oos, turnover | 7 dòng giai đoạn; mỗi phương pháp hai cột U gross, U net (%) |
| T09 `T09_FF48_utility_gain` | Tỷ lệ cải thiện độ thỏa dụng so với Naive trên FF48 | T08 | Phương pháp, Delta U gross(%), Delta U net(%) |
| T10 `T10_FF100_successive_oos` | Hiệu suất ngoài mẫu FF100 — Sai số giữa hai xấp xỉ liên tiếp | returns_oos FF100, successive | Như T02 |
| T11 `T11_FF100_successive_compute` | Số vòng lặp và thời gian CPU trung bình FF100 — Sai số giữa hai xấp xỉ liên tiếp | runs FF100, successive | Như T03 |
| T12 `T12_FF100_vip_oos` | Hiệu suất ngoài mẫu FF100 — Phần dư VIP | returns_oos FF100, vip | Như T04 |
| T13 `T13_FF100_vip_compute` | Số vòng lặp và thời gian CPU trung bình FF100 — Phần dư VIP | runs FF100, vip | Như T05 |
| T14 `T14_FF100_sharpe_tests` | Ý nghĩa thống kê về sự chênh lệch tỷ số Sharpe ngoài mẫu trên FF100 | returns_oos FF100, statistics | Như T06 |
| T15 `T15_FF100_turnover` | Vòng quay danh mục trung bình trên FF100 | weights FF100 | Như T07 |
| T16 `T16_FF100_utility` | Độ thỏa dụng trước và sau phí trên FF100 | returns_oos, turnover | Như T08 |
| T17 `T17_FF100_utility_gain` | Tỷ lệ cải thiện độ thỏa dụng so với Naive trên FF100 | T16 | Như T09 |
| T18 `T18_sensitivity_c` | Ảnh hưởng của tham số nới lỏng c đến hiệu năng thuật toán | sensitivity/c | Dataset, c, số vòng TB, CPU TB(s), số tài sản TB, m/sigma |
| T19 `T19_sensitivity_p` | Ảnh hưởng của tốc độ suy giảm p đến hiệu năng thuật toán | sensitivity/p | Dataset, p, số vòng TB, CPU TB(s), số tài sản TB, m/sigma |

T15–T17 là phần mở rộng đối xứng cho FF100: Sơn trình bày bảng kinh tế riêng trên FF48; xin duyệt nếu muốn bỏ để sát bố cục gốc hơn. T18–T19 thay cho các bảng độ nhạy tham số riêng của SA-IFB. Không tạo bảng lambda nếu đã chứng minh bất biến và người dùng chấp thuận bỏ lưới.

**Mẫu bảng hiệu suất ngoài mẫu** (T02/T04/T10/T12):

| Giai đoạn | IRMFBFM nới lỏng m | sigma | m/sigma | Brodie’s Alg. m | sigma | m/sigma | Naive m | sigma | m/sigma |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 07/1976–06/1981 | — | — | — | — | — | — | — | — | — |
| 07/1981–06/1986 | — | — | — | — | — | — | — | — | — |
| 07/1986–06/1991 | — | — | — | — | — | — | — | — | — |
| 07/1991–06/1996 | — | — | — | — | — | — | — | — | — |
| 07/1996–06/2001 | — | — | — | — | — | — | — | — | — |
| 07/2001–06/2006 | — | — | — | — | — | — | — | — | — |
| 07/1976–06/2006 | — | — | — | — | — | — | — | — | — |

Tập trung so sánh tài chính IRMFBFM nới lỏng, Brodie và Naive; sáu thuật toán VIP đều xuất kết quả tính toán. Brodie không có kết quả VIP nếu không có tiêu chuẩn tương thích; được ghi riêng như benchmark đạt chuẩn của chính nó, không giả lập Case VIP. Dấu — chỉ là placeholder, không phải dữ liệu. Mọi giai đoạn 5 năm phải đủ 60 tháng, toàn kỳ đủ 360 tháng; nếu thiếu, báo cáo độ bao phủ thay vì tạo chỉ tiêu giả.

## 4. Đặc tả biểu đồ (kiểu vẽ giống Sơn)

Lưu tại `new/report_assets/figures/`. Mỗi hình có PDF vector, PNG 300 DPI, và CSV dữ liệu dùng vẽ. Vẽ bằng Matplotlib hoặc thư viện sẵn có. Không đưa tiêu đề dài vào vùng vẽ nếu đã có caption LaTeX. Font thống nhất, dễ đọc trên A4, legend không che dữ liệu, không cắt nhãn. Dùng cùng màu/kiểu nét cho từng phương pháp xuyên suốt; ví dụ IRMFBFM nới lỏng xanh dương nét liền, IRFBSM đỏ/cam nét đứt, Brodie xanh lá nét gạch chấm, Naive xám; các phương pháp còn lại phân biệt bằng nét/marker. Không dựa duy nhất vào màu sắc. Tên hiển thị phải đúng chính tả người dùng chốt.

| Mã / tên file | Caption đề xuất | Đầu vào | Cách vẽ cụ thể |
|---|---|---|---|
| H01 `H01_FF48_successive_assets` | Số lượng tài sản được phân bổ vốn theo thời gian trên FF48 (Sai số giữa hai xấp xỉ liên tiếp) | weights FF48 successive | Line plot, trục X 30 kỳ ngoài mẫu 1976–2006, trục Y số tài sản; mỗi phương pháp một đường, đường ngang nét đứt cùng màu biểu diễn trung bình |
| H02 `H02_FF48_vip_residual` | Quá trình giảm phần dư VIP tại cửa sổ cuối cùng trên FF48 | history FF48 vip W30 | Semilogy, X số vòng lặp k, Y TOL VIP gồm feasibility; mỗi solver một đường; ngang y=1e-5 nét đứt; không kéo dài đường sau khi dừng |
| H03 `H03_FF100_successive_assets` | Số lượng tài sản được phân bổ vốn theo thời gian trên FF100 (Sai số giữa hai xấp xỉ liên tiếp) | weights FF100 successive | Như H01, đúng 30 kỳ; không dùng trục Y FF48 để cắt giá trị FF100 |
| H04 `H04_FF100_vip_residual` | Quá trình giảm phần dư VIP tại cửa sổ cuối cùng trên FF100 | history FF100 vip W30 | Như H02, dùng đúng W30, không chọn cửa sổ có lợi |
| H05 `H05_sensitivity_c` | Ảnh hưởng của mức nới lỏng c đến số vòng lặp trung bình | sensitivity/c | Line + marker; X c, Y số vòng TB; FF48 và FF100 hai panel hoặc hai đường có chú thích, p cố định; đánh dấu cấu hình cơ sở |
| H06 `H06_sensitivity_p` | Ảnh hưởng của tốc độ suy giảm p đến số vòng lặp trung bình | sensitivity/p | Line + marker; X p, Y số vòng TB; c cố định; đánh dấu cấu hình cơ sở |

H01–H04 tương ứng kiểu hình số tài sản và đường phần dư của Sơn. H05–H06 là hình đơn giản phục vụ tham số mới, tùy chọn nếu T18–T19 đã đủ. Không vẽ wealth, boxplot, heatmap, HHI, risk-return hay biểu đồ ngoài phạm vi. Nếu cần hình số tài sản cho VIP, dùng cùng kiểu H01/H03, xin duyệt bổ sung thay vì tự mở rộng.

### 4.1. Quy tắc vẽ số tài sản (H01/H03)

- Một điểm cho mỗi cửa sổ (trọng số mục tiêu tại đầu kỳ testing), không biến 30 trọng số mục tiêu thành 360 điểm giả. Nhãn X có thể lấy năm bắt đầu kỳ, các mốc 1976, 1981, 1986, 1991, 1996, 2001, 2006; ghi rõ 2006 là cuối kỳ cuối cùng nếu dùng làm mốc.
- Y là số tài sản có trọng số vượt ngưỡng đã duyệt; bắt đầu từ 0, tick nguyên; đường trung bình chỉ tính trên kỳ hợp lệ. Nếu Naive làm trục Y quá lớn, có thể không vẽ Naive, ghi rõ Naive luôn có N tài sản, không được cắt đường dữ liệu.
- Ưu tiên ba phương pháp tài chính chính; nếu nhiều solver có đường trùng, ghi nhận và không nhân bản hình. Đường nét đứt biểu thị số tài sản trung bình như Hình 3.1 và 3.4 của Sơn.

### 4.2. Quy tắc vẽ phần dư (H02/H04)

- Dùng phần dư VIP chung, không dùng sai số giữa hai bước thay cho VIP. W30: training 07/2000–06/2005, testing 07/2005–06/2006.
- Trục Y log10, ghi nhãn `Phần dư VIP`; trục X tuyến tính, `Số vòng lặp`. Nếu phần dư bằng 0, dùng marker/ghi chú tại đáy thang hoặc giới hạn hiển thị có chú thích; không thay giá trị trong CSV.
- Thể hiện rõ IRMFBFM nới lỏng và IRFBSM; có thể thêm các solver VIP khác nếu không rối. Naive và Brodie không có lịch sử VIP tương thích thì không vẽ.
- Đường ngang $10^{-5}$; giữ nguyên dao động thực tế, không làm trơn để đẹp hơn, không kéo dài đường sau khi thuật toán dừng.

### 4.3. Hình lambda (chỉ khi được duyệt)

Nếu GĐ1 xác nhận có lý do khoa học để khảo sát lambda, xuất bảng lưới cơ sở/mở rộng và biểu đồ phân phối lambda theo đúng kiểu Hình 3.8 của Sơn: hai panel cơ sở/mở rộng, trục lambda log, ghi số cửa sổ và quy tắc chọn. Với mô hình hiện tại lambda không nhận dạng được từ nghiệm tối ưu; mặc định bỏ hình này, không bịa phân phối.

## 5. Kiểm định thống kê và giá trị kinh tế

### 5.1. Kiểm định JK–Memmel và LW

Đầu vào: chuỗi lợi suất tháng ghép cặp ngoài mẫu cùng ngày, không dùng 6 giá trị Sharpe của các giai đoạn làm mẫu. Đối sánh chính: IRMFBFM nới lỏng vs Brodie’s Alg., IRMFBFM nới lỏng vs Naive; thực hiện cho FF48 và FF100, theo từng tiêu chuẩn dừng có chuỗi hợp lệ. Nếu Brodie và phương pháp đề xuất cùng nghiệm, chấp nhận chuỗi giống nhau; báo kiểm định suy biến nếu phương sai thống kê bằng 0, không tự gán p=1.

$H_0:S_{\mathrm{đề\ xuất}}-S_{\mathrm{đối\ chứng}}=0$, $H_1:\Delta S\ne0$. Mức ý nghĩa 5%, ghi thêm 1%. JK hiệu chỉnh Memmel: kiểm chứng công thức và giả thiết i.i.d. chuẩn từ nguồn. LW (2008): triển khai đúng studentized time-series bootstrap và phương pháp hiệu chỉnh độ dài khối theo bài báo; không đổi tên circular bootstrap cũ thành LW. Các tham số đề xuất đã thảo luận K=1000, M_calib=499, M=4999; xác minh vai trò từng tham số, seed, độ dài khối và HAC với tài liệu gốc trước khi chạy. Nếu thiếu nguồn, dừng xin bổ sung. Không thêm Holm hoặc kiểm định khác vào bảng chính. Dùng p-value thô, ghi rõ đây là kiểm định riêng lẻ, không kiểm soát sai số đa kiểm định.

Đầu ra `new/results/statistics/sharpe_tests.csv`: dataset, stop_id, pair, n, sharpe_a, sharpe_b, delta, p_jk, p_lw, block_length, seed, status, significance. Ký hiệu ** nếu ít nhất một kiểm định p<0.01, * nếu ít nhất một p<0.05 (như chú thích Sơn); ghi rõ kiểm định nào đạt. Không kết luận cả hai kiểm định có ý nghĩa nếu chỉ một đạt. Không bác bỏ H0 không có nghĩa hai phương pháp tương đương.

### 5.2. Turnover và độ thỏa dụng theo Sơn

Sử dụng turnover giữa hai trọng số mục tiêu năm liên tiếp:
$$\mathrm{TO}_t=\tfrac12\|x_{t+1}-x_t\|_1.$$

30 danh mục sinh ra 29 lần thay đổi. Đề xuất không tính mua ban đầu, gán chi phí 0 ở kỳ đầu khi tính chuỗi kinh tế và loại kỳ đầu khỏi thống kê trung bình 29 lần turnover; cần ghi rõ quy ước vì Sơn không mô tả chi tiết. Đây là chỉ số thay đổi trọng số mục tiêu, không phải toàn bộ giao dịch thực tế do drift; Naive có TO mục tiêu bằng 0, không suy diễn không có chi phí thực tế.

Hệ số e ngại rủi ro $\gamma_{\mathrm{risk}}=2$, phí cố định $f=50$ bps = 0.005:
$$U_t^{gross}=r_t-\tfrac{\gamma_{\mathrm{risk}}}{2}\sigma_t^2,\quad r_t^{net}=r_t-f\mathrm{TO}_t,\quad U_t^{net}=r_t^{net}-\tfrac{\gamma_{\mathrm{risk}}}{2}\sigma_t^2.$$

Sơn không nêu đủ chi tiết kỳ tính r và variance. GĐ1 phải chốt một quy ước nhất quán; đề xuất dùng lợi suất trung bình năm hóa và phương sai năm hóa tính từ 12 tháng của mỗi kỳ, trừ phí năm một lần, sau đó lấy trung bình các kỳ trong giai đoạn 5 năm/toàn kỳ. Nếu dùng cách tính utility trực tiếp trên toàn chuỗi từng giai đoạn, phải ghi rõ và không trộn hai cách. Không dùng % trong công thức nội bộ; đổi sang % chỉ lúc báo cáo. Không tự khẳng định đây là đúng code Sơn. Phần trăm cải thiện so với Naive: $100(U-U_{Naive})/U_{Naive}$ khi mẫu dương, nếu bằng 0 hoặc âm, báo chênh lệch tuyệt đối và giải thích tỷ lệ không phù hợp. Không tính phí nhiều mức, không mô phỏng wealth.

Đầu ra `new/results/economics/turnover_by_year.csv`, `utility_by_year.csv`, `utility_by_period.csv`, `utility_gain.csv`. Chỉ tiêu kinh tế chính dùng nghiệm VIP đạt chuẩn của IRMFBFM nới lỏng và Brodie/Naive tương ứng; nếu báo thêm successive phải tách rõ. Công thức phí là quy ước đánh giá kinh tế của Sơn, không phải mô hình hạch toán giao dịch chính xác.

## 6. Phân tích độ nhạy — giữ tối giản

Chỉ khảo sát hai tham số của thuật toán đề xuất, mỗi lần thay một tham số:

- Thay c: `{0, 0.1, 0.5, 1}`; giữ p=1.1.
- Thay p: `{1.1, 1.5, 2, 3}`; giữ c=0.5.
- Cấu hình cơ sở c=0.5, p=1.1 giữ nguyên, không chọn lại dựa vào OOS. Hai lưới trên là đề xuất tiết kiệm thời gian, chốt tại GĐ1; không chạy lưới tích Descartes. Không khảo sát c=2,5 ngoài miền cơ sở nếu chưa duyệt.
- Dùng tiêu chuẩn VIP, epsilon=1e-5. Muốn báo Sharpe toàn kỳ thì cần đủ 30 cửa sổ trên mỗi bộ dữ liệu; không dùng 5 cửa sổ rời rồi gọi là 360 tháng. Tái sử dụng cấu hình cơ sở và c=0 nếu khớp tuyệt đối giao thức mới. Có thể giới hạn độ nhạy chính trên FF48 như bảng độ nhạy tham số của Sơn; đề xuất quyết định ở GĐ1 để tiết kiệm thời gian.
- Báo số vòng TB, CPU TB nếu đáng tin, số tài sản TB, m/sigma, tỷ lệ đạt chuẩn. Không chọn bỏ trường hợp bất lợi. Kiểm tra $\mu+\mu_k<1$ và điều kiện tham số gốc khi xét cận trên; đây không phải chứng minh hội tụ cho biến thể.
- Không khảo sát lambda mở rộng trừ khi người dùng chấp thuận sau khi làm rõ bất biến l1.

Đầu ra `new/results/sensitivity/c_runs.csv`, `p_runs.csv`, `c_summary.csv`, `p_summary.csv`; sinh T18–T19, H05–H06 nếu phù hợp.

## 7. Bốn giai đoạn và điều kiện nghiệm thu

### GĐ1 — Chuẩn hóa và pilot

Đọc tài liệu, đối chiếu mô hình/toán tử giải, xác minh Brodie không bán khống và LW. Tạo `new/` và config đề xuất, không chỉnh code cũ. Báo các lựa chọn còn thiếu thông tin: dữ liệu, cách tái cân bằng, lambda, gamma phần dư, khởi tạo/max_iter, khả năng triển khai Brodie, cách đo CPU, kỳ utility, miền độ nhạy. Chờ người dùng duyệt thiết lập trước khi chạy pilot. Pilot W01 FF48 và FF100, hai tiêu chuẩn dừng; kiểm tra công thức, c=0 trùng IRFBSM gốc, feasibility/KKT, OOS, test không leakage. Báo ngắn kết quả và dừng chờ duyệt GĐ1.

### GĐ2 — Thực nghiệm chính FF48 và FF100

Chạy đủ 30 cửa sổ mỗi bộ theo giao thức duyệt; 6 solver VIP × 2 tiêu chuẩn × 60 cửa sổ = 720 lượt dự kiến (chưa tính Brodie; Naive không phải solver). Tái sử dụng run cũ chỉ nếu mọi điều kiện và dữ liệu trùng khớp, sao chép/đọc chỉ đọc có manifest. Không chạy lại chỉ vì đổi tên hiển thị. Cho phép tối đa 10 worker. Xuất dữ liệu mục 2.3, bảng T01–T05/T10–T13, hình H01–H04. Kiểm tra đủ tháng, trạng thái dừng, dữ liệu và chất lượng nghiệm. Dừng chờ duyệt.

### GĐ3 — Kiểm định, giá trị kinh tế, độ nhạy

Tái sử dụng chuỗi lợi suất và trọng số GĐ2, không chạy lại solver cho JK/LW/turnover/utility. Chạy riêng cấu hình độ nhạy cần thiết. Xuất T06–T09, T14–T19 (theo phạm vi duyệt), H05–H06 nếu cần. Kiểm chứng p-value, trường hợp suy biến, đơn vị utility và nguồn tài liệu. Dừng chờ duyệt.

### GĐ4 — Viết Chương 3

Xuất `new/report_assets/chapter3.tex` (chỉ nội dung chương, không tự đổi template) và `chapter3.md`. Tận dụng bảng/hình đã xuất, label/ref nhất quán. Bố cục sát Sơn:

- 3.1. Đánh giá hiệu quả trên các tập dữ liệu.
  - 3.1.1. Kết quả thực nghiệm trên FF48: hai tiêu chuẩn dừng, bảng hiệu suất ngoài mẫu và hiệu năng, JK/LW, giá trị kinh tế.
  - 3.1.2. Kết quả thực nghiệm trên FF100: tương tự, phần kinh tế tùy quyết định GĐ1.
- 3.2. Phân tích độ nhạy và tính bền vững: tham số c, p; lambda chỉ nếu được duyệt.
- 3.3. Kết luận Chương 3.

Viết tiếng Việt học thuật, không kể lịch sử run, không trình bày code/test, không sao chép số liệu Sơn. Nhận xét theo kết quả mới, không ép kết luận có ý nghĩa thống kê, nhanh nhất hoặc hội tụ lý thuyết. Mọi con số truy được về CSV nguồn. Kiểm tra file LaTeX, ghi rõ nếu chưa có môi trường biên dịch. Không thêm chương lý thuyết hoặc báo cáo bàn giao dài.

## 8. Quy trình phê duyệt và lệnh bắt đầu

Mỗi GĐ cập nhật `new/docs/PROGRESS.md`, báo cáo trong `new/docs/stage_XX.md`; tóm tắt chat tối đa 15 dòng: đã làm, kết quả chính, lỗi/hạn chế, thiết lập cần quyết định, đề xuất duyệt. Chỉ chuyển GĐ khi người dùng ghi rõ duyệt. Không tự đánh dấu APPROVED. Giữ mọi kết quả lịch sử ở ngoài `new/` nguyên trạng.

**Nhiệm vụ hiện tại: chỉ bắt đầu GĐ1, phần đối chiếu và chuẩn bị config. Chưa chạy pilot trước khi người dùng duyệt các thiết lập còn mở. Chưa chạy GĐ2–4.**

### Các điểm không thể coi là tái lập 100% Sơn

- PDF không đủ thông tin về snapshot dữ liệu, sentinel, buy-and-hold hay cố định trọng số tháng, khởi tạo cụ thể, gamma trong VIP, chi tiết chọn lambda và kỳ tính utility. Cần code Sơn hoặc phê duyệt quy ước rõ ràng.
- Chỉ dùng hai tiêu chuẩn dừng theo yêu cầu người dùng; Sơn dùng ba. Không sử dụng phần dư khả thi làm tiêu chuẩn độc lập.
- Tên IRMFBFM nới lỏng, sáu thuật toán VIP và Brodie/Naive là phạm vi của đồ án hiện tại, không phải danh sách thuật toán gốc của Sơn.
- Toán tử giải chính xác và bất biến l1 phải được bảo toàn dù cách trình bày trong tài liệu mẫu có khác biệt; không tái lập lỗi toán học để lấy số liệu giống nhau.

Nguồn đối chiếu chính: Sơn, mô hình (1.9), mục 2.2.1; Chương 3 trang in 40–58 (đặc biệt 41–42 thiết lập, 43–46 bảng và hình FF48, 47–49 kiểm định và utility, 50–54 FF100, 54–57 độ nhạy). Số trang và công thức khác phải kiểm tra từ nguồn trước khi trích dẫn.
