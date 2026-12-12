# V1 Hybrid — tài nguyên tái sử dụng

Gói này chứa đúng 16 model nguồn đã dùng: 14 model Tevy CC0 và 2 model xe CC BY 4.0. Bản Blender chứa 23 nhóm thiết kế tự dựng cùng 8 model nguồn đã chỉnh sửa. Định nghĩa nhóm và phần sửa được khai rõ trong metadata/AUTHORING_TABLES.md; số mesh object không được dùng thay cho số asset.

## File Blender

Trạng thái: pending_root_designated_native_scene. Khi đã bind, mở `V1/scene/V1_HYBRID_FINAL.blend` bằng Blender 4.3.2. File được kiểm tra read-only ở 1080×1920, 24 fps, frame 1–599, Cycles 32 samples; camera, control rig, biểu cảm và visibility dùng keyframe đã bake, không cần chạy builder để phát animation. Asset và texture được pack. File native giữ các geometry/shader đã chỉnh; title, subtitle, impact flash và âm thanh được ghép trong hậu kỳ chung.

## Tài nguyên nguồn

16 GLB gốc và 15 GLB giải nén tương thích Blender được giữ riêng. NSX import trực tiếp nên không nhân đôi. Decoded GLB giữ geometry, UV, skin và animation nguồn; các chỉnh sửa V1 nằm trong `.blend` và builder, không được ghi đè vào GLB pristine. Không cần HDRI ngoài: bầu trời, concrete, aging và screen wallpaper được tạo bằng shader procedural. Metadata kiểm tra không có file ảnh/buffer ngoài bị thiếu trong GLB.

Để rebuild offline, giải nén `V1/assets` vào checkout dự án. Mã nguồn đã chốt:
https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/7f6960b0bd98287b2f62ac92cf829dbed70e754a

Builder SHA256: `143f48e505e89b6e73e30c65d9325dc08d463fcf874012f91b162ebdc3e82620`. Repository source không được nhân đôi trong gói tài nguyên. Các ứng viên không dùng, ảnh/video tham chiếu, render diagnostic và `.blend` low-resolution không nằm trong gói.

## Nguồn và giấy phép

Giữ phần ghi công hai model xe trong `ATTRIBUTION.txt` khi tái phân phối. Nguồn chính, mirror đã kiểm, giấy phép, hash, receipt giải nén và thay đổi từng model nằm trong `PACKAGE_MANIFEST.json` và `metadata/assets`. `metadata/licenses` chứa CC0 và CC BY 4.0 cùng receipt nguồn văn bản.

Manifest, hash và kiểm tra replay xác nhận danh tính/tính toàn vẹn và khả năng phát scene. Chúng không thay thế đánh giá độ tương đồng đồ họa toàn video.
