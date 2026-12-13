# DREAM HOUSE V2 — BÀN GIAO CHAT MỚI

Đây là gói tiếp quản dự án đang thực hiện, không phải dự án trắng và không phải video final.
Đọc HANDOFF_PROMPT.txt trước, sau đó FIX_SPEC.md. Yêu cầu mới nhất trong hai file này thay thế những điều trái ngược trong tài liệu lịch sử.

## Mốc đã xác minh
- Repo https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/dream-house-dual-20261212
- HEAD 873c97b4901941c3f4c50ae83be57968be3b90cb
- Render mới nhất tìm thấy khi bàn giao: run 49018237855, SUCCESS, 13/12/2026 02:56 giờ Việt Nam; commit f045eb80d2d654e7618a87eaddd8ed1631f52389
- Request single-v2-foundation-all-scenes-e01-recovery2, stage probe, 34 frame/23 cảnh, 540×960, 24 samples, 24 FPS.
- Builder: V2/foundation/build_v3.py; dependency_profile foundation_v3; chuẩn bị bằng infra/prepare_foundation_v3.py --workers 4.
- Chưa có video 599 frame final trên nền tảng Bézier mới. Ledger tại checkpoint có 0/23 cảnh được chứng nhận final; điều này không có nghĩa chưa có tiến bộ.
- V1 archived; không tái triển khai. V2 cho phép hybrid/custom geometry. GitHub scope hiện khóa foundation_stage_only=true và max 48 probe frames/request; chuyển stage theo bằng chứng và quyền được cấp, không bỏ qua kiểm định.
- Repo README và reference_spec có một số điều kiện cũ (hai phương án, V2 100% asset). Theo production_scope và yêu cầu mới của người dùng, các điều kiện đó không còn áp dụng.

## Gói này chứa gì?
01_REFERENCE/REFERENCE.mp4: video người dùng đã gửi, checksum khớp shared/source_identity.json, 599 picture frame, 24 FPS, 1080×1920, hình 24.958333s; audio/container ~25.007891s.
02_GITHUB_RENDER/: toàn bộ nội dung delivery artifact 16635532210, gồm 34 PNG nguyên bản, frame manifest, delivery receipt và một scene Blender có trong gói delivery. Đây KHÔNG phải tất cả 23 scene .blend. Các packed scene khác nằm trong artifact chunk của cùng run, xem 05_REPOSITORY/RESTORE_ARTIFACTS.json.
03_FRAME_PAIRS/: 34 ảnh ghép riêng từng frame, gốc bên trái và Blender bên phải. Gốc giữ 1080×1920, render gốc 540×960 được phóng 2× để dễ soi. QUICK_REVIEW.jpg là bảng xem nhanh.
04_USER_FEEDBACK/: 5 screenshot người dùng đánh dấu nhận xét.
05_REPOSITORY/: thông tin truy xuất source và artifact, tránh tải lại tài nguyên không cần thiết.
06_REFERENCE_CHECKS/: ảnh gốc ở mốc lân cận để xác định chuyển cảnh và nhận xét F50/F442 chưa có render đúng mốc.
FRAME_PAIR_MANIFEST.json: quy ước và provenance từng cặp, hash ảnh render.
FIX_SPEC.md: yêu cầu sửa đầy đủ, gồm quyết định chấp nhận khác biệt F45, ưu tiên asset free cho nhà phụ, mở rộng audit 23 cảnh.
HANDOFF_PROMPT.txt: prompt bắt đầu chat mới.

## Quan trọng: sửa sai lệch đánh số frame
Các cặp ở gói trước đọc decoded index = F, nên ảnh gốc bị muộn 1 frame so với Blender. Gói này đọc tuần tự, F1 = index0 và t=(F-1)/24, kiểm đủ 599 frame và đối chiếu hash toàn bộ 34 PNG theo manifest. Ví dụ F41 thực sự có biệt thự ở trên không trong cả hai ảnh, F413 vẫn là hội thoại, F588 chưa có burst; không suy luận lỗi từ cặp cũ.
Các nhận xét người dùng có mốc gõ chưa chắc (F50/F60, F442 so với screenshot F423/F428). Đã ghi rõ trong FIX_SPEC, không tự đổi mốc im lặng.

## Tái sản xuất
Dùng GitHub canonical source và dependency profile ở commit chính xác của render. Đọc production_scope, checkpoint, issue ledger, reference spec, renderer và receipt. Check HEAD mới hơn khi vào chat mới, xác minh source và bằng chứng trước khi lấy bản mới làm baseline.
Gói này không sao chép toàn bộ source repo và toàn bộ thư viện asset nặng. Source và dependency được truy xuất từ GitHub; các artifact khác có ID/URL. Nếu connector hoặc storage không truy xuất được, báo blocker chính xác; không dựng lại từ đầu.
Tài nguyên tham chiếu chỉ dùng đối chiếu; giấy phép âm thanh gốc không tự động cho phép đăng lại kiếm tiền.
