# R12H — kiểm định chuyển động F404–F463

**Đã xem đủ 60/60 frame và hoàn tất phạm vi được giao. Hai chuyển cảnh F423/F456 khớp nguồn; chưa phát hiện xe, cửa hoặc bối cảnh tự trượt/pop trong từng cảnh ở độ phân giải kiểm tra. Chất lượng hình ảnh và tương tác nhân vật vẫn OPEN.** Không sửa source sản xuất, không tạo motion candidate và không cộng một vòng QA toàn video.

## Nguồn và coverage

- Checkpoint: `32db8c57e7504fdb5ba210d3fb77ad794262f3d9`; run `49174104829`; plan `bb9e12eb267b15307c9cb43c04bb0f61f25f29bd92f965989e8f5183097ce245`.
- Nguồn V01 SHA256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`, đã đối chiếu bytes file gốc.
- Native clip SHA256: `59be8b26c0d22a424cf66bb58f4e99ee055f4bb96d01a7efc80a1943f1607bcd`.
- Comparison clip SHA256: `a809b2e31582d772809793c74f70d0dc56247a013db03c5a6a4635c0d184df63`.
- Clip receipt SHA256: `69ea6ea8e8bc44b4bd8ea50d20eadbc35a0bca03a26772da0797aa5703377a7d`.

Comparison thực tế là `evidence/r12h/preview/R12H_F0320_F0463_NATIVE_24FPS_COMPARISON.mp4`; frame local 0 là global 320. VideoTool pointer `sediment://file_00000000cb588206bae27aa88f1a863a`. Đã xem window local **[3,5; 6,0)** ở **24 FPS**, resolution 540×480, qua tám trang liên tiếp: **9+9+8+7+7+7+9+4 = 60 frame**. Không bỏ frame và không xem lại phạm vi 320–403 mà root đã kiểm.

F410, F423, F456 được xem lại bằng VideoTool ở comparison 1080×960. Native gốc của H là **540×960, Cycles 24 samples**; đây chưa phải render final 1080×1920. Clip cố ý im lặng; báo cáo không nhận xét âm thanh. Việc xem frame liên tiếp theo lưới 24 FPS không được mô tả thành phép đo phát video theo đồng hồ thời gian thực.

Đã kiểm hash đủ **60 PNG**, hai MP4, clip receipt và bốn job receipt tương ứng. [JSON đi kèm](V01_R12H_F0404_F0463_MOTION_QA.json) chứa từng frame/timestamp/hash/path, metadata tất cả trang VideoTool, camera/vehicle xuất từ native receipts, các giới hạn và findings có mã riêng.

## Diễn biến và chuyển cảnh

| Phạm vi | Thời gian nguồn | Quan sát nguồn và native H | Kết luận trong phạm vi |
|---|---|---|---|
| F404–422, S19 | 16,8333–17,5833 s | Góc trong cabin. Người mua nói/cử động tay và thân; người bán đứng ngoài cửa giữ tiền. Xe, cửa và nền gần như giữ nguyên. H giữ cabin/prop tĩnh. | Không suy diễn thiếu cử động nhân vật thành lỗi chuyển động môi trường. Các chi tiết cabin chưa đạt bên dưới vẫn cần xử lý. |
| F423–455, S20 | 17,6250–18,9583 s | Cắt ra góc ngoài cửa xe, người mua tựa tay/gestures qua cửa sổ mở. Hai bản đều cắt tại F423. Xe/cửa không tự chuyển động. | Bảo toàn frame cắt. Không thấy door-open animation hoặc xe trượt bất thường. S20 appearance và một số landmark vẫn khác. |
| F456–463, S21 | 19,0000–19,2917 s | Cắt vào cabin thấp và cận hơn; cánh tay người mua che phần dưới, tiền/người bán ngoài cửa. Hai bản cùng đổi cảnh tại F456. | Không thấy frame chuyển cảnh dư/mất hoặc smear. Chỉ kiểm tám frame đầu S21; F464–474 nằm ngoài nhiệm vụ này. |

Camera và vehicle transform xuất từ receipt có đúng **một trạng thái trong mỗi phạm vi shot**. Xe ở gốc, yaw/steer/spin bằng 0. Lens S19/S20/S21 lần lượt **24 / 49,3356018 / 28 mm**. Điều đó hỗ trợ nhận xét native không tự drift trong các hold; không chứng minh camera đã khớp nguồn hoặc đủ điều kiện chấp nhận hình ảnh.

## Những vấn đề cần kiểm sâu

### P1 — housing phía trên và kết cấu trần S19/S21

F410 và F456 cho thấy housing của H đọc thành một oval khá phẳng, trơn với support mảnh lộ rõ; nguồn có khối/recess dày, nhiều lớp và silhouette khác. Các mảng roof lining cũng có bề mặt/phản xạ khác. Phần này nằm trên đầu nhân vật nên actor integration không che hết lỗi.

**H đã có** `V01_CABIN_OBSERVED_OVERHEAD_R12_MATTE_MATERIAL` và `V01_CABIN_NATIVE_UPPER_FRAME_TRIM_R12G`; không được giải thích sai rằng H còn thiếu bản G. Cần đối chiếu hình khối, mặt dưới và chỗ gắn cùng native roof ở cả hai góc, rồi đối chiếu với checkpoint mới hơn nếu có. Không đổi riêng hình oval ở một frame để che sai camera.

### P1 — quan hệ camera, mép cửa và vô-lăng

Trong S21, mép trên cửa/sill của H đọc cao hơn nguồn; quan hệ của sill với rim/column cũng khác. Trong S19, phần rim/hub phía dưới đọc nghiêng và hẹp hơn. Đây là quan sát hình ảnh, **chưa phải nghiệm camera** hoặc kết luận về kích thước xe.

Nên kiểm đồng thời các mốc native có định danh: rim, trục/column, sill, pillar và roof ở F410/F456. Bảo toàn kích thước ghế/vô-lăng/cửa và xác minh mặt tiếp xúc/normal trước diễn xuất. Phần đệm ghế, chỗ ngồi và cabin dưới bị nhân vật che rất nhiều trong nguồn; không dùng diện tích ghế trống của H làm lý do thu/phóng hay bóp mesh.

### P1 — bối cảnh nhìn qua cửa và các bề mặt S20

Ở phần cửa S19 không bị nhân vật che, nguồn có chiều sâu phố/kiến trúc/cây; H có mảng xám/xanh phẳng và tường be rộng, ít chi tiết. S21 cũng còn chênh bề mặt tường và phần kiến trúc phía trên. Người bán sẽ che một phần, nhưng không toàn bộ. Cần kiểm các tia thực sự nhìn thấy và geometry hiện có trong `city_distance_refinement`, giữ nguyên logic không gian và các điểm tựa.

S20 F423–455 có sơn/roof H sáng cam đỏ và highlight rộng hơn nguồn; road/pavement H trơn, xám/be đều hơn. Façade và chân cây khác. Tái dùng nghiên cứu paint/lighting đang có; đây là sai lệch tĩnh, không phải pop chuyển động. Vị trí tương đối B-pillar/window split, gương và tay nắm nên được kiểm bằng nhiều landmark cùng lúc. Người bán che rear body trong nguồn nên không ép fit contour bị che.

### P2 — chi tiết cần giữ mở

Knob cần số ở S19 còn đọc như một khối tối thiếu các dấu/đốm phản sáng thấy ở nguồn. Nó không hoàn toàn bị actor che. Kiểm material/normal và geometry hiện có ở độ phân giải final trước khi thêm chi tiết. Không có chứng cứ trong phạm vi này yêu cầu tự tạo một đường chuyển động xe, cửa hoặc vô-lăng mới.

## Phần bị che và tương tác: chưa được PASS, không phải regression môi trường

Không tính việc thiếu người mua/người bán, lộ toàn bộ ghế, thiếu tay chuyển động, phụ đề thoại chưa có hoặc tờ tiền chưa có bàn tay giữ thành lỗi regression của environment pass. Tuy nhiên, không thể vì chúng sẽ bị che mà bỏ qua các điểm tựa vật lý.

Các registry H ghi đủ required anchor IDs, nhưng trạng thái vẫn là **`STRUCTURAL_METADATA_ONLY_NOT_CHARACTER_CONTACT_OR_VISUAL_PASS`**. Chưa được coi locator là mặt tiếp xúc thật. Khi đến giai đoạn nhân vật, phải kiểm pelvis/thigh với đệm ghế, tay với rim, khuỷu với sill, chân người bán với sidewalk và grip với bề mặt bundle. Roof/pillar/wheel phải che khuất đúng thứ tự. Cash pose hiện là held candidate theo shot; chưa chứng minh lực nắm hay continuity của cánh tay.

## Trạng thái bàn giao

- **Coverage:** đủ 60/60 frame trong phạm vi.
- **Cut timing:** khớp quan sát ở F423 và F456.
- **Temporal environment defects:** chưa thấy pop/slide/door animation ngoài ý muốn trong phạm vi và độ phân giải đã xem.
- **Visual similarity, anatomy/contact, final noise/material quality:** còn OPEN; không gán tỷ lệ tương đồng.
- **Production edits / motion candidate / local Blender / whole-video QA rounds added:** đều bằng 0.

Kết luận chỉ áp dụng cho checkpoint H đã nêu; không thay thế kiểm định những bản native mới hơn.
