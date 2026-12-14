# Car references — character method R01

## Phạm vi và thứ tự đã được cập nhật

Yêu cầu mới của người dùng ngày 14/12/2026 thay thứ tự cũ trong `spec/r12/CHARACTER_AB_AND_V02_SPEC.md`:

**Nghiên cứu phương pháp nhân vật → môi trường V01 → nhân vật V01 → V01 final → môi trường V02 → nhân vật V02 → V02 final.**

Nghiên cứu phương pháp được phép dùng các khung hình thật của V01 làm phép thử native. Hai canary F116 và F622 là bằng chứng nghiên cứu; chúng có cờ `pose_diagnostic_only` và không được đưa vào bản dựng môi trường hay video final. Môi trường vẫn phải hoàn thành trước khi mở sản xuất nhân vật V01. Đây là phân tách phạm vi nghiệm thu, không phải một bước xin duyệt lại người dùng.

Ưu tiên: hình thể và tỷ lệ → tư thế/trọng tâm/tiếp xúc → mắt/ánh nhìn/biểu cảm → bàn tay và khớp → đường nét đúng tác giả. Nét đậm nhạt được tinh chỉnh sau khi hình thể và chuyển động đã đúng. Không tự đặt số lượng bản vẽ hoặc phương pháp nội suy cho toàn bộ phim.

**Trạng thái hiện tại:** hai tư thế đã có đường cong native để kiểm chứng; chưa có khung hình nhân vật nào được nghiệm thu. Chưa hoàn tất vòng QA video nào. Kiểm tra Python hoặc đủ số frame không phải đánh giá chất lượng hình ảnh.

## Kết quả quan sát video gốc

Nguồn V01 có SHA-256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`, 623 frame F0–F622, 24 FPS, 1080×1920. `V01_EXPOSURE_R01.json` ghi chính xác những frame đã được xem: 203 frame khác nhau, gồm toàn bộ F234–246 và F475–499. Ảnh lấy từ video chỉ dùng làm bằng chứng riêng tư; không đưa ảnh, mask, texture, SVG tự trace hoặc video gốc vào source sản xuất.

| Đoạn | Quan sát có ảnh nguồn | Hệ quả sản xuất |
| --- | --- | --- |
| S06 F108–124 | Chủ xe giữ tư thế cầm điện thoại, mặt lo lắng; thay đổi nhỏ về khung hình và điện thoại | Giữ hình thân/mặt tương thích, tách chuyển động điện thoại và tiếp xúc ngón tay. Không vẽ lại toàn thân mỗi frame |
| S11 F219–232 | Tư thế quỳ gần như giữ nguyên; khoan ở mép trên vòm bánh/đèn; bánh vẫn lắp | Vẽ đúng tư thế quỳ và chuỗi vai–khuỷu–cổ tay. Chỉ thêm chuyển động cục bộ nếu thấy trong nguồn |
| S12 F234–246 | Thân chuyển từ cúi sâu sang thẳng hơn; tay vẫn bám bánh rời, bánh chưa lắp vào xe | Các trạng thái tư thế khác nhau phải có silhouette tương ứng. Không kéo dài tay hoặc ép một hình thân đứng thành hình cúi |
| S16 F293–332 | Người ngồi quay lưng, tay phải trên màn hình giữ tiếp xúc sườn sau trong khi ánh sáng đổi | Tái sử dụng tư thế giữ, khóa tiếp xúc theo mesh thật. Tên tay giải phẫu phải được xác định riêng |
| S19–21 | Thân, đầu, bàn tay, miệng đổi không cùng nhịp; người mua có nhận diện riêng | Thư viện biểu cảm/miệng và cử chỉ độc lập. Không dùng hình chủ xe đổi màu để thay người mua |
| S22 F475–499 | Nhiều hình nhân vật giữ theo cặp frame, trong khi xe và nền tiếp tục chuyển động từng frame | Exposure của nhân vật và chuyển động 3D tách rời. Không ép toàn phim chạy “on twos”; cũng không nội suy mọi thay hình |
| S24 F534–622 | Mặt giữ vẻ thản nhiên, mắt nặng mí, miệng khép xuyên qua chớp va chạm F560. Tiền vẫn ở tay buông phía trái màn hình | Không tự thêm giật mình, giật đầu hoặc tư thế phản xạ. Giữ biểu cảm và tiền; giải quyết đúng lớp khói/mảnh xe |

S22 đã quan sát từng frame: F475–476 chỉ tay thấp; F477–478 đổi cử chỉ; F479–489 dấu hai ngón; F490–495 quay về đường và hạ tay; F496–499 trả tay về khu vực vô lăng. Thay miệng vẫn độc lập với các trạng thái này. Những đoạn chưa đọc hết từng frame được ghi rõ trong exposure sheet, không tự coi các mốc lấy mẫu là toàn bộ thời điểm đổi hình.

Mắt của chủ xe thường là mảng mí đen cách điệu, không có lòng trắng/con ngươi tách rời. Kiểm định phải xét trục mặt, độ gần/xa, độ nghiêng, vị trí trên đầu và ngữ cảnh nhìn. Không thêm một bộ con ngươi để thỏa một bài kiểm tra gaze không phù hợp với tác giả.

## Phương pháp được chọn để kiểm chứng

### 1. Pose Library theo silhouette, góc nhìn và trạng thái tiếp xúc

Một mục pose gồm hình thân, góc đầu, cổ, tay/chân, mốc giải phẫu hỗ trợ và mốc tiếp xúc. Tái sử dụng khi những yếu tố đó còn tương thích. Thay hình khi chuyển góc mặt, silhouette lớn, hướng gập khớp, bên che khuất hoặc kiểu nắm. Hình thể có thể giữ dưới camera/prop chuyển động liên tục.

Không dùng tỷ lệ chiều dài chi trên ảnh để bắt lỗi chiều dài xương: thu ngắn phối cảnh là hợp lệ. Chiều dài được kiểm trên khung hỗ trợ 3D có đơn vị, còn hình vẽ được kiểm trong ảnh cùng camera. Tọa độ giày chạm sàn không tự trở thành mắt cá, điểm hông hay trọng tâm.

`support_math.solve_two_bone` giải khung tay/chân với hai chiều dài cố định và một hướng gập được chỉ định. Mục tiêu ngoài tầm, hướng gập không xác định và phép co giãn khác nhau giữa X/Y phải báo lỗi. Nó không kéo chi đến prop. Kết quả vẫn chỉ là khung hỗ trợ; không phải silhouette đẹp hoặc đúng tác giả.

### 2. Expression Library gắn vào đúng head view

Mắt, mày, mũi, miệng, tai và tóc dùng cùng hệ tọa độ đầu. Trong cầu nối native mới, nhóm mặt là con thật của nhóm đầu, nên thay transform đầu không làm miệng/mắt trượt khỏi mặt. Mắt nghiêng theo đầu không cần có cùng Y trên màn hình. Mặt nghiêng khác góc phải được vẽ lại, không kéo một mặt chính diện thành mặt nghiêng.

Biểu cảm, miệng và chớp mắt là các trạng thái exposure độc lập với thân. Chưa có phân tích âm vị/âm thanh thì không gọi thay miệng theo hình ảnh là lip-sync đã đạt. Không thêm nhịp chớp mắt hoặc chuyển động thở mặc định.

### 3. 2.5D Morph có phạm vi

Morph chỉ dùng trong cùng góc nhìn, cùng topology và cùng trạng thái tiếp xúc, giữa các đường cong có đối ứng ngữ nghĩa rõ. Đổi kiểu nắm, xoay từ profile sang front, đổi mặt trước/sau của tay hoặc thay silhouette quan trọng phải dùng hình mới. Fill và ink cùng nhận một target. Exposure của hình thay dùng nội suy `CONSTANT`; chuyển động cục bộ liên tục chỉ dùng khi nguồn cho thấy cần.

Số bản vẽ là kết quả của các thay đổi thật trong phim. Không chia đều mỗi giây thành một số pose cố định.

### 4. Khung 3D, mốc native và hình vẽ 2D có vai trò riêng

Vị trí ghế, mặt đường, bậu cửa, vô lăng, vỏ điện thoại, lốp, khoan và thân xe lấy từ scene thật. Mốc có mặt tiếp xúc phải giữ mesh ID, polygon, tọa độ world, normal và frame. Rotation của locator không phải normal bề mặt.

Mọi nhân vật trong cabin phải chịu occlusion của từng phần xe: mái, trụ, kính, bậu, vô lăng và nội thất. Cửa sổ mở không có một lớp kính tự thêm. Ngón xa nằm sau điện thoại/bánh; ngón gần có thể nằm phía trước. Không dùng một mask đặc của cả xe để che toàn bộ người.

S06 là hình 2D nét sắc bên điện thoại 3D, nền có DOF. Canary giữ nguyên DOF/camera đã dựng. Mặt phẳng art nằm ngay sau vỏ điện thoại; vị trí khung giải phẫu được giữ thành dữ liệu suy luận riêng, không đồng nhất với mặt phẳng này. Một ray từ điểm ngón đã vẽ chạm đúng triangle của vỏ điện thoại để đặt lớp ngón gần. Đó chưa phải nghiệm thu chiều dài cánh tay, cổ tay, từng ngón, cả bàn tay hoặc chuyển động nắm.

S24 có hiện tượng dựng hình riêng của nguồn: nền thu nhỏ nhưng nhân vật phóng lớn. Không thể vừa giữ người cứng ở một độ sâu và chiều cao không đổi, vừa dùng cùng camera để tái tạo hai chuyển động đó. Exposure sheet ghi rõ đây là phóng đại 2D có chủ ý, tách khỏi độ sâu suy luận để kiểm khói/mảnh xe. F622 chỉ là canary đúng khung nguồn, không tự nội suy scale cho cả đoạn hoặc thêm bước đi chưa được thấy.

## Những phần kế thừa và giới hạn đã kiểm tra

Giữ nguyên `V2/foundation/art_v3/`. Cầu nối mới dùng lại `Drawing`, parser Bézier, curve fill/ink và cấu trúc nhóm. Màu, path, trạng thái và thời gian của hai video mới nằm trong `car_references/characters/`.

| Phần cũ | Cách dùng trong dự án này |
| --- | --- |
| `drawing.py` | Kế thừa cách tạo native Bézier, material source vẫn được pin/hash. Material mới có namespace riêng, không sửa palette Dream House |
| `Drawing` camera root | Bổ sung hỗ trợ lens shift thật. S06 có shift Y khác 0; dùng `max(abs(view_frame))` như bản cũ sẽ làm sai canvas |
| `motion.make_shape_key` | Không gọi trực tiếp: helper cũ gắn cứng F582/588/589/598/599 của Dream House. Cầu nối mới nhận exposure của video này |
| `poses.head` / remap | Không dùng fit X/Y độc lập để giả góc nhìn mới. Hai canary S06 và S24 là hai bộ đường nét riêng |
| `visible_transmission=False` của art cũ | Cầu nối mới bật transmission visibility; nếu giữ False, nhân vật sẽ biến mất sau kính thật |
| Shadow/reflection flags | Chưa được coi là chuẩn chung. S15 cần kiểm bóng thân người; từng shot quyết định sau native review |

Line weight hiện đã có các mức tách biệt cho silhouette, đầu, bàn tay và chi tiết bên trong. Tối ưu nét nhấn từng vị trí là bước sau; không dùng việc làm dày nét để che lỗi tư thế hoặc mắt lệch.

## Hai canary native và điểm vào driver

`method_canary.apply_method_canary(scene, result, frame)` chỉ nhận F116 hoặc F622 và chỉ chạy trong Blender trên GitHub. Driver gọi sau kiểm tra scene môi trường không chứa nhân vật cũ, trước save/pack/reopen/render.

- **F116:** `owner_s06_worried_phone`, 28 contour ngữ nghĩa, hình thân/mặt/cổ/tay mới theo nguồn F116. Cần xem mắt, trục mặt, tỷ lệ, liên tục cổ tay, độ gần/xa của ngón với điện thoại, DOF và độ nét.
- **F622:** `owner_s24_front_deadpan`, 33 contour ngữ nghĩa, dáng đứng và biểu cảm thản nhiên. Cần xem tỷ lệ đầu–thân, tay buông, lớp tiền, khói/mảnh xe, độ dày đường nét. Chân nằm ngoài hình nên không tuyên bố đạt tiếp đất.

Con số contour là cấu trúc của hai candidate hiện tại, không phải số lượng hình vẽ áp đặt cho phim. Mỗi contour có thể tạo fill và ink riêng.

Trước và sau khi thêm art, canary kiểm tra camera và matrix của mọi object có sẵn không thay đổi. Receipt có source frame, hash artwork, topology, mốc chiếu, độ sâu từng nhóm và các mục chưa đạt. Tất cả quality flags vẫn `False`. Assembler phải từ chối `pose_diagnostic_only`.

### Vấn đề tiền ở S24

Builder môi trường kế thừa chỉ tạo bundle trong S19–21. Nguồn F534 và F622 còn tiền trong tay buông phía trái màn hình. S24 phải giữ prop đó khi tích hợp. Ở artwork F622, điểm kẹp ngón trong canvas 540×960 là `(145, 814)`, tương ứng UV góc trên trái `(0.268518519, 0.847916667)`. Native receipt xuất world point theo mặt phẳng art; đây là điểm thiết kế của bàn tay để dựng/kiểm pose prop, không phải xác nhận một mặt tiền đã chạm tay.

## Nghiệm thu và công việc tiếp theo

1. Xem canary GitHub đúng source frame và cùng tỷ lệ. Ưu tiên lỗi hình thể, mắt, khớp, silhouette; sửa những lỗi nhìn thấy trước khi mở rộng thư viện.
2. Hoàn tất môi trường V01 theo thứ tự được chốt. Hợp đồng tương tác được cập nhật khi canary phát hiện lỗi native, đặc biệt cash S24, kính cabin và bóng S15.
3. Triển khai các drawing/state còn thiếu theo exposure sheet; hoàn thiện chính clip của phim. Mỗi contact đổi vị trí phải có đoạn liên tục để kiểm; không dùng một ảnh đẹp thay bằng chứng chuyển động.
4. QA vòng hình ảnh; QA chuyển động/tiếp xúc/tốc độ thật 24 FPS; QA toàn phim, cut, audio và tính liên tục. Kiểm provenance/save/reopen là điều kiện kỹ thuật riêng, không tính thay ba vòng này.
5. Chỉ sau V01 final mới mở môi trường và nhân vật V02. Dùng lại code/thư viện nào phù hợp; không gán số cảnh, biểu cảm hoặc timing V01 cho V02 khi chưa đọc chính nguồn đó.

Tư thế, mắt và tương tác đạt trước. Những frame lỗi được sửa/render lại đúng phạm vi phụ thuộc; không khởi động lại toàn bộ nguồn, nghiên cứu và các cảnh đã có bằng chứng tốt.
