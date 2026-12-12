# Thử màu/haze — 2 preset cố định, chưa áp dụng

## Kết luận

Không đề xuất tự động đưa hai preset vào pipeline final. Preset B làm sàn V1 sáng và ấm hơn, nhìn gần độ sáng tổng thể nguồn hơn; mức cải thiện này có thể thấy trên ảnh 287. Tuy vậy cả A và B vẫn giữ lỗ mái màu xanh, không tạo được vùng cháy sáng trắng và haze có chiều sâu của nguồn. Ở V2, B làm trần vốn đã khá sáng thành quá sáng, trong khi hình khối và vị trí ánh sáng vẫn khác. Hai preset không giải quyết được nguyên nhân chính bằng một phép chỉnh màu chung.

Nếu root muốn lựa chọn riêng cho một shot, A là ứng viên nhẹ hơn để xem tiếp trên native, nhưng chưa có phê duyệt và không có preset nào đã được áp dụng. Không tạo thêm preset thứ ba hoặc điều chỉnh tham số sau khi xem kết quả này.

## Phạm vi và phương pháp

- Ảnh chính: V1 R20 frame 287 và V2 R07 `jump_landing_final_r07` frame 287, đều là render Blender 360×640 có sẵn.
- Ảnh đối chiếu: frame 287 trích đúng chỉ số 286 của MP4 nguồn. Ảnh nguồn chỉ nằm ở cột riêng, không đóng góp pixel hoặc thống kê vào phép biến đổi.
- A: tăng sáng tuyến tính tối đa ×1,32 trên PNG đã tone-map, bảo vệ vùng rất đen và giảm tác động lên vùng bão hòa; cân trắng rất nhẹ.
- B: tăng sáng tối đa ×1,50, cùng bảo vệ đen, thêm veil ấm tối đa 6,5% và giảm bão hòa rất nhẹ. Veil là phép toán màu đồng đều theo ngưỡng sáng/bão hòa cố định, không phải mô phỏng thể tích hoặc bản đồ chiều sâu.
- Giữ nguyên toàn bộ tham số với mọi frame và cả hai phiên bản. Không fit histogram, không tự đo exposure từng frame, không AI, không dựng thêm geometry hay sửa scene.
- Kiểm tra giữ màu/viền bằng cùng hai preset trên close-up 194: V1 R17 (không thay đổi đến R20) và V2 checkpoint R07b. Đây là holdout kiểm rủi ro, không đề xuất áp preset vào shot 194.

## Kết quả đo trên ảnh 287

Các số dưới đây là độ chói RGB hiển thị chuẩn hóa 0–1, không phải độ rọi vật lý. Không dùng làm điểm tương đồng.

| Render | Raw | A | B |
|---|---:|---:|---:|
| V1 trung bình luma | 0,281 | 0,318 | 0,358 |
| V2 trung bình luma | 0,405 | 0,459 | 0,504 |
| V1 pixel mới chạm trần một kênh | — | 0,001% | 0,013% |
| V2 pixel mới chạm trần một kênh | — | 0,059% | 0,186% |

Cả hai preset giữ nguyên các pixel có luma đầu vào dưới 0,025 (sai khác đo được 0 trên float trước lượng tử hóa). Texture sàn vẫn đọc được; độ lớn gradient cục bộ của ROI sàn tăng khoảng 1,12×, không có thao tác làm mờ. Tuy nhiên số này không chứng minh mọi chi tiết hoặc độ tương phản cảm nhận được bảo toàn.

## Rủi ro màu nhân vật

Hoodie vẫn đỏ nhưng sáng hơn, đặc biệt preset B. Holdout 194 có khoảng 3,19%/4,96% pixel của V1 và 6,99%/8,05% pixel của V2 mới chạm trần ít nhất một kênh ở A/B; bao gồm vùng da và các phần sáng, không chỉ áo. Vì vậy không nên đưa cả shot nhân vật close-up vào một grade chung với garage. Viền đen vẫn rõ trong hình thực tế nhưng da sáng và phẳng hơn, làm thay đổi cảm giác màu nguyên bản.

## Giới hạn quan sát

Nguồn có bloom và vùng trắng quanh lỗ mái, sàn sáng bụi, không khí tán xạ và vệt sáng theo chiều sâu. Raw V1 tối hơn nhiều ở tường/trần; raw V2 có trần xanh sáng và lỗ mái nhiều/mở hơn. Grade ảnh không thể sửa vị trí nguồn sáng, phân bố haze theo khoảng cách, hình dạng lỗ mái, density geometry hoặc camera. Không đánh dấu PASS đồ họa bằng các preset này.

## File kiểm tra

- `COMPARE_0287_TWO_FIXED_PRESETS.jpg`: nguồn | raw | A | B; hàng V1 rồi V2.
- `SKIN_INK_HOLDOUT_0194.jpg`: kiểm giữ màu da, áo và nét viền.
- `PILOT_METRICS.json`: tham số cố định, hash input/output, thống kê.
- `run_two_presets.py`: toàn bộ phép toán tái lập. Không được gọi từ builder hoặc hậu kỳ canonical.
