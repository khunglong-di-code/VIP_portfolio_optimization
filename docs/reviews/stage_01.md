# Báo cáo Giai đoạn 1 — Chuẩn hóa giao diện và kiểm thử

Ngày 2026-12-11 (Asia/Saigon). Trạng thái **REVIEW**, chưa được phê duyệt.

## 1. Mục tiêu, phạm vi và căn cứ phê duyệt

Người dùng đã phê duyệt Giai đoạn 0 và yêu cầu thực hiện duy nhất Giai đoạn 1 trong file đính kèm `Pasted text.txt`, tiêu đề “PHÊ DUYỆT GIAI ĐOẠN 0 — TRIỂN KHAI GIAI ĐOẠN 1”. Đã cập nhật trạng thái Giai đoạn 0 thành APPROVED theo phê duyệt này; báo cáo stage_00.md được giữ nguyên.

Đã chuẩn hóa validation, metadata và unit test cho 7 thuật toán bằng unittest. Không đổi công thức, giá trị mặc định, tiêu chuẩn dừng, hoặc nghiệm trả về; không thực hiện Giai đoạn 2. Các thí nghiệm đều tổng hợp nhỏ, N=1 hoặc 2; tối đa 200 vòng cho một lần gọi. Không chạy dữ liệu tài chính, grid, rolling windows hay backtest.

## 2. File tạo/sửa và thay đổi cụ thể

| File | Thay đổi |
|---|---|
| FBM.py | validation chung, bảo vệ callback, norm hữu hạn, metadata; lưu y tùy chọn chính là điểm prox x_new |
| MFBSM_Tseng.py | cùng validation/metadata; giữ nguyên bước cố định và hiệu chỉnh Tseng |
| MFBSM_Tseng_LS.py | validation thống nhất (tol>0, loại boolean làm số vòng), kiểm tra lhs/rhs hữu hạn, đếm B/prox của mọi lần thử, lưu bước nhận và sigma của vòng kế |
| RMFBSM.py | validation/metadata; giữ min, theta và nhánh mẫu số 0 |
| IRFBSM.py | validation/metadata; giữ bất đẳng thức tham số và mọi bước quán tính/nới lỏng |
| IRFBSM_relaxed_mu.py | validation/metadata; kiểm tra mu_k/mu_effective hữu hạn; giữ k=1, dãy c/(k+1)^p và min, không clip |
| SA_IFB.py | dùng kiểm tra vector chung thay helper lồng, validation hữu hạn của các power; giữ ba điểm khởi tạo, mọi dãy và quy tắc g+rho_k |
| common_libs.py | mở rộng check_vector; thêm validate_solver_inputs, checked_norm, SolverMonitor để không lặp logic ở 7 file; hai hàm lập bảng/vẽ giữ nguyên AST |
| tests/test_algorithms.py | validation, 21 ca hồi quy mã trước sửa, metadata, phép tính tay, đối chiếu thuật toán và dừng giả |
| tests/test_irfbsm.py | 13 test chuyên biệt c=0, c>0, gamma và chỉ số mu_k |
| tests/fixtures/stage_01_legacy.json | 21 snapshot được chụp từ 7 file trước chỉnh sửa, kèm hash và signature; không tự tái sinh khi chạy test |
| docs/reviews/stage_01_tests.txt | log UTF-8 nguyên văn của lượt chạy 71 test cuối |
| docs/reviews/stage_01.md | báo cáo này |
| docs/PROGRESS.md | GĐ0 APPROVED theo người dùng, GĐ1 REVIEW, GĐ2–9 PENDING |

Không tạo module thuật toán mới. common_libs là nơi đã có check_vector; bổ sung helper tại đây để thống nhất kiểm tra và đếm lời gọi mà không hợp nhất các vòng lặp toán học khác nhau.

File giữ nguyên: ba XLSX, ba PDF trong References/, AGENTS.md, .gitignore, stage_00.md. Giữ nguyên deletion của VIP_full_algorythms.ipynb, VIP_portfolio_optimize.ipynb và readme.md. Không cài dependency, commit hoặc push. Ba thuật toán relaxed/LS/SA vốn untracked vẫn là untracked, không coi chúng là file mới do lượt này tạo.

## 3. Công thức, mặc định và tương thích API

Tất cả tham số cũ giữ nguyên tên, thứ tự positional và default, được kiểm tra bằng signature lưu trước sửa. Chỉ thêm **keyword-only `store_y=False`**. Các khóa output cũ được giữ nguyên, kiểm chứng từng khóa với snapshot. Không ép SA-IFB hoặc LS thành IRFBSM.

Những điểm được giữ nguyên khi rà mã/diff:

```text
IRFBSM:
  w = x + alpha*(x-x_prev)
  y = prox(w-gamma*B(w),gamma)
  x_new = (1-theta)*w + theta*y + theta*gamma*(B(w)-B(y))
  gamma_next = min(gamma,mu*||w-y||/||B(w)-B(y)||), hoặc gamma nếu d=0

IRFBSM relaxed mu:
  cùng w,y,x_new; chỉ dùng mu_effective=mu+c/(k+1)^p trong min
  vòng code k bắt đầu 1, giá trị đầu c/2^p

Tseng LS:
  reset sigma mỗi vòng; g=gamma*beta^j
  nhận khi g*||B(x)-B(y)|| <= mu*||x-y||

SA-IFB:
  giữ (1-alpha_k)*x và hai hiệu quán tính trong w
  giữ x_new=y-gamma*(B(y)-B(w))
  giữ min(gamma+rho_k,(mu_step+xi_k)*n/d), d=0 thì gamma+rho_k

Mọi solver: dừng sau vòng lặp khi ||x_new-x||_2 <= tol.
```

Không thêm xi vào hai IRFBSM, không bỏ min, không thay alpha/theta, không thêm epsilon hoặc repair. checked_norm gọi đúng np.linalg.norm cũ, chỉ báo lỗi nếu kết quả không hữu hạn. Bất đẳng thức C(theta,mu) cũ giữ nguyên; không thêm điều kiện hội tụ chưa xác minh. Test mu_effective=3.0 xác nhận không clip, chỉ là kiểm tra số học exploratory.

**Phạm vi tương thích:** giữ các lời gọi đúng hợp đồng vector shape (N,), các mặc định và khóa cũ. Theo yêu cầu mới, input trước đây vô tình được chấp nhận như vector rỗng, ma trận bị flatten, scalar, complex, tol=0/NaN, max_iter=0/boolean nay bị ValueError. Đầu vào số thực một chiều vẫn chuyển sang float như trước. Đây là siết validation được người dùng yêu cầu, không phải thay công thức. Callback nay nhận bản sao; callback thuần không đổi kết quả, callback mutate/reuse buffer không làm hỏng trạng thái solver. Callback không được dựa vào identity/alias của bộ nhớ solver.

## 4. Metadata và quy ước chỉ số

| Khóa mới | Ý nghĩa |
|---|---|
| stop_reason | `step_tolerance` khi điều kiện dừng cũ thỏa; `max_iter` nếu hết vòng; không chứng nhận tối ưu |
| elapsed_time | wall seconds bằng time.perf_counter, bắt đầu sau validation/thiết lập callback và đến khi tạo metadata trả về |
| time_history | {0:0.0}, mốc k là thời gian tích lũy sau cập nhật/lưu history của vòng k, ngay trước kiểm tra dừng |
| n_B, n_prox | số lời gọi thực tới callback, gồm mọi lần thử backtracking; không có chẩn đoán toán tử thêm trong solver |
| gamma_used_history | khóa 1..iterations, bước thực dùng để tính y và x_new ở vòng code k |
| gamma_next_history | bước khởi đầu vòng code k+1; với LS là sigma đầu vào vì vòng sau reset |
| y_history | chỉ có khi store_y=True; lưu copy điểm prox được nhận, không lưu mọi trial LS |

elapsed_time bao gồm validation/copy của các toán tử trong vòng lặp, đếm call, lưu history và kiểm tra dừng; không gồm validation input ban đầu, serialization hoặc phần dựng output sau khi chụp thời gian. Không đo CPU time, không gọi wall time là CPU time. Việc copy và history có overhead; chưa dùng timing này để kết luận tốc độ.

gamma_history cũ của RFBSM/IRFBSM/relaxed/SA vẫn lưu **bước sau cập nhật**; LS vẫn lưu **bước nhận đang dùng**. Hai history mới loại bỏ nhầm lẫn mà không đổi trường cũ. FBM/Tseng cố định có used=next=gamma. Có thể dùng `iter_list=range(max_iter+1)` để lưu toàn bộ x qua cơ chế cũ; mặc định chỉ lưu các mốc cũ. Chưa kiểm tra dừng tại x0 trước vòng lặp vì phải giữ hành vi cũ.

SA-IFB tiếp tục `res[0]=x1`; vòng code k=1 sinh x2. Các solver khác có res[0]=x0, vòng k=1 sinh x1. History mới dùng vòng code k, không tự đổi chỉ số toán học của SA.

Ví dụ output thật: B(x)=2x, prox(z,g)=z, x_minus1=x0=[1], gamma=1, theta=.8, mu=.5, alpha=.1, c=.8, p=2, max_iter=1:

```json
{
  "iterations": 1,
  "converged": false,
  "stop_reason": "max_iter",
  "residual": 1.6,
  "n_B": 2,
  "n_prox": 1,
  "gamma_used_history": {"1": 1.0},
  "gamma_next_history": {"1": 0.35},
  "gamma_history": {"0": 1.0, "1": 0.35},
  "mu_history": {"1": 0.7},
  "mu_k_history": {"1": 0.2},
  "elapsed_time": 0.0002545000024838373,
  "time_history": {"0": 0.0, "1": 0.0002505000011296943}
}
```

Thời gian trên là một lần quan sát, không phải benchmark hoặc giá trị kỳ vọng của test; JSON đổi khóa số nguyên thành chuỗi khi serialize.

## 5. Danh sách kiểm thử và kết quả thực thi

Môi trường: Python 3.10.11, NumPy 2.2.6, pandas 2.3.3, matplotlib 3.10.9; unittest thư viện chuẩn. Không dùng pytest hoặc solver ngoài.

| Nhóm unittest | Số test đạt | Nội dung |
|---|---:|---|
| InputValidationTests | 15 | vector rỗng/sai shape/complex/NaN/Inf; max_iter/tol/gamma/controls; B/prox không callable hoặc trả sai; overflow norm và iterate; bước không hợp lệ |
| LegacyRegressionTests | 21 | 7 thuật toán × quadratic, prox l1, nghiệm khởi tạo; so exact toàn bộ khóa cũ và history theo snapshot trước sửa |
| MetadataAndCompatibilityTests | 13 | signature/default; np.int64 max_iter; bộ đếm độc lập; clock giả kiểm chứng perf_counter; bước used/next; y tùy chọn; không alias/mutate kể cả input read-only; callback mutate/reuse buffer |
| MathematicalTests | 9 | nghiệm quadratic/singleton; RFBSM theta=1 so Tseng; IRFBSM alpha=0 so RFBSM; SA tính tay/index/d=0; LS backtracks/calls/failure; dừng giả |
| RelaxedMuTests | 13 | 7 ca c=0, tính tay c>0, bước dương/không tăng, d=0, min giữ/giảm, mu_effective>1 |
| **Tổng cuối** | **71** | **fail=0, error=0, skip=0** |

Log đầy đủ: [stage_01_tests.txt](stage_01_tests.txt). Lượt cuối báo `Ran 71 tests in 0.486s`, `OK`; đây là thời gian chạy test suite, không phải thời gian benchmark solver. Các test dùng subTest để bao phủ nhiều solver/giá trị; 71 là số test case unittest, không phải tổng số subtest.

### Hồi quy c=0

7 ca: bước adaptive, bước nhỏ giữ nguyên, prox l1, B=0/mẫu số 0, nghiệm khởi tạo, dừng do max_iter và dừng thành công từ điểm chưa phải nghiệm. Dùng `np.testing.assert_array_equal`, **khớp exact**, không chỉ allclose: mọi iterate được lưu, residual_history (gồm NaN mốc 0), gamma_history, gamma_used_history, gamma_next_history, nghiệm cuối, residual cuối, iterations, converged, stop_reason và số call. Không so timing.

Hai ca bước adaptive/nhỏ cấu hình max_iter=80, tol=1e-12 vẫn dừng do max_iter; test giữ và báo đúng trạng thái, không tuyên bố hội tụ. Ca khởi tạo tại nghiệm dừng sau 1 vòng như code cũ. Ca thành công từ điểm chưa tối ưu dùng gamma=.2, max_iter=200, tol=1e-9.

Snapshot trước sửa gồm hash/signature và kết quả thật, không phải nghiệm chuẩn. Nghiệm chuẩn được kiểm tra riêng: Q=diag(1,2), A=.3I có nghiệm duy nhất 0; và B=0, A là nón pháp tuyến của một singleton có nghiệm [2,-1]. Với singleton, theta=1 và alpha=0 cho các solver có tham số đó để phép cập nhật là phép chiếu trực tiếp. Các bài toán cho FBM đều có B cocoercive.

Quan sát quadratic nhỏ với gamma=.2, max_iter=200, tol=1e-10 (chỉ kiểm thử, không so hiệu năng):

| Thuật toán | Vòng lặp | converged theo điều kiện cũ |
|---|---:|---|
| FBM | 80 | True |
| Tseng | 101 | True |
| Tseng LS | 101 | True |
| RFBSM | 128 | True |
| IRFBSM | 114 | True |
| IRFBSM relaxed mu | 114 | True |
| SA-IFB | 56 | True |

Không suy ra phương pháp nào nhanh hơn từ số vòng lặp này. Trên ca bước nhỏ, relaxed có cùng iterate với gốc vì min giữ gamma; đây là hành vi đúng, không sửa để tạo khác biệt.

LS: sigma=3, B(x)=x, prox identity, beta=.5, mu=.9; mỗi vòng thử 3,1.5,.75 và nhận .75. Hai vòng có 4 backtracks, 6 prox calls và 8 B calls, khớp bộ đếm độc lập. gamma_next_history mỗi vòng là 3 vì reset sigma. Khi max_backtracks=0, vẫn raise RuntimeError như API cũ; không trả dict stop_reason giả.

### Dừng giả được giữ và ghi nhận

B(x)=x, prox identity, gamma=1e-20, x0=[1.5,-2], các điểm quán tính đầu bằng nhau. FBM/Tseng/RFBSM/IRFBSM/relaxed có r_x=0 do số học hữu hạn, converged=True và stop_reason=step_tolerance, trong khi phần dư cố định độc lập gamma_ref=1 bằng ||x||=2.5. Không sửa tol, không repair x, không đổi converged cũ. Chẩn đoán này chỉ chạy trong test, ngoài bộ đếm solver; không triển khai ba tiêu chuẩn dừng Giai đoạn 2.

## 6. Lỗi phát hiện, cách xử lý và lịch sử chạy test

- Probe trước sửa xác nhận nhiều solver nhận tol=NaN/max_iter=0; FBM/Tseng/LS/RFBSM nhận vector rỗng. Một số ca empty của solver quán tính bị chặn gián tiếp bởi shape điểm trước, không phải kiểm tra vector rỗng trực tiếp. Nay chặn thống nhất, test đã đạt.
- SA trước đây chưa kiểm tra finite eta_power/summable_power; nay kiểm tra chung. LS trước đây cho tol=0; nay tol>0 theo yêu cầu bổ sung.
- Trước đây callback có thể mutate vector hoặc dùng chung buffer làm thay đổi giá trị B(w) đã lưu. Nay copy input/output tại ranh giới callback, có test trực tiếp.
- Norm của vector hữu hạn vẫn có thể overflow; checked_norm báo ValueError khi kết quả không hữu hạn, không thêm epsilon hoặc thay cách tính.
- **Lượt đầu:** chạy 68 test case, có **3 subtest failures** trong test singleton (RFBSM, IRFBSM, relaxed). Test giả định sau 5 vòng với theta=.8 sẽ trùng nghiệm chính xác. Đây là giả định test sai: cập nhật còn phần nới lỏng, chưa tới target. Đã sửa **cấu hình** thành theta=1, alpha=0 để kiểm tra phép chiếu trực tiếp; giữ nguyên target [2,-1] và assert exact, không nới expected value. Sau sửa, 68 test đạt. Bổ sung kiểm tra buffer, chi phí y_history và dừng c=0 từ điểm chưa phải nghiệm đưa tổng cuối lên 71, đều đạt.
- Sửa hai chuỗi thông báo tiếng Việt bị PowerShell truyền sai encoding trong lúc chỉnh sửa; không đổi logic. Một patch tài liệu không khớp thứ tự context bị từ chối, đã áp lại; không ảnh hưởng test hay công thức.

## 7. Kiểm tra diff và phạm vi

Đã kiểm tra git status/diff trước sửa, chụp hash mã gốc cho fixture, đọc diff tracked sau sửa và đọc lại đầy đủ các thuật toán vốn untracked. `git diff --check` không báo lỗi. AST 10/10 file Python (8 module + 2 file test) hợp lệ.

Hash trước/sau khớp cho **9 file ngoài phạm vi sửa**: ba XLSX, ba PDF, AGENTS.md, .gitignore, stage_00.md. Hai hàm show_iteration_table và plot_convergence trong common_libs có AST giống HEAD. Ba deletion của người dùng còn nguyên. Các default/API và output cũ được bảo vệ bằng 21 snapshot cùng test signature riêng.

## 8. Giới hạn và vấn đề chưa giải quyết

References/ hiện có ba PDF: 2021_VIP_Cholamjiak_Relax_JSC.pdf, DATN_NguyenTheSon.pdf và SonNT_NCKH_B2026_V6.pdf, khác với thời điểm kiểm kê GĐ0. Không sửa báo cáo lịch sử GĐ0. Môi trường không có pypdf/fitz/pdfplumber. Có pdftotext của MiKTeX nhưng thử đọc bài báo 2021 và báo cáo SA trả exit 3221226505, thông báo “Please finish the setup before proceeding”. Không cài hoặc cấu hình lại TeX. Vì vậy **chưa đọc được nội dung PDF để xác nhận đầy đủ lý thuyết/định danh SA-IFB**; bằng chứng ở đây là kiểm thử code, đối chiếu công thức code/AGENTS và nghiệm tường minh, không phải chứng minh hội tụ.

Ba PDF Brodie, DeMiguel và Nguyễn Quang Chiến vẫn chưa có trong repo. Không tải mới. Thiếu openpyxl/cvxpy không chặn unit test tổng hợp và vẫn chưa cài thêm. Sentinel FF100 và chính sách mô hình/đơn vị còn như GĐ0, chưa xử lý.

Validation và copy thêm overhead; timing có ghi history, chưa tách phiên timing nhẹ hoặc đo CPU. Không khẳng định nhanh hơn hoặc hội tụ tổng quát. Exception validation/line search vẫn raise, chưa có schema kết quả thất bại từng phần. Những đầu vào hữu hạn nhưng cực đoan gây overflow phép lũy thừa có thể raise lỗi số học; không clip hoặc sửa công thức để tiếp tục. Các mẫu test hữu hạn không thay thế chứng minh cho mọi toán tử.

## 9. Lệnh tái lập và tiêu chí nghiệm thu

Chạy từ thư mục gốc repository, không cần cài thêm package:

```powershell
$env:PYTHONIOENCODING='utf-8'
python -B -m unittest discover -s tests -v
git diff --check
git status --short
git diff -- FBM.py MFBSM_Tseng.py RMFBSM.py IRFBSM.py common_libs.py
```

Để xem ba file vốn untracked, dùng Get-Content -Encoding UTF8 hoặc editor; git diff mặc định không bao gồm chúng. Log test bàn giao được tạo bằng unittest.TextTestRunner(stream=io.StringIO(),verbosity=2), sau đó write_text(...,encoding='utf-8'); không tự tái sinh fixture expected.

Đạt nghiệm thu thực thi GĐ1: 7 solver có validation/metadata, baseline giữ nguyên trên các ca hồi quy, c=0 khớp từng bước, test phép tính tay/nhánh bước/call counts/status đạt, dừng giả được minh họa rõ. Đối chiếu nguồn lý thuyết vẫn có giới hạn công cụ đã nêu, không tự coi đã xác nhận.

## 10. Đề xuất Giai đoạn 2 — chưa thực hiện

Sau khi người dùng duyệt GĐ1: xây dựng phần dư chung và ba tiêu chuẩn dừng được duyệt theo mô hình áp dụng; tách stop_met khỏi xác nhận tối ưu; xác định gamma_ref cố định; bổ sung adapter/runner chung và đo chi phí chẩn đoán so với lời gọi chính. Chốt quy ước timing/CPU, mặc định API tương thích và cách xử lý exception trước runner. Cần đọc được tài liệu Sơn để đối chiếu quy trình, không tự bổ sung mô hình hoặc xử lý tài chính trong lượt này.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 1. TÔI CHƯA TRIỂN KHAI GIAI ĐOẠN TIẾP THEO.
