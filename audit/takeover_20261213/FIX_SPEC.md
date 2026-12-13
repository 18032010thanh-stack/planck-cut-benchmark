# FIX SPEC — YÊU CẦU MỚI NHẤT CỦA NGƯỜI DÙNG

## A. Phạm vi bắt buộc và thứ tự ưu tiên

Chỉ V2, V1 lưu trữ. Người dùng đánh giá ảnh V2 Bézier đã tốt hơn hôm trước, nhưng chưa đạt final. Giữ tiến bộ hiện có; không tái triển khai V1 hay bỏ toàn bộ nền tảng mới. Không sử dụng AI tạo ảnh (ý tưởng đã thảo luận nhưng chưa duyệt). Tài liệu cũ ghi 2 video hoặc 100% Free Asset bị thay thế bởi yêu cầu này.

Ưu tiên P0: tạo hình nhân vật, hướng mặt/mắt/miệng, tay và pose, tiếp xúc sàn/đạo cụ, vị trí và timing hành động, lỗi che khuất. P1: cây/đường và môi trường, nhà kho, vật liệu đổ nát, bố cục nội thất, ánh sáng cao cấp. Không sửa máy móc nếu đã đạt; một lỗi chung cần sửa ở hệ thống và kiểm tra tất cả cảnh bị ảnh hưởng.

## B. Các yêu cầu người dùng đã chỉ rõ

| Mốc người dùng nhắc | Yêu cầu bắt buộc |
|---|---|
| F36 | Giữ phần nhà nhỏ đã khá tốt. Bổ sung cây và kiến trúc hậu cảnh phù hợp, đường/vỉa hè bớt phẳng và trống. Tăng chiều sâu chứ không nhồi chi tiết. |
| F45 | Bỏ phần bậc/nền/cầu thang trắng xấu được thêm nhằm ép giống mẫu. Dùng asset căn biệt thự gốc sạch đẹp. Người dùng chấp nhận sai khác ở phần này; không cố tái tạo cầu thang bằng hình học xấu. |
| F50 | Người dùng nhận xét miệng lệch một bên. Mốc này không thuộc 34 render hiện có, F50 nằm S03 còn F60 là cận thoại; xem ảnh gốc và kiểm tra F50/F60 cùng chuỗi, xác định đúng mốc trước khi sửa. |
| F80 | Đầu bị ngắn/nén; sửa hình học 2D, tỷ lệ đầu/cổ và góc nhìn từ sau, giữ nhất quán. |
| F220 | Phế thải phải có tông đồng/kim loại ấm, cũ và bẩn hơn; không phủ đồng tất cả vật liệu. Bản preview được tạm chấp nhận về điểm này nhưng final phải sửa. Đối chiếu đúng vùng, gỉ, bề mặt và màu mẫu. |
| F255 (người dùng có ghi 025/0255) | Lỗi nặng: tạo hình không còn tự nhiên, tay trái trông đứt lìa, mắt nhìn camera sai. Vẽ lại pose quỳ/hai tay chạm đầu, đúng hướng mặt và mắt chéo về bên phải theo mẫu; vai, khuỷu, cổ tay, bàn tay và chân phải liền mạch, có tiếp xúc. |
| F281 | Lỗi nhân vật tương tự F255 nhưng nhẹ hơn; sửa tư thế và tương tác chổi, không tạo lại toàn cảnh nếu không cần. |
| F288 | Nhân vật rất nhỏ; người dùng tạm thấy ổn. Giữ chất lượng hiện có nếu chuỗi chuyển động và timing đúng. Không đầu tư chi tiết vô hình. |
| F305 | Lỗi nặng cả bối cảnh lẫn nhân vật, vị trí/staging sai. Cặp đã đồng bộ cho thấy nhân vật tại mép trái đẩy xe hỏng, không phải nhân vật tùy ý đứng trước căn phòng. Kiểm chuỗi F294–329, đúng trạng thái xe, tay, tiếp xúc và camera; đừng dùng một frame lệch để suy ra vị trí. |
| F318 | Vị trí tương đối đúng nhưng môi trường quá trống, thiếu vật thể nhân vật đang xử lý; bổ sung đúng động cơ/máy móc và đạo cụ quan sát được; phải đọc rõ hành động, không tự thêm vật vô liên quan. |
| F395 | Chân bị cắt bất thường dù nguồn còn thấy chân. Phân biệt crop hợp lệ với cắt bởi sàn/mask/mesh/plane; kiểm tra nguyên nhân. Đỏ phải nhìn chéo sang xanh, không nhìn camera. Xanh hướng đúng hơn nhưng mặt phẳng, thiếu chiều sâu hình họa. Vẽ đúng góc front/3/4/profile; tạo bàn tay giản lược tự nhiên, không kẻ từng ngón cứng khiến biến dạng. |
| F423/F428 (người dùng ghi F442) | Ảnh khoanh đỏ là cảnh góc cao S15, không phải tự mặc định F442. Nguồn có cây, đường có ánh sáng/bóng và nhiều lớp hậu cảnh; V2 trống, nhà hộp lạc lõng. Dùng asset free cho nhà phụ vì không có yêu cầu đặc biệt về kiến trúc nội thất/kích thước; không tự build nhà phụ. Sửa bố cục, cây, ánh sáng và góc máy để giống cảm giác nguồn. |
| F440 | Đỏ cầm remote đen có nút đỏ, bấm điều khiển từ xa cạnh cửa cuốn tự động; không thò tay mở cửa phụ. Sửa tay, prop, khoảng cách tới cánh cửa, eyeline và hành động tiếp nối S17. |
| F461 | Nhân vật nhỏ quá, không chạm đất; sửa tỷ lệ và mặt sàn, vị trí trên màn hình. Đồng thời kiểm cửa cuốn đã mở đúng mức để nhìn thấy xe theo nguồn. |
| F489–589 / nội thất | Đã tương đối ổn về bố cục ở vài shot, nhưng còn tối và chưa sang. Nâng ánh sáng, phối cảnh, vật liệu và cách thể hiện hai xe, gym, giường, máy tính. Phần thưởng phải đủ hấp dẫn sau công sức dọn cả nhà; không biến thành một căn phòng tối trống. |

## C. Mở rộng kiểm định cả 23 cảnh
Bảng này là phạm vi kiểm tra bổ sung, không khẳng định mọi lỗi còn tồn tại ở source mới hơn. So sánh cặp ảnh đúng commit, kiểm clip liên tục khi hành động phức tạp.

| Cảnh / frame | Kiểm tra và xử lý |
|---|---|
| S01 1–11 | Nhà nhỏ xuất hiện, hậu cảnh cây, đường, tỉ lệ mái/hiên, actor lưng và độ sâu. |
| S02 12–35 | F24 tay khoanh ngang ngực, tay bám tự nhiên, mắt nhắm và cười đúng mốc; hoodie, vai, nét viền, lip-sync; không làm tay dạng thanh cứng. |
| S03 36–53 | F36/F41/F45: biệt thự rơi từ trên xuống, camera lùi, không phải chỉ lia ngang. F41 cả nguồn lẫn render đều có nhà ở trên không; kiểm timing/scale/landing, không đánh lỗi chỉ vì nổi giữa trời. Bỏ phần bậc trắng xấu theo yêu cầu; nền cây/đường. |
| S04 54–68 | F60 hướng mắt, miệng, bàn tay ngửa, cử chỉ từ chối, hướng cổ tay, elbow. |
| S05 69–85 | Whip-pan đúng nhịp; F80 đầu lưng bị nén, pose khoanh tay và nhà hiện đại đúng khung. |
| S06 86–117 | F100 pose nhún vai hai tay, cánh tay và khẩu hình, hướng mặt; không vẽ ngón thành que cứng. |
| S07 118–154 | F135 mặt tiền kho, dây điện, đường/vỉa hè, cây, màu trời và kết cấu cửa, chuyển cảnh đúng. |
| S08 155–185 | F175 mắt/mồm, vai, tay buông, nền cây có chiều sâu và cột/tín hiệu. Kiểm dissolve theo effect spec. |
| S09 186–199 | F194 grimace, hình tay, cửa cuốn và chiều sâu ngoài đường. |
| S10 200–248 | F220 vật liệu tông ấm/đồng cũ, mật độ vụn, mái hỏng irregular, dây leo, xe/máy, ánh sáng xuyên mái; không làm mọi mảnh vụn giống nhau. |
| S11 249–262 | F255 pose quỳ và tay/mắt là P0. Không để chân lơ lửng, khớp gãy. |
| S12 263–335 | F281/288/305/318: đúng quy trình quét, nhảy, dọn, đẩy xe, xử lý máy. Kiểm thời điểm đổ nát biến mất, vật thể thực sự có mặt, đúng vị trí. Kiểm sàn bẩn trước cải tạo; tránh trắng cháy và phòng trống quá sớm. |
| S13 336–366 | F340/350/358: từng trạng thái tháo mái, ngồi/treo dầm, đóng mái, sửa tường/sàn/đèn; kiểm che khuất, tiếp xúc, timing và transition. Không biến cả quá trình thành đổi phòng xám tức thời. |
| S14 367–413 | F395/413: hội thoại, góc mặt 3/4, gaze đỏ→xanh, gesture, không mất chân; F413 cắt cảnh ở mốc kế tiếp, kiểm chính xác. |
| S15 414–432 | F423/428: góc cao từ cửa nhìn ra đường, actor đỏ bị che một phần hợp lý, xanh nhỏ hơn/xa đúng phối cảnh, bóng nắng/cây/nhà phụ asset free. |
| S16 433–445 | F440: remote và bấm nút đúng, không mở tay cánh cửa phụ. |
| S17 446–475 | F461: shutter nâng, thấy xe, actor đúng cỡ và tiếp đất; dùng chung shell và door state. |
| S18 476–505 | F489: GT-R độ, đèn hậu, cánh gió, diffuser, mâm và sơn; camera gần xe và ánh sáng sang. |
| S19 506–531 | F516: hai xe đúng tỷ lệ/độ sâu, xe trắng mui mở ghế đỏ, background actor và cửa; sửa ánh sáng. |
| S20 532–548 | F540: rack, tạ, bench, thảm, quan hệ tiền/trung/hậu cảnh; đèn sáng vừa đủ và sản phẩm đọc rõ. |
| S21 549–564 | F555: giường/nếp chăn gối, thảm, tường, bố cục và ánh sáng; không tăng sáng cháy trắng. |
| S22 565–581 | F574: bàn, màn hình, ghế, loa, phụ kiện, cửa sổ, ánh sáng và góc camera. |
| S23 582–599 | F588 trước chạm; F589 bắt đầu hiệu ứng. Kiểm pose nghiêng, bàn tay chạm đúng, chuyển động và chân, camera/bench/tạ. So sánh picture master riêng với final đã ghép chớp/contrast burst; không coi hiệu ứng chưa ghép là lỗi geometry. |

## D. Quy tắc kiểm định và bàn giao

- Dùng source video thật và ảnh render thực tế. Frame F = decoded index F-1. Bộ cặp trước lệch một frame, không dùng làm chuẩn mốc nữa.
- Giữ raw PNG 540×960; ảnh ghép phóng render 2× chỉ để nhìn dễ, không phải render HD mới.
- Mỗi lỗi ghi frame, scene, source commit/hash, ảnh hoặc clip trước/sau, nguyên nhân, phương án và trạng thái. Cập nhật shared/scene_issue_ledger.json và shared/quality_gate.json, tránh tạo tài liệu trùng lặp.
- Các lỗi ghi từ preview cũ phải kiểm chứng lại trên source mới nhất. Chỉ đánh PASS khi có bằng chứng thật. Kết quả kỹ thuật SUCCESS không phải VISUAL_PASS.
- Khi ảnh tĩnh ổn, kiểm các chuyển động khó ở 24 FPS, giữ timing. Sau đó hoàn thiện từng cảnh; chỉ render lại cảnh bị ảnh hưởng. Không cần demo ngoại lai. Tận dụng source và frame đã đạt.
- Không bắt buộc giữ khớp tuyệt đối các chi tiết người dùng đã cho phép thay (đặc biệt F45), nhưng không tự hạ tiêu chuẩn hoặc thay đổi nội dung.
- Kiểm tra dependency closure trước khi dispatch. Giới hạn runner/bộ nhớ, cache theo source/render state; không khởi chạy nhiều job nặng gây OOM.
- Sau khi có bằng chứng nền tảng, chuyển stage đúng cơ chế production_scope/quality gate; không gỡ guard để bỏ qua QA. Render final 599 frame, 24fps 1080×1920, 23 cảnh. Hậu kỳ và âm thanh, kiểm định ít nhất ba vòng. Không tự công bố PASS dựa trên báo cáo.
- Gửi ảnh/clip thực tế khi có, không chờ phê duyệt từng bước; lưu source, tài nguyên, quyền sử dụng, checkpoint và artifact bền vững. Không dùng AI tạo ảnh hoặc source frame giả render.
