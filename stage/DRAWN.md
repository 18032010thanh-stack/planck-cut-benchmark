# Dream House • Astra Drawn

## Cảnh và nét vẽ

[Tải cảnh Blender tại phiên bản này](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/f8d5dea9aeccabca4ab01c6e32f738901e41f617). Đọc cách ghép các phần trong README ở nhánh đó. Mở từng cảnh bằng Blender 4.3. Trên Outliner, tìm Astra.#### ở frame cần sửa. Vào Edit Mode để sửa vùng màu hoặc đường viền. Bật Overlays nếu cần. Đường nét gốc có thể sửa bằng các lệnh M, L, Q, C, Z ở những file dưới đây. Tọa độ thiết kế tính theo bề ngang 540 đơn vị, gốc ở trên trái. Kết quả xuất 1080 × 1920.

| Hình quan sát được trong bản gốc | Quyết định vẽ của Astra |
|---|---|
| F0012–0035, hai tay vẫn nằm trên ngực khi mắt nhắm, mở và miệng đổi hình | redraw.py vẽ đường bao chung của áo và hai tay. Giữ nếp khuỷu tay khi thay đổi góc má, chân tóc, khẩu hình. |
| F0054–0055 tay khép, F0056–0067 tay ngửa. F0088–0089 chuyển thẳng từ khoanh tay sang mở tay | gesture.py có bản vẽ riêng cho ba trạng thái của cánh tay, nếp nách và cổ tay. Bàn tay gần camera có khối đen ở miệng tay áo. |
| F0141–0160 hình hiện dần. F0161–0180 nét miệng thay đổi trên dáng đối xứng. F0185–0195 nhe răng, sau đó thả lỏng | Giữ đường áo và đầu trong đoạn thoại, đổi đường vai và chiều cao cổ lúc lao vào. Nền chuyển động theo camera gốc. |
| F0249–0250 chắp tay, F0251–0252 đưa tay lên, F0253 trở đi áp tay lên trán | shop.py có ba đường bao riêng cho thân và chân quỳ. Từ F0263 dùng các mốc đỡ trong dữ liệu Astra để vẽ lại đường cong qua khớp. Các chi tiết ở xa được lược bớt. |
| F0367–0370 bắt đầu câu hỏi, F0371 đưa một tay lên, về sau mở hai tay | people.py giữ người nghe, đổi cả đường bao vai và tay người nói. Góc cao có hình đầu và thân riêng. |
| F0582–0588 giữ lấy đà, tiếp theo là đảo tương phản, F0598–0599 thấy hai bàn tay nắm nhau | Vẽ đường tay lấy đà, đón tay và một hình bàn tay chung tại điểm chạm. Hai bàn chân đổi trụ. |

Đây là nhận xét từ các chuỗi hình đã giải mã. Không thể suy ra phần mềm, số bản vẽ trên giấy hay loại rig của tác giả. Ngôn ngữ nét được chọn gồm đường bao ngoài đậm, bờ tóc gãy, má có đoạn thẳng chuyển sang cằm cong, nét trong mảnh hơn, bóng áo theo hướng gập. Tông da và tỉ lệ được điều chỉnh cho từng góc. Hình nhỏ trong kho vẫn dùng hỗ trợ hình học, không phải mọi nét ở từng frame đều được vẽ thủ công riêng.

## Tái tạo

1. Bản gốc để dựng nằm ở [414f632](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/414f632d32ace6fc013da247b9eb3c4e3bfbb318). Tải các phần theo hướng dẫn, đối chiếu SHA256. Đặt native5 cạnh thư mục checkout. paper.py xóa hình cũ khỏi bản làm việc trước khi đưa nét mới vào. S07, S10, S18–22 được giữ nguyên, gồm S19 với hai nhân vật Astra ở xa. Các nhánh môi trường, Motion Master và Motion Learning được giữ riêng.
2. Chỉnh nguồn trong stage. Dùng Blender 4.3 với phụ thuộc trong drawn.yml. Để ghi lại cảnh, tạo thư mục ../drawn, chạy `blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P stage/paper.py -- S02`. Lệnh này chỉ tạo và mở lại file. Mã sử dụng recording surface để đọc path. Mesh nét và mảng tô được tạo trong không gian camera trước khi Cycles tính hình.
3. Render duy nhất trên Actions. Đặt đúng nhánh và khoảng cần thay ở matrix.packet trong .github/workflows/drawn.yml, đổi drawing.queue trong cùng commit. Nguồn chính là file Python, sửa trực tiếp trong .blend không tự ghi ngược vào Python. Với thay đổi trực tiếp, sử dụng file đã sửa làm đầu vào và bỏ bước tạo lại hình trong dailies.py. Không dùng bộ điều phối post6 của bản trước.
4. dailies.py giữ riêng lớp nhân vật khi không có vật thể chen trước. Nền chuyển động của S03/05/09 và nửa đầu chuyển cảnh S07 được lấy từ các lượt môi trường đã kiểm tra SHA. Các lượt này có hạn lưu. Nếu không còn, tạo lại lớp nền từ cảnh trống đúng frame bằng GitHub Actions. Khâu còn lại dùng cảnh tích hợp, sau đó Compositor và VSE. Đồng bộ thời gian theo (F−1)/24.
5. stage/cut.json khóa từng reel bằng commit, run và attempt, kèm hash video với các đoạn giữ lại. Giải nén reel mới dưới thư mục theo run ID, giữ file .tsv bên cạnh .mp4. Giữ các reel cũ đã duyệt riêng. Dùng `python stage/assemble_drawn.py /path/holds /path/reels /path/output` để ghép và thêm mix5/Stereo.wav. Cập nhật đúng mục khi đổi nguồn hoặc phục hồi. Không tự lấy file mới nhất trùng tên. Cảnh 100–140 cũ chỉ dùng phần 118–140.
6. File .blend chứa cảnh và các hình vẽ trước hậu kỳ. Nhãn, chữ, hiệu ứng và âm thanh đi cùng mã nguồn. Các giấy phép môi trường nằm ở credits, font ở fonts. Không đưa video gốc, âm thanh gốc hay bảng đối chiếu lên kho công khai.
