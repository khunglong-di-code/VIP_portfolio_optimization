# Báo cáo Giai đoạn 2 — Tiêu chuẩn dừng và đo chi phí chung

Ngày 2026-12-11 (Asia/Saigon). Trạng thái **REVIEW**. Chỉ Giai đoạn 2 được thực hiện; Giai đoạn 1 được đánh dấu APPROVED theo lời phê duyệt rõ ràng của người dùng.

## 1. Mục tiêu, phạm vi và tài liệu đã đọc

Đã đọc ba PDF hiện có bằng pypdf 7.3.1: bài báo 2021 (23 trang), đồ án Sơn (73 trang PDF) và báo cáo SA (57 trang). Trích văn bản toàn bộ trong bộ nhớ rồi đọc đối chiếu các phần thuật toán, giả thiết, định lý và tiêu chuẩn dừng liên quan. Không coi việc trích văn bản là đã thẩm định mọi chứng minh/bảng số trong nguồn.

Đã xây dựng ba tiêu chuẩn dừng và phần dư điểm bất động tổng quát; tích hợp qua tùy chọn vào 7 solver; tách trạng thái, call counts, wall/CPU time; kiểm thử tổng hợp nhỏ. Không chạy FF10/FF48/FF100, không xử lý sentinel, không xây mô hình portfolio chính thức, không khảo sát lưới hoặc thực hiện Giai đoạn 3.

### Đối chiếu nguồn, trang và công thức

“Trang PDF” dưới đây đếm từ 1, “trang in” là số hiển thị trong tài liệu.

| Nội dung | Nguồn/trang | Kết quả đối chiếu |
|---|---|---|
| Điểm bất động của resolvent | Bài báo 2021, trang PDF/in 3, mục 2 | Nghiệm thỏa x=J_(gamma A)(x-gamma B(x)) với gamma>0; cơ sở của phần dư độc lập |
| RFBSM | Bài báo 2021, PDF/in 4–5, (5), Algorithm 1 (C1)–(C3), Theorem 1 trang 5 | RMFBSM.py khớp khi lấy theta_n,mu_n hằng; giữ nhánh d=0 tương ứng quy ước chia 0 của nguồn |
| IRFBSM | Bài báo 2021, PDF/in 11, Algorithm 2 (D1)–(D3), (21), Theorem 3 | w,y,x_new,min và bất đẳng thức C(theta,mu)>alpha(1+alpha)/(1-alpha)^2 khớp code |
| Giả thiết RFBSM/IRFBSM | Theorem 1 trang 5 và Theorem 3 trang 11 | A đơn điệu cực đại, B đơn điệu Lipschitz, tập nghiệm khác rỗng; không mở rộng định lý này sang biến thể mu+mu_k |
| SA-IFB | DATN: trang in 32–35 / PDF 40–43; Thuật toán 2.1, (2.1)–(2.3), Định lý 2.1 | Khớp ba điểm đầu, theta_k,delta_k,w,prox,hiệu chỉnh Tseng và min(gamma+rho_k,(mu+xi_k)n/d) |
| SA-IFB đối chiếu chéo | Báo cáo SA: trang in/PDF 21–23 và 25; (A1)–(A3), (C1)–(C3), Thuật toán 2.1 và Định lý 2.1 | Các bước thuật toán và giả thiết được trình bày tương ứng; định lý nguồn phát biểu hội tụ mạnh tới nghiệm chuẩn nhỏ nhất dưới giả thiết nguồn |
| Case 1 | DATN trang in 41 / PDF 49, mục 3.1, (i) | norm(x_(k+1)-x_k) **<** 1e-5; không có số công thức riêng |
| Case 2/3 | DATN trang in 42 / PDF 50, mục 3.1, (ii)/(iii) | Tổng ba hạng khả thi; phần dư resolvent + khả thi; dấu **<** 1e-5, gamma>0 |
| Ba case đối chiếu chéo | Báo cáo SA trang in/PDF 32, mục 3.1 (i)–(iii) | Cùng ba biểu thức và dấu < |

### Khác biệt đã báo trước khi triển khai, không tự sửa thuật toán

1. **SA-IFB:** default code alpha_power=.99, eta_power=1.1 khớp ví dụ Chương 2 (DATN trang in 34/PDF 42; báo cáo SA trang 23), nhưng **không phải cấu hình thực nghiệm Chương 3**: alpha_k=log^(-30)(k+1), eta_k=log^(-31)(k+1) ở DATN trang in 42/PDF 50 và báo cáo SA trang 33. Giữ nguyên các default lũy thừa, không thay dãy hoặc tuyên bố đã tái lập cấu hình Chương 3.
2. **Dấu dừng:** code cũ dùng <= tol, nguồn dùng <. Giữ nguyên API cũ; cấu hình mới mặc định strict=True (<), cho phép strict=False (<=) tường minh.
3. **Điểm đánh giá:** nguồn viết Case 2/3 tại x_k, còn Case 1 dùng x_(k+1)-x_k. Theo yêu cầu và AGENTS.md, giao thức mới đánh giá tại **raw x vừa cập nhật**, hoặc điểm khởi tạo khi check_initial=True. Không coi đây là tái lập nguyên xi chỉ số nguồn. SA vẫn res[0]=x1, vòng code 1 sinh x2.
4. Trong DATN trang in 38/PDF 46 có trình bày resolvent qua projection sau soft threshold. Không sử dụng công thức hợp thành này để xây prox portfolio; mô hình/prox chính thức thuộc Giai đoạn 4 và vẫn cần đối chiếu tính đúng. Không chuyển nhãn “Hieu's Alg.” Chương 3 thành IRFBSM chỉ theo tên.

Đối chiếu trên xác minh mapping công thức/code, không phải chứng minh mới hoặc kiểm toán đầy đủ các chứng minh của nguồn.

## 2. File tạo/sửa

| File | Thay đổi Giai đoạn 2 |
|---|---|
| stopping_criteria.py (mới) | iterate_residual, portfolio_feasibility, callback factory, fixed_point_residual, vip_residual, StoppingCriteria bất biến, tracker riêng mỗi solve, run_solver dùng chung |
| 7 file thuật toán | Thêm keyword-only stopping=None; hook kiểm tra điểm đầu/cuối vòng; chẩn đoán cuối và bắt lỗi opt-in; giữ nguyên các phép cập nhật |
| common_libs.py | Mở rộng SolverMonitor quản lý tracker, trạng thái, call counts theo mục đích; CPU qua process_time, wall qua perf_counter |
| tests/test_stopping_criteria.py (mới) | 38 test mới, nhiều subtest trên 7 solver và 3 case |
| tests/test_algorithms.py | Giữ nguyên 58 test trong file; test signature chỉ thêm whitelist stopping và assert keyword-only/default None. Không đổi giá trị kỳ vọng hoặc xóa test |
| docs/reviews/stage_02.md, stage_02_tests.txt | Báo cáo và log thực thi mới |
| docs/PROGRESS.md | GĐ1 APPROVED theo người dùng, GĐ2 REVIEW, GĐ3–9 PENDING |

Giữ nguyên tests/test_irfbsm.py (**13 test**), fixture stage_01_legacy.json và mọi báo cáo/log GĐ0–1 đã duyệt. Tổng số test GĐ1 vẫn là **71**: 58 + 13; phân nhóm chi tiết ở mục 6 dưới đây.

Hash 13 file có sẵn ngoài phạm vi sửa khớp trước/sau: 3 XLSX, 3 PDF, AGENTS.md, .gitignore, 3 báo cáo/log cũ, test_irfbsm.py và fixture. Hai notebook và readme.md tiếp tục giữ deletion của người dùng. Không commit/push, không khôi phục hoặc ghi đè kết quả đã duyệt.

## 3. Công thức và API sử dụng

```python
from stopping_criteria import StoppingCriteria, run_solver

# Bài toán tổng hợp có L=2, nên gamma_ref=.5; dùng cùng config cho 7 solver.
criterion = StoppingCriteria(
    case=3, gamma_ref=0.5, tol=1e-5,
    feasibility=None,        # VIP tổng quát; truyền callback nếu có ràng buộc
    strict=True, check_initial=True,
    record_history=True, final_diagnostics=True,
)
result = run_solver(solver, **solver_arguments, stopping=criterion)
```

Các biểu thức thực hiện:

```text
r_x = ||x_new-x_old||_2
r_feas = |mean_returns @ x-rho| + |sum(x)-1| + ||minimum(x,0)||_1
r_fixed_point = ||x-prox(x-gamma_ref*B(x),gamma_ref)||_2
r_vi = r_fixed_point + r_feas
```

portfolio_feasibility chỉ là hàm đo ràng buộc trên vector tổng hợp, không tạo objective/prox/portfolio solver. Có no_short=False để bỏ hạng âm khi mô hình cho phép bán khống. Solver chỉ thấy callback feasibility, không chứa mean_returns/rho hoặc giả định portfolio. Case 2 bắt buộc callback; nếu không có ràng buộc, Case 3 dùng r_feas=0 và feasible_met=None (không áp dụng).

gamma_ref bắt buộc dương hữu hạn, được caller chọn và giữ bất biến trong StoppingCriteria. Không lấy từ gamma_k; các test kiểm tra mọi solver dùng cùng .125 hoặc 1/L=.5 tùy bài toán. run_solver không tự thay bước hoặc cấu hình.

Không truyền stopping: mọi default cũ, điều kiện <= tol=1e-8, số vòng, res, residual/gamma history và exception vẫn giữ như GĐ1. Truyền stopping: dùng stopping.tol (default 1e-5) và strict của cấu hình đó; tham số tol cũ vẫn giữ default/validation nhưng không quyết định case mới. Không thay max_iter=10000 hay công thức thuật toán.

Tại điểm đầu, r_x chưa xác định, lưu None và không dùng nó làm 0 để dừng Case 1. Case 2/3 có thể dừng ở 0 vòng nếu kiểm tra ban đầu thỏa. check_initial=False bỏ kiểm tra ban đầu. raw x luôn được giữ; không clip, normalize, repair hoặc thay bằng y.

## 4. Trạng thái và history

- stop_met: case được chọn đã đạt ngưỡng; không đồng nghĩa tối ưu.
- feasible_met: so r_feas với cùng tol/dấu; None nếu không có callback hoặc chưa tính.
- optimality_met: so r_vi độc lập với cùng tol/dấu; None nếu chưa đo hoặc kết thúc do lỗi. Đây là kiểm tra phần dư số học, không phải chứng minh tối ưu toàn cục cho callback tùy ý.
- Với tùy chọn mới, converged=True chỉ khi stop_met=True và optimality_met=True, không có lỗi. Case 1/2 đơn độc không đủ xác nhận. Không có tùy chọn mới: giữ converged cũ, feasible/optimality=None.
- stop_reason mới: case_1_tolerance, case_2_tolerance, case_3_tolerance, max_iter hoặc computational_error. status: stopped/max_iter/computational_error.
- Lỗi validation input/config vẫn raise. Khi opt-in, lỗi ValueError/ArithmeticError/RuntimeError trong solve/chẩn đoán trả trạng thái lỗi và error_message (ArithmeticError gồm FloatingPointError, OverflowError và ZeroDivisionError); lỗi lập trình khác vẫn raise. Legacy vẫn raise như trước. Không chạy chẩn đoán thêm sau lỗi đã ghi nhận.

residual và residual_history cũ tiếp tục là r_x; không đổi thành phần dư case đang chọn. r_x/r_feas/r_fixed_point/r_vi cuối lưu riêng. Nếu dừng ở điểm đầu, residual=None (không có bước trước). Kết quả lỗi giữ x hiện có và những history đã tính, không bịa residual hoặc thời gian cho vòng bị lỗi; nên chỉ diễn giải thành công khi status phù hợp.

record_history=True tạo stopping_residual_history[k] chứa những phần dư **đã thực sự tính** ở vòng đó; hạng chưa tính là None. Không tính mọi case chỉ để điền history. Các chẩn đoán cuối không ghi ngược vào history kiểm tra dừng. res[0]/gamma histories và các khóa cũ giữ quy ước GĐ1.

## 5. Chi phí và ví dụ kết quả thực

| Bộ đếm | Phạm vi |
|---|---|
| n_B, n_prox | thuật toán chính, gồm toàn bộ trial LS; giữ ý nghĩa GĐ1 |
| n_B_stopping, n_prox_stopping | lời gọi phục vụ tiêu chuẩn dừng, kể cả tại điểm đầu |
| n_B_diagnostic, n_prox_diagnostic | chẩn đoán bổ sung tại nghiệm cuối |
| n_B_total, n_prox_total | tổng ba nhóm trên |
| n_feas_stopping, n_feas_diagnostic | lần gọi callback khả thi theo mục đích |

Case 1 dùng r_x đã tính trong solver; Case 2 chỉ tính feasibility; Case 3 tính feasibility + một B/prox tại gamma_ref mỗi điểm kiểm tra. final_diagnostics=True (mặc định opt-in) chỉ bổ sung các phần dư cuối còn thiếu; dùng cache cùng điểm để không gọi lại. Có thể tắt tường minh; khi đó các kiểm tra chưa làm giữ None, không gán thành công. Callback khả thi phải tự đo ràng buộc, không ẩn các lời gọi B/prox ngoài tracker nếu muốn bộ đếm toán tử phản ánh đầy đủ.

elapsed_time là wall seconds bằng perf_counter; cpu_seconds bằng process_time. Cả hai bắt đầu sau validation/setup và bao gồm kiểm tra ban đầu, vòng lặp, kiểm tra dừng, copy/history, chẩn đoán cuối trước khi tạo metadata. Không gồm cài dependency, dựng bài toán hoặc serialization. time_history[k] lấy sau kiểm tra dừng vòng k; chẩn đoán cuối nằm trong elapsed_time, không cộng ngược vào mốc k. Mốc 0 là gốc thời gian 0, không phải thời gian kiểm tra điểm đầu. Chưa chạy lượt timing nhẹ/median hoặc so sánh tốc độ.

Ví dụ thật với IRFBSM, B(x)=x, prox identity, gamma_k=1e-20, gamma_ref=1, max_iter=2:

| Cấu hình | iterations | stop_met | converged | r_x | r_vi | Lời gọi B chính/dừng/cuối |
|---|---:|---|---|---:|---:|---|
| Case 1, x0=[1.5,-2], không kiểm tra đầu | 1 | True | False | 0 | 2.5 | 2 / 0 / 1 |
| Case 2, x0=[1,0], callback ràng buộc ngân sách/không âm, kiểm tra đầu | 0 | True | False | None | 1 | 0 / 0 / 1 |
| Case 3, x0=[1.5,-2], không kiểm tra đầu | 2 | False | False | 0 | 2.5 | 4 / 2 / 0 |

Case 2 trên khả thi nhưng chưa tối ưu; Case 3 không dừng giả theo bước nhỏ. Không sử dụng các số này làm benchmark.

## 6. Kiểm thử, lệnh chạy và kết quả

| Nhóm test | Pass |
|---|---:|
| 5 nhóm GĐ1: validation/legacy/toán học/metadata/relaxed | 15 + 21 + 9 + 13 + 13 = 71 |
| ResidualFormulaTests (mới) | 15 |
| StoppingIntegrationTests (mới) | 23 |
| **Tổng** | **109** |

**Fail=0, error=0, skip=0.** Log [stage_02_tests.txt](stage_02_tests.txt) ghi lượt cuối `Ran 109 tests in 0.908s`, `OK`. Đây là thời gian suite, không phải số liệu hiệu năng solver. Các lượt tích hợp 71/107/108/109 test đều đạt, không có test thất bại bị che hoặc expected value bị đổi để qua test. Ca cuối bổ sung kiểm tra ZeroDivisionError trong callback được ghi nhận khi opt-in, vẫn raise trong API cũ.

Test mới bao phủ dữ liệu tính tay r_x=5, từng ràng buộc và tổng r_feas=2, r_fixed_point=3, r_vi bằng tổng; điểm khả thi chưa tối ưu; no-short/bán khống; gamma_ref bất biến; source < và lựa chọn <= tại biên đúng bằng tol; kiểm tra điểm đầu; Case 2 tại raw x mới chứ không phải x cũ; history tùy chọn; chẩn đoán cuối/caching; main/stopping/final counts gồm LS; status lỗi/max_iter; hồi quy c=0 từng iterate và mọi residual/gamma/status/count cho cả ba case. Giữ đầy đủ 71 ca cũ, chỉ mở rộng assertion signature để xét keyword mới.

Test đồng hồ giả tách wall/CPU: một vòng Tseng có 3 lời gọi chính và 2 lời gọi kiểm tra/chẩn đoán, mỗi lời gọi mô phỏng wall=1 và CPU=.25. Kết quả elapsed_time=5, cpu_seconds=1.25; time_history[1]=3 nếu hai lời gọi là chẩn đoán cuối, hoặc 5 nếu là kiểm tra dừng Case 3. Không dùng sleep hoặc bỏ chi phí kiểm tra dừng.

Lệnh tái lập từ repo:

```powershell
# Chỉ cài pypdf nếu chưa có, theo phê duyệt riêng của người dùng:
python -m pip install pypdf
$env:PYTHONIOENCODING='utf-8'
python -B -m unittest discover -s tests -v
git diff --check
git status --short
```

Log bàn giao được tạo bằng unittest.TextTestRunner(stream=io.StringIO(),verbosity=2) và write_text(...,encoding='utf-8'). Không tự tái sinh fixture GĐ1.

## 7. Kiểm tra bảo toàn và sự cố công cụ

Đã kiểm tra status/diff trước sửa, lưu hash/source GĐ1 trong bộ nhớ và rà diff sau sửa, gồm cả các file vốn untracked. So sánh AST trước/sau cho các biểu thức gán w,y,x_new,gamma_new,numerator,denominator,condition,inertial_bound,mu_k,mu_effective và các dãy SA/điều kiện LS: **7/7 solver giữ nguyên** (số biểu thức 1/2/4/6/9/11/16 theo phương pháp). Thay đổi cấu trúc try/except/hook chỉ phục vụ dừng và trạng thái. git diff --check không có lỗi. Kiểm tra hash/phạm vi: 13 file cũ giữ nguyên, đúng 10 file có sẵn thay đổi trong phạm vi cho phép và các file mới liệt kê ở mục 2.

Lượt pip đầu bị sandbox chặn mạng (WinError 10013). Chạy lại với quyền mở mạng cho đúng lệnh người dùng đã cho phép, cài thành công duy nhất pypdf 7.3.1; typing_extensions đã có sẵn, không cài package khác. Một lệnh kiểm tra AST gộp quá nhiều source vượt giới hạn dòng lệnh Windows (206), chưa thực thi; tách theo từng file rồi 7/7 kiểm tra đạt. Không phải lỗi thuật toán/test.

## 8. Giới hạn, nghiệm thu và quyết định chờ duyệt

Đạt phạm vi GĐ2: ba phần dư theo nguồn và yêu cầu, callback ràng buộc ngoài solver, gamma_ref cố định, 7 solver dùng chung runner, giữ API cũ, phân biệt dừng/khả thi/phần dư tối ưu/max_iter/lỗi, tách chi phí và kiểm thử nhỏ đầy đủ. Không có blocker thực thi GĐ2 còn lại.

Còn giới hạn: khác cấu hình SA của Chương 3 đã nêu; < và chỉ số đánh giá được ghi rõ; chưa chứng minh hội tụ biến thể mu+mu_k, chưa tự xác minh mọi chứng minh nguồn, chưa đo benchmark. Dữ liệu/mô hình/prox/đơn vị/giao thức tài chính và sentinel chưa được xử lý. Ba PDF Brodie/DeMiguel/Chiến vẫn chưa có; không tải thêm.

Quyết định trước mắt là duyệt GĐ2 hoặc yêu cầu sửa. Có đủ điều kiện kỹ thuật để đề xuất GĐ3 sau phê duyệt: smoke VI tổng hợp N=10/50, nghiệm tham chiếu, seed/condition number và cấu hình công bố, kiểm tra c=0 trước khảo sát. Chưa chạy bước nào của GĐ3. Nếu muốn đổi SA sang dãy logarithm để tái lập Chương 3, cần duyệt thay đổi riêng; không cần đổi đó để thực hiện benchmark thuật toán theo code đã được duyệt, miễn ghi đúng cấu hình.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 2. TÔI CHƯA TRIỂN KHAI GIAI ĐOẠN TIẾP THEO.
