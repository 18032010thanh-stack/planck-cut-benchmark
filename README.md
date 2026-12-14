# Dream House • Astra Drawn

Mở S01.blend đến S23.blend bằng Blender 4.3. Số frame trên timeline là số frame toàn phim. S08 có tiền cảnh vào từ F0141. Bật Overlays để chọn các hình có tên Astra.####. Các vùng màu và viền là mặt lưới có thể chỉnh được trong Edit Mode. Từng hình gắn với camera, không có ảnh chụp video gốc. Hình của S19 ở xa được giữ từ bản Astra Stage. Nhạc và tiếng nằm trong Stereo.wav, chữ và các chuyển cảnh quang học được xử lý ở bước Blender Compositor và VSE riêng.

Nhánh [astra-drawn-20261214](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/astra-drawn-20261214) chứa các đường vẽ và mã ghép. Cần giữ các thư mục credits và fonts. Chỉ render trên GitHub Actions.
## Nguồn và quyền

* Môi trường V2 R03 do chủ kho cấp, các cảnh chỉ dùng bản bridge đã loại nhân vật. `credits/audit` có danh sách tài nguyên, giấy phép, URL và phạm vi. Giữ nguyên `credits` và `fonts` khi chuyển giao.
* [Honda NSX 1990 của Lexyc16](https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d) và [Nissan Skyline GTR r35 của Black Snow](https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2) theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mô hình đã được điều chỉnh cho bối cảnh. Xem thông tin tác giả, biến đổi và nguồn trong credits/V2/assets.
* Montserrat và Lilita One theo SIL OFL, đính kèm giấy phép. [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) theo Apache 2.0, [bản ONNX](https://github.com/thewh1teagle/kokoro-onnx).
* Việc nhận đầu vào để tái tạo không xác lập quyền phát hành tác phẩm gốc, nhân vật hoặc video đối chiếu ra công chúng. Không dùng gói này làm giấy phép phát hành thương mại.

## Khôi phục file từ GitHub

```bash
sha256sum -c PARTS.sha256
cat PART-* | zstd -dc --long=30 | tar -xf -
cd drawn
sha256sum -c SHA256SUMS
```
