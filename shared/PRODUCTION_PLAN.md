# Dream House — thí nghiệm hai phương pháp độc lập

## Mục tiêu và bằng chứng đầu vào

Tái tạo toàn bộ MP4 bằng Blender theo hai hệ asset độc lập. V1 kết hợp mô hình tự dựng và tài nguyên miễn phí; V2 chỉ được dùng mô hình miễn phí đã có sẵn, có thể sửa geometry/material/rig/animation. Không chuyển mô hình tự dựng V1 sang V2. Hình tham chiếu chỉ dùng trong bảng đối chiếu, không dùng làm kết quả render hay texture giả dựng.

Đầu vào thực tế: MP4 1080 × 1920, 24 fps, **599 frame**, video 24,958333 giây; track AAC stereo 44,1 kHz dài 25,007891 giây. Container dài 25,007891 giây. Timeline và 23 cảnh được ghi trong `reference_spec.json`; mọi frame trong đặc tả là 1-based.

Đã quan sát toàn video bằng Video Understanding và xem dày hơn các đoạn 0–4; 10,33–15,15; 22,85–23,49 giây. Cắt cảnh được hỗ trợ bằng chênh lệch pixel, không coi mọi đỉnh sai khác là một hard cut. Caption được đọc từ hình; OCR chỉ là dữ liệu hỗ trợ. Mô hình hiện tại không nghe được nội dung audio do công cụ trả về, vì vậy không tuyên bố đã nghe hoặc chép chính xác những lời ngoài caption.

## Nền tảng thị giác

Nhân vật có màu phẳng, đường viền đen dày, tóc góc cạnh và biểu cảm hình họa. Môi trường có phối cảnh, bóng đổ, phản xạ và texture chi tiết. Có thể tái tạo bằng nhân vật toon trong thế giới 3D; đây là lựa chọn triển khai, không phải khẳng định công nghệ gốc. V1 ưu tiên rig 2.5D tùy chỉnh để khớp silhouette và nét mặt. V2 sửa nhân vật rigged tải sẵn, tỷ lệ và shader trong phạm vi được cho phép.

Khung cảnh gồm ba kiểu nhà bị từ chối (cottage, biệt thự cổ điển, villa hiện đại), nhà kho công nghiệp, kho hoang đầy phế liệu, quá trình dọn/cải tạo và garage hoàn thiện. Garage final phải có **hai xe**, rack bánh, khu tập, giường, bàn máy tính và hai nhân vật đập tay.

## Trình tự sản xuất

1. Đọc toàn bộ video và chốt timeline chung. Ghi rõ điều quan sát được và điều chưa biết.
2. Kiểm tra GitHub bằng Blender canary thật, tải artifact và xác minh hash. Không đưa canary kỹ thuật vào kết quả đồ họa của dự án.
3. V1/V2 tìm asset độc lập, lưu nguồn, giấy phép, bản gốc và hash. Dùng chung công cụ giải nén định dạng nếu cần, không dùng chung mô hình tự dựng.
4. Render representative poses, ruin, finished garage, gym/desk, high-five. Đối chiếu tại cùng timestamp với MP4.
5. Sửa nền tảng trước khi render toàn bộ; sau hai thử nghiệm không tiến bộ thì đổi giải pháp cụ thể.
6. Cài đủ 23 cảnh và599 frame, motion liên tục, camera, reveal/cleanup/transitions. Render full preview của cả hai.
7. QA vòng1 đồ họa; vòng2 motion bằng clip; vòng3 full video và audio. Những phần chưa đạt không được đổi nhãn thành PASS.
8. Render final đạt điều kiện, bảo toàn phần đã hợp lệ, mux cùng audio đầu vào để so sánh asset công bằng.
9. Bàn giao hai MP4, hai hệ source/asset/.blend, licence manifests, ảnh đối chiếu và báo cáo thực đo.

## Cấu trúc và tái sử dụng

- `V1/`: nguồn, asset gốc, asset đã sửa và builder Hybrid.
- `V2/`: nguồn, asset gốc, asset đã sửa và builder 100% Free Asset.
- `shared/`: đặc tả, timeline, overlay/caption, QA và công cụ chuyển đổi định dạng.
- `infra/`: GitHub Actions, render plan, receipt, chunk/recovery, assembly.
- `qa/`: ảnh tham chiếu có nhãn, ảnh render, motion clips, findings và quyết định kiểm tra.

Mỗi mesh hiển thị V2 cần có provenance tới asset gốc. Camera, đèn, animation, compositor, shader và text overlay được tạo bằng code. Những model chưa tìm được tương đương phải ghi rõ asset thay thế và sai khác, không được tự dựng âm thầm.

## Cổng chất lượng

Vòng1: bố cục, tỷ lệ nhân vật, nét mặt/tay, độ dày viền, mức chi tiết foliage/kiến trúc/phế liệu, vật liệu xe và đồ đạc, ánh sáng. Vòng2: tiếp xúc bàn tay-chổi/nút điều khiển, chân-sàn, trọng tâm, tiến trình dọn sạch, cửa cuốn, high-five, camera và nhịp. Vòng3: đúng599frame,24fps,1080x1920; đủ tất cả storybeats; âm thanh giữ nguyên độ dài; không frame mất/đen ngoài ý đồ, không lỗi decode hoặc texture.

Độ giống không được suy ra từ SSIM toàn khung hoặc vài ảnh đẹp. So sánh định tính theo cảnh, hỗ trợ bằng camera/layout measurements nếu thích hợp. Không bịa điểm phần trăm giống.

## Chi phí và thời gian

Tách nghiên cứu/timeline/hạ tầng dùng chung khỏi tìm asset/viết code/render riêng V1,V2. Agent và job ghi timestamp/elapsed thực. Tổng CPU job-minutes khác wall-clock vì chạy song song. Token/credit không có telemetry thì ghi **không được hệ thống cung cấp**. Không biến ước lượng thành số đo.

## Nguồn kỹ thuật sơ bộ

- Blender4.3 Shader to RGB: https://docs.blender.org/manual/en/4.3/render/shader_nodes/converter/shader_to_rgb.html — node chỉ dành cho EEVEE.
- Blender4.3 Solidify: https://docs.blender.org/manual/en/4.3/modeling/modifiers/generate/solidify.html — geometry shell/normal/material offset.
- tevy Casual Walker: https://tevy.dev/models/casual-walker — trang nguồn mô tả rig56bones,4animation,CC0; phải kiểm tra GLB thực tế.
- tevy Power Rack: https://tevy.dev/models/power-rack — trang nguồn mô tả rack thép,barbell,plates,CC0; phải kiểm tra mesh thực tế.

Nguồn và giấy phép tài nguyên dùng cuối cùng nằm ở manifest của từng phương án. Giấy phép asset tải mới không tự động cấp quyền cho track âm thanh đầu vào.
