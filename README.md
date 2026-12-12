# DREAM HOUSE — hai phương pháp xây dựng asset

Thí nghiệm tái tạo một video tham chiếu dọc dài25,007891giây với599frame hình ở24fps bằng Blender4.3.2. V1 dùng hình học tự dựng kết hợp tài nguyên miễn phí; V2 dùng hình học của tài nguyên miễn phí có sẵn và các bản chỉnh sửa của chúng.

## Cấu trúc

- `V1/build.py`: scene và rig của phương án Hybrid.
- `V2/build.py`: scene và rig của phương án Free Asset.
- `shared/reference_spec.json`:23cảnh, frame chính xác, asset checklist và caption quan sát từ mẫu.
- `shared/PRODUCTION_PLAN.md`: phương án nghiên cứu, thi công và ba vòng kiểm tra.
- `shared/tools/`: chuyển định dạngGLB, xác minh và tải đúng phiên bản asset.
- `shared/finish_video.py`: chữ và âm thanh dùng chung sau render.
- `shared/compare_frames.py`: bảng đối chiếu có nhãn rõ video tham chiếu/V1/V2.
- `infra/`: workflow GitHub Actions, chia job, receipt và phục hồi artifact.

## Dựng và render

Tải lại các asset đã khóa hash bằng công cụ chuẩn bị. Sau đó chạy Blender:

```bash
python shared/tools/prepare_assets.py --variant V1
blender -b -t 4 --python V1/build.py -- --output outputs/V1 --start 1 --end 599 --width 1080 --height 1920 --samples 32
```

V2 dùng tương tự với đường dẫn và tênV2. Có thể chạy `--probe 24,220,489,588` để kiểm tra nhân vật, kho hoang, garage và cú đập tay. Các file phải tên `frame_0001.png` đến `frame_0599.png`.

Workflow có thể chạy trên nhánh độc lập `dream-house-dual-20261212` trong repo công khai `18032010thanh-stack/planck-cut-benchmark`. Thay `infra/render_request.json` để yêu cầu job mới. Kết quả kỹ thuật và kết luận đồ họa là hai trường riêng; trạng thái hoàn tất không được suy ra từ việc Actions có dấu xanh.

## Âm thanh và nguồn tham chiếu

MP4 tham chiếu không được dùng làm texture hoặc hình nền trong hai video tái tạo. Chỉ chương trình đối chiếu đọc ảnh từ mẫu. Bản ghépA/B dùng cùng trackAAC từ file người dùng cung cấp để không tạo sai khác do âm thanh. File tham chiếu được giữ ngoài repo; truyền đường dẫn cục bộ bằng `--reference-audio`. Quyền của assetCC0 tải mới không tự động áp dụng cho âm thanh này.

## Tái sử dụng

Giữ nguyên manifest, giấy phép, các bản gốc đã khóa hash, bản chuyển đổi và file.blend đã đóng gói. Các hành động sửa geometry, texture, rig và camera phải được mô tả trong hồ sơ riêng từng phương án. Nếu có asset thay thế khác hình tham chiếu, ghi rõ trongQA và báo cáo so sánh.

## Trạng thái

Đây là source trong quá trình triển khai. Xem `shared/quality_gate.json` và receipt artifact để biết giai đoạn đã được kiểm tra thực tế. Không mặc định source này đã đạt chuẩnfinal trước khi có đủ bằng chứng.
