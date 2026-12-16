# Astra • bắt đầu ở đây
Đọc pilot.json và dòng cuối cycles.jsonl. Chỉ dùng plugin GitHub, không browser. Nhánh sản xuất astra-house-cels-20261215. Bản thử xanh là phương án nghiên cứu. Giữ bản gốc. Ưu tiên tư thế tương đương trước khi đổi góc.
1. Nguồn mcugfVT5RhY, 1080×1920, 24 fps, 599 khung, đếm từ 1. Đã có video gốc, xem hd/README.md. Xác minh nội dung và mốc cắt trước khi đo HD. Không dùng render làm chuẩn. Không đưa tham chiếu riêng lên GitHub.
2. Nền sạch F045 lấy từ run 49516213255, artifact 16867142319, SHA256 của ZIP a29fa05134040be81d487f99044d0ee80f993d279fa96c0ae7a95b69e5e65dfe. Dùng để ghép alpha. Không trừ nền Blender khỏi video gốc. Kiểm tra khớp khung, vật che, bóng và mép tóc. Tái dùng nền, chỉ render lớp đổi.
3. Tách đường bao, khoảng trống âm và nét trong. Đo đầu/gáy, vai, tay, ngón, gấu áo, chân riêng theo góc. So nét tay đậm thuôn, cổ tay, mắt và miệng ở cận cảnh. Chỉ giữ tư thế lặp khi hình gốc giữ. Vẽ riêng pha đổi tư thế. Không suy diễn tay chân bị che.
4. So alpha trực tiếp theo kích thước gốc, rồi kiểm tra riêng sai lệch vị trí. Màu cam là thiếu, xanh là thừa. Kiểm tra khung kề và xem đúng tốc độ. Đánh giá thêm khung chưa dùng để chỉnh. Không duyệt bằng IoU đơn lẻ.
5. Sau mỗi vòng ghi cycles.jsonl gồm giả thuyết, thay đổi, bằng chứng, lỗi còn lại và quyết định. Sửa quy trình nếu phát hiện mới. Chờ chủ dự án duyệt trước khi nhân rộng.
