# Astra Drawn • 14/12/2026

[Xem cảnh Blender, hướng dẫn dựng và ghi chú diễn xuất](stage/DRAWN.md). Tài liệu phía dưới mô tả phiên bản Astra trước đó.

# ASTRA • Every Guy’s Dream House

Bản dựng lại 23 cảnh. Mở `delivery/Astra.mp4` để xem. Có chuyển trắng ngắn ở F0362–0363 và đảo tương phản ở F0589–0597.

## Dựng và sửa phim

* `delivery/Astra-Edit.blend` dùng Blender 4.3, 23 đoạn phim trên kênh 1, bản phối stereo trên kênh 2. Giữ MP4 và mix.wav trong cùng thư mục để đường dẫn tương đối hoạt động. Các cảnh cùng dùng một nguồn hình đã ghép. Chỉnh nét và đổi bối cảnh ở các nguồn bên dưới.
* `delivery/Astra-Ink.blend` là bản nét Grease Pencil riêng. Chọn Wardrobe, lớp Poses và chuyển sang Edit Mode ở hình cần sửa. Có 599 key gồm cả hình trống ở các cảnh không có người. Tọa độ camera trực giao, 200 px/m. Bản chuyển đổi lấy mẫu đường cong, màu phẳng và nét viền. Chồng nét, lỗ tô, độ dày và thứ tự hiển thị trong viewport có thể khác kết quả Cairo. Nét gốc nằm trong Python. Thay đổi thủ công trong .blend không tự đồng bộ ngược vào Python.
* `ink.py` chứa màu, mắt, mặt, bàn tay, áo, chân và cách xếp lớp. `test.py` chứa hai góc đầu. `figure.py` chứa góc nghiêng, quỳ, dọn xưởng, đối thoại và high-five. `action.py` chọn dáng, phối cảnh, mask, chuyển cảnh và hiệu ứng. Mốc tính từ F0001, giây bằng (F−1)/24. Bố cục 540 × 960 nhân đôi khi vẽ. Bánh xe, mái, cửa, ánh sáng và phối cảnh thuộc môi trường Blender. Các nhân vật được ghép bằng hệ nét 2D, không có rig nhân vật GPT-6 Pro trong pipeline.
* `passes/` chứa 21 lớp RGBA trước khi nhân alpha theo thời gian và bảy mask xám. Hiệu ứng nhòe áp dụng lên nền trước khi đặt người lên. `plates/` có 61 ảnh Cycles toàn khung và chín câu thoại riêng. `probes/` là 29 ảnh kiểm chứng của bridge.
* `audio/` giữ thoại, nhạc, hiệu ứng, jaw.json và bản phối trước gain. `delivery/mix.wav` là bản nghe đã hạ 2 dB. Nhạc và hiệu ứng do music.py tổng hợp. Giọng tiếng Anh dùng Kokoro v1.0 qua kokoro-onnx, các preset có trong voice.py. Không đóng gói mô hình hay âm thanh tham chiếu.

## Dữ liệu môi trường

[Gói môi trường trên nhánh riêng](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/astra-ink-env-20261213) giữ nguyên các byte kiểm chứng. Nếu có tệp Environments.tar.zst giao cùng bộ nguồn, giải nén ở thư mục gốc dự án bằng lệnh dưới đây. Dùng zstd hỗ trợ cửa sổ dài.

    zstd -dc --long=30 Environments.tar.zst | tar -xf -
    python verify.py

Nếu tải từ nhánh môi trường, ghép các phần ENV-00 đến ENV-12 theo thứ tự tên. Tham khảo SHA256SUMS ở nhánh đó. Mỗi tệp Blender mở riêng được. Khung đầu và cuối của từng tệp nằm trong SCENE_INDEX.csv.

## Chạy lại bằng GitHub Actions

Các workflow dưới .github/workflows chỉ kích hoạt khi thay đổi tệp .queue tương ứng trên nhánh Astra. Nếu dùng nhánh mới, đổi bộ lọc branches cho đúng. Không đẩy thay đổi vào nhánh sản xuất GPT-6 Pro.

1. Sửa nét, dáng hoặc thoại. Nếu cần tạo thoại mới, thay voice.queue, lấy thư mục lines từ artifact speech và cập nhật plates/lines. Bản hiện tại đã kèm các câu thoại.
2. Đổi edit.queue để ghép 599 hình và tạo stems trên GitHub. Các ảnh nền đã có trong Git nên restore.py không cần artifact còn hạn. Muốn dựng lại cảnh 3D, dùng plates.queue. Khi gói Actions đã hết hạn, lấy các tệp từ nhánh môi trường theo hướng dẫn bên trên. plates.py ưu tiên tệp đặt tại environments/ và luôn kiểm băm. Thay ảnh tương ứng dưới plates/ bằng kết quả mới trước khi ghép.
3. Cập nhật audio từ artifact sound. Đặt ID lượt ghép ở dòng đầu native.queue. Workflow native sẽ lấy movie, chạy finish.py và pencils.py. Thay nội dung delivery bằng hai artifact master và native. Workflow repair ghi lại lần sửa giới hạn trên đúng bản R2, phụ thuộc các IDR của R2. Không dùng cách chia này cho một phim mới có điểm cắt khác.
4. Để đối chiếu nội bộ, comparison.py cần ba nguồn đủ 599 hình và đúng SHA của F553. compare.yml dùng khóa phiên và X25519 + AES-GCM. Cần tạo cặp khóa mới bằng envelope.py generate, thay recipient.pub bằng khóa công khai và giữ khóa bí mật ngoại tuyến. Không đưa nguồn tham chiếu, bản so sánh rõ hoặc khóa bí mật vào kho công khai. Video đối chiếu và 16 bảng hình được giao riêng.

## Nguồn và quyền

* Môi trường V2 R03 do chủ kho cấp, các cảnh chỉ dùng bản bridge đã loại nhân vật. `credits/audit` có danh sách tài nguyên, giấy phép, URL và phạm vi. Giữ nguyên `credits` và `fonts` khi chuyển giao.
* [Honda NSX 1990 của Lexyc16](https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d) và [Nissan Skyline GTR r35 của Black Snow](https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2) theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mô hình đã được điều chỉnh cho bối cảnh. Xem thông tin tác giả, biến đổi và nguồn trong credits/V2/assets.
* Montserrat và Lilita One theo SIL OFL, đính kèm giấy phép. [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) theo Apache 2.0, [bản ONNX](https://github.com/thewh1teagle/kokoro-onnx).
* Việc nhận đầu vào để tái tạo không xác lập quyền phát hành tác phẩm gốc, nhân vật hoặc video đối chiếu ra công chúng. Không dùng gói này làm giấy phép phát hành thương mại.
