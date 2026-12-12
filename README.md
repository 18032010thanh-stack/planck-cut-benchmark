# DREAM HOUSE — hai phương pháp xây dựng asset

Thí nghiệm tái tạo một video tham chiếu dọc dài25,007891giây với599frame hình ở24fps bằng Blender4.3.2. V1 dùng hình học tự dựng kết hợp tài nguyên miễn phí; V2 dùng hình học của tài nguyên miễn phí có sẵn và các bản chỉnh sửa của chúng.

## Cấu trúc

- `V1/build.py`: scene và rig của phương án Hybrid.
- `V2/build.py`: scene và rig của phương án Free Asset.
- `shared/reference_spec.json`:23cảnh, frame chính xác, asset checklist và caption quan sát từ mẫu.
- `shared/PRODUCTION_PLAN.md`: phương án nghiên cứu, thi công và ba vòng kiểm tra.
- `shared/DETAILED_SHOT_SPEC.md`: hành động, camera, tiểu tiết, phương pháp V1/V2 và tiêu chí kiểm tra của từng cảnh.
- `shared/tools/`: chuyển định dạngGLB, xác minh và tải đúng phiên bản asset.
- `shared/finish_video.py`: chữ và âm thanh dùng chung sau render.
- `shared/compare_frames.py`: bảng đối chiếu có nhãn rõ video tham chiếu/V1/V2.
- `infra/`: workflow GitHub Actions, chia job, receipt và phục hồi artifact.

## Dựng và render

Các lệnh chạy từ thư mục gốc của project, với Blender4.3.2, FFmpeg, Node.js và Python/Pillow. Công cụ giải mã GLB dùng các dependency đã đóng gói và khóa hash trong `shared/tools/vendor`. Không đổi tên file nguồn hoặc bỏ bước tạo texture nét mặt V2.

Tải lại các asset đã khóa hash bằng công cụ chuẩn bị. Ví dụ đầy đủ bằng Cycles:

```bash
python shared/tools/prepare_assets.py --variant V1
blender -b -t 4 --python V1/build.py -- --output outputs/V1 --start 1 --end 599 --width 1080 --height 1920 --samples 32 --engine CYCLES --save-blend --hero-plate

python shared/tools/prepare_assets.py --variant V2
python V2/make_face_texture.py
blender -b -t 4 --python V2/build.py -- --output outputs/V2 --start 1 --end 599 --width 1080 --height 1920 --samples 32 --engine CYCLES --denoise --hero-plate
```

Có thể chạy `--probe 24,194,220,255,270,423,489,588,589,598` để kiểm tra các frame có rủi ro trước. Khi chỉ probe, bỏ `--hero-plate` nếu chưa cần bộ29 layer phụ. Các frame chính có tên `frame_0001.png` đến `frame_0599.png`. Hai variant lưu scene packed riêng; không dùng scene hoặc geometry tự dựng V1 làm đầu vàoV2.

GitHub Actions chia công việc thành các dải frame độc lập; chỉ một job mỗi variant lưu `.blend` và một job render các layer fade. `infra/assemble.py` kiểm coverage/hash/decode và tạo picture master lossless. `shared/finish_video.py` thêm các effect đo được, chữ và audio. Xem `shared/POSTPRODUCTION.md` cho lệnh finish và thứ tự layer; không bỏ qua kiểm tra semantic của hero/park/warehouse.

Workflow có thể chạy trên nhánh độc lập `dream-house-dual-20261212` trong repo công khai `18032010thanh-stack/planck-cut-benchmark`. Thay `infra/render_request.json` để yêu cầu job mới. Kết quả kỹ thuật và kết luận đồ họa là hai trường riêng; trạng thái hoàn tất không được suy ra từ việc Actions có dấu xanh.

## Âm thanh và nguồn tham chiếu

MP4 tham chiếu không được dùng làm texture hoặc hình nền trong hai video tái tạo. Chỉ chương trình đối chiếu đọc ảnh từ mẫu. Bản ghépA/B dùng cùng trackAAC từ file người dùng cung cấp để không tạo sai khác do âm thanh. File tham chiếu được giữ ngoài repo; truyền đường dẫn cục bộ bằng `--reference-audio`. Quyền của assetCC0 tải mới không tự động áp dụng cho âm thanh này.

## Tái sử dụng

Giữ nguyên manifest, giấy phép, các bản gốc đã khóa hash, bản chuyển đổi và file.blend đã đóng gói. Các hành động sửa geometry, texture, rig và camera phải được mô tả trong hồ sơ riêng từng phương án. Nếu có asset thay thế khác hình tham chiếu, ghi rõ trongQA và báo cáo so sánh.

## Trạng thái

Đây là source trong quá trình triển khai. Xem `shared/quality_gate.json` và receipt artifact để biết giai đoạn đã được kiểm tra thực tế. Không mặc định source này đã đạt chuẩnfinal trước khi có đủ bằng chứng.
