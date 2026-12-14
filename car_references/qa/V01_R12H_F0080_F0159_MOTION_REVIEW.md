# V01 R12H — Kiểm định chuyển động F80–159

**Đã đọc đủ 80 frame liên tục trên lưới 24 FPS. Còn lỗi P1; chưa đạt nền tảng môi trường hoặc chuyển động.** Báo cáo chỉ đánh giá actual H, không dùng thành công render hay các kiểm tra số học làm chứng nhận chất lượng.

## Bằng chứng và giới hạn

- Run **49174104829**, source **32db8c57e7504fdb5ba210d3fb77ad794262f3d9**, plan `bb9e12eb267b15307c9cb43c04bb0f61f25f29bd92f965989e8f5183097ce245`.
- Comparison riêng: `evidence/r12h/preview/R12H_F0080_F0207_NATIVE_24FPS_COMPARISON.mp4`; chỉ đọc đoạn **0–3,333333 giây**, tương ứng **F80–159**. Nguồn bên trái, native bên phải, mỗi bên 540×960. Không đọc lặp F160–207.
- 13 trang VideoTool ở 24 FPS đã hiển thị lần lượt đủ 80 frame; xem thêm full pixel comparison F95/141/142/143/144 và PNG nguyên bản của cả 19 frame S07 F125–143.
- Kiểm lại 10 archive frames/receipts: SHA khớp bản tải đã đối chiếu GitHub, CRC đều hợp lệ. 80 PNG đều đúng SHA trong frame record và bảng ghép clip; kích thước 540×960, 24 FPS, Cycles CPU 24 samples, đúng source H. Có 80 SHA PNG khác nhau. **Không suy ra motion pass từ số hash khác nhau.** JSON chứa hash từng frame, camera, auxiliary và lớp transition.
- Reference SHA `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Chỉ lưu phép đo, không công khai frame nguồn. Comparison là clip im lặng; không nhận đã kiểm âm thanh. Việc đọc dense frame không được mô tả thành chứng nhận phát âm thanh/hình thời gian thực.

## 1. P1 — Chữ “Photo” bị mất do mặt chữ và nền đồng phẳng

Trong H, nhãn Photo giữ cùng nội dung và tọa độ nhưng nét chữ lúc rõ, lúc vỡ hoặc gần biến mất. Mất nặng tại **125, 129, 133, 135, 136, 138, 139, 143**. Nguồn giữ nhãn đọc được F125–141; sau đó nó mờ cùng transition. Thiếu nhân vật không giải thích được lỗi chữ ở native.

Đo trực tiếp RGB8 PNG, vùng `[228,808,266,826)` trên ảnh 540×960, đếm pixel có `min(R,G,B)>200`:

| Frame | 125 | 126 | 127 | 128 | 129 | 130 | 131 | 132 | 133 | 134 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pixel chữ trắng | 21 | 147 | 204 | 195 | 1 | 229 | 217 | 175 | 27 | 200 |

| Frame | 135 | 136 | 137 | 138 | 139 | 140 | 141 | 142 | 143 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Pixel chữ trắng | 6 | 0 | 224 | 27 | 15 | 227 | 228 | 190 | 26 |

Đây là chỉ báo độ phủ nét chữ trên chính native, không phải điểm giống nguồn/OCR. Bảng crop `evidence/r12h/preview/S07_UI_DEPTH_NATIVE_CROPS.png` phóng nearest-neighbor các pixel thực để nhìn rõ mất nét.

**Nguyên nhân cụ thể:** `video01/phone.py`, hàm con `build_phone.text()`, đặt chữ ở `distance-.006`, tức z camera −0,544 m; hình `photo selected` cũng ở `distance-.006`. Chữ có `extrude=0`. Hai mặt đồng phẳng nên có thể tranh chấp giao tia; camera thay đổi giữa các frame làm sai số số thực hiện ra thành mất nét. Đây không phải texture bị mất khi reopen: phone UI là curve/native geometry.

Root đã cho phép ứng viên tách **riêng mặt chữ Photo trong S07** ra trước 0,1 mm, sau khi đã tạo xong chữ. Không sửa shape, font, scale, XY, camera, nền nút hoặc thứ tự nội dung. Chi tiết pure proof ở `V01_R12_S07_PHOTO_UI_DEPTH_FIX.json`. Chưa có ảnh native mới; canary ưu tiên **125/129**, frame láng giềng **126 hoặc 130** nếu cần chứng minh nét ổn định qua thời gian.

## 2. P1 — Điện thoại S07 thiếu chuyển động của cả thiết bị

Nguồn cho thấy thân máy và các điều khiển tiến gần/trôi xuống, còn H giữ case/UI cố định trên màn hình. Đo landmark điều khiển trên nguồn full 1080×1920:

| Đại lượng | F125 | F141 | Thay đổi |
|---|---:|---:|---:|
| Tâm Y nút Photo xanh | 1599 | 1696 | +97 px |
| Rộng vùng xanh | 155 | 164 | +9 px |
| Tâm notch X | 566,5 | 546 | −20,5 px |
| Tâm notch Y | 437 | 441 | +4 px |

Các mốc được tách bằng màu/độ tối trong ROI cố định, sai số cạnh do nén/AA khoảng 1–2 px; đây là chứng cứ chuyển động, **chưa phải fit đủ góc case**. Sự khác biệt giữa trôi notch và trôi điều khiển dưới hỗ trợ thay đổi pose/phóng đại của cả máy, không phải sửa riêng chữ.

`phone.build_phone()` luôn dùng distance 0,55 m, growth 1, shift_y 0 trong S07; `progress` không tham gia pose. Mọi bộ phận parent camera. Camera S07 có dao động nhẹ và capture camera copy cùng matrix/lens52, nhưng không tạo chuyển động máy tương đối với mắt nhìn. `physical_phone` 20 cm dùng S03–S06; sửa rigid phone M/P dùng S17/S18. **S07 chưa được các sửa sau H xử lý.**

Ưu tiên kế tiếp đã được root giao: đo các cạnh thật F125/129/135/141 và phần outgoing144–149, fit một rigid whole-device transform với UI đi cùng thiết bị. Không kéo từng mảnh, không dời thế giới/camera để giả chuyển động máy, không suy diễn bàn tay khi chưa dựng actor.

## 3. P1 — Chuyển cảnh còn sai ở bố cục và cách suy giảm

Dense F141–144 cho thấy nguồn đã có lớp đường/màn mờ yếu xuyên vùng dưới máy/bàn tay tại **142–143**, trong khi H chưa composite trước144. F145–148 native còn một thân máy đứng yên rất rõ và hai hình xe/grille lệch nhau mạnh. Nguồn giảm dấu điện thoại không đều theo vị trí, còn xe chuyển đến bố cục gần nhau hơn. F151 gần sạch, F152 không còn phone rõ ở cả hai.

Receipt H xác nhận đúng cùng frame tuyệt đối cho cả S07/S08, trọng số vào S08 lần lượt **.10/.24/.43/.64/.80/.90/.96/.99 tại144–151**, và title chỉ xuất một lần. Không có chứng cứ job ghép nhầm timestamp. Vấn đề nằm ở mô hình transition scalar cùng hình điện thoại/capture còn sai. Không phục hồi được compositor gốc hay alpha gốc từ kiểm định này.

Bản `V01_S08_SOURCE_TRANSITION_MOTION_AUDIT.json` cũ ghi143 chưa thấy lớp vào rõ; bằng chứng mới chi tiết hơn về phần mờ yếu142–143 cần được giữ như residual. **Chưa thay timing/global alpha:** sửa pose máy trước, sau đó đối chiếu lại141–152 và các native component riêng. Không tăng motion blur để che ghost hoặc nhân rộng patch opacity.

## 4. Những phần cần giữ và phần còn mở

| Đoạn | Quan sát actual | Kết luận có giới hạn |
|---|---|---|
| S04 F80–94 | Mặt lưng điện thoại tồn tại, không thấy flip/pop; camera và parallax xe/biển tiến liên tục. | Giữ hình học/metric đã dựng. Chưa kiểm bàn tay/contact. |
| S05 F95–107 | Cut đúng tại95; điện thoại nhỏ mặt trước vẫn nằm bên trái, xác nhận rõ ở native F95 full pixel. | Không báo “mất điện thoại” do thumbnail nhỏ. |
| S06 F108–124 | Case đồng, ba lens/logo và bố cục cận tồn tại liên tục; biến đổi nhỏ, không nhảy mặt. | Chưa chứng nhận grip, giải phẫu hoặc DOF1080. |
| S07 F125–143 | Cut đúng125; màn hình ảnh native có nội dung liên tục, không đảo UV/đen trống. | UI Photo, pose máy và kiểu chữ/viền còn khác nguồn. |
| S08 F152–159 | Xe/camera/đường tiến liên tục; không thấy freeze/pop trong 8 frame sạch này. | Không chứng nhận cả cảnh hoặc toàn video; không suy ra no-slip chỉ từ ảnh. |

Native pavement trong S04–S07 sáng/xám và thiếu vân mảng/đường nối so với nguồn ấm. Lookout còn thưa cây, chi tiết biển và hàng rào. Hood/side highlight và front modified còn khác, native screen capture thừa hưởng các lỗi môi trường đó. Auxiliary thực là **360×640 float32 Linear Rec.709 EXR, cùng frame, packed hash khớp**, đi qua một view transform; không có cơ sở sửa bằng tăng opacity hoặc bù màu toàn UI.

S08 H còn mây kết khối sáng, đường ít ấm, hood/bumper trắng và fog lamp trắng hơn nguồn. Receipt có native Cycles shutter **0,35 frame / 0,0145833 giây**, lấy pose từ cùng hàm car/camera/wheels. Không tăng shutter để che sai lighting.

H có trước I–P. K/O/P có guard/topology/normal và ứng viên sửa front; L chỉ mall S09/S10. P sửa hướng Nishita so với SUN lệch157° trong S08 nhưng bảo toàn camera-sky DAG, nên không nhận nó đã sửa morphology mây. Các beauty/component guard mới vẫn cần actual. Không yêu cầu làm lại công việc đã có bằng chứng ở phạm vi khác.

## Phạm vi chấp nhận và công việc tiếp

Đây là một kiểm định motion một phần, **không cộng thành một vòng QA toàn video**, không đạt môi trường, không đạt video final. Chưa có nhân vật là trạng thái đã chủ ý, không ghi lỗi actor vào nền tảng. Khi tích hợp A/A+B sau này phải kiểm bàn tay ôm case, ngón che shutter đúng, điểm tựa và thứ tự che khuất thật; không suy diễn đã đạt từ anchor registry.

Thứ tự xử lý hẹp: xác minh native Photo depth125/129 → rigid pose S07 độc lập → reassess composite141–152 → đối chiếu appearance sau các candidate đang chờ. Không render local, không tạo ảnh AI, không dùng frame nguồn làm vật liệu hoặc kết quả render. File JSON giữ đầy đủ timestamp, SHA, receipt, phép đo và giới hạn để root tích hợp.
