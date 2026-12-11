# GĐ1 (đợt NEW) — Thiết lập thực nghiệm và các điểm cần quyết định

**Trạng thái: REVIEW · 2026-12-12.** Thiết lập D1–D12 đã được người dùng duyệt theo khuyến nghị; pilot W01 đã chạy (mục 7).

## 1. Phạm vi đã làm

- Đọc kế hoạch `KE_HOACH_THUC_NGHIEM_NEW.md`. File nằm ở **gốc repo**, không ở `new/`; đã sao chép nguyên văn vào `new/KE_HOACH_THUC_NGHIEM_NEW.md` (sha256 `ff7d7a00…d4c1a9`), bản gốc giữ nguyên.
- Đối chiếu Sơn (`reference/DATN_NguyenTheSon.pdf`): tr. 41–42 (thiết lập, ba tiêu chuẩn dừng, tham số), Bảng 3.1/3.3/3.5/3.9/3.10/3.11, công thức (3.1) turnover và utility tr. 48–49, mục 2.2.1 (resolvent).
- Kiểm kê mã và run cũ có thể tái sử dụng: solver sáu thuật toán, `portfolio_model.py` (P_C chính xác), `experiments/reference_solver.py`, `experiments/brodie_lars.py`, `experiments/ledoit_wolf_2008.py`, run GĐ6 (FF48), GĐ7 (FF100), 10-B2.
- Tạo `new/` (khung thư mục), `new/configs/experiment.json` (bản nháp, các khóa `PENDING:Dk`), `new/src/build_input_manifest.py` và `new/data/input_manifest.json`.
- Kiểm tra chẩn đoán nhỏ, chỉ đọc (không phải pilot): Naive theo hai quy ước giao dịch so với bảng Sơn; resolvent; tỷ trọng trên ô điền 0 của FF100 từ run GĐ7.

Không sửa code, dữ liệu, kết quả hay `AGENTS.md` cũ.

## 2. Thiết lập thực nghiệm đề xuất (hoàn chỉnh)

| Hạng mục | Thiết lập | Nguồn/căn cứ |
|---|---|---|
| Dữ liệu | FF48 (48 ngành), FF100 (100 danh mục quy mô × B/M), value-weighted, tháng; file trong `Data/`, không tải mới | Manifest: FF48 sha256 `bb633e…`, FF100 `67bf01…`; file có 1926-07…2026-09 |
| Đơn vị | % → thập phân, chia 100 đúng một lần | `experiments/portfolio_data.py` |
| Sentinel | −99.99/−999/NaN; −100 không phải sentinel. FF48: 0 ô; FF100: 136 ô trong 1971-07…2006-06 (ME7 BM10: 12, ME10 BM8: 24, ME10 BM9: 24, BIG HiBM: 76) | manifest, theo từng cửa sổ |
| Rolling | train 60, test 12, stride 12, W01 train 07/1971–06/1976 … W30 test 07/2005–06/2006; OOS 360 tháng | Sơn tr. 42 |
| Mô hình (1.9) | min ‖Rx−ρ1‖²/T + λ‖x‖₁ trên C={1ᵀx=1, μ̂ᵀx=ρ, x≥0}, ρ = trung bình μ̂ | Sơn tr. 42 |
| Splitting | B=∇g=(2/T)Rᵀ(Rx−ρ1), L=(2/T)‖R‖₂²; J_{γA}=P_C chính xác | mục 3 |
| Nghiệm tham chiếu | CLARABEL + SLSQP + KKT (không phải đối chứng) | GĐ4 cũ |
| Thuật toán | FBM γ=1.99/L; MFBSM-Tseng γ=0.99/L; MFBSM-Tseng-LS σ=5/L, μ=0.9, β=0.5, ≤60 backtrack; RFBSM γ₀=1/L, θ=0.8, μ=0.5; IRFBSM thêm α=0.1; **IRMFBFM nới lỏng** (code `IRFBSM_relaxed_mu`) thêm c=0.5, p=1.1 | Đã xác nhận trong `configs/stage_06.json` cũ |
| μ_k | c/(k+1)^p, k≥1 trong code (LaTeX k≥0: c/(k+2)^p); c=0 ≡ IRFBSM | `IRFBSM_relaxed_mu.py` |
| Khởi tạo, giới hạn | x⁻¹=x⁰=1/N; max_iter=100000 (không gán cho Sơn) | config cũ |
| Tiêu chuẩn dừng | `successive`: ‖x^{k+1}−x^k‖<1e−5 (case 1 cũ), kiểm tra sau bước lặp thực; `vip`: ‖x−P_C(x−γB(x))‖+r_feas<1e−5 (case 3 cũ). Không có tiêu chuẩn thứ ba | Sơn tr. 42–43 |
| Đối chứng tài chính | Brodie’s Alg. (LARS w_pos), Naive 1/N | mục 4 |
| Chỉ tiêu | m=12·r̄, σ=√12·s(ddof=1), m/σ; toàn kỳ tính lại từ 360 tháng; n_active: \|x\|>1e−5 | Sơn tr. 42 |
| Kiểm định | IRMFBFM nới lỏng vs Brodie, vs Naive; JK–Memmel và LW 2008 (K=1000, M_calib=499, M=4999, khối {1,2,4,6,8,10}, seed 20261211); p thô | `experiments/ledoit_wolf_2008.py`, B2 |
| Kinh tế | TO=½‖x_{t+1}−x_t‖₁; γ_risk=2; phí 50 bps | Sơn (3.1), tr. 49 |
| Độ nhạy | c∈{0,0.1,0.5,1} (p=1.1); p∈{1.1,1.5,2,3} (c=0.5); tiêu chuẩn `vip` | kế hoạch mục 6 |
| Tính toán | ≤10 worker, BLAS/OpenMP 1 luồng, checkpoint/resume, run-id + hash config | kế hoạch 0.1 |

Điều kiện tham số: với θ=0.8, α=0.1, vế phải α(1+α)/(1−α)²=0.1358; vế trái tại μ→1 vẫn ≥ (1−θ)/θ = 0.25. Cận trên μ+μ_k lớn nhất trong lưới (c=1, p=1.1, k=1) là 0.5+1/2^{1.1}=0.967<1. Mọi cấu hình độ nhạy thuộc miền tham số gốc khi thay μ bằng cận trên (nhóm A). Đây không phải chứng minh hội tụ cho biến thể.

## 3. Kết quả đối chiếu chính

1. **Resolvent.** Trên C, ‖x‖₁=1ᵀx=1, nên F=g+λ trên C và nghiệm không phụ thuộc λ; prox của λ‖·‖₁+ι_C là P_C(z−γλ1)=P_C(z), vì C nằm trong siêu phẳng pháp tuyến 1. Kiểm tra số trên FF48 W01 (200 điểm z, γλ=2.6e−3): ‖P_C(z)−P_C(z−γλ1)‖_∞≤4.5e−17. Công thức P_C∘prox_{γλ‖·‖₁} ở mục 2.2.1 của Sơn lệch tới 4.8e−3, không phải resolvent chính xác. Giữ P_C.
2. **Run cũ khớp giao thức mới.** GĐ6 (FF48) và GĐ7 (FF100) dùng đúng tham số, x⁰, max_iter, γ_ref=1/L, tol 1e−5 cho case 1 và case 3. Tất cả 720 lượt cần thiết đạt stop_met. Với `successive`, chỉ FBM đạt kiểm chứng tối ưu (30/30 mỗi bộ); năm solver còn lại dừng với r_VIP tới 2.5e−5 (IRFBSM họ) hoặc 1.4e−3 (Tseng, FF48). Với `vip`, 180/180 mỗi bộ đạt tối ưu.
3. **Naive của Sơn không tái lập được trên dữ liệu hiện có.** FF48 07/76–06/81: Sơn m=29.37%, σ=19.14%; dữ liệu hiện có 17.45%/16.65% (tái cân bằng tháng) hoặc 17.62%/16.86% (buy-and-hold). FF100 07/96–06/01: Sơn 6.15%, hiện có 16.90%/17.03%. Snapshot dữ liệu khác; không dùng Naive để chọn quy ước giao dịch. Hai quy ước chỉ lệch 0.1–0.5 điểm % m.
4. **Utility của Sơn suy ra được từ bảng.** U gross = m_p − σ_p² (thập phân năm hóa, γ=2) trên từng giai đoạn 60 tháng khớp Bảng 3.9 với số liệu Bảng 3.5 (Trường hợp 3). Ví dụ 23.12−13.92²/100=21.18; 24.10−11.60²/100=22.75 (Sơn 22.76). “Toàn bộ” bằng trung bình 6 giai đoạn: Our 15.04 (Sơn 15.03; tính trực tiếp 360 tháng cho 15.09), Naive 13.44. Gain: (15.03−13.44)/13.44=11.8% ≈ Sơn 11.86%. Naive net thấp hơn gross 0.05 ở 76–81 và 0.01 toàn kỳ, đúng bằng phí mua ban đầu ½‖x₁−0‖₁·50bps=0.25% chia cho 5 hoặc 30 năm. Our net không suy ngược chính xác được.
5. **FF100 điền 0 dồn tỷ trọng vào tài sản điền.** Nghiệm IRMFBFM nới lỏng (`vip`, GĐ7) đặt 14.8–44.9% tỷ trọng vào tài sản có ô điền 0 ở 9/30 cửa sổ (W1 0.40, W2 0.35, W3 0.15, W5 0.31, W26–W30 0.27–0.45). Chuỗi lợi suất 0 có phương sai thấp nên mô hình ưu tiên chúng. W30, cửa sổ của H04, chịu ảnh hưởng.
6. **Brodie.** `brodie_lars.py` chạy LARS có hai đẳng thức (hệ 11–16, Brodie et al. arXiv v3) tới điểm gãy khả thi w_pos. Trên C, mọi τ đủ lớn cho cùng w_pos, nên lưới τ/λ theo Sharpe không thay đổi danh mục không bán khống. B2 cũ đạt KKT 60/60, chênh mục tiêu ≤9.4e−14. Có căn cứ triển khai.
7. **LW 2008.** Có `reference/LedoitWolf2008_IEW_WP320.pdf` và triển khai Boot-TS studentized, QS-HAC tiền làm trắng, hiệu chỉnh khối (K, M_calib, M như kế hoạch). **Thiếu PDF Jobson–Korkie (1981) và Memmel (2003)** trong workspace; công thức JK–Memmel hiện lấy từ GĐ8C cũ, chưa đối chiếu nguồn gốc.
8. **Máy đo.** i5-12500H lai: CPU 0–7 là 4 P-core (4.5 GHz, có HT), 8–15 là E-core (3.3 GHz). CPU time phụ thuộc loại lõi; timing song song FF100 cũ không đồng nhất.

## 4. Đầu vào/đầu ra sẽ dùng

Theo kế hoạch mục 2.3: `config.json`, `complete.json`, `windows.csv`, `runs.csv`, `weights.csv`, `returns_oos.csv`, `history.csv.gz` (W30 `vip` bắt buộc), `reference.csv`, `timing_protocol.json` dưới `new/results/<dataset>/<run_id>/`. Bảng T01–T19, hình H01–H06 theo tên trong kế hoạch. Không tạo bảng/hình lambda nếu D3 được duyệt.

## 5. Quyết định cần người dùng chốt trước pilot

| # | Vấn đề | Phương án | Đề xuất |
|---|---|---|---|
| D1 | Thiếu dữ liệu FF100 | (a) điền 0 như cũ, N=100; (b) loại tài sản có sentinel trong train của cửa sổ (N=96–100, chỉ dùng train), ô thiếu trong test điền 0 | **(b)**: (a) tạo “tài sản gần phi rủi ro” giả, nhận tới 45% tỷ trọng, kể cả W30. Nếu giữ (a) để nhất quán, chương phải nêu hạn chế này |
| D2 | Lợi suất OOS | (a) buy-and-hold 12 tháng, trọng số trôi theo giá, tái cân bằng cuối tháng 6; (b) cố định trọng số hằng tháng (như cũ) | **(a)**: đúng mô tả “tái cân bằng hằng năm” của Sơn; không có bằng chứng phân định từ bảng Sơn |
| D3 | λ | Cố định 1e−3, không lưới, không bảng/hình λ | **Cố định** (chứng minh + kiểm tra số mục 3.1) |
| D4 | γ trong phần dư VIP | 1/L cố định mỗi cửa sổ, chung cho mọi solver | **1/L** |
| D5 | Brodie | (a) LARS w_pos; có mặt trong bảng OOS (cùng trọng số cho cả hai tiêu chuẩn dừng), không có trong bảng số vòng/CPU, ghi chú số điểm gãy và CPU LARS riêng; (b) thêm dòng riêng trong T03/T05 có đánh dấu khác đơn vị | **(a)** |
| D6 | Trọng số giao dịch | (a) P_C(x_raw) cho mọi solver, lưu raw/projected/độ hiệu chỉnh; (b) raw | **(a)**; lời giải `successive` chưa tối ưu vẫn được dùng, có cờ chất lượng |
| D7 | Đo CPU | (a) chạy timing riêng, ≤4 worker ghim P-core (CPU 0,2,4,6), 1 luồng BLAS, 3 lần lấy trung vị `process_time`; (b) 10 worker không ghim (nhanh, thời gian kém tin cậy) | **(a)**; ước tính ~20–25 phút cho 720 lượt |
| D8 | Tái sử dụng run cũ | (a) chạy lại 720 lượt trong `new/`, run cũ chỉ dùng kiểm tra hồi quy (số vòng phải trùng); (b) sao chép số vòng/trọng số GĐ6–7, chỉ đo lại CPU | **(a)**: tốn ít, cô lập sạch, timing đồng nhất |
| D9 | Utility, phí | (a) theo bằng chứng Bảng 3.9: U_p=m_p−σ_p² từ 60 tháng của giai đoạn; toàn kỳ = trung bình 6 giai đoạn; m_net=m−f·ΣTO/số năm; tính phí mua ban đầu ½‖x₁‖₁ cho mọi phương pháp kể cả Naive; T07 lấy TB/độ lệch chuẩn 29 lần thay đổi; (b) theo đề xuất kế hoạch: U từng năm rồi lấy trung bình, không tính mua ban đầu | **(a)**: tái tạo đúng số gross và Naive net của Sơn |
| D10 | Độ nhạy c, p | Đủ 30 cửa sổ; FF48 và FF100 (5 cấu hình mới × 30 × 2 = 300 lượt) hoặc chỉ FF48 | **Cả hai bộ, 30 cửa sổ**, tái sử dụng c=0 và cơ sở từ GĐ2 mới |
| D11 | T15–T17 FF100 kinh tế | Giữ hoặc bỏ | **Giữ** |
| D12 | Nguồn JK–Memmel | Bổ sung PDF Jobson–Korkie (1981), Memmel (2003) vào `reference/`, hoặc chấp nhận công thức GĐ8C đã dùng, ghi rõ chưa đối chiếu nguồn gốc | **Bổ sung PDF** nếu có |

Pilot sau khi duyệt: W01 FF48 và FF100, hai tiêu chuẩn dừng, sáu solver + Brodie + Naive; kiểm tra c=0 trùng IRFBSM theo từng iterate, feasibility/KKT so với tham chiếu, OOS 12 tháng, test không rò rỉ (đổi dữ liệu test không đổi trọng số), số vòng khớp GĐ6–7 (nếu D1=(a)).

## 6. Lệnh đã chạy

```bash
.venv/bin/python -B new/src/build_input_manifest.py   # ghi new/data/input_manifest.json
```

Các chẩn đoán nhỏ (Naive hai quy ước, resolvent, tỷ trọng ô điền 0) chạy bằng script tạm ngoài repo, chỉ đọc. Chưa có unit test mới; chưa chạy test suite.

## 7. Pilot W01 (sau khi duyệt D1–D12)

Run `new/results/pilot/pilot_W01_20261212/`; code `new/src/{rolling,portfolio,metrics,pilot}.py`; test `new/tests/test_new_gd1.py`. Đo tuần tự, ghim CPU 0 (P-core), 1 luồng BLAS, trung vị 3 lần `process_time`.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -B -m new.src.pilot --run-id <mới>
.venv/bin/python -B -m unittest discover -s new/tests -t . -v
```

**Test:** 10 pass, 0 fail/skip. Lần chạy đầu bắt được lỗi thật: chuỗi lợi suất hằng cho σ≈1e−18 nên Sharpe bị thổi lên khoảng 1.9e16. Đã sửa để σ=0 và Sharpe không xác định. Không chạy lại bộ test cũ vì code cũ không đổi.

**Dữ liệu W01:** FF48 N=48, rank 48. FF100 loại ME10 BM8, ME10 BM9, BIG HiBM (36 ô sentinel trong train), N=97, rank 60 < N. Không có sentinel test. Nghiệm tham chiếu CLARABEL có sai số KKT 1.3e−12 (FF48) và 6.6e−12 (FF100); SLSQP lệch ≤6.5e−10.

| Bộ | Tiêu chuẩn | FBM | MFBSM-Tseng | MFBSM-Tseng-LS | RFBSM | IRFBSM | IRMFBFM nới lỏng |
|---|---|---:|---:|---:|---:|---:|---:|
| FF48 | successive: vòng / CPU(s) | 913 / 0.131 | 1581 / 0.258 | 1180 / 0.589 | 2762 / 0.468 | 2555 / 0.440 | 2393 / 0.418 |
| FF48 | vip: vòng / CPU(s) | 786 / 0.243 | 1745 / 0.556 | 1767 / 1.254 | 3365 / 1.245 | 3019 / 1.024 | 2760 / 0.989 |
| FF100 | successive: vòng / CPU(s) | 2223 / 0.367 | 3711 / 0.636 | 2846 / 1.601 | 6045 / 1.111 | 5756 / 1.076 | 5483 / 1.014 |
| FF100 | vip: vòng / CPU(s) | 1849 / 0.641 | 4272 / 1.499 | 4967 / 3.650 | 7586 / 2.695 | 7044 / 2.564 | 6555 / 2.369 |

**Kiểm tra:**
- *Dừng và tính tối ưu.* Có 24/24 lượt đạt stop_met, không lượt nào chạm max_iter hay lỗi, và ba lần đo cho nghiệm trùng tuyệt đối. Với `vip`, 12/12 lượt đạt kiểm chứng tối ưu (r_VIP<1e−5). Với `successive`, chỉ FBM đạt (r_VIP≈5e−6); năm solver còn lại có r_VIP từ 1.5e−5 đến 1.2e−4, được giữ lại kèm cờ chất lượng.
- *c=0.* Trên cả hai bộ và hai tiêu chuẩn, IRMFBFM nới lỏng với c=0 trùng IRFBSM tuyệt đối ở mọi iterate (2556–7045 điểm) và mọi gamma.
- *Hồi quy FF48.* Số vòng của 12/12 lượt trùng run GĐ6 cũ. FF100 không so được vì D1 đổi universe.
- *Không rò rỉ.* Thay toàn bộ 12 tháng test bằng số ngẫu nhiên và đánh dấu sentinel test: universe và trọng số (IRMFBFM nới lỏng ở hai tiêu chuẩn, Brodie) không đổi.
- *Trọng số dùng.* P_C(x_raw) có |Σx−1|≤4.4e−16 và min=0. Độ hiệu chỉnh lớn nhất là 1.1e−5 (Tseng-LS, successive).
- *Brodie.* LARS cần 18 (FF48) và 17 (FF100) điểm gãy, CPU 0.005–0.007 s. KKT ≤3.3e−13, khoảng cách tới tham chiếu ≤4.8e−10, trọng số không âm, 6 và 7 tài sản active như tham chiếu.
- *Lịch sử VIP.* `history.csv.gz` có đủ 6 solver × 2 bộ và kết thúc đúng tại vòng dừng.

**OOS W01** (12 tháng buy-and-hold, chỉ để kiểm tra vận hành, không dùng kết luận):

| Bộ | Phương pháp | m | σ | m/σ |
|---|---|---:|---:|---:|
| FF48 | IRMFBFM nới lỏng (vip) | 13.95% | 7.39% | 1.889 |
| FF48 | Brodie’s Alg. | 13.94% | 7.38% | 1.890 |
| FF48 | Naive | 5.90% | 10.65% | 0.554 |
| FF100 | IRMFBFM nới lỏng (vip) | 10.39% | 7.44% | 1.397 |
| FF100 | Brodie’s Alg. | 10.51% | 7.41% | 1.419 |
| FF100 | Naive | 18.17% | 11.06% | 1.643 |

**Nhận xét cần lưu ý trước GĐ2:**
1. Ngưỡng 1e−5 trên phần dư VIP vẫn để trọng số lệch nghiệm tham chiếu 3.6e−3 (FF48) đến 1.1e−2 (FF100), dù objective gap chỉ ~5e−8. Vì vậy Brodie (gần nghiệm chính xác) và IRMFBFM nới lỏng có thể khác nhau ở m/σ (FF100 W01: 1.419 so với 1.397) chỉ do dung sai. Khi diễn giải kiểm định Sharpe ở GĐ3 cần nêu rõ điểm này.
2. FF100 có rank 60 < N=97, nên không thể kết luận nghiệm duy nhất chỉ từ rank. Các ứng viên tham chiếu trùng nhau tới 2.8e−10. Ưu tiên phần dư/objective/KKT; khoảng cách trọng số là chỉ tiêu phụ.
3. Với cùng `vip`, IRMFBFM nới lỏng giảm 8.6% (FF48) và 6.9% (FF100) số vòng so với IRFBSM. Đây mới là một cửa sổ, chưa phải kết luận.
4. CPU của tiêu chuẩn `vip` gồm chi phí tính phần dư mỗi vòng (thêm một lần B và một phép chiếu). Vì vậy CPU/vòng của `vip` cao hơn `successive`.
5. D12 vẫn chờ PDF Jobson–Korkie (1981) và Memmel (2003) trước GĐ3.

**Đề xuất GĐ2 (chưa thực hiện):** chạy runner 30 cửa sổ × 2 bộ × 6 solver × 2 tiêu chuẩn = 720 lượt, cộng Brodie và Naive. Dùng 4 worker ghim CPU 0, 2, 4, 6, có checkpoint/resume và hash. Đo CPU 3 lần lấy trung vị. Lịch sử VIP lưu cho W30 (lượt riêng, không đo thời gian). Đối chiếu số vòng FF48 với GĐ6. Xuất T01–T05, T10–T13, H01–H04. Ước tính khoảng 25–35 phút.

ĐANG CHỜ DUYỆT GIAI ĐOẠN 1. Tôi chưa triển khai Giai đoạn 2.
