# Báo cáo Giai đoạn 3 — Benchmark VI tổng hợp

Ngày 2026-12-11 (Asia/Saigon). Run: `results/stage03_20261211/`.
Trạng thái: **REVIEW**. Hoàn tất thực nghiệm và kiểm thử; chưa được người dùng phê duyệt.

## 1. Phạm vi và phê duyệt

Người dùng đã phê duyệt Giai đoạn 2 qua file đính kèm có tiêu đề “PHÊ DUYỆT GIAI ĐOẠN 2 — TRIỂN KHAI GIAI ĐOẠN 3”. PROGRESS ghi GĐ2 APPROVED theo phê duyệt này. Chỉ thực hiện GĐ3: hai họ VI tổng hợp, khảo sát c/p/gamma, so sánh 7 thuật toán và đối chứng IRFBSM tune gamma trên tập phát triển.

Không đọc lợi suất tài chính để thực nghiệm, không xử lý sentinel, không xây portfolio/rolling/backtest, không khôi phục notebook và không chạy GĐ4. Không cài dependency mới hoặc sửa mã solver/stopping đã duyệt.

## 2. File tạo/sửa và vị trí output

- Tạo `configs/stage_03.json`: khóa mô hình, seed, phân tách development/evaluation, tham số và số lần đo trước smoke.
- Tạo `experiments/__init__.py`, `synthetic_problems.py`: hai mô hình và kiểm tra nghiệm/KKT/prox/gradient/L.
- Tạo `experiments/benchmark_vi.py`: gọi solver nguyên trạng, timing riêng history, checkpoint từng cấu hình và chọn ứng viên từ development.
- Tạo `experiments/analyze_vi.py`: bảng, kiểm tra hồi quy, tổng hợp cặp và hình từ kết quả thật; không chạy solver.
- Tạo `experiments/README_stage_03.md`: lệnh tái lập, giới hạn và quy ước đo.
- Tạo `tests/test_benchmark_vi.py`: kiểm tra nghiệm tham chiếu độc lập, generator, observer, protocol và cách tính phần trăm/speedup.
- Tạo báo cáo này, `docs/reviews/stage_03_tests.txt` sau lượt test cuối; cập nhật `docs/PROGRESS.md`.
- Output: `results/stage03_20261211/` gồm config/manifest, selection và bản đóng băng trước evaluation, kiểm tra bài toán, NPZ tham chiếu/khởi tạo, checkpoint `runs/<configuration_id>/`, summary/failure CSV, timing từng lượt, history CSV UTF-8 nén gzip, bảng và PNG/PDF.

Lịch sử nén vẫn là CSV đầy đủ, đọc bằng pandas.read_csv(path) hoặc gzip.open(...,encoding='utf-8'). Không thêm results vào Git index, không commit/push. Các file đã duyệt được kiểm tra hash, không ghi đè.

## 3. Hai mô hình và nghiệm tham chiếu

### Tuyến tính

Gọi s là hoán vị của geomspace(1,κ,N). Dựng M=diag(m), m_i thuộc [0.1,0.3]; Q=diag(s-m). M và Q đều xác định dương, M+Q=diag(s) có condition number κ. Sinh target độc lập, đặt b=-(M+Q)target. B(x)=Qx+b.

prox(z,gamma) giải hệ chéo (I+gamma M)y=z bằng chia từng tọa độ. Nghiệm tham chiếu giải hệ chéo (M+Q)x=-b: x_star_i=-b_i/(m_i+q_i). Không tạo nghịch đảo. Unit test N=10 kiểm tra lại bằng np.linalg.solve trên ma trận dense, độc lập với phép giải chéo của generator.

Objective tương ứng: .5*x.T@(M+Q)@x+b.T@x; gap được tính ổn định bằng .5*(x-x_star).T@(M+Q)@(x-x_star). L=max(q)>0 chính xác cho B.

### Chuẩn l1 và ridge

F(x)=.5*||Tx-z||²+sigma1*||x||_1+sigma2*||x||², sigma1=.05, sigma2=.1. T chéo, t_i=sqrt(q_i-2sigma2), q là phổ geomspace(1,κ,N) được hoán vị. B(x)=T.T@(Tx-z)+2sigma2*x=q*x-T.T*z; A=∂(sigma1||x||_1); prox là soft threshold gamma*sigma1.

Dựng target ngẫu nhiên có khoảng 35% tọa độ 0, chọn subgradient s_i=sign(target_i) ở tọa độ khác 0 và s_i thuộc [-.7,.7] ở tọa độ 0. Đặt z_i=(q_i*target_i+sigma1*s_i)/t_i. Nghiệm tham chiếu được tính lại theo KKT: x_star=soft(T.T*z,sigma1)/q. Kiểm tra riêng gradient+sigma1*subgradient=0; ở tọa độ 0 kiểm tra |gradient_i|<=sigma1. L=max(q), condition number của B là κ; sigma2>0 bảo đảm nghiệm duy nhất.

Ở cả hai họ, B là gradient convex với phổ dương nên cocoercive; FBM hợp lệ trên lớp này. Đây là **các bài toán chéo**, không đánh giá ma trận dense/tương quan hoặc VI đơn điệu không cocoercive. Không chọn lại họ bài toán theo kết quả thuận lợi.

Mỗi problem case kiểm tra tính hữu hạn, điều kiện phổ, KKT, prox, gradient finite difference và bất đẳng thức Lipschitz trên vector thử độc lập. NPZ giữ thứ tự tọa độ q/m/b/t/z/x0/x_star và SHA-256 trong problem_checks.csv để tái lập.

## 4. Tiêu chuẩn và tham số chung

Case 3 của module đã duyệt: r_VIP(x)=||x-prox(x-gamma_ref*B(x),gamma_ref)||_2, gamma_ref=1/L cố định chung mỗi bài toán. tol=1e-5, strict=True, max_iter=10000, check_initial=True, feasibility=None. Không thay default API cũ. Theo dõi r_x, sai số chuẩn 2 tới nghiệm duy nhất và objective gap.

Tất cả solver cùng x0~Normal được sinh từ seed+10000. x_minus1=x0; SA có cả x1=x0. Seed và thứ tự solver hoán vị được lưu/tái lập. Dùng float64, BLAS/OpenMP threads=1 theo biến môi trường đặt trước import NumPy của runner.

| Phương pháp | Tham số/cỡ bước |
|---|---|
| FBM, Tseng cố định | gamma=.9/L; nhỏ hơn 1/L và nằm trong miền bước tương ứng |
| Tseng LS | sigma=5/L, mu=.9, beta=.5, max_backtracks=60; reset sigma mỗi vòng |
| RFBSM | theta=.8, mu=.5, gamma0=1/L ở so sánh main |
| IRFBSM và relaxed | mu=.5, theta=.8, alpha=.1; gamma0 L thuộc {.05,1,5}, main=1; cùng mọi tham số ngoài c,p |
| SA-IFB | gamma0=1/L, mu_step=.5, tau=.1, alpha_power=.99, eta_power=1.1, summable_power=3 |

SA giữ code hiện tại, không tuyên bố tái lập dãy logarithm Chương 3 của Sơn. IRFBSM gốc có thêm đối chứng tune gamma trên development; không tune lại ở evaluation.

Phân nhóm dùng mu_eff_upper=mu+c/2^p theo k bắt đầu 1. Nhóm A yêu cầu upper<1 và C(theta,upper)>alpha(1+alpha)/(1-alpha)^2. Nhóm B là exploratory. Cờ nhóm A và việc upper<1 **không phải chứng minh hội tụ x của biến thể**. Mu không clip; gamma giữ min nguyên trạng. Bảng parameter_domain.csv chứa cả các cấu hình vượt miền. Cờ convergence_guaranteed=False của các hàng biến thể nghĩa là không đưa ra bảo đảm mới, không khẳng định dãy phân kỳ.

## 5. Thiết kế development/evaluation và lựa chọn đã đóng băng

| Phần | Bài toán | Cấu hình solver |
|---|---|---:|
| Smoke | 2 họ × N{10,50} × κ10 × seed11 = 4 | 7 phương pháp = 28; thêm 12 cặp c=0 tại 3 gamma |
| Development | 2 họ × N50 × κ{10,100} × seed{11,29} = 8 | 42/problem = 336 |
| Evaluation | 2 họ × N{10,50,100,500} × κ{10,100} × seed{101,202} = 32 | 12/problem = 384 |

Development: c={0,.1,.5,1,2,5,10} tại p=2; p={1.1,1.5,2,3} tại c=.5 và 2. Bỏ trùng cặp c,p cho 13 biến thể, cộng baseline gốc =14, nhân 3 gamma =42/problem. Thu hẹp lưới phát triển ở N50 để kiểm soát chi phí; không bỏ c hoặc p bất lợi. Smoke vẫn có N10 và đánh giá cuối vẫn đủ N10/50/100/500. Không chạy N200/1000 hoặc p=4 ngoài danh sách cập nhật của người dùng.

Chọn **ứng viên c>0** theo success rate cao trước, sau đó median wall ratio ghép với IRFBSM gốc cùng problem/gamma trên các cặp cùng đạt ngưỡng; tiếp đến iteration ratio, c nhỏ hơn và p để phá hòa. c=0 là control, không được coi là cấu hình “cải tiến có nới lỏng”. Quy tắc không bắt buộc ứng viên phải thắng baseline. Tập đánh giá dùng seed khác, không dùng để chọn lại.

Development chọn **c=.5,p=1.1**: success=20/24 cấu hình (83.33%), 20 cặp cùng đạt ngưỡng; median iteration ratio=.9760401722 (giảm 2.396%), median wall ratio=1.006496285 (**chậm hơn .650%**). Đây chỉ là ứng viên dương được chọn, không phải cấu hình đã chứng minh tốt hơn. Upper mu_eff≈.7333, thuộc nhóm A. Baseline tune gamma chọn 1/L, success 8/8 problem development, median wall≈.0593986s; 5/L cũng thành công nhưng median wall≈.07486095s; .05/L chỉ thành công 4/8.

selection.json được sao chép thành evaluation_selection_frozen.json trước lần gọi evaluation; analyzer kiểm tra bằng nhau. Main gồm 7 phương pháp; bổ sung IRFBSM gốc/relaxed tại .05/L và 5/L (4 hàng/problem), và IRFBSM_tuned (1 hàng/problem). Đối chứng tuned ở đây chọn cùng gamma với main, giúp xác nhận main baseline không bị cố ý chọn yếu.

## 6. Đo chi phí và lưu lịch sử

Mỗi cấu hình: 1 lượt history riêng, sau đó 3 lượt timing; báo median. Lượt history làm warm-up và không tham gia median. Timing vẫn bao gồm các history nội bộ sẵn có của solver đã duyệt, nhưng không có observer/reference diagnostics dày của runner.

Observer scoped quanh ResidualTracker.evaluate gọi hàm gốc đúng một lần, rồi ghi error/objective gap và CPU/wall tại mốc sau kiểm tra dừng; không thêm lời gọi B/prox hoặc thay phép tính thuật toán. Không sửa file solver. Unit test so sánh trace và timing exact nghiệm/cuối/residual/count/status. Đồ thị CPU dùng lượt history này, có overhead ghi lịch sử; không dùng đường cong CPU làm thay thế median timing.

Lưu n_B/n_prox chính và stopping/diagnostic/total theo module đã duyệt, gồm mọi trial LS. elapsed_time là wall, cpu_seconds đo process_time. Tổng thời gian phase bao gồm setup, validation và ghi file, khác thời gian solve. Số đo CPU=0 ở ca ngắn được giữ nguyên; tỷ lệ CPU khi một bên bằng 0 để trống, không gán vô hạn hoặc coi là thắng.

So sánh ghép cặp chỉ tính giảm vòng/speedup khi **cả hai đạt ngưỡng**. Tất cả failure/max_iter vẫn nằm trong summary/failures và mẫu số thành công; bảng paired có số cặp bị loại rõ ràng. Iteration win/tie/loss là so sánh số nguyên chính xác. Wall win/tie/loss dùng biên ±5% mô tả nhiễu, khai báo trước evaluation, không phải kiểm định ý nghĩa thống kê. Bảng raw vẫn giữ mọi tỷ lệ wall có dấu.

## 7. Kết quả cuối và kiểm thử

### 7.1. Kết quả ghép cặp độc lập — không chọn lại c,p

Ứng viên c=.5,p=1.1 được đóng băng trước evaluation. Mọi cặp dùng cùng problem, x0, gamma0, mu, theta, alpha và cùng r_VIP<1e-5. Phần trăm là **median của phần trăm từng cặp**: 100*(baseline-new)/baseline; không phải phần trăm từ tỷ số hai median gộp. Số dương là giảm, số âm là tăng.

| gamma0×L | Cặp cùng đạt / tổng | Giảm vòng (%) | Giảm wall (%) | Giảm CPU (%) | Thắng/hòa/thua vòng | Thắng/hòa/thua wall ±5% |
|---|---|---:|---:|---:|---|---|
| .05 | 18/32 | 0.000 | **-3.193** | 0.000 | 0/18/0 | 1/12/5 |
| **1 — main** | **32/32** | **5.402** | **3.755** | **0.000** | **28/1/3** | **12/17/3** |
| 5 | 32/32 | 4.436 | 1.993 | 0.000 | 32/0/0 | 3/27/2 |
| Gộp 3 gamma | 82/96 | 3.996 | 1.870 | 0.000 | 60/19/3 | 16/56/10 |

Main có median wall speedup=1.0390, CPU speedup ghép cặp=1.0. Mức giảm wall 3.755% nhỏ hơn biên ±5% đang dùng để mô tả hòa timing; không có kiểm định/CI để gọi đây là cải thiện thời gian có ý nghĩa thống kê. Không suy ra thuật toán mới luôn nhanh hơn.

Ví dụ cụ thể tại gamma0=1/L:

| Problem | Vòng gốc → mới | Giảm vòng (%) | Giảm wall (%) |
|---|---|---:|---:|
| l1_n10_k100_s101 | 792 → 660 | +16.667 | +15.870 |
| linear_n10_k100_s101 | 1532 → 1285 | +16.123 | +16.949 |
| l1_n10_k10_s101 | 110 → 110 | 0 | xem CSV raw |
| linear_n10_k10_s202 | 123 → 130 | **-5.691** | **-11.150** |
| l1_n10_k10_s202 | 101 → 105 | **-3.960** | **-5.152** |
| linear_n10_k10_s101 | 158 → 159 | **-0.633** | **-0.199** |

Ba ca thua vòng của main đều được giữ trong bảng. Với gamma0=.05/L, 32/32 cặp có x cuối, số vòng và lịch sử r_x/r_VIP/reference_error/gamma khớp exact; cả hai gamma không giảm. Mu_eff chỉ nằm trong nhánh min, nên nới lỏng không tác động phép lặp ở miền bước nhỏ này. Trong 18 cặp cùng đạt ngưỡng, biến thể vẫn chậm hơn wall median 3.193% vì overhead; 14 cặp còn lại **cả hai** hết max_iter, không được tính speedup.

Đối chứng IRFBSM_tuned chọn gamma=1/L trên development. Khi đo lại riêng như auxiliary, số vòng baseline không đổi; median giảm vòng ghép cặp của ứng viên là 5.742% cho l1 và 5.402% cho tuyến tính. Wall tương ứng 5.760% và 5.710%, khác main do một lượt đo baseline riêng. Giữ cả hai bảng, không chọn bản thời gian thuận lợi hơn làm headline. Đây là tune **gamma**, không phải tuyên bố đã tối ưu toàn bộ mu/theta/alpha của baseline.

### 7.2. Ảnh hưởng c,p trên development

Bảng dưới là median giảm số vòng so với gốc, cùng đạt ngưỡng; mỗi ô tại gamma 1 hoặc 5 có 8 problem development, không dùng dữ liệu evaluation để tìm lại tham số.

| c, p=2 | gamma0 L=1 | gamma0 L=5 |
|---:|---:|---:|
| 0 | 0.000% | 0.000% |
| .1 | +1.230% | +.561% |
| .5 | +.770% | +.594% |
| 1 | **-.306%** | **-.294%** |
| 2 | **-1.433%** | **-2.273%** |
| 5 | **-2.881%** | **-4.819%** |
| 10 | **-3.666%** | **-5.422%** |

Không có quy luật “c lớn hơn luôn tốt hơn”; c lớn ở p=2 làm tăng số vòng trên các ca này. Với gamma nhỏ, mọi c/p có cùng số vòng; condition100 thường chạm trần nên không được diễn giải việc cùng 10000 là hội tụ tương đương.

Tại gamma0 L=1: c=.5 có median giảm vòng 2.838%, 1.419%, .770%, .564% lần lượt theo p=1.1/1.5/2/3; c=2 cho 3.296%, -.204%, -1.433%, -1.845%. p chậm hơn có lợi trong một số cấu hình nhưng c=2,p=1.1 là nhóm B exploratory; không có chứng minh được rút ra từ sự cải thiện này. Xem development_effects.csv và sensitivity.csv để phân tách theo họ/condition/seed, không chỉ xem median gộp.

### 7.3. So sánh cả 7 phương pháp ở cấu hình main

32 problem/phương pháp, cùng mức phần dư. Bảng giữ cả thất bại và thời gian thực thi tới cap. Median gộp ở bảng này khác phép ghép cặp mục 7.1; không lấy chênh lệch hai median gộp để thay cho phần trăm ghép cặp.

| Phương pháp | Đạt ngưỡng | Median vòng | Median wall (s) | Median CPU (s) | Median r_VIP | Median sai số nghiệm |
|---|---|---:|---:|---:|---:|---:|
| FBM | 32/32 | 226.5 | .017916 | .023438 | 9.8937e-6 | 2.2619e-4 |
| Tseng | 32/32 | 240 | .024066 | .023438 | 9.9071e-6 | 2.1912e-4 |
| Tseng LS | 32/32 | 251 | .058780 | .054688 | 9.3598e-6 | 1.6454e-4 |
| RFBSM | 32/32 | 431.5 | .047804 | .054688 | 9.9456e-6 | 2.2908e-4 |
| IRFBSM | 32/32 | 389.5 | .043154 | .039063 | 9.9342e-6 | 2.2669e-4 |
| SA-IFB | **0/32** | **10000** | 1.194398 | 1.187500 | **1.1191e-3** | 1.1761e-2 |
| IRFBSM relaxed mu | 32/32 | 339 | .038862 | .031250 | 9.8677e-6 | 2.2629e-4 |

FBM có wall median thấp nhất trên hai họ cocoercive chéo này. Biến thể IRFBSM không phải phương pháp nhanh nhất trong 7 phương pháp. SA-IFB hiện tại chưa đạt ngưỡng trong ngân sách 10000 ở toàn bộ ca main; không kết luận thuật toán sai hay phân kỳ từ việc hết cap. Thành phần viscosity/default giữ nguyên và không tự tune để thay đổi kết quả.

### 7.4. Thất bại và trường hợp hết cap

| Phase | Solver | max_iter |
|---|---|---:|
| Smoke | SA-IFB | 4 |
| Development | IRFBSM gốc | 4 |
| Development | Các cấu hình relaxed, gồm c=0 control | 52 |
| Evaluation | IRFBSM gốc tại gamma nhỏ | 14 |
| Evaluation | Relaxed tại gamma nhỏ | 14 |
| Evaluation | SA-IFB | 32 |
| **Tổng** | | **120** |

Tổng 748 cấu hình: 628 dừng đạt ngưỡng, 120 hết cap, **0 computational_error**. Evaluation có 60 thất bại trên 384 cấu hình; main chỉ có 32 thất bại SA trên 224 hàng. Không bỏ hàng, không thay phương pháp, không tăng riêng max_iter hoặc sửa tiêu chuẩn. failures.csv lưu toàn bộ trạng thái và r_VIP/error/timing cuối.

Có 10 cấu hình có median CPU=0 (4 smoke và 6 evaluation FBM). Windows GetProcessTimes cho nhiều mốc CPU trùng/bậc thang ở ca ngắn dù API công bố resolution=1e-7; vì vậy tỷ lệ CPU nhỏ cần đọc thận trọng. Giữ raw CPU, không tạo infinity hoặc coi 0 là thắng; đồ thị CPU phản ánh đúng bậc thang của số đo. Giảm CPU ghép cặp main median=0%, chưa có bằng chứng chắc chắn về cải thiện CPU trên toàn tập.

### 7.5. Unit test, smoke và hậu kiểm

- **126 pass, 0 fail, 0 error, 0 skip**: giữ nguyên cả 109 test cũ; thêm 6 test mô hình, 6 test runner/protocol và 5 test phân tích. Không sửa expected value cũ.
- Log [stage_03_tests.txt](stage_03_tests.txt): lượt đầy đủ báo 126 test, `OK` (thời gian suite ghi trong log, không phải benchmark). Lượt kiểm tra trước benchmark có 121 ca và cũng đạt; 5 ca phân tích bổ sung kiểm tra denominator/failure/CPU zero/tie/mismatch gamma.
- Smoke: 12 cặp c=0 tại N10/50 và 3 gamma khớp **từng vector iterate**, residual/gamma history, status/count. Development: 24 cặp c=0 khớp history scalar và bước/count/status; kết quả ở c_zero_regression.csv và tables/c_zero_development.csv. Không so timing như bằng chứng c=0.
- Hậu kiểm độc lập đọc lại nghiệm cuối của **748/748 cấu hình**, tính lại r_VIP và sai số tham chiếu, kiểm tra counts/median-repeat/status/gamma; tất cả đạt. Mỗi lượt hậu kiểm gọi thêm 748 B và 748 prox; audit.json ghi lượt cuối. Chi phí hậu kiểm/xuất lại bảng hình không cộng vào n_B/n_prox của solve hoặc timing.
- Hash 26/27 file có sẵn lúc bắt đầu giữ nguyên; file cũ duy nhất sửa là docs/PROGRESS.md. Bao gồm 7 solver, common_libs, stopping_criteria, cả 109 test/fixture cũ, dữ liệu, PDF và báo cáo/log đã duyệt. source_integrity.json ghi danh sách. Không khôi phục ba file người dùng đã xóa. Git index không có output mới.
- Đã đọc diff, kiểm tra AST và `git diff --check` không lỗi. Không phát hiện lỗi cần sửa ở GĐ1/2; mọi code thí nghiệm mới nằm đúng phạm vi được phép.

## 8. Bảng, hình, thời gian chạy và tái lập

[summary.csv](../../results/stage03_20261211/summary.csv), [analysis.json](../../results/stage03_20261211/analysis.json), [audit.json](../../results/stage03_20261211/audit.json) là điểm vào. Các bảng trong tables/: seven_algorithms/by_problem, paired_comparisons/summary, tuned_comparisons/summary, development_comparisons/effects, sensitivity, parameter_domain và c_zero_development. CSV giữ độ chính xác gốc và null khi không áp dụng.

summary.csv có schema tối thiểu theo AGENTS.md, bổ sung family/dimension/condition và các bộ đếm chi tiết. dataset là synthetic_linear/synthetic_l1; window/date/lambda_reg/các chỉ số danh mục không áp dụng được để null, không tạo dữ liệu tài chính giả. mu_step của SA được giữ tên riêng.

Có **14 PNG + 14 PDF**:

| Yêu cầu | Tên hình (mỗi tên có .png/.pdf) |
|---|---|
| r_VIP theo vòng | linear_residual_iteration, l1_residual_iteration |
| r_VIP theo CPU | linear_residual_cpu, l1_residual_cpu |
| Sai số nghiệm theo vòng | linear_error_iteration, l1_error_iteration |
| Lịch sử bước | linear_gamma_history, l1_gamma_history |
| Theo c,p | iterations_by_c, iterations_by_p, cp_heatmap |
| Gamma đầu | gamma_initial_effect |
| Tổng hợp 7 solver | seven_algorithms |
| Tỷ lệ đạt | success_rates |

Ca convergence được chọn trước: N50, condition100, seed101, đủ 7 phương pháp. Không chọn ca thắng đẹp sau khi xem evaluation. Đồ thị phần dư/sai số dùng log-y, đồ thị tổng hợp log-y để thấy cả phương pháp chạm cap. Những điểm 0 chỉ được thay bằng tiny khi vẽ log, không sửa CSV. Đã xem trực quan hình tổng hợp, CPU residual và p-sweep: nhãn/đơn vị/legend rõ, failure/max_iter không bị giấu.

Môi trường: Python 3.10.11, NumPy 2.2.6, pandas 2.3.3, SciPy 1.15.3, matplotlib 3.10.9; CPU nhận diện AMD64 Family 25 Model 80 Stepping 0. BLAS/OpenMP threads=1, float64. Manifest lưu executable/platform/source/config SHA-256; code_snapshot.json lưu hash code thí nghiệm cuối. Không cài package trong GĐ3.

Wall tổng phase: smoke 27.238s, development 421.356s, evaluation 469.506s (~15.30 phút tổng, gồm setup/validation/history/timing/ghi output). 748×3=2244 lượt timing và 748 lượt history; thêm 24 lần solve cho 12 cặp c=0 smoke. Thời gian tìm tham số không được nhập vào timing solve evaluation. Output khoảng **101 MiB** với lịch sử đầy đủ nén gzip; không thêm vào Git index hoặc commit.

Lệnh tái lập chi tiết ở [README_stage_03.md](../../experiments/README_stage_03.md). Chọn run-id mới để đo lại; chạy lại cùng run-id chỉ resume/giữ checkpoint, không ghi đè run đã hoàn tất:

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

Log shell ban đầu được PowerShell ghi UTF-16; đã chuyển các log của run mới sang UTF-8, giữ nguyên nội dung. Không có lỗi solver/test bị che, không sửa dữ liệu hoặc tham số để làm số đẹp. Ở cùng run, manifest kiểm tra config và source hash để tránh trộn checkpoint khác phiên bản.

## 9. Nghiệm thu, giới hạn và đề xuất

Đạt phạm vi GĐ3: hai ví dụ có nghiệm độc lập, smoke trước lưới, c=0 khớp, đủ c/p/gamma và N được yêu cầu, nhiều seed tách phát triển/đánh giá, median timing, đầy đủ failure/call counts/history, bảng và hình thật, không sửa solver cũ. Không có blocker kỹ thuật còn lại.

Giới hạn: hai họ chéo và cocoercive; chưa đánh giá ma trận dense/tương quan, VI không cocoercive, financial data hoặc nhiều máy. Chỉ 2 seed độc lập mỗi dimension/condition; timing 3 lần và CPU có độ phân giải hiệu dụng hạn chế, chưa có kiểm định/CI. Baseline tune gamma có phạm vi hữu hạn. Mu_eff thuộc A không chứng minh hội tụ mới. Một số c/p làm chậm hơn; ứng viên có ba ca thua vòng main. SA hết cap được giữ nguyên cấu hình, không được che bằng tăng ngân sách. Các tỷ lệ không dự báo lợi ích tài chính.

**Đề nghị duyệt GĐ3 về quy trình và bằng chứng thực nghiệm**, với kết luận có điều kiện: c=.5,p=1.1 giảm vòng lặp ở phần lớn ca main, lợi ích wall nhỏ và không đồng đều; không kết luận vượt trội tổng quát hoặc nhanh nhất trong 7 phương pháp. Cấu hình này chỉ là ứng viên chờ người dùng chốt trước dữ liệu thật, không tự coi đã được duyệt cho portfolio.

Sau phê duyệt GĐ3, đề xuất GĐ4 là xác nhận mô hình/splitting, đơn vị và chính sách sentinel FF100, kiểm tra gradient/prox/nghiệm tham chiếu, rồi smoke đúng một cửa sổ FF10. Cần duyệt mô hình hard no-short hay bán khống và xử lý l1 hằng trên simplex; chưa thực hiện bất kỳ nội dung nào của GĐ4.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 3. TÔI CHƯA TRIỂN KHAI GIAI ĐOẠN TIẾP THEO.
