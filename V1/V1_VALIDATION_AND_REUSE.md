# V1 Hybrid — bản dựng, kiểm định và tái sử dụng

## Phạm vi thực tế

V1 có toàn bộ 599 frame ở24fps và23 đoạn theo timeline chung. Đây là cảnh Blender thực: nhân vật là mesh/curve2.5D có các control phân cấp; môi trường, kiến trúc, xe và đồ nội thất là hình học3D. Không có frame tham chiếu hay ảnh AI làm texture thay kết quả render. Chưa coi việc render được là đạt độ tương đồng toàn phim; vòng kiểm phim native hoàn chỉnh thuộc báo cáo tổng của dự án.

Phong cách quan sát được từ nguồn là nhân vật phẳng có viền đen trên bối cảnh có phối cảnh, vật liệu và bóng đổ3D. Không xác định được phần mềm hoặc renderer của bản gốc. V1 chọn cách dựng2.5D+3D sau khi xem ảnh render thực và sửa các lỗi nền tảng.

## Mã nguồn và native scene

- Builder: `build.py`, revisionR20. SHA256: `143f48e505e89b6e73e30c65d9325dc08d463fcf874012f91b162ebdc3e82620`.
- Native checkpoint: `evidence/release_r20/DREAM_HOUSE_V1.blend`, đủ599frame, texture được pack, builder nằm trong Text Editor.
- Checkpoint local dùng360×640/16samples cho hai stills kiểm287/293; các motion diagnostic dùng216×384/8samples. Lệnh final phải đặt1080×1920/32samples; native scene xuất từ GitHub final cần giữ thiết lập đó.
- Rig là hệ thống empty/control có animation đã bake thành FCurves, không phải file chỉ giữ pose cuối và không phải Armature xương sinh học đầy đủ.
- Các nhóm control gồm torso, head, front/back/profile, shoulder, elbow, wrist, thigh, knee và ankle. Các biểu cảm/pose riêng gồm mắt mở/nhắm, grin, grimace, closed smile, crossed arms, kneeling, sweeping, pushing, running và high-five.

## Nguồn asset và cách đếm

Build thực sử dụng16 original model IDs:14 Tevy CC0 và2 xe CC BY4.0. `assets_manifest.json` còn giữ8 candidate/rejected IDs để chứng minh quá trình tìm kiếm; chúng không được tính là asset đã dùng. Số instance không đồng nghĩa với số original model.

Builder ghi23 nhóm model tự dựng. Đây là các nhóm thiết kế có nghĩa như hai nhân vật, ba căn nhà, garage, broom, remote, wing/trim và các nhóm đạo cụ nhỏ. Không cộng số mesh, curve hoặc số instance thành số asset. Danh sách đầy đủ và định nghĩa ở `build_metrics.json`.

Các original model có chỉnh geometry hoặc material gồm Nissan R35, Honda NSX1990, bộ CNC/lathe/drill, bed, office desk, office chair và hai rubble heaps. Thay vị trí, góc xoay và scale instance không tự động được tính là sửa original model.

Honda NSX1990 được chỉnh thành white targa. Không khẳng định chắc mẫu/trim hoặc original asset của xe mui trần trong nguồn; vẫn còn khác biệt hình học. Câu suy đoán “khác make” trong metadataR15 đã được sửa trong source/metadata hiện tại.

Các file `*_ATTRIBUTION.txt`, `*_LICENSE.json`, `*_SOURCE.json`, `assets_manifest.json` và `V1_ASSET_SOURCES.md` giữ nguồn chính thức, giấy phép, credit và hash. Khi dùng xe CC BY, phải giữ credit tương ứng. Bộ source không dùng candidate Ferrari không xác minh được nguồn gốc.

## Các lỗi nền tảng đã sửa qua render thật

| Nhóm | Bằng chứng kiểm tra | Thay đổi đã xác nhận |
|---|---|---|
| Nhân vật | R07–R17 stills và clip high-five | Close portrait tách calibration khỏi full-body; profile riêng; mắt nhắm/grin; miệng nghiến răngS09; chân/tay không còn đường viền ngang ở khớp; một gối/temple contact có pose riêng |
| Căn nhà | R14 vàR17frames1/3/5/7/47/82 | Mái cottage đúng dốc, front gable/arched bay/porch; mansard/dormer/balustrade; OTS mansion/villa nhỏ ở lower-left; cottage xuất hiện3, overshoot5, settle7 |
| Garage cũ | R15/R16frame263 và cleanup diagnostic | Vật liệu loang đen/xanh nhiều tần số, plaster cracks, lỗ trần răng cưa, volume bụi thật, rubble dày và giảm saturation |
| Cleanup | R16/R18 consecutive frames263–335 | Actor gần→xa→gần; giữ rubble đến281, dọn282–287; actor và xe/máy dùng chung đường đi; sửa sweep foot cycle và giữ đế giày sát sàn |
| Cars/bed/desk | R11/R15 và các stills tương ứng | R35 thay buggy; thứ tự silver-left/white-right; hai người sau xe; giường gray hai gối; bàn và ghế không bị hood xe che |
| High-five | R16/R18frames582–599, MP4 đủ18frame | Camera không còn bị rack che; giữ wind-up đến588, contact589, hai root tiến gần, palms đi chung target trong recoil đến598 |
| Aux transition | R17hero141/155, park155, warehouse155 | Mute visibility FCurves và restore snapshot trước isolation; hero-onlyRGBA, park không người, warehouse đúng camera. Root có semantic smoke report riêng |

## Các vòng kiểm

1. **Đồ họa:** nhiều stills thực từ Blender ở cùng timestamp. Những candidate sai cơ bản (buggy Spectral, roof cottage bị ngược, camera rack che, wrong car order) đã bị loại/sửa. Đây vẫn là tái tạo tương đối, không phải xác nhận pixel match.
2. **Chuyển động:** clip liên tục263–335 và582–599 ở24fps. Diagnostic lowres dùng để xem choreography/contact/timing, không dùng để chấm final graphics. Frame có sửa được render lại; các frame không đổi được bảo toàn và có provenance.
3. **Toàn bộ phim:** GitHub full previewR10 đã cho phép kiểm đủ599frame/story và phát hiện lỗi toàn tuyến. Sau các sửaR20, phim native hoàn chỉnh vẫn phải được xem lại; không lấy preview cũ làm PASS cho final mới.

## Phần còn khác và giới hạn

Nhân vật là bản diễn giải2.5D tự dựng; dáng mặt, đường tóc, nếp áo và biểu cảm chưa trùng hoàn toàn nguồn. Mô hình xe cũ, máy công nghiệp, bố cục cây/đường, tỷ lệ chiều sâu garage và một số đạo cụ còn khác. Chuyển động dùng keyframe/IK phẳng và choreography timelapse; không phải mô phỏng rigid-body/human biomechanics đầy đủ. Hình final cần được so sánh ở độ phân giải gốc để đánh giá các khác biệt này.

Không có số liệu đo đáng tin cho thời gian tìm asset, thời gian viết code, tokens hoặc credits riêng V1; các trường đó đểnull. `MEASURED_LOCAL_RUNS.json` chỉ ghi wall clocks được đo trực tiếp và timestamp file. Các diagnostic khác resolution/samples/renderer không được dùng làm kết luận chi phí final. Số liệu GitHub final theo profile chung là nguồn đo chính.

## Tái sử dụng

Có thể mở `.blend` và scrub toàn599frame mà không chạy lại builder. Để dựng biến thể mới, dùng source project cùng các asset original/decoded và chạy builder theo README. Texture đã pack phục vụ việc mở native; bản rebuild cần original model files theo manifest. Giữ nguyên credit xe, receipt chuyển đổi và file nguồn. Các control nhân vật, vật liệu aging, room/house generators, prop factories và đường chuyển động đều còn trong source/native, không bị bake thành video2D duy nhất.

## Bằng chứng motion release đã hoàn tất

- `evidence/MOTION_V1_CLEANUP_R20_DIAGNOSTIC.mp4`:73frame,24fps,3.041667s,216×384.
- `evidence/MOTION_V1_HIGHFIVE_R18_DIAGNOSTIC.mp4`:18frame,24fps,0.750000s,216×384; đoạn này giữ nguyên trongR20.
- Các frame được bảo toàn/render lại có bản ghi `evidence/motion_release/frame_provenance.json`.
- Kiểm ảnh305R19 xác nhận hero và xe còn trong mép trái đúng nhịp. Contact sheet cleanup bao phủ13timestamps; high-five được root kiểm clip18frame và xác nhận các lỗi timing/recoil cũ đã sửa.

Đây là freeze source cho native candidate; kết luận độ tương đồng/quyết định final vẫn cần xem hai phim native hoàn chỉnh.

### Bổ sung jump/landing R20

Sửa riêng284–293: chổi giữ bằng ma trận wrist của rig, chéo lên trái lúc bật nhảy;292–293 chuyển sang crouched landing có sole contact. Hai still287/293 đã render kiểm thực. Geometry, vật liệu, các đoạn khác và aux pass không thay đổi.

Root đã xem và xác nhận hai probesR20: chổi đọc được trong cú nhảy287 và landing293 đã hạ. Source143f48… được freeze vào native candidate. Clip cleanupR20 đã cập nhật đúng10frame284–293, phần còn lại bảo toàn bằng provenance.
