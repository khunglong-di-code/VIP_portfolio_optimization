# AGENTS.md — đợt thực nghiệm NEW

- Đặc tả chính thức: `new/KE_HOACH_THUC_NGHIEM_NEW.md` (bản sao từ gốc repo). Tuân thủ thêm `AGENTS.md` ở gốc repository.
- Mọi code, config, test, log, kết quả, bảng, hình, chương mới chỉ ghi dưới `new/`. Được đọc/sao chép module cũ; không sửa hoặc ghi đè code, dữ liệu, kết quả cũ.
- Tên hiển thị thuật toán đề xuất: **IRMFBFM nới lỏng** (code `IRFBSM_relaxed_mu`). Không dùng “Our Alg.”.
- Chỉ FF48, FF100; không bán khống; chỉ hai tiêu chuẩn dừng `successive` và `vip`, tol 1e-5.
- Bốn giai đoạn GĐ1–GĐ4; mỗi giai đoạn cập nhật `new/docs/PROGRESS.md`, báo cáo `new/docs/stage_XX.md`, dừng chờ người dùng duyệt rõ ràng. Không tự đánh dấu APPROVED.
- Không commit/push, cài dependency hoặc tải dữ liệu khi chưa được phép. Tối đa 10 worker, BLAS 1 luồng/worker, checkpoint/resume, run-id + hash config.
