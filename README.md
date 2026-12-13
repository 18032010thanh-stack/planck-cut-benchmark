# Astra Stage • 23 cảnh Blender

Kèm bản lưu gốc S01–S23 với hình 2D trong camera thật, gói texture, đường dẫn ánh sáng, tệp kiểm tra và các điểm tiếp xúc. S08 có lớp vào sớm từ F0141. Chỉ render trên GitHub Actions. Xem quy trình, hậu kỳ, âm thanh, kiểm định, sửa đổi và ghi chú về khác biệt giữa các lượt render trên nhánh [astra-stage-599-r5](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/astra-stage-599-r5/stage). Hãy giữ thư mục credits khi sử dụng.
## Nguồn và quyền

* Môi trường V2 R03 do chủ kho cấp, các cảnh chỉ dùng bản bridge đã loại nhân vật. `credits/audit` có danh sách tài nguyên, giấy phép, URL và phạm vi. Giữ nguyên `credits` và `fonts` khi chuyển giao.
* [Honda NSX 1990 của Lexyc16](https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d) và [Nissan Skyline GTR r35 của Black Snow](https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2) theo [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Mô hình đã được điều chỉnh cho bối cảnh. Xem thông tin tác giả, biến đổi và nguồn trong credits/V2/assets.
* Montserrat và Lilita One theo SIL OFL, đính kèm giấy phép. [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M) theo Apache 2.0, [bản ONNX](https://github.com/thewh1teagle/kokoro-onnx).
* Việc nhận đầu vào để tái tạo không xác lập quyền phát hành tác phẩm gốc, nhân vật hoặc video đối chiếu ra công chúng. Không dùng gói này làm giấy phép phát hành thương mại.

## Ghép gói từ nhánh lưu trữ

```sh
sha256sum -c FILES.sha256
cat MASTER-* | zstd -dc --long=30 | tar -xf -
```
