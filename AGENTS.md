# AGENTS.md — Đồ án 2: IRFBSM nới lỏng μ và tối ưu danh mục đầu tư

## 1. Mục tiêu và phạm vi

Bạn là Codex, trợ lý lập trình nghiên cứu toán ứng dụng. Hãy triển khai, kiểm thử và đánh giá biến thể IRFBSM với quy tắc cập nhật cỡ bước nới lỏng μ + μ_k, đối chiếu với IRFBSM gốc và các thuật toán hiện có, sau đó ứng dụng vào bài toán danh mục Markowitz theo quy trình thực nghiệm Chương 3 của Nguyễn Thế Sơn.

Không giả định thuật toán mới nhanh hơn, tạo danh mục thưa hơn hoặc đã được chứng minh hội tụ. Mục tiêu là kiểm chứng khách quan và tái lập được. Trả lời, báo cáo và chú thích quan trọng bằng tiếng Việt; tên biến, API và tên file bằng tiếng Anh, nhất quán với repository.

### Điều chỉnh phạm vi đã được người dùng duyệt sau Giai đoạn 3

Các quyết định dưới đây áp dụng từ Giai đoạn 4 trở đi và thay thế mọi chỉ dẫn cũ mâu thuẫn về số thuật toán hoặc quyền bắt đầu Giai đoạn 4:

- Giai đoạn 3 đã được người dùng phê duyệt về quy trình và kết quả hiện có. Giữ nguyên toàn bộ mã, unit test, cấu hình, báo cáo, bảng, hình và output lịch sử Giai đoạn 3; không chạy lại giai đoạn này trong lượt cập nhật phạm vi.
- Thực nghiệm mới chỉ sử dụng **6 thuật toán**: FBM, MFBSM Tseng, MFBSM Tseng Line Search, RFBSM (`RMFBSM.py`), IRFBSM và IRFBSM relaxed mu. Không sử dụng SA-IFB trong benchmark, rolling window, bảng so sánh hoặc đồ thị mới. Naive 1/N vẫn là benchmark tài chính khi giai đoạn liên quan được duyệt, không tính vào 6 solver.
- Không xóa `SA_IFB.py`, không xóa hoặc vô hiệu hóa unit test SA-IFB; việc bảo toàn/kiểm tra mã lịch sử không phải đưa SA-IFB trở lại tập thực nghiệm mới. Các yêu cầu 7 thuật toán ở Giai đoạn 0–3 mô tả phạm vi lịch sử, không áp dụng cho Giai đoạn 4 trở đi.
- Cấu hình khởi đầu được duyệt cho IRFBSM relaxed mu: `mu=0.5`, `theta=0.8`, `alpha=0.1`, `c=0.5`, `p=1.1`. Đây là ứng viên chọn từ VI tổng hợp, chưa khẳng định tối ưu hoặc vượt trội trên dữ liệu tài chính. Giữ quy ước k bắt đầu 1, `mu_k=c/(k+1)**p`; không tự đổi tham số để có kết quả đẹp. So sánh chính với IRFBSM gốc dùng cùng mu/theta/alpha/gamma0/khởi tạo/tiêu chuẩn dừng, trừ thành phần nới lỏng.
- **Phê duyệt Giai đoạn 3 lần này không cho phép lập trình/chạy Giai đoạn 4.** Trước khi triển khai, phải trình và chờ người dùng duyệt mô hình danh mục, cách tách A/B và resolvent, gradient, ràng buộc, xử lý l1 hằng trên simplex không bán khống, chính sách missing FF100 và bộ giải tham chiếu độc lập. Không tự chọn mô hình hoặc làm sạch/điền/bỏ dữ liệu.
- **Quyết định Giai đoạn 4 người dùng đã chốt (2026-12-11), thay thế các đề xuất mâu thuẫn ở mục 9; người dùng đã yêu cầu triển khai Giai đoạn 4:**
  1. Mô hình: **không bán khống**, giữ đúng (1.9) của Sơn, C={sum(x)=1, mean_returns@x=rho, x>=0}. Không dùng mô hình cho bán khống. Vì ||x||_1=1 trên C, J_(gamma A)=projection_C; lambda_reg cố định, không grid lambda_reg như cơ chế tạo thưa; ghi rõ hạn chế trong báo cáo.
  2. Missing FF100 (`Data/FF100_AVG_Value_Weighted_Returns_Monthly.xlsx`, 136 ô -99.99 trong 1971-07..2006-06 tại ME7 BM10, ME10 BM8, ME10 BM9, BIG HiBM): **điền 0** trước khi đổi sang decimal, giữ 100 tài sản, ghi số ô đã điền vào manifest; không sửa file gốc.
  3. So sánh công bằng: mỗi thuật toán dùng cỡ bước lớn nhất lý thuyết cho phép (cặp IRFBSM gốc/relaxed mu vẫn cùng mu/theta/alpha/gamma0); đo objective gap/khoảng cách tới nghiệm tham chiếu độc lập và residual VIP/feasibility; báo cáo wall time và số vòng.
- **Phê duyệt Giai đoạn 4 và quyết định Giai đoạn 5 (người dùng, 2026-12-11), thay thế chỉ dẫn mâu thuẫn ở mục 10:**
  1. Chỉ dùng **FF48 và FF100**; bỏ FF10 khỏi mọi thực nghiệm mới (giữ kết quả lịch sử). Chỉ 6 thuật toán, không SA-IFB.
  2. Giữ nguyên mô hình, splitting, projection, nghiệm tham chiếu (CLARABEL+SLSQP+KKT), điền 0 sentinel FF100 (ghi số ô theo cửa sổ), không grid lambda_reg, tham số 6 thuật toán như GĐ4 (IRFBSM/relaxed: mu=.5, theta=.8, alpha=.1, gamma_0=1/L; relaxed thêm c=.5, p=1.1).
  3. Runner hỗ trợ Case 1/2/3 của Sơn; **Case 3 tol=1e-5 là tiêu chuẩn chính**, bổ sung Case 3 tol=1e-8; max_iter=100000. Case 2 dừng 0 vòng khi x0 khả thi: ghi nhận, không coi là tối ưu, không đổi x0.
  4. Rolling: train 60, test 12, stride 12; dữ liệu 1971-07..2006-06; OOS 1976-07..2006-06; 30 cửa sổ/dataset. Không dùng dữ liệu test cho gradient, rho, L hoặc tham số. x0=1/N mỗi cửa sổ, mỗi thuật toán.
  5. Lưu x_raw và x_portfolio=projection_C(x_raw) cho cả 6 thuật toán, kèm norm hiệu chỉnh, thời gian chiếu, phần dư trước/sau; không đổi trạng thái hội tụ của x_raw. Đánh giá tài chính chính thức chỉ cho lượt đạt kiểm tra tối ưu và khả thi; Case 1/2 dừng mà chưa tối ưu lưu riêng. returns_oos = R_test @ x_portfolio (tái cân bằng hàng tháng về cùng tỷ trọng, không phải buy-and-hold).
  6. Metrics: mean tháng, 12*mean, sqrt(12)*std, mean/vol (Sơn), số active theo ngưỡng công bố, Herfindahl, wealth tích lũy, turnover mục tiêu và turnover giao dịch có trôi giá (tách riêng); chưa có chi phí giao dịch; benchmark 1/N.
  7. GĐ5 chỉ chạy W1–W3 của FF48 và FF100 (tạo và kiểm thử đủ 30 cửa sổ). Không chạy 30 cửa sổ, không làm GĐ6.
- **Phê duyệt Giai đoạn 5 và phạm vi Giai đoạn 6 (2026-12-11):** chỉ FF48, đủ W1–W30, 6 thuật toán × {Case1 1e-5, Case2 1e-5, Case3 1e-5 (chính), Case3 1e-8} = 720 cấu hình, 3 lần đo lấy trung vị; giữ nguyên cấu hình GĐ5; checkpoint/resume có kiểm tra hash; không chạy FF100/GĐ7 khi chưa duyệt.
- **Phê duyệt Giai đoạn 6 và phạm vi Giai đoạn 7 (2026-12-11):** chỉ FF100, W1–W30, cùng giao thức/tham số GĐ6 (720 cấu hình), không tune trên FF100; giữ điền 0 sentinel, báo cáo ô điền theo cửa sổ/tài sản; không mặc định nghiệm duy nhất (rank<100), ưu tiên r_VIP, r_feas, objective gap, KKT, sai khác lợi suất trong mẫu; khoảng cách trọng số chỉ là chỉ tiêu phụ. Không chạy lại FF48.
- **Kế hoạch Giai đoạn 8 bổ sung (chưa triển khai):** benchmark Global Minimum Variance (GMV), Inverse Volatility Portfolio (IVP), Shrinkage GMV (S-GMV) trên cả FF48 và FF100.
- **Phê duyệt Giai đoạn 7 và quy định Giai đoạn 8 (2026-12-11):** chỉ FF48/FF100, 6 thuật toán, không FF10/SA-IFB; không đổi mô hình/công thức/tham số; tối đa 10 worker song song, BLAS/OpenMP 1 luồng mỗi worker; checkpoint/resume cho tác vụ dài; không ghi đè lịch sử; run mới ghi đúng giai đoạn trong metadata. Thứ tự 8A (SKIPPED: không đo lại timing FF100; timing FF100 chỉ tham khảo, chỉ tiêu chính là số vòng và số lần gọi B/prox) → 8B benchmark EW/GMV/IVP/S-GMV (Ledoit–Wolf, F=mI) không bán khống, không ràng buộc lợi suất mục tiêu, tái sử dụng trọng số GĐ6–7 → 8C kiểm định m/σ (paired block bootstrap; phải trình H0/H1, công thức, p-value, CI, multiplicity và chờ duyệt trước khi lập trình) → 8D độ nhạy c∈{0,.1,.5,1,2,5}, p∈{1.1,1.5,2,3} trên W1,W8,W15,W22,W30 (giữ c=.5,p=1.1 là chính thức) → 8E độ nhạy loại tài sản thiếu FF100 (universe chỉ từ train) và phí 0/10/25/50 bps trên trading turnover L1 → tổng hợp. Mỗi phần chờ duyệt riêng; tóm tắt chat ≤15 dòng.
- **Phê duyệt 8B (2026-12-11):** người dùng duyệt 8B và yêu cầu trình phương pháp 8C rồi triển khai luôn 8C, 8D, 8E và tổng hợp GĐ8 trong cùng lượt; không làm GĐ9 khi chưa được yêu cầu.
- **Phê duyệt có điều kiện GĐ8 và phạm vi GĐ9 (2026-12-11):** chấp nhận 8A skip, benchmark EW/GMV/IVP/S-GMV, bootstrap khối tròn ghép cặp + JK–Memmel, cửa sổ W1/W8/W15/W22/W30, fill-zero chính thức, phương án loại thiếu train + điền 0 test cho độ nhạy, c=.5/p=1.1 chính thức. GĐ9 theo thứ tự 9A rà soát → 9B report_assets (bảng LaTeX, hình PDF/PNG) → 9C nội dung chương → 9D kết luận/hạn chế → 9E bàn giao; mỗi phần chờ duyệt; không chạy lại thực nghiệm lớn; không dùng timing FF100 làm bằng chứng; không viết thuật toán cải tiến nhanh nhất hay đã chứng minh hội tụ.
- **Phê duyệt GĐ8 và 9A (2026-12-11):** duyệt kèm đính chính 9A. 9B: chuẩn hóa bảng/hình vào `report_assets/` (tables/figures main+appendix, summaries, manifest), tên hiển thị FBM, MFBSM-Tseng, MFBSM-Tseng-LS, RFBSM, IRFBSM, IRFBSM cải tiến; không chạy solver, không viết chương; dừng chờ duyệt trước 9C.
- Lượt điều chỉnh này chỉ sửa `AGENTS.md`, `docs/PROGRESS.md` và trình phương án trực tiếp trong chat. Không chạy lại Giai đoạn 3, rolling window hoặc backtest; không sửa thuật toán, test hay output đã duyệt.

## 2. Quy tắc phê duyệt bắt buộc (ưu tiên cao nhất)

- Chỉ làm **một giai đoạn** trong mỗi lượt công việc. Lần đầu đọc file này, chỉ thực hiện Giai đoạn 0 (kiểm kê, chỉ đọc mã nguồn/dữ liệu).
- Sau khi hoàn thành hoặc gặp blocker, ghi báo cáo giai đoạn, trình bày kết quả kiểm thử và dừng. Không tự chuyển giai đoạn, kể cả khi còn thời gian hoặc có thể chạy thêm.
- Chỉ chuyển sang giai đoạn N+1 khi người dùng nói rõ `DUYỆT GIAI ĐOẠN N` hoặc có lời phê duyệt tương đương rõ ràng. Yêu cầu sửa giai đoạn N không phải là phê duyệt. Không tự đánh dấu APPROVED.
- Nếu người dùng chỉ yêu cầu xem xét hoặc giải thích, không tự sửa code. Nếu thay đổi công thức, mô hình, dữ liệu, đơn vị, tiêu chuẩn dừng, hoặc giao thức chọn tham số đã duyệt, dừng và xin duyệt thay đổi trước khi thực hiện.
- Trước khi sửa, kiểm tra `git status --short`, đọc diff và giữ nguyên thay đổi của người dùng, kể cả file untracked. Không reset, checkout đè, clean, xóa dữ liệu, tự commit/push hoặc cài dependency nếu chưa được cho phép. Không ghi đè kết quả đã duyệt.
- Không chạy toàn bộ rolling windows, lưới lớn hoặc tính toán tốn tài nguyên ở giai đoạn chưa được phép. Báo cáo lỗi thật, không sinh số liệu giả hoặc đánh dấu kiểm thử thành công khi chưa chạy.
- Duy trì `docs/PROGRESS.md`: giai đoạn, trạng thái (PENDING / IN_PROGRESS / REVIEW / APPROVED / BLOCKED), cấu hình, lệnh tái lập, file thay đổi, kết quả, blocker và quyết định cần duyệt. Nếu tài liệu chưa có, được tạo trong Giai đoạn 0. Các báo cáo lưu `docs/reviews/stage_XX.md`. Không được coi việc ghi trạng thái là phê duyệt.

### Mẫu báo cáo bắt buộc cuối mỗi giai đoạn

1. Mục tiêu và phạm vi đã thực hiện.
2. File đã tạo/sửa (kèm lý do), file giữ nguyên.
3. Công thức và tham số đã dùng, nguồn và những quyết định chưa được xác nhận.
4. Lệnh đã chạy, số test pass/fail/skip, kết quả thật và đường dẫn output.
5. Sai sót, giới hạn, trường hợp không hội tụ và blocker.
6. Tiêu chí nghiệm thu đạt/chưa đạt; đề xuất cụ thể cho giai đoạn tiếp theo (chưa thực hiện).
7. Kết thúc bằng `ĐANG CHỜ DUYỆT GIAI ĐOẠN N. Tôi chưa triển khai giai đoạn tiếp theo.`

## 3. Hiện trạng dự kiến (phải xác minh, không suy đoán API)

Theo ảnh project của người dùng:

```text
<repo>/
├── Data/
│   ├── FF10_AVG_Value_Weighted_Returns_...
│   ├── FF48_AVG_Value_Weighted_Returns_...
│   └── FF100_AVG_Value_Weighted_Returns_...
├── .gitignore
├── FBM.py
├── IRFBSM_relaxed_mu.py
├── IRFBSM.py
├── MFBSM_Tseng_LS.py
├── MFBSM_Tseng.py
├── RMFBSM.py
└── SA_IFB.py
```

Tên đầy đủ và định dạng dữ liệu cần đọc từ thư mục `Data/`, phân biệt chữ hoa/thường. Tìm thêm `common_libs.py`, `VIP_full_algorythms.ipynb`, `VIP_portfolio_optimize.ipynb` nếu có; không coi chúng chắc chắn tồn tại trong repo. Không tạo lại chức năng đã có. `SA_IFB.py` dự kiến là SA-IFB của Sơn, phải xác minh công thức trước khi gán nhãn. `RMFBSM.py` dự kiến triển khai RFBSM. Không đồng nhất mọi thuật toán có tên Hieu's Alg. với IRFBSM nếu công thức khác nhau.

### Tài liệu cần đối chiếu nếu có trong workspace

- `2021_VIP_Cholamjiak_Relax_JSC.pdf`: Cholamjiak, Đặng Văn Hiếu, Yeol Je Cho (2021), Relaxed Forward–Backward Splitting Methods for Solving Variational Inclusions and Applications; thuật toán IRFBSM và điều kiện tham số.
- `DATN_NguyenTheSon.pdf`: Chương 3, trang in 40–58, đặc biệt 41–42: rolling window, ba tiêu chuẩn dừng, thước đo; mục 3.2 về độ nhạy.
- `SonNT_NCKH_B2026_V6.pdf`: báo cáo SA-IFB, đối chiếu khi cần.
- `Sparse and stable Markowitz portfolios.pdf`: Brodie và cộng sự, mô hình chuẩn ℓ1.
- `demiguel2007.pdf`: benchmark 1/N và thước đo ngoài mẫu.
- `NguyenQuangChien_DA1_CoThuyChecked.pdf`: ví dụ VI và cách vẽ residual theo vòng lặp/thời gian; thuật toán riêng của Chiến có quy tắc `(a+a_k)` (trang in 25), không phải chứng minh hội tụ trực tiếp cho IRFBSM mới.

Nếu tài liệu không nằm trong workspace, báo thiếu; không giả vờ đã đọc hoặc thay thế bằng công thức từ trí nhớ. Các thông số sau đây lấy từ quy trình đã trao đổi hoặc là đề xuất cần duyệt.

## 4. Đặc tả toán học cần bảo toàn

Bài toán: `0 ∈ (A+B)(x)`. Dùng `B(x)` và `prox(z, gamma)` với prox là `J_(gamma A)(z)`; kiểm tra API hiện có trước khi viết adapter.

IRFBSM gốc (ký hiệu Python gamma tương ứng λ_k trong bài báo):

```text
w_k = x_k + alpha * (x_k - x_(k-1))
y_k = prox(w_k - gamma_k * B(w_k), gamma_k)
x_(k+1) = (1-theta)*w_k + theta*y_k + theta*gamma_k*(B(w_k)-B(y_k))
if ||B(w_k)-B(y_k)|| > 0:
    gamma_(k+1) = min(gamma_k, mu*||w_k-y_k|| / ||B(w_k)-B(y_k)||)
else:
    gamma_(k+1) = gamma_k
```

Biến thể nghiên cứu chỉ thay `mu` trong quy tắc cập nhật bằng `mu_eff = mu + mu_k`, với `mu_k = c/(k+1)^p`, `c >= 0`, `p > 1` (họ dãy được đề xuất để thực nghiệm, không khẳng định cần thiết về lý thuyết). Code trước đây dùng `for k in range(1, max_iter+1)` nên mu_k đầu tiên là `c/2**p`; giữ hoặc đề xuất thống nhất chỉ số, ghi rõ mapping giữa x0 và vòng lặp thực tế. Không thêm xi vào gamma, không bỏ min, không thay theta/alpha và không clip mu_eff nếu chưa được duyệt. Khi c=0 phải tái tạo IRFBSM gốc với cùng dữ liệu, tham số và tiêu chuẩn dừng.

Điều kiện tham số hằng trong code IRFBSM hiện biết:

```text
0 < theta <= 1; 0 < mu < 1; 0 <= alpha < 1; gamma_0 > 0
C(theta,mu) = theta*(1-mu**2)/(2-theta+mu*theta)**2 + (1-theta)/theta
C(theta,mu) > alpha*(1+alpha)/(1-alpha)**2
```

Đối chiếu lại bài báo. Phân nhóm cấu hình: (A) nằm trong điều kiện gốc kể cả khi lấy cận trên mu_eff, (B) thỏa điều kiện theo mu cơ sở nhưng vượt miền/điều kiện ở một số vòng đầu. Nhóm B chỉ là exploratory; không gọi là được bảo đảm hội tụ. Nếu dãy mu_k -> 0, B Lipschitz với L>0 và giữ min, gamma_k không tăng, có cận dưới min(gamma_0,mu/L)>0 trong số học chính xác. Đây không phải chứng minh hội tụ của x_k. Không nhầm mu thuật toán với vector mean returns, hoặc gamma với lambda điều chuẩn ℓ1. Dùng `mean_returns`, `lambda_reg`, `gamma`, `mu`, `mu_k`, `mu_eff`.

## 5. Giai đoạn 0 — Kiểm kê repository và đề xuất thiết kế (chỉ đọc)

- Kiểm tra cây thư mục, git status, phiên bản Python, dependencies, khả năng import, notebook/cấu hình/test sẵn có. Không chạy notebook toàn phần hoặc sửa mã thuật toán. Chỉ chạy lệnh kiểm tra không phá hủy, tránh import có side effect; có thể đọc AST để lấy signature.
- Lập bảng 7 thuật toán: tên hàm, signature, công thức, giả thiết, cách lấy bước, điểm khởi tạo, tiêu chuẩn dừng, history, return schema và lỗi tiềm ẩn. Đối chiếu IRFBSM gốc và mới từng dòng. Kiểm tra file SA_IFB và Tseng LS thực tế, không suy diễn từ tên.
- Kiểm kê Data: file thực, định dạng, sheet, dòng header, date range, số cột, đơn vị %, giá trị thiếu/sentinel, trùng ngày. Chỉ đọc, không đổi file gốc.
- Xác định đã có mô hình portfolio, prox, metrics, rolling window hay chưa. Kiểm tra tài liệu tham khảo khả dụng.
- Đề xuất cấu trúc tối thiểu dựa trên repo thực và phạm vi sửa từng file. Ghi các quyết định cần người dùng duyệt, nhất là mô hình hard no-short hay cho phép bán khống, đơn vị, period, lựa chọn tham số và đầu ra x hay y.

**Nghiệm thu:** bảng kiểm kê có căn cứ, danh sách blocker và kế hoạch chỉnh sửa, chưa thay đổi code thuật toán hoặc dữ liệu. DỪNG.

## 6. Giai đoạn 1 — Chuẩn hóa giao diện, kiểm thử thuật toán

Chỉ thực hiện sau duyệt Giai đoạn 0. Ưu tiên adapter hoặc bổ sung tham số tùy chọn tương thích ngược; không refactor hàng loạt nếu không cần.

- Giữ các khóa hiện có `x`, `iterations`, `converged`, `residual`, `res`, `residual_history`, `gamma_history` khi có. Bổ sung có kiểm soát `stop_reason`, `time_history`, `n_B`, `n_prox`, `mu_history`, `mu_k_history` và history phần dư chung nếu đã duyệt; ghi rõ gamma đang dùng hay gamma sau cập nhật. Không ép SA-IFB hoặc line search thành IRFBSM.
- Kiểm tra vector, input hữu hạn, max_iter/tol hợp lệ, không mutate input, mẫu số bằng 0, NaN/Inf, dừng do max_iter, nghiệm khởi tạo, cỡ bước dương. Không dùng epsilon tùy tiện để làm sai công thức.
- Test c=0: cùng từng iterate, gamma và iteration count (exact hoặc allclose với sai số công bố, không so thời gian). Test một vòng tính bằng tay với c>0; xác nhận không đổi công thức cập nhật x, gamma không tăng, mu_k đúng chỉ số. Test trường hợp mu_eff không có tác động vì min chọn gamma cũ; test lỗi dừng giả khi gamma rất nhỏ hoặc điểm lặp không đổi nhưng chưa tối ưu.
- Dùng `pytest` hoặc test framework sẵn có; chạy test nhỏ. Với FBM chỉ chạy trong lớp toán tử thỏa cocoercivity. Không tự thay các điều kiện hội tụ.

**Nghiệm thu:** test hồi quy và test toán học đạt, hoặc báo blocker rõ; baseline giữ nguyên kết quả. DỪNG.

## 7. Giai đoạn 2 — Tiêu chuẩn dừng và đo hiệu năng chung

Dựa trên Chương 3 của Sơn, dùng tol mặc định đề xuất `1e-5`, so sánh bổ sung `1e-8` nếu cần; giữ giá trị mặc định API cũ nếu việc đổi gây mất tương thích. `max_iter=10000` là đề xuất, không được tăng riêng cho thuật toán mới để có kết quả đẹp.

Tại nghiệm trả về `x_new` (ghi rõ quy ước chỉ số):

```text
case 1: r_x = ||x_new - x_old||_2
case 2: r_feas = abs(mean_returns @ x - rho)
                 + abs(sum(x)-1) + sum(abs(minimum(x,0)))
case 3: r_vi = ||x - prox(x - gamma_ref*B(x), gamma_ref)||_2 + r_feas
```

Với mô hình cho phép bán khống, bỏ hạng vi phạm không bán khống; với VI tổng quát không có ràng buộc portfolio, dùng phần dư điểm bất động độc lập. Case 2 chỉ đo tính khả thi, không chứng nhận tối ưu. Dùng cùng `gamma_ref > 0` cố định theo bài toán cho mọi thuật toán (ví dụ 1/L khi L>0, lựa chọn cần ghi cấu hình); không nhầm với gamma_k. Theo dõi cả ba phần dư cuối cho mọi case để nhận biết dừng giả. Chuẩn hóa việc kiểm tra tại x0; nếu tái lập case theo từng bước lặp như nguồn, ghi rõ sai khác. Không ghi converged=True chỉ vì max_iter hoặc vì r_x nhỏ khi báo cáo tối ưu; phân biệt `stop_met` và xác nhận residual chung.

Đo wall time bằng `time.perf_counter`, CPU bằng `time.process_time` nếu gọi là CPU. Tách thời gian setup, tuning, solve và kiểm tra/ghi log; đo solve với tiêu chuẩn dừng thực sự đang dùng (bao gồm chi phí kiểm tra dừng). Tính cả số lần B, prox trong line search và kiểm tra dừng; tách số lần chẩn đoán thêm. Tách lượt đo timing khỏi lượt ghi history dày nếu cần; nêu rõ overhead. Dùng cùng máy, seed, điểm khởi tạo, precision, quy ước BLAS threads; median của 3–5 lần đo nếu phù hợp. Không coi số vòng lặp giữa các phương pháp là cùng chi phí.

**Nghiệm thu:** ba tiêu chuẩn được kiểm thử bằng vector tự tính, tất cả adapter có thể chạy chung một runner; timing và stop reason đúng. DỪNG.

## 8. Giai đoạn 3 — Benchmark VI tổng hợp và khảo sát μ_k

Chưa chạy rolling portfolio. Xây dựng ít nhất hai bài toán kiểm thử có nghiệm tham chiếu: (i) quadratic SPD với A=0 hoặc A=aI, B=Qx-b (nghiệm giải hệ tuyến tính), (ii) Lasso chéo hoặc bài toán prox ℓ1 có nghiệm tường minh. Có thể thêm toán tử đơn điệu không cocoercive cho các thuật toán phù hợp, không gán FBM là đối chứng được bảo đảm ở lớp đó. Nếu tập nghiệm không duy nhất, đánh giá phần dư, objective hoặc khoảng cách tới tập nghiệm thay vì ép trùng nghiệm tham chiếu.

- Smoke trước N=10, 50; sau đó N=10,50,100,200,500,1000 với seed và condition number công bố (giới hạn nếu cần). Cùng bài toán và khởi tạo; x_minus1=x0 trừ khi kiểm tra riêng.
- So sánh 7 thuật toán nếu hợp lệ. Với IRFBSM và mới, giữ nguyên gamma_0, mu, theta, alpha; thêm IRFBSM gốc đã tune công bằng làm đối chứng phụ để tránh lợi thế do chọn baseline yếu. Không chọn chung cỡ bước phi hợp lệ cho FBM/Tseng. Thử gamma_0 nhỏ, gần ngưỡng 1/L và lớn hơn ngưỡng cho thuật toán thích nghi (đánh dấu rõ cấu hình exploratory nếu cần).
- Khảo sát c = [0,0.1,0.5,1,2,5,10], p=2; sau đó p=[1.1,1.5,2,3,4] tại một vài c hợp lệ. Tách nhóm A/B ở mục 4. Nếu tài nguyên hạn chế, thu hẹp pilot và ghi rõ, không âm thầm bỏ trường hợp xấu.
- Đo iterations, timing, residual chung, norm sai số nghiệm (nếu duy nhất), objective gap, n_B, n_prox, gamma cuối, gamma history, mu_eff, tỷ lệ đạt ngưỡng, dao động và thất bại. Vẽ semilogy residual theo iteration và thời gian; gamma theo iteration; bảng/heatmap c,p; lưu lịch sử thực.
- Chọn cấu hình ứng viên theo độ chính xác trước, ổn định, sau đó thời gian; dùng seed hoặc bài toán validation độc lập. Chốt cấu hình cần người dùng duyệt trước khi sang dữ liệu thật. Không mặc định phải tìm ra cấu hình thắng.

**Nghiệm thu:** benchmark tái lập được, kết quả c=0 khớp, bảng và hình thật; giải thích khi gamma không đổi hoặc khi cải tiến chậm hơn. DỪNG.

## 9. Giai đoạn 4 — Dữ liệu tài chính, mô hình và nghiệm tham chiếu

**Cổng duyệt bổ sung:** đã được người dùng chốt mô hình, chính sách dữ liệu và kiểm chứng tham chiếu (mục 1) và yêu cầu triển khai ngày 2026-12-11. Áp dụng tập 6 thuật toán và cấu hình ứng viên ở mục 1.

### Data

Dùng file thực có trong `Data/`, không tải mới khi chưa được duyệt. Xác minh dữ liệu lợi suất tháng value-weighted, đổi % sang decimal đúng một lần nếu cần; sentinel/missing (-99.99, -999, NaN) được **điền 0 theo quyết định đã duyệt** (mục 1) và ghi vào manifest. Kiểm tra ngày, thứ tự, cột tài sản, tháng thiếu, duplicate; báo lỗi hoặc dùng chính sách xử lý được duyệt. Không sửa file gốc. Lưu manifest/hash dữ liệu, khoảng thời gian và quy tắc làm sạch.

### Mô hình đề xuất để duyệt

```text
min_x f(x) + lambda_reg*||x||_1 + indicator_C(x)
f(x) = ||R@x - rho*ones(T)||_2**2 / T
C = {x: sum(x)=1, mean_returns@x=rho, x>=0}  # hard no-short
mean_returns = mean(R, axis=0)
rho = mean(mean_returns)  # lợi suất lịch sử của 1/N
B(x) = (2/T)*R.T@(R@x - rho*ones(T))
L = (2/T)*||R||_2**2
A = subdiff(lambda_reg*||x||_1 + indicator_C)
```

**Cảnh báo quan trọng:** với x>=0 và sum(x)=1, ||x||_1=1 trên C. Do vậy lambda_reg chỉ cộng hằng số vào objective và không tạo thưa trực tiếp hoặc thay đổi tập nghiệm. Không chạy grid lambda_reg như thể đây là cơ chế tạo thưa trong hard no-short. Khi dùng mô hình này, resolvent chính xác là phép chiếu lên C; có thể giữ lambda cố định hoặc tái lập grid chỉ để kiểm tra tính bất biến (cần duyệt). Nếu muốn kiểm soát bán khống và khảo sát regularization, đề xuất một mô hình riêng bỏ x>=0 nhưng giữ hai đẳng thức, dùng prox của tổng ℓ1 + indicator_C thực sự (không mặc nhiên dùng soft threshold rồi projection). Không tự chuyển mô hình hoặc thêm penalty/ridge/ràng buộc khác để tránh suy biến. Nếu source sử dụng splitting khác, mô tả chính xác sự tương đương hoặc khác biệt trước khi chọn.

- Kiểm tra gradient bằng finite difference, L qua spectral norm, prox bằng nghiệm QP/convex solver độc lập hoặc KKT. Xử lý rank-deficient, hai đẳng thức phụ thuộc, rho khả thi. Chọn solver dựa trên dependency đã có, không cài mới tự ý. Nếu prox gần đúng, ghi tolerance và trạng thái solver.
- Tạo nghiệm tham chiếu tối ưu trên cùng objective/ràng buộc bằng solver độc lập đủ chính xác; không dùng thuật toán mới làm ground truth. Đánh giá objective gap, feasibility và VI residual. FF100 có thể không duy nhất do T=60<N=100; khác biệt trọng số không nhất thiết là sai.
- Smoke FF10 trên đúng một cửa sổ có dữ liệu hợp lệ. Không chạy backtest toàn bộ.

**Nghiệm thu:** model và splitting được duyệt, gradient/prox được kiểm tra, nghiệm tham chiếu khả dụng, dữ liệu sạch có manifest. DỪNG.

## 10. Giai đoạn 5 — Rolling window và pilot W1–W3 (FF48, FF100; xem quyết định mục 1)

Kế thừa Sơn: training 60 tháng, test 12 tháng, stride 12 tháng; tái tối ưu cuối tháng 6. Mục tiêu OOS tái lập 07/1976–06/2006 (30 cửa sổ), cần dữ liệu 07/1971–06/2006. Tài liệu Sơn mô tả dữ liệu 1976–2006 nhưng bảng bắt đầu OOS 1976; ghi rõ cách xử lý nếu dữ liệu không đủ, không tạo tháng giả. FF10 là pilot bổ sung, không phải dataset được báo cáo trong đồ án Sơn.

```text
W1: train 1971-07..1976-06, test 1976-07..1977-06
W2: train 1972-07..1977-06, test 1977-07..1978-06
...
W30: train 2000-07..2005-06, test 2005-07..2006-06
```

- Xác định windows bằng tháng lịch, kiểm tra 60/12 tháng liên tiếp, train_end < test_start và không trùng OOS. Dữ liệu test không được dùng cho gradient, L, rho, chọn lambda hoặc chọn c,p.
- Nếu mô hình cho phép bán khống hoặc có regularizer hữu hiệu, lưới nguồn `np.logspace(-4, log10(5), 20)`; chọn bằng Sharpe trên dữ liệu training theo giao thức đã duyệt. Đề xuất validation theo thứ tự thời gian (không shuffle; tách phần fit/validation trong 60 tháng) rồi refit đủ 60 tháng. Ghi rõ đây là điều chỉnh nếu nguồn không xác định chi tiết CV. So sánh solver trên cùng lambda_reg để tách hiệu năng thuật toán khỏi lựa chọn mô hình; tuning riêng là thí nghiệm phụ. Không chọn c,p dựa trên OOS.
- Quy ước lợi suất phải được duyệt: `R_test @ x` tương ứng trọng số mục tiêu cố định mỗi tháng (tái cân bằng ngầm hàng tháng); nếu thực sự buy-and-hold 12 tháng, cập nhật trọng số theo lợi suất mỗi tháng. Không đánh đồng hai cách. Naive 1/N dùng cùng giao thức nắm giữ. Turnover phải nhất quán với quy ước này.
- Không tự clip/normalize/project nghiệm để che sai số. Nếu muốn dùng y hoặc repair để giao dịch, lưu riêng nghiệm raw và repaired, đo chi phí và phần dư, áp dụng chung theo giao thức được duyệt. Cửa sổ thất bại phải có status và được báo cáo; không âm thầm bỏ hoặc thay bằng naive.
- Pilot FF10: chạy 1 cửa sổ trước, sau đó tối đa 3 cửa sổ, 6 solver trong phạm vi mới nếu hợp lệ + naive, 3 cases; không có SA-IFB. Lưu weights, monthly returns, config, residuals, timings và lỗi. Kiểm thử no-look-ahead bằng thay đổi dữ liệu test mà weights đã chọn phải giữ nguyên.

**Nghiệm thu:** rolling runner đúng lịch, không rò rỉ, kết quả pilot đối chiếu solver tham chiếu, đủ thông tin để duyệt cấu hình chính thức. DỪNG.

## 11. Giai đoạn 6 — Thực nghiệm FF48 chính thức

Sau khi duyệt pilot và chốt tham số, chạy FF48 với cả ba tiêu chuẩn dừng, 6 thuật toán trong phạm vi mới nếu hợp lệ và naive; không có SA-IFB. Chạy một cửa sổ smoke rồi toàn bộ khoảng OOS đã duyệt. Lưu cấu hình trước khi chạy, checkpoint theo cửa sổ để resume không ghi đè. Lưu kết quả ngay cả khi phương pháp mới thua hoặc không hội tụ.

Các chỉ số hàng tháng (decimal): `annual_return = 12*mean(r)`, `annual_volatility = sqrt(12)*std(r,ddof=1)`, `sharpe = annual_return/annual_volatility` theo quy ước m/σ của Sơn (không trừ risk-free; nếu dùng excess return phải báo khác). Khi volatility=0, ghi undefined, không gán vô hạn tùy ý. Số active = count(abs(x)>1e-5) mặc định đề xuất; ghi cả số short, tổng negative exposure, feasibility, objective và optimality residual. Không gọi annual_return là CAGR.

Xuất bảng OOS tổng thể và theo các nhóm 5 năm tương ứng nguồn (nếu đủ dữ liệu), bảng iterations/time/call counts, tỷ lệ stop_met, tỷ lệ đạt residual chung, số cửa sổ thất bại. Vẽ số tài sản active theo thời gian và mean, convergence ở cửa sổ cuối và một cửa sổ khó được chọn theo quy tắc công bố, gamma history. Tính speedup từ thời gian ghép cặp cùng bài toán/case, ghi mẫu số và số cửa sổ hợp lệ. Báo cả số lần mới thắng/hòa/thua baseline.

**Nghiệm thu:** đầy đủ kết quả thật FF48, raw CSV và hình, khả năng tái lập, không che thất bại. DỪNG.

## 12. Giai đoạn 7 — Thực nghiệm FF100 chính thức

Lặp lại đúng giao thức FF48 đã duyệt trên FF100 với tập 6 thuật toán nếu hợp lệ, không có SA-IFB. Không tune trên OOS FF100, không sửa tiêu chuẩn dừng hoặc thời gian đo để ưu tiên thuật toán mới. Nếu cấu hình thất bại, ghi nhận và xin duyệt thí nghiệm bổ sung riêng. Kiểm tra đặc biệt rank-deficiency và nghiệm không duy nhất. Nếu muốn FF10 toàn kỳ làm benchmark bổ sung, xin duyệt trước, không tự chạy.

**Nghiệm thu:** cùng schema với FF48, bảng và đồ thị có thể so sánh, báo cáo thất bại và giới hạn. DỪNG.

## 13. Giai đoạn 8 — Độ nhạy và kiểm định thống kê

- Bổ sung benchmark tài chính GMV, IVP, S-GMV trên FF48 và FF100 (quyết định người dùng 2026-12-11); công thức/ước lượng shrinkage cần trình duyệt trước khi chạy.

Chỉ dùng tập 6 thuật toán đã duyệt cho mọi thí nghiệm/bảng/hình mới, không đưa SA-IFB trở lại. Giữ nguyên kết quả lịch sử có SA-IFB.

- Khảo sát độ nhạy c,p và các tham số mu,theta,alpha,gamma_0 (thay một yếu tố mỗi lần, phân nhóm miền tham số). Chọn cửa sổ hoặc tập development đã duyệt. Không biến phân tích OOS hậu nghiệm thành lựa chọn cấu hình chính thức.
- Nếu lambda_reg thực sự ảnh hưởng mô hình, khảo sát lưới mở rộng [1e-6,10] như Sơn. Với hard no-short, kiểm tra bất biến objective trừ hằng số; không diễn giải khác biệt do tolerance như tác dụng sparsity của ℓ1.
- Tính turnover, mean–variance utility, chi phí giao dịch nếu đã thống nhất hệ số risk aversion, công thức turnover (half-L1 hoặc L1), phí và tần suất. Không áp dụng ngầm tham số chưa duyệt.
- Kiểm định chênh lệch Sharpe với Jobson–Korkie hiệu chỉnh Memmel và Ledoit–Wolf bootstrap theo nguồn (kiểm tra công thức và assumptions). Dùng chuỗi OOS ghép đúng tháng; bootstrap tái lấy mẫu chung theo thời gian, có seed, ghi block length, số lần bootstrap, CI/p-value; nếu thiếu điều kiện triển khai, báo rõ thay vì gắn nhãn sai. Không coi chênh lệch Sharpe không đáng kể là bằng chứng thuật toán vượt trội. Nếu nhiều phép kiểm định, báo cách xử lý multiplicity hoặc giới hạn diễn giải.
- Nếu hai solver tối ưu cùng bài toán nhưng trọng số hoặc Sharpe khác, điều tra tolerance, không duy nhất, prox error và feasibility trước khi kết luận cải tiến tài chính.

**Nghiệm thu:** bảng phân tích có căn cứ, cấu hình tái lập, kết quả âm cũng được giữ. DỪNG.

## 14. Giai đoạn 9 — Tổng hợp báo cáo và đóng gói tái lập

Tổng hợp kết quả đã duyệt, không chạy thêm thí nghiệm chưa được phép. Viết báo cáo Markdown tiếng Việt gồm mô hình, thuật toán, cấu hình, môi trường, bảng, hình và nhận xét; phân biệt kết quả lý thuyết đã chứng minh, dự đoán và thực nghiệm. Không sao chép số liệu từ Sơn như kết quả của mình. Không tuyên bố tính mới hoặc hội tụ mạnh khi chưa có chứng minh. Tạo README với lệnh tái lập từng giai đoạn, dependency versions, seed, hash dữ liệu và vị trí output. Rà soát test, đường dẫn tương đối, không hardcode đường dẫn máy cá nhân. DỪNG để người dùng duyệt cuối cùng.

## 15. Cấu trúc và định dạng đầu ra đề xuất (không tạo hết ngay)

Tận dụng cấu trúc repo trước. Chỉ tạo module khi chức năng chưa tồn tại, ưu tiên script chạy được không phụ thuộc notebook, notebook dùng để gọi runner và trình bày kết quả. Ví dụ:

```text
configs/                   # JSON hoặc YAML tùy dependency có sẵn
experiments/               # benchmark_vi, sensitivity_mu, rolling_portfolio
tests/                     # unit/regression/integration (tên thư mục thực: tests)
docs/PROGRESS.md
docs/reviews/stage_XX.md
results/<run_id>/          # config, manifest, logs, csv, histories, figures
```

Đề xuất các module `stopping_criteria.py`, `portfolio_model.py`, `portfolio_metrics.py`, `rolling_window.py` chỉ khi cần. Giữ tên file thuật toán hiện có. Tách data khỏi output, không ghi output lớn vào git nếu chưa được đồng ý.

Schema tối thiểu summary CSV: `run_id,dataset,window_id,train_start,train_end,test_start,test_end,algorithm,stop_case,seed,lambda_reg,gamma_init,gamma_final,mu,theta,alpha,c,p,iterations,stop_met,stop_reason,wall_seconds,cpu_seconds,n_B,n_prox,r_x,r_feas,r_vi,objective,objective_gap,n_active,n_short,negative_exposure,status,error_message`. Dùng null khi không áp dụng, không điền 0 giả. Lưu weights theo asset_id và OOS returns theo date, không mất mapping cột. Log iteration ghi rõ index, gamma_used, gamma_next, mu_eff, residual và elapsed time. Lưu CSV UTF-8, hình PNG và PDF/SVG nếu phù hợp, title/label/unit/legend rõ, log-scale residual với xử lý zero chỉ phục vụ hiển thị, không sửa raw data.

## 16. Lệnh bắt đầu

Khi người dùng yêu cầu bắt đầu, hãy đọc toàn bộ chỉ dẫn này, thực hiện Giai đoạn 0 duy nhất và báo cáo. Khi quay lại một phiên mới, đọc `docs/PROGRESS.md`, kiểm tra lời duyệt của người dùng, chỉ thực hiện đúng giai đoạn được cho phép. Nếu chưa xác định đã được duyệt, hỏi ngắn gọn; tuyệt đối không tự chạy các giai đoạn còn lại.
