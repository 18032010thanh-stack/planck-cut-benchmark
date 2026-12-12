# Dream House — sản xuất một video V2

## Phạm vi hiện hành — cập nhật theo chỉ đạo mới nhất

**Chỉ sản xuất một video final trên nền V2. V1 đã dừng phát triển và được lưu trữ nguyên trạng.** Ràng buộc V2 phải dùng100% asset có sẵn và mục tiêu so sánh hai phương pháp đã được người dùng hủy. V2 được tự dựng, chỉnh sửa, kết hợp asset miễn phí hợp lệ và tiếp nhận thành phần có giá trị từ V1. Không tiếp nhận nền tảng hình vẽ cũ đã bị loại. Artwork Bézier mới bắt đầu trước lúc đổi phạm vi được lưu nguyên bản V1 R23 và chuyển sang `V2/foundation/art_v3` với provenance rõ ràng.

Các yêu cầu còn hiệu lực: tái tạo đủ23 cảnh,599 frame,24fps,1080×1920; ưu tiên chất lượng/độ tương đồng; kiểm định hình ảnh, chuyển động và toàn phim; render GitHub; không dùng ảnh AI hoặc pixel nguồn để giả kết quả Blender; lưu nguồn, asset, giấy phép, bằng chứng và checkpoint. Video tham chiếu chỉ xuất hiện trong ảnh đối chiếu. Mọi lệnh render V1 hoặc full dual cũ là lịch sử, không phải yêu cầu hiện hành.

`DREAM_HOUSE_FULL_FRAME_AUDIT.zip` và đặc tả23 cảnh là bằng chứng sửa chính. Các quan sát preview gắn commit8dc8102; native R20/R07 gắn7f6960b và phạm vi frame rõ. Phải kiểm phiên bản hiện có trước khi sửa, giữ những cải thiện cục bộ đã được chứng minh. `quality_gate.json` và `scene_issue_ledger.json` quản lý trạng thái hiện tại.

Đầu vào thực tế: MP4 1080 × 1920, 24 fps, **599 frame**, video 24,958333 giây; track AAC stereo 44,1 kHz dài 25,007891 giây. Container dài 25,007891 giây. Timeline và 23 cảnh được ghi trong `reference_spec.json`; mọi frame trong đặc tả là 1-based.

Đã quan sát toàn video bằng Video Understanding và xem dày hơn các đoạn 0–4; 10,33–15,15; 22,85–23,49 giây. Cắt cảnh được hỗ trợ bằng chênh lệch pixel, không coi mọi đỉnh sai khác là một hard cut. Caption được đọc từ hình; OCR chỉ là dữ liệu hỗ trợ. Mô hình hiện tại không nghe được nội dung audio do công cụ trả về, vì vậy không tuyên bố đã nghe hoặc chép chính xác những lời ngoài caption.

## Nền tảng thị giác

Nhân vật nguồn là hình vẽ hoạt hình2D có chủ đích: silhouette, contour, nếp áo, tay và biểu cảm được thiết kế theo góc nhìn. Môi trường có phối cảnh3D, bóng đổ, phản xạ và texture chi tiết. Không xác nhận phần mềm/renderer gốc. Nền tảng `Cartoon/poly` V1 và casual-walker bị ép mặt phẳng V2 đã bị loại về thị giác. V2 mới dùng artwork Bézier nhiều lớp trong Blender, có hình riêng cho các góc và biểu cảm, giữ các control/timing hữu ích sau khi kiểm lại tiếp xúc. Môi trường và xe được đo/đối chiếu độc lập, không dùng thay đổi camera để che model yếu.

Khung cảnh gồm ba kiểu nhà bị từ chối (cottage, biệt thự cổ điển, villa hiện đại), nhà kho công nghiệp, kho hoang đầy phế liệu, quá trình dọn/cải tạo và garage hoàn thiện. Garage final phải có **hai xe**, rack bánh, khu tập, giường, bàn máy tính và hai nhân vật đập tay.

## Trình tự sửa đang thực hiện

1. Đọc audit và đối chiếu đúng source/revision; lưu nguyên V1 R20/R22/R23 cùng V2 R07/R08. Run49003903018 đã hủy đúng phạm vi, giữ artifact hợp lệ và file Blender.
2. Thay nền tảng nhân vật bằng hình vẽ mới tại F24/F194/F588, rồi các hành động có thật trong phim. Sửa hình vẽ trước khi nhân rộng animation.
3. Song song: fit camera bằng điểm neo/đường phối cảnh; dựng lại nhà kho nhất quán qua các trạng thái; đối chiếu và chỉnh xe, vật liệu, nội thất, mật độ đổ nát.
4. Render các frame/clip Blender có giá trị kiểm chứng. Sau hai lần sửa không cải thiện thì đổi phương pháp. Không chạy full599 frame khi P0 còn rõ.
5. Hoàn thiện các cảnh phụ thuộc trên nền tảng đã qua kiểm định, giữ phần không bị ảnh hưởng. QA hình ảnh native, chuyển động liên tục, rồi toàn cut có hậu kỳ/âm thanh.
6. Render/ghép một final V2 đúng599 frame,24fps,1080×1920; kiểm decode, thời lượng, chữ/flash/âm thanh và xuất bảng đối chiếu.
7. Bàn giao một MP4 final V2, source/asset/rig/.blend/giấy phép/QA và toàn bộ checkpoint. Không tuyên bố hoàn thành nếu còn lỗi nhìn thấy rõ hoặc thiếu bằng chứng.

## Phân công phiên sửa hiện hành

- Root: quyết định kỹ thuật, camera đo từ ảnh, nhà kho/garage, địa hình đổ nát, tích hợp và kiểm định toàn cảnh; chỉ root publish/dispatch.
- Agent `v1_hybrid` (tên phiên lịch sử): chỉ artwork/animation V2 mới tại `V2/foundation/art_v3`; không phát triển V1.
- Agent `v2_free_asset` (tên phiên lịch sử): xe thể thao `candidatecar_v3`, tiếp đến nội thất `interiors_v3`; ràng buộc free-only đã hủy.
- Agent `github_infra`: archive/checkpoint/guard và adapter GitHub; tiếp đến ba nhà mở đầu `exteriors_v3`, tách khỏi nhà kho do root phụ trách.

Các agent thực sự đang hoạt động trong cùng phiên; không có giả định một model Extra High bên ngoài tự chạy. Mỗi phần có owner để tránh nghiên cứu và sửa trùng.

## Cấu trúc và tái sử dụng

- `V1/`: lưu trữ lịch sử; không còn tác vụ phát triển/render mới.
- `V2/`: nguồn đang phát triển, artwork mới, asset miễn phí và geometry tự dựng/đã chỉnh.
- `shared/`: đặc tả, timeline, overlay/caption, QA và công cụ chuyển đổi định dạng.
- `infra/`: GitHub Actions, render plan, receipt, chunk/recovery, assembly.
- `qa/`: ảnh tham chiếu có nhãn, ảnh render, motion clips, findings và quyết định kiểm tra.

Tài nguyên tải về cần nguồn, giấy phép và hash. Geometry mới cần tác giả/phương pháp và revision. Thành phần tiếp nhận từ V1 phải ghi bản nguồn và lý do được giữ; quy tắc cũ cấm geometry V1 không còn hiệu lực sau chỉ đạo đổi phạm vi. Không nhập lại nhân vật polygon hoặc model casual-walker bị loại chỉ vì dễ tích hợp.

## Cổng chất lượng

Vòng1: bố cục, tỷ lệ nhân vật, nét mặt/tay, độ dày viền, mức chi tiết foliage/kiến trúc/phế liệu, vật liệu xe và đồ đạc, ánh sáng. Vòng2: tiếp xúc bàn tay-chổi/nút điều khiển, chân-sàn, trọng tâm, tiến trình dọn sạch, cửa cuốn, high-five, camera và nhịp. Vòng3: đúng599frame,24fps,1080x1920; đủ tất cả storybeats; âm thanh giữ nguyên độ dài; không frame mất/đen ngoài ý đồ, không lỗi decode hoặc texture.

Độ giống không được suy ra từ SSIM toàn khung hoặc vài ảnh đẹp. So sánh định tính theo cảnh, hỗ trợ bằng camera/layout measurements nếu thích hợp. Không bịa điểm phần trăm giống.

## Chi phí và thời gian

Giữ số đo lịch sử của hai nhánh riêng. Từ lúc đổi phạm vi, ghi chi phí cho V2 hoạt động và công việc lưu trữ/chung, không tiếp tục tính như một benchmark hai phương pháp. Agent và job ghi timestamp/elapsed thực. Tổng CPU job-minutes khác wall-clock vì chạy song song. Token/credit không có telemetry thì ghi **không được hệ thống cung cấp**. Không biến ước lượng thành số đo.

## Nguồn kỹ thuật sơ bộ

- Blender4.3 Shader to RGB: https://docs.blender.org/manual/en/4.3/render/shader_nodes/converter/shader_to_rgb.html — node chỉ dành cho EEVEE.
- Blender4.3 Solidify: https://docs.blender.org/manual/en/4.3/modeling/modifiers/generate/solidify.html — geometry shell/normal/material offset.
- tevy Casual Walker: https://tevy.dev/models/casual-walker — trang nguồn mô tả rig56bones,4animation,CC0; phải kiểm tra GLB thực tế.
- tevy Power Rack: https://tevy.dev/models/power-rack — trang nguồn mô tả rack thép,barbell,plates,CC0; phải kiểm tra mesh thực tế.

Nguồn và giấy phép tài nguyên dùng cuối cùng nằm ở manifest của từng phương án. Giấy phép asset tải mới không tự động cấp quyền cho track âm thanh đầu vào.
