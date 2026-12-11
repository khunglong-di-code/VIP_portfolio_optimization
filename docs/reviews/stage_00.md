# Báo cáo Giai đoạn 0 — Kiểm kê repository

Ngày 2026-12-11 (Asia/Saigon). Trạng thái **REVIEW**. HEAD `4e12071`.

## 1. Mục tiêu và phạm vi đã thực hiện

Đã đọc toàn bộ AGENTS.md bằng UTF-8, kiểm kê working tree, đọc 7 thuật toán và common_libs.py, phân tích AST, kiểm tra import, đọc cấu trúc và toàn bộ ô dữ liệu của 3 workbook XLSX. Không chạy thuật toán hoặc notebook, không tune, không backtest và không sửa dữ liệu.

### Hiện trạng và thay đổi sẵn có của người dùng

```text
.gitignore
AGENTS.md                         # untracked từ đầu
common_libs.py
FBM.py
IRFBSM.py
IRFBSM_relaxed_mu.py               # untracked từ đầu
MFBSM_Tseng.py
MFBSM_Tseng_LS.py                  # untracked từ đầu
RMFBSM.py
SA_IFB.py                         # untracked từ đầu
Data/
  FF10_AVG_Value_Weighted_Returns_Monthly.xlsx
  FF48_AVG_Value_Weighted_Returns_Monthly.xlsx
  FF100_AVG_Value_Weighted_Returns_Monthly.xlsx
__pycache__/                      # đã có, bị ignore
```

Git báo `D VIP_full_algorythms.ipynb`, `D VIP_portfolio_optimize.ipynb`, `D readme.md`; các diff là deletion, không có thay đổi nội dung tracked khác. Đã đọc diff và tham khảo nội dung HEAD của notebook để nhận biết chức năng cũ, chỉ trong bộ nhớ; không khôi phục, không chạy, không coi các notebook là file hiện hữu. Không có requirements, pyproject, cấu hình thí nghiệm, test suite, rolling runner hoặc báo cáo tiến độ trước đó trong working tree.

### Môi trường

| Thành phần | Kết quả thực tế |
|---|---|
| Python | 3.10.11, 64-bit MSC v.1929; executable `C:\Users\DoKhu\AppData\Local\Programs\Python\Python310\python.exe` |
| NumPy | 2.2.6, import thành công |
| pandas | 2.3.3, import thành công |
| matplotlib | 3.10.9, import thành công |
| SciPy | metadata 1.15.3 và module spec có; chưa import/chạy solver |
| openpyxl, pytest, cvxpy | không có package metadata và module spec |
| Mã nguồn | AST 8/8 đạt; import 8/8 đạt |

AST xác nhận ở cấp module chỉ có import và định nghĩa hàm trước khi thử import. Chạy `python -B` để không tạo bytecode mới. Không gọi hàm vẽ nên không mở GUI. common_libs import pandas/matplotlib ngay ở cấp module; vì vậy các solver dùng check_vector cũng phụ thuộc hai thư viện này dù không lập bảng/vẽ.

## 2. File tạo/sửa và file giữ nguyên

Chỉ tạo hai tài liệu:

- `docs/PROGRESS.md`: trạng thái, kết quả, blocker và cổng phê duyệt.
- `docs/reviews/stage_00.md`: bảng kiểm kê, bằng chứng, kế hoạch và lệnh đọc lại.

Giữ nguyên toàn bộ 8 file Python, AGENTS.md, .gitignore, ba XLSX, các file untracked ban đầu và ba deletion của người dùng. Không cài dependency, commit, push hoặc khôi phục file.

## 3. Công thức, API, tham số và quyết định chưa xác nhận

### Chữ ký thực tế của 7 thuật toán

Trong bảng, `M=10000`, `t=1e-8`, `I=(1,10,100,1000,10000)` là cách viết gọn của các default thực tế, không phải alias trong code.

| File: dòng | Hàm và signature |
|---|---|
| FBM.py:5 | `fbm(x0, B, prox, gamma, max_iter=M, tol=t, iter_list=I)` |
| MFBSM_Tseng.py:5 | `mfbm_tseng(x0, B, prox, gamma, max_iter=M, tol=t, iter_list=I)` |
| MFBSM_Tseng_LS.py:5 | `mfbm_tseng_linesearch(x0, B, prox, gamma, max_iter=M, tol=t, iter_list=I, mu=0.9, beta=0.5, max_backtracks=60)` |
| RMFBSM.py:5 | `rmfbsm(x0, B, prox, gamma, theta, mu, max_iter=M, tol=t, iter_list=I)` |
| IRFBSM.py:4 | `irfbsm(x_minus1, x0, B, prox, gamma, theta, mu, alpha, max_iter=M, tol=t, iter_list=I)` |
| IRFBSM_relaxed_mu.py:6 | `irfbsm_relaxed_mu(x_minus1, x0, B, prox, gamma, theta, mu, alpha, c=0.5, p=2.0, max_iter=M, tol=t, iter_list=I)` |
| SA_IFB.py:4 | `sa_ifb(x_minus1, x0, x1, B, prox, gamma, mu_step=0.5, tau=0.1, alpha_power=0.99, eta_power=1.1, summable_power=3.0, max_iter=M, tol=t, iter_list=I)` |

Mọi API gọi `B(vector)` và `prox(vector, gamma)`; không có prox portfolio cụ thể trong working tree.

### Công thức và bước lặp thực tế

Ký hiệu `g` là bước đang dùng; `d=||B(u)-B(y)||`, `n=||u-y||`; `y=prox(u-g*B(u),g)` trừ FBM chỉ có bước prox. Đây là tóm tắt code, chưa phải xác nhận với PDF.

| Thuật toán | Điểm đầu, công thức | Bước và kiểm tra điều kiện hiện có | Giả thiết cần xác nhận khi sử dụng |
|---|---|---|---|
| FBM | `x=x0`; `x_new=prox(x-g*B(x),g)` | g cố định, hữu hạn >0 | A đơn điệu cực đại; B cocoercive và bước phù hợp; code không biết L/cocoercivity |
| Tseng | `x=x0`, u=x; `x_new=y+g*(B(x)-B(y))` | g cố định, hữu hạn >0 | B đơn điệu Lipschitz, bước phù hợp; code không kiểm tra ngưỡng theo L |
| Tseng LS | `x=x0`, u=x; hiệu chỉnh Tseng | mỗi vòng reset về gamma đầu vào; thử g=gamma*beta^j, j=0..max_backtracks; nhận khi `g*d<=mu*n`; mu,beta trong (0,1); thất bại raise RuntimeError | B và A phù hợp FBF; chưa đối chiếu nguồn, không suy ra nhãn Armijo–Goldstein chỉ từ docstring |
| RFBSM (file RMFBSM) | `x=x0`, u=x; `x_new=(1-theta)*x+theta*y+theta*g*(B(x)-B(y))` | `g_next=min(g,mu*n/d)` nếu d>0, ngược lại giữ g; theta trong (0,1], mu trong (0,1) | giả thiết nguồn RFBSM chưa đối chiếu; tên file không có nghĩa là quán tính |
| IRFBSM | `x=x0`, `x_prev=x_minus1`; u=w=`x+alpha*(x-x_prev)`; `x_new=(1-theta)*w+theta*y+theta*g*(B(w)-B(y))` | như RFBSM tại w; alpha trong [0,1); kiểm tra C(theta,mu)>alpha*(1+alpha)/(1-alpha)^2 | đối chiếu điều kiện gốc với PDF còn thiếu |
| IRFBSM relaxed mu | đầu và x_new như IRFBSM | thay mu bằng `mu+c/(k+1)^p` trong min; c>=0 hữu hạn, p>1 hữu hạn; chỉ kiểm tra điều kiện với mu cơ sở | không có chứng minh hội tụ trong repo; chưa phân loại A/B tự động |
| SA-IFB (nhãn trong code) | bắt đầu tại x1, giữ x0 và x_minus1; w và x_new xem dưới | `g_next=min(g+rho_k,(mu_step+xi_k)*n/d)`; d=0 thì g+rho_k | cần PDF để xác nhận đúng Thuật toán 2.1 của Sơn; không gọi đây là IRFBSM |

SA_IFB.py:78–145 thực hiện chính xác:

```text
alpha_k = 1/(k+1)^alpha_power
eta_k = 1/(k+1)^eta_power
mu_k = rho_k = xi_k = 1/(k+1)^summable_power
d1 = x-x_prev; d2 = x_prev-x_prev2
theta_k = min(eta_k/||d1||,tau) nếu ||d1||>0, ngược lại tau
delta_k = max(-eta_k/||d2||,-mu_k) nếu ||d2||>0, ngược lại -mu_k
w = (1-alpha_k)*x + theta_k*d1 + delta_k*d2
y = prox(w-g*B(w),g)
x_new = y-g*(B(y)-B(w))
```

SA-IFB có hệ số co `(1-alpha_k)` và hai hiệu quán tính; bước có thể tăng. Kiểm tra hiện tại: gamma dương hữu hạn, 0<mu_step<1, tau>=0 hữu hạn, 0<alpha_power<=1, eta_power>alpha_power, summable_power>1, max_iter>=1, tol>0. Một số kiểm tra chưa loại NaN/Inf hoặc kiểu không nguyên, cần test ở Giai đoạn 1.

### Dừng, history, schema và rủi ro

Tất cả 7 phương pháp dừng khi `||x_new-x||_2<=tol` sau một vòng, không kiểm tra nghiệm tại điểm đầu; `converged=True` chỉ có nghĩa điều kiện này thỏa. Hết max_iter vẫn trả nghiệm với converged=False. Chưa có kiểm tra tối ưu độc lập, thời gian hoặc n_B/n_prox chuẩn hóa.

Đặt schema chung S = `x, iterations, converged, residual, res, residual_history`.

| Phương pháp | Return/history | Lỗi tiềm ẩn thấy qua đọc mã, chưa thực thi test |
|---|---|---|
| FBM | S | thiếu validation max_iter/tol; bước không được kiểm tra theo cocoercivity |
| Tseng | S | thiếu validation max_iter/tol; không kiểm tra g theo L, có thể dừng giả |
| Tseng LS | S + `gamma_history, backtrack_history, total_backtracks, prox_calls` | có validation max_iter/tol; backtracking failure làm mất kết quả từng phần qua exception; chưa đếm B; gamma_history có nghĩa khác các phương pháp adaptive |
| RFBSM | S + gamma_history | thiếu validation max_iter/tol; gamma rất nhỏ có thể khiến r_x nhỏ khi chưa tối ưu |
| IRFBSM | S + gamma_history | như RFBSM; x_prev ban đầu không copy trực tiếp nhưng code không gán phần tử vào input; cần test không mutate |
| relaxed mu | S + gamma_history + mu_history + mu_k_history | như IRFBSM; điều kiện chỉ theo mu cơ sở, chưa kiểm tra cận mu_eff; mu_eff lớn có thể để min giữ bước cũ |
| SA-IFB | S + gamma_history | res[0]=x1, lần k=1 sinh x2; khác chỉ số vật lý của các solver còn lại; validation chưa đầy đủ |

`res` lưu copy điểm đầu, các mốc iter_list và điểm cuối; residual_history lưu mọi vòng, mốc 0 là NaN. RFBSM/IRFBSM/relaxed/SA-IFB lưu gamma_history[0] là bước đầu và gamma_history[k] là **bước sau cập nhật**, chưa dùng cho x_new ở vòng k. LS lưu gamma_history[0] là bước thử sigma, gamma_history[k] là **bước nhận đang dùng**. LS có prox_calls = iterations + tổng số lần giảm; không đồng nhất khóa này với số B hoặc mọi chi phí chẩn đoán.

check_vector trong common_libs.py:5 ép dtype=float rồi reshape(-1), kiểm tra shape và tính hữu hạn; vì thế đầu vào ma trận vẫn có thể bị làm phẳng, vector rỗng chưa bị loại. Norm có thể overflow dù các thành phần hữu hạn; chưa có kiểm tra residual hữu hạn rõ ràng. Không có history y, time, stop_reason. Các callback B/prox tùy ý vẫn có thể mutate đầu vào; chưa được kiểm thử.

### Đối chiếu IRFBSM gốc và mới theo từng khối thực thi

| IRFBSM.py | IRFBSM_relaxed_mu.py | Kết quả đọc mã |
|---|---|---|
| 4–6 | 6–12 | thêm c,p và đổi tên hàm; các default cũ giữ nguyên |
| 49–52 | 68–73 | cùng khởi tạo, bản mới copy thêm x_minus1 |
| 54–78 | 79–115 | cùng kiểm tra gamma/theta/mu/alpha và bất đẳng thức C; bản mới thêm c,p |
| 80–86 | 121–130 | cùng history cũ; thêm hai history mu |
| 88–101 | 136–162 | cùng range bắt đầu 1, w, Bw, y, By và công thức x_new, thứ tự tính giữ nguyên |
| 103–104 | 165–170 | cùng chuẩn Euclid của x_new-x |
| không có | 173–177 | tính mu_k và mu_effective, lưu history |
| 106–111 | 180–194 | cùng numerator, denominator, min và nhánh d=0; chỉ thay mu bằng mu_effective |
| 113–128 | 196–216 | cùng kiểm tra bước, cập nhật điểm/bước, lưu nghiệm và dừng |
| 130–140 | 222–235 | cùng schema cũ; thêm mu_history/mu_k_history |

Theo code, `res[0]=x0`, vòng code k=1 sinh x1 bằng bước gamma đầu vào; sau đó cập nhật gamma cho vòng 2. Dãy đầu tiên là `mu_k=c/2**p`. Trong ký hiệu toán bắt đầu tại x0, vòng code k tương ứng cập nhật từ x_(k-1) sang x_k; vì vậy tránh gọi gamma_history[k] là bước đã dùng ở vòng k. Không thêm xi, không bỏ min, không clip mu_eff, không đổi theta/alpha. c=0 có cùng công thức và thứ tự phép toán chính; **chưa chạy test hồi quy nên chưa xác nhận trùng iterate thực tế**.

Điều kiện C trong cả hai file khớp biểu thức AGENTS.md mục 4. Nguồn xác nhận hiện tại chỉ là AGENTS.md và code, chưa phải bài báo. Phân nhóm A/B nên dùng cận trên `mu+c/2**p` theo chỉ số hiện tại; không tự clip hoặc từ chối nhóm B nếu chưa duyệt giao thức. Tính gamma không tăng của hai IRFBSM theo min không chứng minh hội tụ x.

### Dữ liệu thực

Đọc XLSX như ZIP/XML, không cần openpyxl. Mỗi file chỉ có Sheet1, header hàng 1, A1 trống, ngày YYYYMM ở A2:A1204, dữ liệu hàng 2–1204. Có đúng 1203 tháng tăng liên tiếp từ 1926-07 đến 2026-09, không duplicate hoặc tháng khuyết. Tên cột tài sản không trùng. Toàn bộ ô tài sản tồn tại, là số hữu hạn; không có ô trống hoặc công thức trong vùng dữ liệu. A1 trống là ô header ngày, không phải lợi suất thiếu.

| File (trong Data/) | Kích thước byte | Vùng | Số tài sản/ô số | Min/max raw, gồm sentinel | Ô -99.99 toàn kỳ | Ô -99.99 trong 1971-07–2006-06 |
|---|---:|---|---:|---|---:|---:|
| FF10_AVG_Value_Weighted_Returns_Monthly.xlsx | 93642 | A1:K1204 | 10 / 12030 | -34.86 / 79.79 | 0 | 0 |
| FF48_AVG_Value_Weighted_Returns_Monthly.xlsx | 380228 | A1:AW1204 | 48 / 57744 | -99.99 / 300 | 2400 | 0 |
| FF100_AVG_Value_Weighted_Returns_Monthly.xlsx | 1077979 | A1:CW1204 | 100 / 120300 | -100 / 275 | 1455 | 136 |

Đã kiểm tra thêm -999 và -999.99: không có. Không tự coi -100 là sentinel. FF48 có -99.99 từ 1926-07 đến 1969-06. FF100 có -99.99 đến tháng cuối file; trong period mục tiêu, 136 ô phân bố trên 84 tháng từ 1975-07 đến 2004-06, tại CU=ME10 BM8 (24 ô), CV=ME10 BM9 (24), CW=BIG HiBM (76), BS=ME7 BM10 (12). Như vậy đủ lịch không đồng nghĩa đủ giá trị hợp lệ; cửa sổ đầu FF100 đã chứa sentinel.

FF10 có cột NoDur, Durbl, Manuf, Enrgy, HiTec, Telcm, Shops, Hlth, Utils, Other. FF48 từ Agric đến Other. FF100 là danh mục size×book-to-market, từ SMALL LoBM đến BIG HiBM; không phải 100 ngành. Mapping giữ nguyên theo header.

Tên file nói Monthly/Value_Weighted; workbook không có nhãn đơn vị %, format phần trăm hoặc chú giải nguồn. Giá trị raw (ví dụ FF10 1926-07 NoDur=1.44) và loader trong notebook HEAD đều phù hợp với **đơn vị % được dự kiến**, nhưng provenance/value-weighted và đơn vị chưa được xác nhận độc lập bằng tài liệu gốc. Chưa chuyển đổi; đề xuất duyệt chia 100 đúng một lần trước mô hình. Không tải dữ liệu mới.

SHA-256 dữ liệu (để kiểm tra lại file gốc):

```text
FF10  93e65374b8e0e8761e1361fe7c929be07b15cd7e152800b35ddfc0f9d85a4faf
FF48  bb633ef38ef338e61fd9e7e9568cfad9bce8afe063592f932603b880785d2df4
FF100 67bf0140eb77791a4b0ffede371070ebf083e090b3540af32c797943f6249bc4
```

### Chức năng portfolio sẵn có và tài liệu

Working tree chỉ có kiểm tra vector, bảng iteration và đồ thị residual theo iteration trong common_libs; chưa có model/prox portfolio, financial metrics hoặc rolling window đang sử dụng được.

Chức năng cũ ở **notebook đã xóa, xem từ HEAD**: loader CSV/ZIP/Excel, parse ngày, nhận diện sentinel, chia 100, inspect_returns; get_last_5_years lấy tail(60); prepare_problem tạo gradient `(2/T)*R.T@(R@x-p)` và phép chiếu CVXPY/OSQP lên hai đẳng thức + x>=0. Đây là mô hình hard no-short không có regularizer hữu hiệu; prox bỏ qua gamma vì là projection. Cấu hình cũ CLEAN=True, FILL="zero" không phù hợp yêu cầu mới, không tái sử dụng nguyên trạng. Có biến TRAIN_MONTHS/TEST_MONTHS/FIRST_TEST/LAST_TEST nhưng chưa có runner rolling trong các hàm tìm thấy. Không sao chép output notebook làm kết quả kiểm thử mới.

Thiếu toàn bộ sáu tài liệu trong phạm vi repository được cung cấp:

- 2021_VIP_Cholamjiak_Relax_JSC.pdf
- DATN_NguyenTheSon.pdf
- SonNT_NCKH_B2026_V6.pdf
- Sparse and stable Markowitz portfolios.pdf
- demiguel2007.pdf
- NguyenQuangChien_DA1_CoThuyChecked.pdf

Không tìm tài liệu ngoài workspace hoặc thay công thức từ trí nhớ. Vì vậy chưa xác nhận SA-IFB đúng nguồn, điều kiện hội tụ nguyên bản, Chương 3 và các công thức thống kê theo nguồn.

### Quyết định cần duyệt và thiết kế tối thiểu đề xuất

1. **Giai đoạn 1:** giữ 7 file và các chữ ký mặc định; thêm tùy chọn/metadata tương thích ngược khi cần. Validation hữu hạn, vector, max_iter/tol, không mutate; thêm stop_reason, time_history, n_B, n_prox và quy ước gamma_used/gamma_next, giữ các khóa cũ. Chưa thay tiêu chuẩn dừng mặc định; phần dư chung/runner thuộc Giai đoạn 2.
2. Giữ k bắt đầu 1, mu_k đầu c/2^p, c=0 tái tạo gốc; output mặc định vẫn là raw x. Lưu y chỉ nếu được duyệt bổ sung; không repair/normalize/clip. SA-IFB cần mapping res[0]=x1 riêng, đề xuất khởi tạo ba điểm bằng nhau cho so sánh sau này, chờ duyệt.
3. Tạo tests/ nhỏ ở Giai đoạn 1, ưu tiên unittest trong thư viện chuẩn vì pytest chưa có; nếu chọn pytest cần cho phép cài dependency. Test hồi quy c=0 theo từng iterate/gamma/count, một vòng c>0, nhánh min không tác động, mẫu số 0, input lỗi, max_iter, dừng giả. Không tune hoặc chạy benchmark ở giai đoạn này.
4. Tận dụng common_libs, chưa cần refactor để bỏ pandas/matplotlib. Chỉ thêm adapter nếu runner chung thực sự cần. Sau đó mới cân nhắc stopping_criteria.py (GĐ2), experiments/ và configs/ JSON (GĐ3), portfolio_model.py và loader (GĐ4), portfolio_metrics.py/rolling_window.py (GĐ5). Không tạo tất cả ngay. Khi tái dùng ý tưởng loader cũ phải bỏ chính sách fill-zero; không khôi phục notebook đã xóa nếu chưa được yêu cầu.
5. **Mô hình:** chốt hard no-short với prox projection hay cho phép bán khống. Với no-short và sum(x)=1, ||x||_1=1: lambda_reg chỉ cộng hằng, không tạo thưa trực tiếp; đề xuất không grid lambda vì sparsity. Nếu chọn bán khống, phải duyệt model và prox đúng của tổng l1+indicator, không soft-threshold rồi projection tùy ý. Chưa triển khai lựa chọn nào.
6. **Dữ liệu:** xác nhận đơn vị % và chia 100 một lần, nguồn monthly value-weighted; chọn chính sách FF100 cho 136 ô mã thiếu. Đề xuất trước tiên đánh dấu lỗi/cửa sổ bị ảnh hưởng và trình phương án giữ universe hoặc đổi period/universe để duyệt; không tự điền, bỏ dòng/tài sản hoặc thay nguồn. FF48/FF10 đủ giá trị theo các kiểm tra đã làm trong period đề xuất.
7. **Period và tham số:** đề xuất train 60/test 12/stride 12, OOS 1976-07–2006-06 và dữ liệu 1971-07–2006-06 theo AGENTS.md, chưa tái lập hay chạy. Các lựa chọn tol=1e-5, max_iter=10000, gamma_ref=1/L, gamma_0, mu/theta/alpha, c/p và validation chỉ là đề xuất cho giai đoạn thích hợp. Không dùng mặc định notebook cũ max_iter=100000 làm cấu hình được duyệt.
8. **Quy ước nắm giữ:** cần chốt trọng số mục tiêu mỗi tháng (`R_test@x`) hay buy-and-hold 12 tháng; raw x hay y cho giao dịch. Không quyết định ngầm khi làm Giai đoạn 1. Xử lý benchmark 1/N, turnover và chi phí sau khi thống nhất.

## 4. Lệnh đã chạy và kết quả kiểm tra

Các nhóm lệnh đã thực hiện:

```powershell
Get-Content -Encoding UTF8 -LiteralPath AGENTS.md -Raw
git status --short
git diff --stat
git diff --numstat
git diff -- readme.md
git diff -- VIP_full_algorythms.ipynb VIP_portfolio_optimize.ipynb
git ls-files
git rev-parse --short HEAD
git diff --check
Get-ChildItem -Force
Get-Command python,python3,py -ErrorAction SilentlyContinue
Get-Content -Encoding UTF8 FBM.py,IRFBSM.py,IRFBSM_relaxed_mu.py,MFBSM_Tseng.py,MFBSM_Tseng_LS.py,RMFBSM.py,SA_IFB.py,common_libs.py
rg --no-ignore -n -g '*.py' 'def |for k|gamma_new|residual <=' .
$env:PYTHONIOENCODING='utf-8'
# Các đoạn Python đọc AST/import/XLSX được truyền qua stdin:
# @' ... '@ | python -B -
```

Diff notebook được đọc qua subprocess trong Python; JSON HEAD chỉ được parse trong bộ nhớ, không thực thi cell. Python kiểm tra metadata bằng importlib.metadata.version, module spec bằng importlib.util.find_spec, AST bằng ast.parse và ast.unparse; sau khi rà top-level mới importlib.import_module 8 module. Đếm file PDF/notebook bằng pathlib.rglob, không thấy file nào trong repository.

| Kiểm tra | Đạt | Lỗi cuối cùng | Chưa chạy |
|---|---:|---:|---|
| AST module | 8 | 0 | — |
| Import module project | 8 | 0 | — |
| Import numpy/pandas/matplotlib | 3 | 0 | — |
| Đọc workbook ZIP/XML | 3 | 0 | — |
| Unit/regression/solver test | 0 | 0 | toàn bộ; pytest chưa có, không có suite hiện hữu |

**Unit test pass/fail/skip = 0/0/0**, không dùng số kiểm tra AST/import để tuyên bố thuật toán đúng. Không có dữ liệu hội tụ, thời gian solve hoặc output benchmark mới. Output kiểm kê được tổng hợp ngay trong báo cáo này, không tạo results/.

Kiểm tra cuối: SHA-256 của cả 8 file Python khớp trước/sau; hash 3 workbook khớp bảng trên. Đã thực thi lại chính đoạn kiểm kê XLSX nhúng bên dưới và tái tạo đủ số tháng, min/max, missing và sentinel của 3 bộ. Hai tài liệu đọc UTF-8 được, có cùng câu kết chờ duyệt; git diff --check không báo lỗi. Trạng thái Git chỉ thêm docs/ so với ban đầu. Một phép assert phụ so sánh với literal tiếng Việt truyền qua stdin PowerShell bị lỗi encoding; kiểm tra lại trực tiếp hai chuỗi đọc UTF-8 từ tài liệu đã đạt. Lỗi đó không ảnh hưởng kết quả kiểm kê XLSX hay file được lưu.

Lỗi công cụ đã gặp và khắc phục: Get-Content không chỉ định UTF-8 hiển thị sai dấu (đã đọc lại toàn bộ đúng UTF-8); Python stdout cp1252 gây UnicodeEncodeError khi in signature tiếng Việt (đã chạy lại với UTF-8); `where.exe python` không trả kết quả hữu ích trong lượt đầu (đã xác định bằng Get-Command và sys.executable); `rg ... *.py` báo glob Windows không hợp lệ, sau đó tìm mặc định không ra kết quả nên dùng `--no-ignore -g '*.py' .` thành công. Đây là lỗi kiểm kê, không phải test thuật toán fail.

### Mã đọc lại kiểm kê XLSX (thư viện chuẩn, không ghi file)

Chạy từ repo bằng `python -B -` với UTF-8 và đoạn sau qua stdin. Mã báo header/missing/sentinel và kiểm tra liên tục tháng để tái lập bảng chính; không sửa hoặc chuẩn hóa dữ liệu.

```python
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from collections import Counter
from hashlib import sha256
import math
import posixpath

ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
for path in sorted(Path('Data').glob('*.xlsx')):
    print(path.name, path.stat().st_size, sha256(path.read_bytes()).hexdigest())
    with ZipFile(path) as archive:
        strings = []
        if 'xl/sharedStrings.xml' in archive.namelist():
            strings = [''.join(e.itertext()) for e in
                       ET.fromstring(archive.read('xl/sharedStrings.xml')).findall('s:si', ns)]
        rels = {e.attrib['Id']: e.attrib['Target'] for e in
                ET.fromstring(archive.read('xl/_rels/workbook.xml.rels'))}
        workbook = ET.fromstring(archive.read('xl/workbook.xml'))
        for sheet in workbook.findall('s:sheets/s:sheet', ns):
            target = rels[sheet.attrib['{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id']]
            target = target.lstrip('/') if target.startswith('/') else posixpath.normpath('xl/' + target)
            rows = ET.fromstring(archive.read(target)).findall('s:sheetData/s:row', ns)
            dates, values, missing, sentinels, headers = [], [], [], [], []
            for row in rows:
                cells = {}
                for cell in row.findall('s:c', ns):
                    value_node = cell.find('s:v', ns)
                    value = value_node.text if value_node is not None else None
                    if cell.attrib.get('t') == 's':
                        value = strings[int(value)]
                    elif cell.attrib.get('t') == 'inlineStr':
                        value = ''.join(cell.find('s:is', ns).itertext())
                    cells[cell.attrib['r']] = value
                rn = row.attrib['r']
                if rn == '1':
                    headers = list(cells.values())
                    continue
                date = int(cells['A' + rn])
                assert 1 <= date % 100 <= 12
                dates.append(date)
                for col in range(1, len(headers) + 1):
                    index, label = col + 1, ''
                    while index:
                        index, digit = divmod(index - 1, 26)
                        label = chr(65 + digit) + label
                    key = label + rn
                    raw = cells.get(key)
                    if raw is None:
                        missing.append(key)
                        continue
                    value = float(raw)
                    assert math.isfinite(value)
                    values.append(value)
                    if value in (-99.99, -999.0, -999.99):
                        sentinels.append((date, key))
            serial = [d // 100 * 12 + d % 100 - 1 for d in dates]
            gaps = [(dates[i-1], dates[i]) for i in range(1, len(dates))
                    if serial[i] - serial[i-1] != 1]
            print(sheet.attrib['name'], 'headers', headers)
            print('months', len(dates), min(dates), max(dates),
                  'duplicates', {d:n for d,n in Counter(dates).items() if n > 1},
                  'gaps', gaps, 'missing', missing, 'range', (min(values), max(values)),
                  'sentinels', len(sentinels),
                  'period_rows', sum(197107 <= d <= 200606 for d in dates),
                  'period_sentinels', sum(197107 <= d <= 200606 for d,_ in sentinels))
```

## 5. Sai sót, giới hạn và blocker

- Thiếu PDF: chưa xác nhận nguồn thuật toán/điều kiện/quy trình Sơn. Bảng công thức phản ánh code và AGENTS.md, không thay thế đối chiếu bài báo.
- Thiếu dependency: pytest cho lựa chọn test runner, openpyxl cho pandas.read_excel, cvxpy cho prox cũ. Có thể dùng unittest để làm Giai đoạn 1 mà không cài thêm; chưa quyết định solver portfolio.
- Sentinel FF100 trong khoảng mục tiêu là blocker cho backtest đúng universe 100 tài sản nếu chưa có chính sách được duyệt. Không điền 0 hoặc lặng lẽ bỏ tài sản.
- Đơn vị/provenance dữ liệu chưa được xác nhận bằng nguồn gốc; chưa được coi tên file là đủ chứng nhận.
- Thiếu test và runner: chưa có bằng chứng số về c=0, hội tụ, sparsity hoặc cải thiện thời gian. Không có trường hợp không hội tụ được quan sát vì chưa chạy solver.
- Notebook cũ đã xóa chứa chức năng có thể tham khảo, nhưng cấu hình fill-zero không được giữ theo giao thức mới. Không xem notebook bị xóa là chức năng đang hoạt động.

## 6. Tiêu chí nghiệm thu và đề xuất tiếp theo

Đạt phạm vi kiểm kê: có 7 API/công thức/history/schema, đối chiếu IRFBSM theo khối, môi trường và import thực, workbook/header/ngày/mã thiếu/hash, danh sách tài liệu thiếu, thiết kế tối thiểu và quyết định cần duyệt. Không thay mã thuật toán/dữ liệu. Chưa đạt xác nhận nguồn lý thuyết vì PDF thiếu; đã ghi blocker thay vì suy diễn.

Đề xuất sau khi được duyệt: chỉ Giai đoạn 1 với validation và test nhỏ, giữ default API/công thức, ưu tiên unittest không cần cài mới; kiểm chứng c=0, một vòng c>0, gamma/history và các nhánh lỗi. Chưa thực hiện đề xuất này. Không yêu cầu chốt toàn bộ quyết định tài chính ngay để bắt đầu test thuật toán, nhưng phải chốt trước giai đoạn liên quan.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 0. Tôi chưa triển khai giai đoạn tiếp theo.
