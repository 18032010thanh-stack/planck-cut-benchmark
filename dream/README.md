# Nhà trong mơ

Phim dọc 30 giây, 720 khung hình ở 24 fps. Minh đội mũ xanh và mặc áo khoác vàng. Bảo đeo kính tròn và mặc áo đỏ. Cả hai muốn có một chỗ để cùng chơi sau giờ làm.

## Từ quan sát đến diễn xuất

Trong video tham chiếu, các cảnh nhìn qua vai xen với cận cảnh phản ứng. Ở khoảng giây 2–4, hướng lòng bàn tay, độ mở hai cánh tay và độ nghiêng đầu làm rõ thái độ. Ở giây 7–10, nhịp nhảy lên, hạ vai và khoảng lặng khi thấy căn phòng tạo bất ngờ. Đoạn cuối dành phần lớn khung hình cho không gian.

Phim này dùng ba lần từ chối, một quãng nhạc chùng xuống trong nhà kho và một câu đùa về số giường. Tư thế có nhịp lấy đà và trả lực. Mũ, huy hiệu, màu áo và kính giúp nhận diện hai người khi thay đổi cỡ cảnh. Hình nhân vật dùng đường cong và mảng màu đổ bóng, dựng thành lưới trên một sân khấu trực giao. Mỗi hình giữ hai khung. Phối cảnh nền đến từ các camera Blender của 23 cảnh đã đóng gói.

| Khung phim từ 0 | Nội dung |
| --- | --- |
| 0–179 | Ba ngôi nhà, ba phản ứng |
| 180–311 | Tìm thấy kho, bật nhảy rồi khựng lại |
| 312–455 | Nảy ra ý tưởng, quét dọn và bật sáng |
| 456–527 | Bảo chất vấn, Minh bấm điều khiển |
| 528–635 | Mở cửa, hai xe và chuyến tham quan |
| 636–719 | Một giường, câu đáp và cú chạm nắm tay |

## Tái sử dụng

- `inputs.json` ghi ID artifact và SHA-256 của từng tệp nền. Dùng S09–S15 từ lượt phục hồi. Các gói chứa thư mục ASSET_CREDITS với thông tin tác giả và giấy phép, gồm điều khoản NoAI của Honda NSX. Xem thêm [danh mục asset](../infra/foundation_v3_assets.json) và [nguồn mô hình](../infra/foundation_v3_model_locks.json).
- `plates.py` tải và xác minh tệp rồi dùng Blender 4.3.2 Cycles trên GitHub. Khóa hình nền có kích thước 810 × 1440.
- `cels.py` tạo lưới và vật liệu. `cast_ink.py` chứa hình dáng và khớp tay. `performance.py` đặt thời điểm diễn xuất. `screen.py` xuất lớp RGBA hoặc thư viện Blender chứa lưới đã đặt khóa hiển thị. Khung phim 0 ứng với khung Blender 1.
- `score.py` tổng hợp nhạc và âm thanh ở 48 kHz. `cut.py` thực hiện chuyển động máy hậu kỳ, bóng tiếp xúc, chữ và ghép các lớp thành H.264/AAC. Chữ dùng [Montserrat Bold](../shared/fonts/Montserrat-OFL.txt).
- Dùng workflow `dream-plates.yml` và `dream-ink.yml` để sản xuất lại từng lớp. Các lệnh chạy từ thư mục gốc repo trên GitHub Actions. Mở thư viện Ink theo đúng khoảng khung của từng phần. Muốn chỉnh động tác, sửa đường khớp trong `performance.py` rồi tạo lại phần tương ứng.
