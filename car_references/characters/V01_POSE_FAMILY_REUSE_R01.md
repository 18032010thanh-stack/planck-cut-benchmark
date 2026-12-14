# V01 — bảng tái sử dụng pose và phạm vi cần vẽ mới R01

## Quyết định áp dụng

Hạ tầng native `Drawing` đã có đủ khả năng tạo các nhân vật V01 bằng đường cong Bézier, fill, ink, nhóm có pivot, exposure và morph có điều kiện. Không cần dựng lại renderer nhân vật hoặc thay `V2/foundation/art_v3/`. Hai candidate F116/F622 hiện kiểm chứng cầu nối đó; **chưa có pose nào được nghiệm thu qua ảnh native**.

Phần tái sử dụng có giá trị nhất là ngôn ngữ đường cong và cấu trúc lớp. Việc một pose cũ có tên “kneel”, “rear” hoặc “profile” chưa chứng minh silhouette, hướng nhìn, tỷ lệ hoặc tiếp xúc của nó đúng cho V01. Các contour mới phải dựa trên trạng thái thật trong nguồn. Giữ thân hoặc đầu khi có bằng chứng cùng hình; tách biểu cảm và bàn tay khi chúng đổi độc lập. Không đặt trước số hình vẽ.

Tài liệu này chỉ chuẩn bị sản xuất nhân vật V01 sau môi trường. Không triển khai V02. Timeline và các frame đã đọc trước đó ở `V01_EXPOSURE_R01.json`; các ảnh nguồn bổ sung được xem trực tiếp cho bảng này là F284, F314, F439 và F510. Nguồn V01 SHA-256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Ảnh nguồn giữ ngoài repository.

## Có thể áp dụng ngay từ Drawing system

| Thành phần | Phần dùng ngay | Điều kiện và phần không được suy diễn |
| --- | --- | --- |
| Native Bézier fill/ink | Parser M/L/C/Z, native curve và vật liệu riêng, mỗi contour có tên ngữ nghĩa | Fill phải khép kín; ink tại đường nối vai/cổ không được tạo một đường cắt thừa. Kiểm hình thực vẫn bắt buộc |
| Canvas và bố trí | 540×960, camera thật, lens shift, uniform scale/rotation/translation trong cầu nối mới | Không fit X/Y riêng để biến góc nhìn. Art-plane depth và khung giải phẫu 3D là hai dữ liệu riêng |
| Nhóm đầu và mặt | Mặt là con thật của đầu; tóc, tai, mắt, miệng theo cùng hệ tọa độ | Một góc nhìn mới có thể cần skull, near/far eye, mũi và tai mới. Không “xoay” chỉ bằng dịch pupil |
| State exposure | Visibility `CONSTANT`; thân, tay, mặt, miệng có bảng thời gian độc lập | Timing Dream House cũ không dùng lại. Chưa đọc đủ frame thì không coi biên state lấy mẫu là biên chính xác |
| Morph | `add_morph_target` mới nhận frame/state cụ thể; fill và ink đổi đồng bộ | Chỉ cùng topology, view và kiểu tiếp xúc. Đổi tay trước/sau, kiểu nắm hoặc silhouette lớn dùng hình thay |
| Neo tiếp xúc | Raycast mesh thật, group depth, điểm tiếp xúc có frame/world/normal; giải hai xương cố định | Một điểm raycast đúng không chứng minh cả bàn tay hoặc chiều dài chi đúng. Cần ảnh native và đoạn chuyển động |
| Che khuất | Art bật visibility trong transmission; dùng kính, trụ, mái, vô lăng và nội thất thật | Không phủ cả xe bằng mask. Tay/đầu không được xuyên mái hoặc thân xe để vừa khung nguồn |
| Contour cũ | `rear_hero`, `hero_profile588`, `hero_turn`, `poses_ab` cung cấp mẫu cách diễn tả cổ–hoodie, mặt nghiêng và chi gập | Chỉ là thư viện xây dựng. Không gọi nguyên pose với vị trí/thời gian/bbox cũ rồi tuyên bố phù hợp V01 |
| Bàn tay cũ | `palm_up`, `relaxed_hand` hữu ích cho cấu trúc lòng bàn tay và ngón gom | Phone, khoan, bánh, tiền, cử chỉ hai ngón đều phải có thiết kế tiếp xúc tương ứng |
| Hỗ trợ giải phẫu | `support_math` giữ chiều dài xương, pole rõ, kiểm tách penetration/slip, thiếu joint là incomplete | Khung ẩn không tự bảo đảm silhouette đẹp, gaze hoặc trọng tâm. Không lấy điểm giày làm mắt cá hoặc hông |

## Họ pose toàn bộ V01

Đây là cách nhóm để quản lý tái sử dụng. Một hàng có thể cần nhiều hình thay, hoặc chỉ một thân giữ với nhiều biểu cảm. Số lượng được quyết định sau khi đọc đầy đủ exposure tương ứng.

| Phạm vi | Họ pose và lớp có thể giữ | Hình/trạng thái phải bổ sung hoặc kiểm chứng | Phụ thuộc native và rủi ro chính |
| --- | --- | --- | --- |
| S01 F0–14 | Chủ xe ngồi profile trái; giữ phần thân trên khi camera/xe chạy | Đầu profile theo nguồn, miệng nói; cánh tay gần/xa quanh vô lăng | `driver_seat`, `steering_wheel`, cửa/kính/trụ. Thân dưới bị che nên không tự thêm silhouette lộ ra |
| S02 F15–35 | Mảnh nhân vật trong cabin nhìn từ sau; cùng liên kết ghế | Chỉ các phần thực sự nhìn thấy, nếu có; không cần toàn thân rear độc lập chỉ để đủ tên pose | Kính sau, ghế, mái phải che đúng. Không coi nhân vật bị che là đã kiểm gaze/giải phẫu |
| S03 F36–69 | Đi vòng mũi xe, đầu gần front/3⁄4; tái sử dụng nhận diện đầu với body states phù hợp | Arm swing, bước lộ ra F63–69, điện thoại xuất hiện; thân bị che trước đó vẫn có chuyển động nhất quán | `front_bumper_owner_path`, `phone_hold`; chân/đầu gối và bám đất ở phần lộ ra. Không nội suy một thân đứng thành bước đi |
| S04 F70–94 | Đứng cầm điện thoại; body/head hold có các đoạn nghiêng | Lean, thu mắt/góc đầu, tay giữ điện thoại; miệng đổi riêng | Điện thoại quay lưng ra camera; chuỗi vai–khuỷu–cổ tay liên tục. Có thể phát triển từ ngôn ngữ candidate S06 nhưng khác tỷ lệ khung và view |
| S05 F95–107 | Crouch chụp ảnh nhìn rear 3⁄4, cắt sát mép trái | Cổ/lưng, cánh tay nâng, đùi/cẳng chân/giày thu ngắn theo nguồn | `photo_crouch`, `phone_hold`, camera điện thoại. Mẫu crouch cũ hữu ích cho construction, không thay hình nguồn |
| S06 F108–124 | Close-up lo lắng; candidate F116 đã có hình đầu, cổ, thân và tay | Xác định chính xác exposure đầu/mặt và thay đổi nhỏ; review hai mắt, mép hàm, cổ tay, ngón và vỏ máy | F116 chỉ canonical diagnostic. Raycast ngón gần đã có bridge; DOF/camera giữ nguyên. Một điểm chạm không đủ nghiệm thu grasp |
| S07 F125–143; lớp ra S08 F144–151 | Bàn tay điện thoại POV có thể giữ body hand; camera/phone đổi vị trí liên tục | Near/far fingers, thumb/shutter state và fade theo nguồn | `phone_hold`, `phone_shutter`; độ dày vỏ, không xuyên máy. Tay biến mất theo transition không phải đổi sang tay lái bằng morph |
| S08 F144–185, driver rõ từ F152 | Chủ xe front ngồi trong cabin; thân trên và đầu có thể giữ | Silhouette ghế ngồi, near/far arms, ánh nhìn ra đường, miệng nếu thấy | Transmission visibility, kính/vô lăng/táp-lô. Màu qua kính và occlusion là bằng chứng ảnh cần xem |
| S09 F188–200 | Không có nhân vật nhìn thấy | Không bổ sung nhân vật | Giữ môi trường trống theo nguồn |
| S10 F202–217 | Chủ xe cúi ngắm xe, heart-eyes; đầu/mắt/miệng tách thân | Hai tay chạm hai thái dương, cùi chỏ và cổ nghiêng đúng; heart-eye face có thiết kế riêng | `admire_stand`, hai temple anchors. Đây là tay chạm đầu, không phải tay tì lên xe |
| S11 F219–232 | Quỳ profile phải cúi, tư thế gần giữ | Cặp chân quỳ/đặt chân, thân/cổ, hai tay dùng khoan; mặt nhìn nơi làm việc | Knee/toe/sole thật; `drill_grip`, `drill_trigger`, `drill_tip`. Bánh vẫn gắn trên xe. Tham khảo `poses_ab` về contour quỳ liên tục nhưng vẽ lại theo nguồn |
| S12 F234–246 | Cúi profile trái với bánh rời; cùng tiếp xúc tay–bánh qua các trạng thái | Ít nhất các thay đổi silhouette quan sát được: cúi đầu → thân thấp/tay gập → thân thẳng hơn/gối còn gập. Số drawing chốt bằng toàn đoạn | Hai wheel grips, mặt bánh, nền. Giữ chiều dài tay; bánh không tự gắn vào xe. Đã xem mọi frame, nhưng chưa có native body |
| S13 F249–261 | Driver đêm profile sang front trong xe xoay | Các head/body view theo yaw thật, tay lái; không kéo mặt profile thành front | Camera/car parent, kính, vô lăng và seat. Tách chuyển động xe liên tục khỏi exposure đổi view |
| S14 F264–276 | Chủ xe phía phải màn hình quay sang hành khách; hai torso cabin | Đầu owner quay tương tác, companion có nhận diện/đầu và biểu cảm riêng | Driver/passenger anchors, kính/trụ/mái. Không sao chép owner đổi màu thành companion |
| S15 F279–290 | Owner tốt nghiệp đang trên không, tay khoanh, chân gập, cười | **Trang phục tối và mũ tốt nghiệp**, không phải hoodie đỏ; silhouette tay khoanh và chân gập; vị trí shadow | `graduation_stand` không phải bằng chứng chân đang tiếp đất. F284 cho thấy khoảng hở và bóng đổ rõ. Shadow flag mặc định cũ phải xử lý theo shot |
| S16 F293–332 | Ngồi rear bên trái, một tay tì sườn sau; nguồn giữ body khi ánh sáng đổi | Thân ngồi, hood/nape, tay gần gập khuỷu, bàn tay xòe tiếp xúc; chân lộ ít | `beach_sit`, `rear_panel_touch`; vị trí mông/nền và bàn tay/quarter mesh phải hợp lý. Dùng rear contour grammar, không scale thân đứng thành ngồi |
| S17 F335–357 | Chưa có tay đến cuối đoạn; tay đưa lên F356–357 | Entry pose/path được đo theo nguồn; nối đúng sang S18 | `phone_hold`; không vẽ tay suốt toàn S17 |
| S18 F358–392 | POV phone + thumb; họ cơ chế tương tự S07 | Thiết kế ngón theo phía máy/angle thực; thumb action, SOLD F383, white transition F388–392 | Thứ tự lớp ngón/màn hình, contact khi bấm. Không mặc định dùng nguyên path/timing S07 |
| S19 F393–422 | Buyer trong xe; owner đứng ngoài sad front và tiền | Buyer: đầu/áo tối không tay, kính, râu cằm, mũ ngược, dây chuyền; cử chỉ và miệng riêng. Owner: mặt buồn và tay tiền | Seat/wheel; `seller_stand`, `seller_cash`. Owner front F622 có ngôn ngữ đầu/hair hữu ích nhưng mặt buồn/view/scale phải riêng |
| S20 F423–455 | Buyer tì khuỷu bậu, head tilt; owner foreground rear 3⁄4 giữ tiền | Cử chỉ chỉ tay từ khoảng F435, forearm bên ngoài xe, head turn và mouth; owner rear gần | `buyer_elbow_sill`, `steering_wheel`, tiền. F439 thấy đầu nghiêng, hai mắt/kính theo trục đầu; không ép mắt cùng Y màn hình |
| S21 F456–474 | Buyer profile cận, cánh tay lớn phía camera; owner front phía ngoài | Buyer profile riêng và foreshortening tay, mouth; owner sad/front held | Bậu cửa/vô lăng; không làm tay to bằng kéo dài xương. Kính mắt và râu bám đúng head view |
| S22 F475–499 | Buyer side seated, cử chỉ riêng với body giữ | Low point F475–476; đổi F477–478; peace F479–489; quay/lower F490–495; về wheel F496–499; miệng độc lập | Xe/nền chạy từng frame trong khi nhân vật có hold; bàn tay hai ngón cần silhouette chính xác. Cần đoạn native liên tục, không chỉ keyframe |
| S23 F500–533 | Owner rear đứng yên; buyer/cabin theo xe chạy | Owner rear head/hood/trousers và tay; chỉ buyer fragments thực sự thấy | `seller_stand`, ghế/vô lăng; smoke depth. F510 có phần buyer cao gần mái: phải phân biệt người nghiêng ra cửa với xuyên mái, không phá occlusion xe để khớp vị trí ảnh |
| S24 F534–622 | Owner front deadpan/body held; candidate F622 có contour | Gắn tiền vào tay buông phía trái màn hình, phóng đại 2D riêng theo editorial, depth smoke/debris; không thêm startled pose | `seller_reaction_stand`, `seller_cash`. Chân ngoài khung, không gọi ground-contact pass. Đầu/biểu cảm giữ qua F560 |

## Những lần đổi hình có tính bắt buộc về cấu trúc

- Front ↔ profile ↔ rear phải có các head view tương ứng; tọa độ mắt/mũi/tai không sinh ra bằng squash một mặt front.
- S03 bước đi, S12 thay độ cúi, S15 chân gập trên không và S16 ngồi rear có silhouette khác nhau. Không dùng một body path xoay các miếng để che việc thiếu hình đúng.
- Nắm điện thoại, nắm khoan, đẩy bánh, tì sườn xe, giữ tiền, chỉ tay và peace là các trạng thái bàn tay khác. Giữ đúng contour chung ở những ngón không đổi là hợp lý; thay đổi topology không phải morph.
- Buyer và companion là actor riêng. Owner có thể tái sử dụng nhận diện skull/hair ở góc phù hợp, nhưng trang phục tốt nghiệp cũng cần bộ contour riêng.

## Review native F116/F622 được chuẩn bị

Review dùng đúng frame và tỷ lệ nguồn. Ảnh có actor được so sánh riêng với frame môi trường cùng build nếu cần xác định lỗi sẵn có. Các thông số hoặc receipt chỉ giải thích kết quả; quyết định hình ảnh phải dựa trên render GitHub thực.

| Vòng xem canary | F116 | F622 | Bằng chứng cần lưu |
| --- | --- | --- | --- |
| Anatomy, tỷ lệ và silhouette | Crown–chin–neck; chiều rộng mặt/hoodie; liên tục vai–sleeve–wrist, ngón không bị kéo | Head/body, vai/cổ, hai tay buông, đầu ngón và vạt áo | Crop source/native cùng tỷ lệ, landmark đo được, lỗi cụ thể và vùng ảnh |
| Mắt, trục đầu và biểu cảm | Mắt gần/xa, hai mí trong cùng mặt, brows lo lắng, nhìn về điện thoại | Heavy lids cân theo trục front, miệng khép/deadpan, không startled | Crop face, các mốc crown/chin/eye; phân biệt thiết kế mí đen với gaze có pupil |
| Tiếp xúc và depth | Điện thoại che mặt/tay đúng, ngón gần nằm đúng mặt sau, sleeve không xuyên case, độ nét khớp | Cash hiện diện, điểm kẹp tại UV (0.268518519, 0.847916667), khói/debris trước/sau hợp lý | Receipt mesh hit và clearance cùng ảnh; không gọi grasp đầy đủ chỉ từ raycast |
| Phong cách | Đường góc tóc/hàm, màu phẳng trong view transform có sẵn, nét ngoài/nét trong | Tỷ lệ contour, đầu ngón, hood, màu source và scene grading | Ghi lỗi shape trước lỗi line weight; không đổi lighting môi trường để che palette sai |

Một canary tĩnh không đủ kiểm chuyển động. Các đoạn S03, S04, S12, S19–22 và chuyển vào/ra điện thoại là trọng tâm vòng QA chuyển động sau khi có actor sequence. Ba vòng kiểm định cuối vẫn là: hình ảnh/frame → chuyển động/tiếp xúc ở 24 FPS → toàn phim/cut/audio/liên tục, có sửa và render lại lỗi giữa các vòng. Chưa hoàn thành vòng nào ở thời điểm ghi bảng này.
