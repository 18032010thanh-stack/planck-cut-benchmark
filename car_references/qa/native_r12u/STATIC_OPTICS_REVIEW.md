# R12U — independent S23 static optics review

## Kết luận và phạm vi

**Đã kiểm tra ảnh native thực tế tại F500, F508, F515, F522 và F530. Chưa chấp nhận camera/pose/world cho production.** F515 và F522 giữ được kích thước và hướng nhìn tổng thể của BMW khá gần nguồn; F500 còn sai lệch cục bộ lớn giữa đầu xe và đuôi xe. Bối cảnh phố và traffic chưa được đăng ký lại với camera này. Cả năm ảnh chỉ là `STATIC_OPTICS_DIAGNOSTIC_NOT_PRODUCTION`.

Đây là đánh giá độc lập của `/root/audit_handoff`, ngày 2026-12-14, trên ảnh đã render bằng GitHub Actions. Không sửa production, không chạy Blender cục bộ và không tạo ảnh bằng AI. Không tăng số vòng whole-video QA. Không chứng nhận motion, smoke, audio, diễn xuất hay final.

Nguồn được xem trực tiếp bằng VideoTool tại đúng `frame / 24`, một frame mỗi lần; cả năm phản hồi đều có một ảnh và `next_cursor = null`. Sau đó xem đủ năm PNG native và năm cặp đối chiếu cùng tỷ lệ. Audio không được yêu cầu. Các cặp ảnh có pixel tham chiếu chỉ nằm trong evidence riêng tư, không thuộc danh sách commit công khai.

## Provenance đã kiểm tra độc lập

| Thuộc tính | Giá trị |
|---|---|
| Source commit U | `d72aa1185fa60848e5827e0f866268893887559b` |
| Actions run / attempt | `49193019428 / 1` |
| Plan ID | `9ecf0830444c0fc21a87fd702966c1becc5280a23b588d7304ac03033b981b63` |
| Request | `v01_r12u_verified_lookout_sky_and_s23_static_recovery` |
| Request SHA-256 | `8ecd7cfa848a9c223e08d81bb1b122135ddb5513272d417fc04be7ef049e11c2` |
| Reference video SHA-256 | `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92` |
| Actual render | Cycles CPU, 720 × 1280, 32 samples; timeline 24 FPS |
| Camera | 42 mm, fixed world position; angular view changes by frame |

Đã tính lại SHA-256, số byte và ZIP CRC của **10 archive** (PNG + receipt cho năm job); giải mã đầy đủ năm PNG RGB; đối chiếu SHA/byte với `frame_records.json` và `job_receipt.json`; kiểm tra frame, plan, commit, run, attempt, request, exit code 0 và `missing_frames = []`. Bản curated và bản nguyên artifact có PNG/receipt giống nhau. SHA của ba module đã đọc (`departure_pose_diagnostic.py`, `departure_metric_camera.py`, `location_city.py`) khớp plan U.

Scene snapshot có receipt và hash; đánh giá này **không** tự mở lại `.blend`. Các trường bảo toàn mesh/UV/material, fixed-world và native contact dưới đây là bằng chứng construction do native receipt ghi, tách biệt khỏi nhận xét hình ảnh.

## Những phần giữ lại và những phần chưa đạt

| Frame | Thời điểm | Camera / pose / contact trong ảnh thực tế | Sai lệch cần giữ mở |
|---|---:|---|---|
| 500 | 20.833333 s | Đuôi xe lớn ở góc phải, bánh sau gần và mái xe nằm gần vùng nguồn; xe không có khoảng hở rõ ràng với đường tại các phần lốp nhìn thấy. | Đầu xe và gương bị đẩy sang trái nhiều hơn nguồn trong khi đuôi khá gần. Không thể chữa bằng dịch toàn xe. Đường, hàng cây, van và nhà còn sai tỷ lệ/đăng ký. |
| 508 | 21.166667 s | Hướng nhìn từ đuôi sang sườn phải và vùng chiếm hình của BMW được giữ tương đối tốt; bóng tiếp xúc có mặt. | Vùng biển số/trunk vẫn khác hình và tỷ lệ; kính sau sáng/xám hơn nguồn, đèn hậu nâu/amber thay vì dải trên sáng và phần dưới đỏ tối. Van và mép đường chưa khớp. |
| 515 | 21.458333 s | Là một holdout tĩnh tốt hơn: silhouette, vị trí và hướng BMW gần nguồn; góc bánh trước có biểu hiện quay rõ. | Chưa đủ để khóa camera. Hatchback đối diện còn lệch trái, phố vẫn sai và bề mặt xe còn sáng/trơn hơn nguồn. Không suy tốc độ/slip từ ảnh này. |
| 522 | 21.750000 s | BMW nhỏ ở phía phải, hướng đuôi và kích thước tổng thể khá gần nguồn; không thấy lỗi nổi xe rõ ở phần lốp có thể đọc. | Hatchback lớn hơn và lệch trái; xe tải đỏ ở mép trái nguồn chưa có trong native. Tỷ lệ cây và façade vẫn khác. |
| 530 | 22.083333 s | BMW ở xa sau xe đối diện, cùng lớp chiều sâu tổng quát với nguồn. Snapshot này vốn được ghi `LOW_CONFIDENCE_INTERPOLATED_LATE_HOLDOUT`. | Hatchback quá lớn và lệch trái, để lộ **nhiều sườn BMW hơn** nguồn; BMW cũng chưa được khóa bằng holdout muộn này. Xe tải đỏ thiếu. |

### P1 — F500 còn sai phối cảnh cục bộ

Đo thủ công trên source đã giảm đều xuống 720 × 1280 và native nguyên 720 × 1280: tâm gương ngoài không bị nhân vật che ở nguồn khoảng `(328, 826)`, native khoảng `(254, 830)`. Chênh lệch tương đương khoảng **−111 px ngang, +6 px dọc ở 1080 × 1920**, độ đọc khoảng ±4 px mỗi ảnh ở độ phân giải 720. Đây là measurement ảnh, không phải landmark đã giải từ geometry.

Bánh sau gần chỉ có sai lệch nhỏ hơn nhiều và trái dấu theo trục ngang. Phần lốp trước bị khói nguồn che một phần nên **không** dùng tâm ước lượng của nó làm pin chính xác. Sai lệch khác nhau theo phần xe bác bỏ cách chữa bằng một phép dịch toàn xe. Camera, rigid pose, hình thể model và cách chọn landmark cần được phân tách trong joint audit; báo cáo này không quyết định đổi lens hay warp geometry.

### P1 — đường và bối cảnh chưa theo camera ứng viên

Mép vỉa hè native xuất hiện như một dải đen rộng, sắc và có góc chiếu khác; nguồn có ranh giới vàng/be hẹp với dải ven đường hồng. Mặt đường native ít biến thiên và hệ bóng cây khác rõ ở vùng không bị khói nguồn che. Dải fascia xanh, kích thước/vị trí các thân và tán cọ, khoảng cách cửa sổ của hai tháp chưa giống nguồn. Tường native sáng ấm, sạch hơn bề mặt xanh xám có vệt chân tường trong nguồn. Cần phân biệt đăng ký thế giới với chi tiết/asset kiến trúc; chỉ dịch một backdrop sẽ không giải quyết cả hai.

Receipt ghi rõ `context_registration_applied = false`, fixed-world được giữ nguyên. `departure_pose_diagnostic.py` chỉ thay camera/xe; `location_city.py` vẫn tạo world cũ. Vì vậy các lỗi này là **phần chưa hoàn thành đã hiện rõ trong actual**, không phải bằng chứng rằng helper tĩnh lén thay world.

Đối với dải đen, source `_road_and_walk()` cho thấy mặt đường và curb/sidewalk có phần tiếp giáp; chưa có bằng chứng để kết luận đó là lỗ mesh. Cần kiểm tra mặt bên, normal và chiếu sáng của curb trước khi vá topology.

### P1 — traffic sai đăng ký và thiếu xe tải

Tại F530, bbox hatchback đọc xấp xỉ trên ảnh 720 là source `x = 220…420`, native `x = 161…393` (±5 px). Native rộng hơn khoảng 16% và lệch trái khoảng 43 px theo tâm. Điều này làm phạm vi che khuất BMW sai: native để lộ nhiều sườn hơn nguồn. F515/F522 cũng cho thấy xe đối diện lệch trái. Van gần F500 lớn hơn nguồn, nhưng đến F530 nhỏ và lệch trái, nên không thể giải bằng một scale asset cố định đơn lẻ.

`location_city.py` nói rõ các `SUV_APPROACH_KEYS` được fit theo camera S23 cũ; diagnostic giữ traffic nguyên vị trí. Cần fit một đường đi có chiều sâu và mặt đường hợp lý cùng world/camera mới, rồi kiểm tra liên tục qua cut. **Không** có chấp nhận motion nào từ năm bbox này.

Nguồn F522/F530 còn có xe tải đỏ tiến vào từ mép trái; native không có. `_traffic()` hiện chỉ tạo van và SUV. Đây là thiếu object môi trường, không thuộc danh sách FX/actor cố ý loại trừ.

### P1/P2 — bề mặt và chi tiết xe còn khác

Ở F500/F508, native có dải phản xạ sáng rộng và gợn dọc cửa/cản, trong khi nguồn giữ nhiều đỏ tối hơn; kính sau của native xám sáng hơn. Đèn hậu native nâu/amber và mất phân chia sáng/tối rõ của nguồn. Các chi tiết overfender/đinh tán và trunk/plate cũng chưa tương đương. Biển số trắng F508 rộng khoảng 25% hơn nguồn khi đọc thủ công, nhưng số này không phải chuẩn kích thước vật lý và không đủ để điều chỉnh camera.

Đây là nhận xét hình ảnh theo nhiều vùng vật thể, không kết luận riêng coat, exposure hay world là nguyên nhân. Không có AOV của S23 trong gói này. Không được dùng patch phản xạ S08/S15 chưa tích hợp để tuyên bố các frame U này đã sửa.

## Ground support và giới hạn của bằng chứng

Native receipt của 20 bánh trong năm frame ghi root scale `[1,1,1]`, ray hit trên `Sale road continuous surface` và chênh cao giữa điểm thấp nhất lốp với mặt đường từ **0.0297 mm đến 2.0467 mm**. Sai số native/pure projection lớn nhất trong năm receipt dưới 0.00053 px. Những kiểm tra này xác nhận helper được dựng như dự kiến; chúng không xác nhận wheel slip, trọng lượng chuyển động, suspension hay liên tục qua cut. Nhìn năm ảnh không thấy lỗi nổi xe rõ ở các bánh nhìn được; vùng tiếp xúc nguồn bị khói che vẫn chưa thể đối chiếu đầy đủ.

Các loại trừ đã được kiểm tra: nhân vật chưa có; `legacy_s23_puff_streams`, `refine_departure_smoke`, `build_departure_tire_deposits` không được dựng; motion blur tắt; không cấp production motion callback. Không trừ điểm những thiếu vắng này và không gọi chúng là đã đạt. Các pose tĩnh từng có nội suy bị loại do gia tốc quá cao; năm ảnh đẹp không khôi phục quyền sử dụng đường đi đó.

## Evidence và bước tiếp theo

JSON đi kèm lưu hash năm PNG/receipt, measurement và các phát hiện. Evidence riêng tư: `evidence/r12u/preview/STATIC_F000500.jpg`, `STATIC_F000508.jpg`, `STATIC_F000515.jpg`, `STATIC_F000522.jpg`, `STATIC_F000530.jpg`; các ảnh source và lưới đo `STATIC_SOURCE_*`, `STATIC_GRID_*` cũng chỉ nằm ở đó. `STATIC_PROVENANCE.json` SHA-256: `327ee2e635a5566364ca3cc7bcbcaa027e9c55f7473131d73d971f7827e56d1c`.

Giữ nguyên những snapshot/ground contracts đã chứng minh về construction để làm baseline. Joint audit tiếp theo cần giải F500 differential residual, world/traffic registration và chuyển tiếp S22→S23; sau đó mới dựng lại đường đi hợp lý cùng wheel/smoke history. Giữ F515/F522 làm holdout tĩnh và F530 làm holdout muộn chưa khóa. Cần clip liên tục 24 FPS, FX đầy đủ và nhân vật ở đúng giai đoạn trước khi chấp nhận cảnh.

**Danh sách public của lần review này chỉ gồm `STATIC_OPTICS_REVIEW.md` và `STATIC_OPTICS_REVIEW.json`. Không có pixel tham chiếu, audio hay production edit.**
