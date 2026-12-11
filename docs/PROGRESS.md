# Tiến độ thực nghiệm IRFBSM

Ngày cập nhật: 2026-12-11 (Asia/Saigon). HEAD nền: `4e12071`. Không commit/push.

## Trạng thái phê duyệt

| Giai đoạn | Trạng thái | Căn cứ |
|---|---|---|
| 0 — kiểm kê | **APPROVED** | Phê duyệt rõ ràng trước GĐ1 |
| 1 — giao diện và kiểm thử | **APPROVED** | Phê duyệt rõ ràng trước GĐ2 |
| 2 — tiêu chuẩn dừng và chi phí | **APPROVED** | Người dùng phê duyệt qua file đính kèm triển khai GĐ3 |
| 3 — benchmark VI tổng hợp | **APPROVED** | Người dùng phê duyệt quy trình và kết quả hiện tại, đồng thời điều chỉnh phạm vi tiếp theo |
| 4 — dữ liệu, mô hình và nghiệm tham chiếu | **APPROVED** | Người dùng phê duyệt 2026-12-11 (“PHÊ DUYỆT GIAI ĐOẠN 4 — TRIỂN KHAI GIAI ĐOẠN 5”); [stage_04.md](reviews/stage_04.md) |
| 5 — rolling window, pilot W1–W3 FF48/FF100 | **APPROVED** | Người dùng phê duyệt 2026-12-11 (“PHÊ DUYỆT GIAI ĐOẠN 5 — TRIỂN KHAI GIAI ĐOẠN 6”); [stage_05.md](reviews/stage_05.md) |
| 6 — FF48 toàn kỳ W1–W30 | **APPROVED** | Người dùng phê duyệt 2026-12-11 (“PHÊ DUYỆT GIAI ĐOẠN 6 — TRIỂN KHAI GIAI ĐOẠN 7”); [stage_06.md](reviews/stage_06.md) |
| 7 — FF100 toàn kỳ W1–W30 | **APPROVED** | Người dùng phê duyệt 2026-12-11 (kết quả, số vòng, tham chiếu, tài chính) |
| 8A — Đo lại thời gian FF100 | **SKIPPED** | Quyết định người dùng; timing FF100 chỉ tham khảo |
| 8B — Benchmark EW/GMV/IVP/S-GMV | **APPROVED** | Người dùng duyệt 2026-12-11 |
| 8C — Kiểm định m/σ | **APPROVED** | Người dùng yêu cầu trình và làm luôn; docs/reviews/stage_08c.md |
| 8D — Độ nhạy c,p | **APPROVED** | docs/reviews/stage_08d.md |
| 8E — Dữ liệu thiếu + phí | **APPROVED** | docs/reviews/stage_08e.md |
| 8 — Tổng hợp | **APPROVED** | Người dùng 2026-12-11; đính chính ở 9A |
| 9A — Rà soát cuối | **APPROVED** | Người dùng duyệt 2026-12-11 kèm đính chính |
| 9B — Chuẩn hóa bảng/hình | **REVIEW** | report_assets/, docs/reviews/stage_09b.md; 191 test OK |
| 9C–9E | **PENDING** | Chuẩn hóa report_assets, nội dung chương, kết luận, bàn giao |
| 8–9 | **PENDING** | Chưa được phép triển khai. GĐ8 bổ sung benchmark GMV, IVP, Shrinkage GMV trên FF48 và FF100 (ghi nhận 2026-12-11) |

Giai đoạn 3 đã được duyệt. Lượt hiện tại chỉ cập nhật phạm vi và trình phương án Giai đoạn 4; chưa triển khai Giai đoạn 4. Báo cáo [stage_03.md](reviews/stage_03.md), log [stage_03_tests.txt](reviews/stage_03_tests.txt), hướng dẫn [README_stage_03.md](../experiments/README_stage_03.md) và toàn bộ output lịch sử giữ nguyên.

## Quyết định hiện hành từ Giai đoạn 4

- **Đã chốt 2026-12-11:** mô hình không bán khống (1.9), J_(gamma A)=projection_C, lambda_reg=0.001 cố định (hằng trên C, không grid); FF100 điền 0 cho 136 ô thiếu trong 1971-07..2006-06; so sánh công bằng (bước lớn nhất lý thuyết cho phép, đo gap/khoảng cách tới nghiệm tham chiếu CLARABEL + SLSQP + KKT, báo cáo wall và số vòng). **Chỉ dùng FF48 và FF100; bỏ FF10.**
- GĐ4 kết quả chính (W1, 1 cửa sổ): 6/6 solver hội tụ về nghiệm tham chiếu ở cả hai bộ; relaxed mu giảm 8.1–8.6% vòng so với IRFBSM gốc; FBM (γ=1.99/L) nhanh nhất; Case 3 tol 1e-5 để trọng số lệch tới 3.6e-3 (FF48) / 1.3e-2 (FF100). Lệnh: `.venv/bin/python -B -m unittest discover -s tests -v` (136 pass); `.venv/bin/python -B -m experiments.portfolio_stage4 --run-id <mới>`.
- Chờ quyết định cho GĐ5: tol chính thức, quy ước lợi suất ngoài mẫu, gamma0 thuật toán thích nghi, x hay y của Tseng làm trọng số giao dịch.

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

## Giai đoạn 5 — tóm tắt (APPROVED)

- 30 cửa sổ đúng lịch (OOS 1976-07..2006-06, 360 tháng, không trùng), không rò rỉ test; pilot W1–W3 FF48/FF100, 6 solver × Case 1/2/3(1e-5)/3(1e-8).
- Case 3 (1e-5 và 1e-8): 72/72 lượt official. Case 2: 36/36 dừng 0 vòng (x0 khả thi), không official. Case 1: chỉ FBM official.
- Relaxed mu vs IRFBSM gốc (Case 3): −5.8% đến −9.6% vòng, 12/12 cặp thắng. FBM nhanh nhất (~3.5× ít vòng hơn).
- Tài chính: 6 solver tương đương (Sharpe chênh ≤ 2e-3 ở tol 1e-5, ≤ 1e-5 ở tol 1e-8). 36 tháng OOS chưa đủ để kết luận về mô hình so với 1/N.
- Lệnh: `.venv/bin/python -B -m unittest discover -s tests -v`; `.venv/bin/python -B -m experiments.portfolio_stage5 --run-id <mới>`.

## Giai đoạn 6 — tóm tắt (APPROVED)

- FF48 W1–W30, 720/720 cấu hình, 0 max_iter, 0 lỗi tính toán. Case 3 (1e-5 và 1e-8): 180/180 đạt chuẩn mỗi mức; Case 2: 180/180 dừng 0 vòng (không tối ưu); Case 1: chỉ FBM đạt chuẩn (30/30).
- Relaxed mu so với IRFBSM gốc (Case 3 1e-5): giảm vòng TB 6.78% (trung vị 6.49%, 2.9–11.9%), 30/0/0 thắng/hòa/thua; wall −6.19% TB, 16/14/0 (hòa ±5%). Tol 1e-8: −6.90% vòng, 30/0/0.
- FBM nhanh nhất (~3.6× ít vòng hơn relaxed mu). Tài chính 6 thuật toán tương đương (m/σ 1.022); so với 1/N: m/σ cao hơn (1.022 vs 0.902), lợi suất/wealth thấp hơn (12.1% vs 14.1%; 30.3 vs 45.8), chưa trừ phí.
- Tol 1e-5 vs 1e-8: trọng số lệch ≤ 4.5e-3, Sharpe lệch ≤ 2e-4.
- Lệnh: `.venv/bin/python -B -m experiments.portfolio_stage6 --run-id <mới> [--resume]`; `.venv/bin/python -B -m experiments.analyze_stage6 --run-id <mới>`; hướng dẫn `experiments/README_stage_06.md`.


## Giai đoạn 7 — tóm tắt (APPROVED)
- Run `results/stage07_ff100_20261211/`, config `configs/stage_07.json`, 720/720, 161 test OK.
- Case3 official 180/180 mỗi tol; relaxed giảm vòng ~6.0–6.2% so với IRFBSM, 30/0/0. Thời gian đo song song (10 worker) từ W4 → không dùng để kết luận.
- Nghiệm chứng nhận duy nhất 30/30 dù rank 60; tỷ trọng tham chiếu trên tài sản điền 0 tới 0.45.
- Chi tiết: `docs/reviews/stage_07.md`.


## Giai đoạn 8 — quy định
- Chỉ FF48, FF100; 6 thuật toán; không FF10/SA-IFB; tối đa 10 worker, BLAS 1 luồng/worker; checkpoint cho tác vụ dài; không ghi đè lịch sử; metadata run mới ghi đúng giai đoạn (run GĐ7 có complete.json "stage": 6 — giữ nguyên, đã ghi nhận).
- 8A SKIPPED: timing FF100 (một phần tuần tự, phần lớn 10 worker, có cạnh tranh tài nguyên) không dùng để khẳng định tốc độ; chỉ tiêu chính FF100 là số vòng và số lần gọi B/prox; không so sánh trực tiếp timing FF48 vs FF100.
- Thứ tự: 8B → 8C → 8D → 8E → tổng hợp; mỗi phần chờ duyệt riêng.

## Giai đoạn 8B — tóm tắt (APPROVED)
- Run `results/stage08b_benchmarks_20261211/`, config `configs/stage_08b.json`, 168 test OK.
- m/σ FF48: S-GMV 1.101 > GMV 1.083 > mô hình NC 1.022 > IVP 0.925 > EW 0.902. FF100: GMV 1.106 ≈ S-GMV 1.104 > NC 1.058 > IVP 1.011 > EW 0.979. Mô hình NC wealth thấp nhất, turnover cao nhất.


## Giai đoạn 8C–8E và tổng hợp — tóm tắt (REVIEW)
- Runs: `results/stage08c_tests_20261211/`, `stage08d_sensitivity_20261211/` (210/210), `stage08e_missing_costs_20261211/`; configs `configs/stage_08c/d/e.json`; runner `experiments/stage8_runner.py`.
- 8C: không chênh lệch m/σ nào có ý nghĩa 5% (bootstrap khối ghép cặp b=12, B=10 000, Holm).
- 8D: c=0 và c=.5,p=1.1 tái lập đúng GĐ6/7; giảm vòng tăng theo c, giảm theo p; p≥2 có cửa sổ tăng vòng; giữ c=.5,p=1.1.
- 8E: thứ hạng m/σ không đổi ở 0–50 bps; NC mất wealth nhiều nhất do turnover cao; FF100 nhạy với chính sách thiếu.


## Giai đoạn 9A — tóm tắt (APPROVED)
- Công thức IRFBSM khớp Algorithm 2/(21) của bài báo; 0 nhãn A/B sai (c=1,p=1.1 là A).
- Đính chính văn bản: lời gọi toán tử (≈3B+2prox/vòng tính cả dừng), thứ hạng GMV/S-GMV FF100 đổi ở 50 bps, bỏ cận sai số phí. Không cần chạy lại.
- Thiếu 9 tài liệu tham khảo (xem stage_09a.md mục 4).


## Giai đoạn 9B — tóm tắt (REVIEW)
- `report_assets/`: 13 bảng chính, 12 hình chính, 11 bảng + 3 hình phụ lục; generator `experiments/stage9b_assets.py`; 191 test OK.
- Áp dụng đủ đính chính 9A; timing FF100 chỉ ở phụ lục; chưa biên dịch LaTeX (máy không có TeX).

ĐANG CHỜ DUYỆT PHẦN 9B. TÔI CHƯA TRIỂN KHAI PHẦN 9C.

## 9B — APPROVED (người dùng, 2026-12-11)
## 9C — Chương 3 thực nghiệm: REVIEW
- Tạo: `report_assets/chapter3.tex`, `report_assets/chapter3.md`, `experiments/chapter3_tables.py` → `report_assets/tables/chapter3/C01–C05` (chỉ tổng hợp từ kết quả đã duyệt, không chạy solver).
- Test: 191 OK. LaTeX chưa biên dịch (máy không có TeX). Chờ duyệt.

## 9C — chỉnh sửa Chương 3 theo yêu cầu người dùng (2026-12-11): REVIEW
- Bố cục theo ĐATN Sơn: 3.1 (3.1.1 FF48, 3.1.2 FF100; mỗi bộ: hiệu năng theo tiêu chuẩn dừng, hiệu quả ngoài mẫu, kiểm định, giá trị kinh tế/chi phí), 3.2 (c, p, ngưỡng sai số, dữ liệu thiếu), 3.3 kết luận.
- Bỏ khỏi chương toàn bộ ví dụ số tổng hợp (T02, C05, H01 không còn được dùng; mã/kết quả GĐ3 giữ nguyên).
- Tiêu chuẩn dừng trong đồ án: Trường hợp 1 = case1 (r_x), Trường hợp 2 = case3 (r_VIP, tiêu chuẩn chính). case2 (chỉ khả thi) không trình bày, có giải thích ngắn; dữ liệu/kết quả case2 giữ nguyên.
- Bảng mới `report_assets/tables/chapter3/C00, C06–C16` (dựng lại từ CSV main đã duyệt; C01/C02 sinh lại chỉ với 2 trường hợp); hình `report_assets/figures/chapter3/F02, F03, F12` (nhãn Trường hợp 2, bỏ "train"). Bảng/hình main/appendix không đổi.
- Lệnh: `.venv/bin/python -B experiments/chapter3_tables.py`; `.venv/bin/python -B experiments/chapter3_figures.py`; `.venv/bin/python -B experiments/chapter3_markdown.py`. Không chạy solver. 191 test OK.
- Còn lại: bảng phụ lục (A03, A04, A07, A11…) vẫn ghi "Case 3" — cần duyệt nếu muốn đổi nhãn phụ lục.

## Giai đoạn 10-B2 — Brodie w_pos và kiểm định Ledoit–Wolf (REVIEW, 2026-12-12)

- Tiếp tục phương án B2 theo xác nhận của người dùng. Our dùng trọng số IRFBSM cải tiến GĐ6–7, Case 3 tol 10⁻⁵; Brodie dùng LARS giai đoạn ε; Naive dùng 1/N. Giữ lịch W1–W30 trên FF48/FF100, điền 0 FF100 và chi phí 0/10/25/50 bps.
- Brodie đạt KKT 60/60, sai số KKT tuyệt đối cao nhất 1,87×10⁻⁹; 4/4 cặp JK–Memmel và LW Boot-TS hoàn tất, không bác bỏ H₀ ở mức 5%. Bộ kiểm thử 195 pass, 0 fail/error/skip.
- Run chính `results/stage10_b2_final_20261211/`; cấu hình `configs/stage_10_b2.json`; runner `experiments/stage10_b2.py`; hoàn thiện `experiments/brodie_lars.py` và `experiments/ledoit_wolf_2008.py`. Hai run chẩn đoán trước đó được dừng và còn checkpoint.
- Tái lập bằng `.venv/bin/python -B -m experiments.stage10_b2 --run-id <mới>`; dùng `--resume` cho run hiện có. Chi tiết, giới hạn và bước chờ duyệt ở [stage_10_b2.md](reviews/stage_10_b2.md).

## Giai đoạn 10 — cập nhật Chương 3 sau B2 (REVIEW, 2026-12-12)

- Dùng kết quả B2 đã hoàn tất. Giữ sáu thuật toán ở phần hiệu năng. Phần tài chính trên FF48/FF100 dùng Our Alg., Brodie’s Alg. và Naive.
- Cập nhật `report_assets/chapter3.tex`, `chapter3.md`, bộ bảng/hình và phụ lục được nạp từ `Báo_cáo_đồ_án_2/main.tex`. Phần chính và phụ lục đã bỏ các đối chứng cũ. Dữ liệu, code solver và kết quả lịch sử được giữ.
- 5 kiểm thử tài nguyên đạt, các bảng tài chính/kiểm định khớp CSV, đủ nhãn và hình trong cây LaTeX, 250 hash nguồn B2 khớp. Chưa biên dịch PDF vì máy thiếu TeX.
- Lệnh sinh lại và kiểm tra tại [stage_10_report.md](reviews/stage_10_report.md). Không chạy lại sáu thuật toán.
