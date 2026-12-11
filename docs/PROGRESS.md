# Tiến độ thực nghiệm IRFBSM

Ngày cập nhật: 2026-12-11 (Asia/Saigon). HEAD nền: `4e12071`. Không commit/push.

## Trạng thái phê duyệt

| Giai đoạn | Trạng thái | Căn cứ |
|---|---|---|
| 0 — kiểm kê | **APPROVED** | Phê duyệt rõ ràng trước GĐ1 |
| 1 — giao diện và kiểm thử | **APPROVED** | Phê duyệt rõ ràng trước GĐ2 |
| 2 — tiêu chuẩn dừng và chi phí | **APPROVED** | Người dùng phê duyệt qua file đính kèm triển khai GĐ3 |
| 3 — benchmark VI tổng hợp | **APPROVED** | Người dùng phê duyệt quy trình và kết quả hiện tại, đồng thời điều chỉnh phạm vi tiếp theo |
| 4 — dữ liệu, mô hình và nghiệm tham chiếu | **PENDING** | Chỉ trình phương án; chờ duyệt mô hình, missing FF100 và kiểm chứng độc lập trước lập trình |
| 5–9 | **PENDING** | Chưa được phép triển khai |

Giai đoạn 3 đã được duyệt. Lượt hiện tại chỉ cập nhật phạm vi và trình phương án Giai đoạn 4; chưa triển khai Giai đoạn 4. Báo cáo [stage_03.md](reviews/stage_03.md), log [stage_03_tests.txt](reviews/stage_03_tests.txt), hướng dẫn [README_stage_03.md](../experiments/README_stage_03.md) và toàn bộ output lịch sử giữ nguyên.

## Quyết định hiện hành từ Giai đoạn 4

- Chỉ dùng **6 thuật toán**: FBM, MFBSM Tseng, MFBSM Tseng Line Search, RFBSM, IRFBSM, IRFBSM relaxed mu. Không có SA-IFB trong benchmark, rolling, bảng so sánh hoặc hình mới. Giữ SA_IFB.py và mọi unit test; giữ nguyên lịch sử GĐ3 có 7 thuật toán.
- Cấu hình khởi đầu cho biến thể đã được người dùng chọn: **mu=.5, theta=.8, alpha=.1, c=.5, p=1.1**. Đây là ứng viên VI tổng hợp, chưa khẳng định tối ưu trên tài chính. Giữ k bắt đầu 1 và mu_k=c/(k+1)^p.
- Chưa chọn mô hình danh mục hoặc chính sách missing. Phê duyệt GĐ3 lần này không cho phép chạy/lập trình GĐ4, chạy lại GĐ3, rolling hoặc backtest.

## Phương án Giai đoạn 4 — chờ duyệt

1. **Đề xuất baseline không bán khống:** min f(x)+lambda_reg*||x||_1+indicator_C(x), f=||R x-rho*1||²/T, C={sum(x)=1, mean_returns@x=rho, x>=0}. Đề xuất mean_returns=mean(R,axis=0), rho=mean(mean_returns), chỉ từ cửa sổ training; đơn vị decimal sau khi xác nhận nguồn % và chia 100 một lần. Chưa chuyển đổi dữ liệu hoặc chốt mô hình.
2. **Splitting:** B=gradient f=(2/T)*R.T@(R@x-rho*1); L=(2/T)*||R||_2². Với C trên, ||x||_1=1 nên A=∂(lambda_reg*||x||_1+indicator_C)=N_C và J_(gamma A)=projection_C. Lambda chỉ cộng hằng; đề nghị không grid lambda hoặc diễn giải tác dụng tạo thưa trong mô hình này.
3. **Lựa chọn khác nếu cần l1 có tác dụng:** cho phép bán khống, chỉ giữ hai đẳng thức E. Khi đó A=∂(lambda_reg*||x||_1+indicator_E), B giữ như trên; resolvent phải giải đúng min_y .5*||y-z||²+gamma*lambda_reg*||y||_1 trên E. Không mặc nhiên soft-threshold rồi projection. Đây là mô hình khác, cần duyệt trước khi dùng.
4. **FF100:** kiểm kê lịch sử ghi 136 ô -99.99 trong 1971-07–2006-06. Đề xuất giữ file/universe gốc, đánh dấu mã thiếu và không giải cửa sổ có missing, báo trạng thái rõ; không điền 0 hoặc âm thầm bỏ hàng/tài sản. Nếu yêu cầu đủ toàn kỳ, cần duyệt bổ sung nguồn được xác minh hoặc đổi period/universe. Chưa chọn hoặc thực hiện cách xử lý nào.
5. **Kiểm chứng độc lập đề xuất:** SciPy 1.15.3 hiện có, dùng SLSQP cho bài toán convex QP và phép chiếu; kiểm tra KKT, feasibility, objective gap và phần dư VIP. Với bán khống, dùng biến phụ cho |x| khi lập QP của prox. Xử lý đẳng thức phụ thuộc/rank thiếu; không ép trọng số trùng khi nghiệm không duy nhất. CVXPY/OSQP/quadprog chưa có; không cài dependency trong lượt này. Chưa lập trình/chạy bộ giải.

**Cần người dùng chốt:** (a) no-short với l1 hằng hay mô hình cho bán khống; (b) chính sách FF100; (c) phương án SciPy/SLSQP + KKT và các quy ước dữ liệu/tham số được đề xuất. Sau đó mới xin/nhận duyệt triển khai GĐ4.

## Phạm vi và cấu hình lịch sử Giai đoạn 3

- Hai họ chéo: A=Mx,B=Qx+b với M+Q SPD; và l1+ridge với KKT/soft-threshold tham chiếu độc lập. B cocoercive, không tổng quát hóa sang VI không cocoercive.
- Smoke N10/50; development N50, seed11/29; evaluation N10/50/100/500, seed101/202; condition10/100. Config khóa tại configs/stage_03.json.
- Case3 r_VIP<1e-5, gamma_ref=1/L cố định, max_iter=10000, check_initial=True, feasibility=None. Mu=.5, theta=.8, alpha=.1; gamma0 L=.05/1/5. C/p grid đầy đủ theo yêu cầu trong phạm vi N50.
- 748 cấu hình: 28 smoke, 336 development, 384 evaluation. Mỗi cấu hình có 3 timing repeats và 1 history riêng; selection đóng băng trước evaluation. Run tại results/stage03_20261211/.
- Không sửa 7 solver/common_libs/stopping hoặc 109 test cũ. Không cài dependency, dùng dữ liệu tài chính, xử lý sentinel, khôi phục notebook hoặc làm GĐ4.

## Kết quả lịch sử Giai đoạn 3 — không tái chạy

- **126 pass, 0 fail, 0 error, 0 skip**: 109 ca cũ + 17 ca mô hình/protocol/phân tích mới. c=0 smoke 12 cặp khớp từng iterate; development 24 cặp history khớp. Hậu kiểm 748 nghiệm cuối/call counts/median/status đạt.
- Ứng viên development **c=.5,p=1.1**, nhóm A tại cận mu_eff (~.7333), chưa phải chứng minh hội tụ mới. IRFBSM tune gamma riêng chọn 1/L, cùng baseline main.
- Evaluation main gamma0=1/L, 32/32 cặp đạt ngưỡng: median giảm vòng **5.402%**, wall **3.755%**, CPU ghép cặp **0%**. Vòng thắng/hòa/thua **28/1/3**; wall với biên ±5% là **12/17/3**.
- Gamma nhỏ .05/L: lịch sử và x cuối khớp exact ở 32 cặp; 18 cặp cùng đạt ngưỡng, median wall chậm hơn 3.193%, 14 cặp cùng hết cap. Gamma 5/L: 32/32 cặp đạt, median giảm vòng 4.436%, wall 1.993%.
- 628/748 cấu hình đạt ngưỡng, 120 max_iter, 0 computational_error. SA-IFB main hết max_iter ở 32/32 ca, giữ nguyên default. FBM có median wall nhỏ nhất trên hai họ này.
- Có 14 PNG + 14 PDF, CSV/gzip history đầy đủ, config/manifest/selection/NPZ/checkpoint. Output khoảng 101 MiB, không thêm Git index/commit.

## File và kiểm tra bảo toàn của Giai đoạn 3

Chỉ sửa file cũ docs/PROGRESS.md. Tạo configs/stage_03.json, experiments/{__init__,synthetic_problems,benchmark_vi,analyze_vi}.py, experiments/README_stage_03.md, tests/test_benchmark_vi.py, báo cáo/log GĐ3 và results/stage03_20261211/. Hash 26 file cũ còn lại giữ nguyên (nguồn, tests/fixture, dữ liệu/PDF và báo cáo đã duyệt). Xem source_integrity.json và code_snapshot.json trong run.

## Tái lập

```powershell
$env:PYTHONIOENCODING='utf-8'
python -B -m unittest discover -s tests -v
git diff --check
```

Để đo lại dùng run-id mới, chạy smoke → development → đóng băng selection → evaluation → analyze theo README. Cùng run-id chỉ resume/giữ checkpoint, không đo lại để chọn thời gian đẹp hơn.

## Giới hạn và quyết định chờ duyệt

- Lợi ích wall nhỏ, không đồng đều; có ba ca main tăng vòng, c lớn ở p2 thường bất lợi. Không kết luận vượt trội tổng quát hoặc nhanh nhất.
- Chỉ hai họ chéo và 2 seed độc lập mỗi dimension/condition; 3 timing repeats, CPU có giá trị 0/bậc thang ở ca ngắn; chưa kiểm định ý nghĩa thống kê hoặc chứng minh hội tụ biến thể.
- GĐ3 đã được duyệt; cấu hình khởi đầu c=.5,p=1.1 và mu/theta/alpha đã được người dùng chọn cho biến thể, chưa coi là tối ưu tài chính.
- GĐ4 chờ các quyết định mô hình/splitting, đơn vị, chính sách missing và kiểm chứng tham chiếu nêu trên; chưa được lập trình/chạy.

## Kiểm tra lượt cập nhật phạm vi

Chỉ sửa AGENTS.md và docs/PROGRESS.md. Kiểm tra diff/UTF-8 và bảo toàn hash mã, test, cấu hình, dữ liệu/PDF, output GĐ3; giữ nguyên Git index người dùng đã stage. Không chạy unit test hoặc thí nghiệm trong lượt sửa tài liệu này; số 126 pass phía trên là kết quả lịch sử GĐ3, không phải lượt chạy mới.

ĐANG CHỜ DUYỆT PHƯƠNG ÁN GIAI ĐOẠN 4. TÔI CHƯA LẬP TRÌNH HOẶC CHẠY GIAI ĐOẠN 4.
