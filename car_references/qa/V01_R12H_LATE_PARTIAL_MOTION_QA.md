# R12H — kiểm định chuyển động từng frame, F512–543 và F560–575

Ngày: **2026-12-14, Asia/Bangkok**.

**Đã xem đủ48/48 frame được giao ở24FPS. Cut F534 khớp nguồn. Departure perspective/path, hình thái khói/nền đường, flash và đặc biệt nhịp lật plate/panel vẫn còn P1.** Không sửa production, không chạy optimizer, không chạy Blender local hoặc dispatch render. Đây không phải một vòng QA toàn video và không phải acceptance của các candidate mới hơn H.

## Bằng chứng và coverage

- Source checkpoint H: `32db8c57e7504fdb5ba210d3fb77ad794262f3d9`, run `49174104829`.
- Plan: `bb9e12eb267b15307c9cb43c04bb0f61f25f29bd92f965989e8f5183097ce245`.
- Reference video SHA256: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`, kiểm lại đúng bytes.
- Native H: **540×960, Cycles24 samples,24FPS**. Comparison:1080×960, nguồn bên trái540×960 và native bên phải540×960. Đây chưa phải1080×1920 final.

| Comparison clip | SHA256 | VideoTool pages / frame |
|---|---|---|
| `R12H_F0512_F0527_NATIVE_24FPS_COMPARISON.mp4` | `ec49be800785a1094b3419df8f3f01e4d7cfb30f8caa767893916c492cc3cf01` | 8pages:2+2+2+2+2+2+2+2=16 |
| `R12H_F0528_F0543_NATIVE_24FPS_COMPARISON.mp4` | `9576677273e71e7d32b938163b7e0468e4deb2d96d21e9e5598aa86275b89405` | 7pages:2+2+2+3+3+3+1=16 |
| `R12H_F0560_F0575_NATIVE_24FPS_COMPARISON.mp4` | `aed41b6d5939f09abe222a86ec85f9b1b9cf66a5a8a4485a590745bb8449c874` | 6pages:3+3+3+3+3+1=16 |

Mỗi clip được xem qua VideoTool toàn cửa sổ[0;2/3)giây, fps24, resolution1080×960; mọi cursor được đi đến hết, không bỏ hoặc lặp frame trong coverage. Các pointer, metadata từng page, timestamp local/global và48PNGhash có trong [JSON đi kèm](V01_R12H_LATE_PARTIAL_MOTION_QA.json).

Đã đối chiếu bytes48PNG,6MP4,3assembly JSON,3job receipt và3frame-record file. Tất cả đúng checkpoint/run, frame-map và hash của assembly. Đây là chứng cứ kỹ thuật cho đúng bản được xem, không thay thế chất lượng.

**Xem frame liên tiếp trên lưới24FPS không được mô tả thành phát video theo đồng hồ thời gian thực.** Clips cố ý im lặng, không kiểm âm thanh.544–559 và576–622 nằm ngoài báo cáo; không kết luận onset559→560 hoặc trạng thái hạ đất cuối dựa trên đoạn thiếu.

## Diễn biến quan sát

| Phạm vi | Timestamp nguồn của frame đầu/cuối | Quan sát |
|---|---|---|
| F512–533,22frame | 21,3333–22,2083s | Xe đỏ tiếp tục drift/rời xa rồi đi ngang sau xe đen đang tiến tới. Cả nguồn và H giữ thứ tự che khuất xe đen phía trước ở cuối đoạn. Khói/vệt lốp nằm lại trên đường. |
| F534–543,10frame | 22,2500–22,6250s | Cả hai cắt sang reaction tại534. Nguồn có owner và màn khói tăng dần từ dưới; H là environment pass với veil mềm trên đường/vỉa hè. Không thấy một pop toàn cảnh hoặc onset đột ngột trong10frame này. |
| F560–568,9frame | 23,3333–23,6667s | Flash/dust che mạnh cảnh rồi bắt đầu loãng. Nguồn có các mảnh đỏ ở mép khung; H có độ sáng/độ che rất khác, nên sự vắng mặt trong beauty không tự chứng minh object chưa được tạo. |
| F569–575,7frame | 23,7083–23,9583s | Tấm biển và panel lớn đi qua vùng phía trên. Nhịp quay/đường đi của H không khớp chuỗi nguồn, rõ nhất ở574/575. Chưa tới giai đoạn xác nhận tiếp đất và ổn định. |

## Những phần cần bảo toàn

Cut533→534 đúng frame, không có frame chuyển cảnh dư hoặc mất. Xe đen đi tới, van trắng rời xa và xe đỏ chạy qua sau xe đen có chuỗi hiện diện liên tục trong H; không thấy một teleport lớn trong phạm vi. Cần giữ các phần này khi sửa P1, nhưng không gọi traffic/path đã khớp hoàn toàn.

Title giữ sắc nét qua flash và ở cùng vùng bố cục; nó có thể che plate/panel trong một số frame. Không lấy vùng bị title che làm pin của vật thể. Các nguồn xe, scale, supports và thư viện nhân vật/asset đang có được bảo toàn trong nhiệm vụ QA này.

## P1 — departure perspective, đường xe và nền đường

Ở512–518, H đọc thành góc hông nhiều hơn nguồn qua quan hệ rear face–kính hậu–side silhouette–bánh. Khi đi xa520–527, xe H đọc nhỏ/thấp hơn; khác biệt kit/thân/kính cũng tồn tại nên không được ép một bbox đỏ hoặc landmark mơ hồ thành lỗi riêng của trajectory. Source head/arm của người lái không được tính vào roof/vehicle envelope.

Receipt xác nhận H dùng lens32mm, camera cao2,3m và có dịchY3,55m ở512 xuống2,85m ở533, đồng thời đổi orientation. Đây là baseline H; không phải candidate fixed-camera42mm của nghiên cứu S23 về sau. Báo cáo này không sửa hoặc chạy lại fit S23 đã frozen.

Khói H phủ đường bằng những dải xám mềm rộng. Nguồn có các cụm residual khác nhau, vệt lốp cong đậm và bóng cây rõ, cùng nền đường/vỉa hè hồng/nâu giàu tương phản. H thiếu phần tương phản mặt đường đó. Không chỉnh mật độ khói để bù nền xám đều. Cũng không suy chỉ từ beauty rằng mọi khoảng xám đều do extinction: cần giữ các phép đo transport/optical-depth và nghiên cứu nền riêng đã có.

Đoạn512–533 là drift/burnout có chủ ý; không bắt mọi bánh no-slip rồi thay đổi hành động. Sửa tire history về sau phải dùng cùng native contact/trajectory và bảo toàn deposit đã để lại. H chưa có helper persistent tire deposits được publish ở checkpoint muộn hơn, nên không dùng H để đánh giá helper ấy thất bại.

Bối cảnh/traffic còn sai khác tĩnh: cấu trúc façade/palm và xe đỏ ở mép trái trong nguồn không được tái hiện tương ứng ở H. Xe đen/van có nhịp tiến/lùi đọc được, nhưng chưa đo đủ để gọi match metric hoặc timing toàn cảnh.

## P1 — reaction context và giới hạn của preimpact haze

Trong534–543, H thiếu đầu đèn đỏ thấy bên trái nguồn; crown/bush, kiến trúc xa và pavement cũng khác. Mặt lát H xám/be đều, các joint lớn rõ; nguồn có mặt hồng/nâu, patch/bóng và nhiều chi tiết nhỏ hơn. H predates `reaction_world_details` mới hơn; nhận xét này không phải review native của candidate đó.

H có màn khói thấp tăng dần, không thấy pop lớn trong10frame đã xem. Nguồn cũng có màn khói che lower body. Tuy nhiên, owner/áo đỏ là surface contrast quan trọng của nguồn mà H chưa có. Không dùng sự thiếu owner để gọi density sai, cũng không dùng render khói thành công để thông qua độ sâu actor. Các phép đo chart/depth riêng và compositing nhân vật vẫn cần giữ OPEN.

S24 receipt dùng camera fixed-position/fixed-rotation và lens đổi49,0197mm tại534→48,2672mm tại543;560→575 là46,8459→45,5918mm. Không đổi camera trong QA này.

## P1 — flash và medium sau va chạm

F560–565 của H là một vùng pale/white rất rộng, trơn, gần oval, trong khi nguồn có ánh sáng ấm hơn, loang theo khói và rìa tối hơn. Khác biệt còn rõ ở vùng trên và hai bên, nơi không có actor, nên không thể giải thích hết bằng việc thiếu nhân vật. Khi nền H dần lộ ra566–575, bề mặt vỉa hè và tường vẫn đọc khác màu/cấu trúc.

Nhận xét hình ảnh này không nói implementation là billboard: actual metadata ghi `V01_S24_POST_IMPACT_ATMOSPHERE_V2_C_IMAGE_REPAIR`, một world volume và scatter light. Cần nghiên cứu spatial light/medium profile, màu và lớp impact được giữ lại, không tự thay world hoặc exposure để che lỗi chưa tách nguyên nhân. Chưa có phép đo phát realtime hoặc audio impact trong nhiệm vụ này.

## P1 — plate flip569–575 và đường panel

| Frame | Nguồn quan sát | Native H quan sát |
|---|---|---|
| 569 | Plate bắt đầu đọc được ở mép trên, mặt tối/cạnh chéo | Chưa đọc rõ trong beauty; receipt đã có `visible=true` |
| 570–571 | Mặt/cạnh plate nghiêng mạnh, thay đổi góc nhanh | Mặt sáng có chữ vẫn rộng và gần ngang hơn |
| 573 | Plate lộ dưới title, mặt sáng ít/không thấy chữ rõ | Plate còn bị title che nhiều; panel lớn chiếm vùng phía trên |
| 574 | Silhouette plate gần dọc, hẹp | Plate vẫn lộ mặt chữ rộng, nghiêng nhẹ |
| 575 | Plate gần edge-on bên cạnh đầu owner | Plate vẫn rộng, đọc được mặt chữ; panel còn ngang ở upper-left/centre |

Mức chắc chắn cao đối với khác biệt orientation574/575. Identity mặt trước/sau cần source full-resolution và tracking tiếp, không suy rằng vùng ít chữ chắc chắn là mặt sau. First-visible entry lệch khoảng một frame còn phụ thuộc fog/boundary visibility; không chỉ đổi `visible` khi receipt569 đã bật object.

Actual H plate giữ cùng geometry hash, có front/back và edge3mm riêng. `plate_motion_evidence` trong receipt chỉ liệt kê590/592/594/596/598/602/606; nó chưa chứng minh sớm569–575. Không lật texture, đổi chữ hoặc cắt ảnh để làm giả một mặt mới. Cần kiểm rigid orientation/face normal/quán tính, giữ phần muộn có bằng chứng.

Panel lớn nguồn đi qua upper-right→upper-left trong571–575 và phần lớn đã ra khỏi vùng đó ở575; H575 vẫn có một panel ngang lớn ở upper-left/centre. Các mảnh đỏ sớm563–566 cần xác nhận identity riêng; không gộp mọi mảnh thành cùng một door. Actual H source không tạo debris trước564, nhưng phải phân biệt thiếu object với object ngoài frame hoặc bị haze che. Không sửa quỹ đạo chỉ bằng một contour, nhất là khi nguồn có khói/title che.

Chưa kết luận floor pass, rebound hoặc settling. Đến575, các phần đang xét vẫn ở pha văng; H có bóng debris chuyển động trên pavement sáng, nhưng source khác texture/độ che. Các đoạn576–622 mới quyết định tiếp đất và trạng thái cuối.

## Trạng thái và công việc tiếp theo

JSON giữ48 camera/vehicle states, hash, relevant FX/debris metadata và findings có mã. Những mảng array khói dài được tham chiếu qua frame-record hash thay vì chép lặp; dữ liệu gốc vẫn ở artifact.

Coverage của phạm vi này hoàn tất; cut534 được bảo toàn. Visual similarity, physically plausible path/rotation, source-matching FX, actor contact và final quality đều OPEN. Không tính thiếu actor, speech caption, hand-held cash hoặc reaction acting thành regression của environment pass.

Tiếp theo theo phân công root: nghiên cứu plate flip và panel exit từ source/reference/helper hiện hành, giữ cabin/S23 frozen và phần debris muộn đã đạt. Mọi candidate tiếp theo phải có phạm vi riêng, canary sớm và temporal holdout; báo cáo này không tự phê duyệt candidate hoặc thêm một vòng QA toàn video.
