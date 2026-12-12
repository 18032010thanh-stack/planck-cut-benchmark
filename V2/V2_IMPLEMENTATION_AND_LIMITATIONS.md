# V2 — Tái dựng bằng model 3D miễn phí có sẵn

## Trạng thái

Tài liệu này mô tả checkpoint triển khai, không phải chứng nhận độ tương đồng. Bản preview toàn bộ 599 frame đang được kiểm tra bằng kết quả render. Những vòng thử trước đã có sai lệch lớn; các thay đổi code chỉ được coi là đã xử lý sau khi kiểm tra lại hình và chuyển động.

## Phân biệt phương pháp

Toàn bộ mesh hiển thị có nguồn từ model 3D đã được công bố trước nhiệm vụ và tải về độc lập trong thư mục V2. Không nhập model, rig hay geometry tự dựng của V1. Không sử dụng frame tham chiếu làm background hoặc texture của cảnh render. Không dùng ảnh AI để thay thế render Blender.

Những phần được viết riêng là bố trí cảnh, camera, đèn, shader, chuyển động, điều khiển rig và texture vẽ lại khuôn mặt. Việc sửa geometry bao gồm thay đổi tỷ lệ đầu, làm phẳng bề mặt mặt để vẽ toon, thay đổi tóc, sửa áo, tạo đường viền từ bản sao mesh gốc, sửa mái, lấy riêng cấu kiện, sửa mui xe và uốn màn hình. Đây là các chỉnh sửa trên model tải về; không có model nhân vật, kiến trúc hoặc đạo cụ được tạo từ primitive mới.

Tòa nhà gara được lắp từ các mesh tường `gallery-wall`, tấm trần `plaster-ceiling-panel`, cửa cuốn/cửa người đi của `warehouse`, và cửa sổ của `abandoned-warehouse`. Việc lắp ghép và sửa các cấu kiện được ghi rõ thay vì mô tả đây là một model kho xưởng nguyên bản hoàn chỉnh.

## Các nguồn và chỉnh sửa chính

| Thành phần | Model nguồn | Chỉnh sửa trong V2 |
|---|---|---|
| Hai nhân vật | Tevy `casual-walker`, CC0 | Giữ skinning và 55 bone; thay tỷ lệ đầu/tóc; tô lại áo đỏ/áo xanh; texture mặt 5 trạng thái; điều khiển tay/chân và bake chuyển động |
| Nhà nhỏ | Tevy `red-cottage`, CC0 | Đổi riêng siding đỏ sang trắng, giữ texture mái/cửa; animation scale có overshoot tại phần mở đầu |
| Biệt thự cổ điển | Grab3D `mansion` + Tevy `bank-lobby-arched-window-wall` và rail của `city-sidewalk-guard-fence-12-m`, đều CC0 | Giữ mái/chân đế của mansion; dùng 10 module tường cửa vòm có sẵn cho 5 bay × 2 tầng, rail có sẵn làm ban công; bỏ portico dạng đền Hy Lạp |
| Nhà hiện đại | Grab3D `modern-house`, CC0 | Bố trí/tỷ lệ; phần lớn slat trắng, giữ gỗ sẫm ở phần bên |
| Kho cũ | Tevy `abandoned-warehouse`, CC0 | Chuẩn hóa đúng mặt sàn, sửa mái; bỏ mezzanine; vật liệu mốc/peeling nhiều tần số; bỏ đèn điện; giữ lỗ mái và cửa sổ |
| Rác xây dựng | Tevy `rubble-heap-small`, CC0 | Nhiều instance với tỷ lệ khác nhau, dùng lại geometry gốc |
| Máy móc cũ | Tevy `cnc-machine-set`, CC0 | Lấy phần máy tiện/máy khoan, bỏ buồng CNC hiện đại; đổi màu cũ/bẩn |
| Xe chính | Black Snow, Nissan GTR R35, CC BY 4.0 | Sơn bạc, sửa độ bóng; giữ geometry và chi tiết xe gốc |
| Cánh gió xe chính | Tevy `electric-gt`, CC0 | Lấy riêng mesh spoiler và chỉnh tỷ lệ/đặt lên R35 |
| Đèn thanh trần | Tevy `workshop-building`, CC0 | Tách một bộ LED và housing có sẵn, đặt bốn bản sao; giữ provenance của workshop |
| Xe trắng | Lexyc16, Honda NSX 1990, CC BY 4.0 | Bỏ một phần mui/kính theo dạng targa; giữ sơn trắng |
| Ghế đỏ trong NSX | Ghế trong cùng model R35 có giấy phép | Sao chép các mesh ghế có sẵn, đổi màu da đỏ; không lấy ghế của V1 |
| Gym | Tevy `power-rack`, `weight-bench`, `dumbbell-rack`, CC0 | Bố trí; hai quả tạ rời là mesh có sẵn tách từ rack |
| Giường | Tevy `rumpled-single-bed`, CC0 | Nới chiều ngang, hạ giường, bỏ headboard cao, khung đen và vải xám |
| Góc máy tính | Tevy `office-desk`, `desktop-monitor`, `office-chair`, `bookshelf-speaker`, `potted-houseplant`, `smartphone`, `lying-book-stack`, CC0 | Bỏ màn hình gắn sẵn trên desk, uốn đồng bộ display/casing của monitor riêng; shader xanh ngọc; bố trí ghế và đồ vật |
| Cây và trời | Tevy `plane-tree`, `silver-birch`, sky `cumulus-towers`, CC0 | Dùng texture gốc; thêm truyền sáng lá qua alpha gốc; camera DOF |

Danh sách đầy đủ, URL tải, SHA256 và giấy phép được khóa trong `../shared/tools/asset_locks_V2.json`. Model gốc nằm trong `assets/`; bản chuyển đổi tương thích Blender nằm trong `assets/decoded/`. Bản chuyển đổi không thay thế việc lưu model gốc.

Nguồn xe có yêu cầu ghi công:

- **Nissan Skyline GTR r35 — Black Snow**: https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2 — CC BY 4.0. V2 chỉnh sơn, độ bóng và lắp thêm cánh gió từ một nguồn khác.
- **Honda NSX 1990 — Lexyc16**: https://sketchfab.com/3d-models/honda-nsx-1990-1cc15628a00a4739a6b6c01128927c8d — CC BY 4.0. V2 chỉnh mui/kính và bổ sung ghế đã chỉnh từ model R35.
- Giấy phép: https://creativecommons.org/licenses/by/4.0/

Các nguồn CC0 chính: https://tevy.dev/models/ và https://grab3d.com/ . Các file `_LICENSE`, `_LICENSE.json`, `_SOURCE.json`, `_ATTRIBUTION.txt` đi kèm lưu bằng chứng tương ứng. Không suy rộng giấy phép của một nguồn cho nguồn khác.

Hai nguồn bổ sung đã kiểm tra trực quan trước khi dùng:

- Tường cửa vòm: https://tevy.dev/models/bank-lobby-arched-window-wall — v1, CC0 1.0; SHA256 bản GLB gốc `0eea414332ba08a5ab8c3c923f33a1120040be62d2a123a8e5e7d4cd6f5a2faa`.
- Bộ đèn workshop: https://tevy.dev/models/workshop-building — v2, CC0 1.0; SHA256 bản GLB gốc `2b279ee1eb96474d966e331609f6799712482cd96d18ab999836b27d7675aa67`.

Kiểm tra AST ở candidate R07 ghi nhận **39 model nguồn 3D riêng biệt và 1 sky** được gọi trong builder; lock chứa thêm 2 model đã thử nhưng không dùng. Đây là số model nguồn, không phải số mesh hoặc số instance. Số runtime trong file Blender bàn giao cần đọc riêng từ object custom properties. Không có model 3D tự dựng mới; texture mặt vẽ riêng và shader không được tính thành model tải về.

## Khả năng tái sử dụng

Giữ nguyên bản GLB tải về và bản chuyển đổi. Rig nhân vật giữ 55 bone deform của model gốc. Các action nhập vào được gắn `use_fake_user=True` và tiền tố `SOURCE_` để vẫn tồn tại khi mở lại file Blender. Hệ thống phim mới bake riêng camera, bone transform, vật thể động, trạng thái hiển thị, đèn và trạng thái mặt.

Bản `.blend` tạo với `--no-bake` là checkpoint chẩn đoán có scene/rig/asset, không phải bản chuyển động độc lập đầy đủ. Bản bàn giao phải được tạo bằng đường mặc định có bake. Source được nhúng trong `.blend` ở text block `V2_BUILD_SOURCE.py`. Các texture được pack khi lưu file.

Mỗi mesh có các custom property `source_asset`, `asset_source`, `asset_license` và mô tả nguồn. Mesh sao chép cho ghế, cửa sổ, tạ, cánh gió và outline giữ nguồn thực tế; nguồn không bị đổi thành nguồn của vật thể cha.

## Tái tạo

Thư mục làm việc là thư mục gốc của project:

```bash
python shared/tools/prepare_assets.py --variant V2
python V2/make_face_texture.py
blender -b --python V2/build.py -- --output V2/output --start 1 --end 599 --width 1080 --height 1920 --samples 32 --engine CYCLES --denoise
```

Blender chính thức 4.3.2 được dùng để có OpenImageDenoise. Profile chung trong `shared/tools/render_profile.py` khóa CPU, 4 thread, adaptive threshold 0.03, tối thiểu 8 sample, tối đa số sample truyền vào, OIDN Accurate, seed cố định và bounce budget chung cho V1/V2.

`--probe 24,220,489,588` render các timestamp chẩn đoán. `--hero-plate` tạo các pass nhân vật trong suốt và background riêng cho chuyển cảnh. `--no-save-blend` bỏ lưu file scene ở những job chunk không cần bản scene trùng lặp. `--texture-cap` chỉ dành cho thử nghiệm độ phân giải thấp; các số liệu từ lượt thử có cap không được đem so trực tiếp với final giữ texture đầy đủ.

Sau khi đã lưu scene chuyển động và render beauty, auxiliary pass bỏ tạm các action assignment trong bộ nhớ để keyframe của phim không ghi đè camera/pose/visibility của pass ép sang shot8 hoặc shot7. File `.blend` đã lưu không bị thay đổi bởi bước này. `V2_AUX_TIMINGS.json` ghi riêng thời gian các pass bổ sung. Phải kiểm tra nội dung thực tế: hero RGBA chỉ có nhân vật, park không có người, warehouse không chứa park/nhân vật.

Phần title/subtitle, chuyển cảnh và mux âm thanh được xử lý bằng pipeline chung của project. Chúng không được nướng vào model/texture cảnh.

## Các giới hạn cần tiếp tục đánh giá bằng video

- Nhân vật tham chiếu có ngôn ngữ hình họa 2D/2.5D rất rõ. V2 dùng model người 3D có sẵn đã sửa mạnh; hình dáng đầu, vai, bàn tay, áo polo và chuyển động vẫn có thể khác đáng kể.
- Nhà nhỏ và biệt thự cổ điển là asset thay thế có hình thái tương tự, chưa trùng từng ô cửa, gờ phào hay tỷ lệ kiến trúc.
- Cấu trúc lỗ mái, rubble, máy móc và mật độ bụi của kho cũ chưa thể coi là khớp chỉ vì có đủ nhóm đối tượng.
- NSX là thay thế có giấy phép cho xe mui mở trong tham chiếu; không xác nhận xe trắng tham chiếu là cùng model này.
- Nguồn R35 đang dùng không có đầy đủ cánh gió của ảnh quảng bá nguồn, vì vậy cánh gió được lấy từ model khác và phải giữ nguồn riêng.
- Tiếp xúc chổi dùng điểm grip trong hệ tọa độ nhân vật để giữ đúng khi xoay/di chuyển. High-five giữ windup đến frame588, tiếp xúc từ589, sau đó hai nhân vật chùng gối. Khoảng cách bone đúng không tự động chứng minh tiếp xúc bề mặt đẹp; phải xem clip thực tế.
- Các clip và ảnh trước checkpoint final chỉ là bằng chứng thử nghiệm. Không gọi những lỗi đã sửa trong code là PASS trước khi xem render lại.

## Số liệu

Thời gian render từng frame được ghi trong `V2_RENDER_TIMINGS.json`; thông số và tổng wall time mỗi lượt chạy trong `V2_BUILD_METRICS.json`. Memory optimization ghi trong `memory_optimization.json`. Phải dùng số liệu của các job thực tế và tách các lượt thử khỏi final.

Thời gian tìm kiếm asset/viết code không có đồng hồ đo độc lập xuyên suốt. Token và credit không có số đo tin cậy từ hệ thống trong phiên; không tự ước lượng thành số liệu thực tế. Model đã tải nhưng không dùng, model nguồn được dùng, số instance và số geometry chỉnh sửa là các khái niệm khác nhau, cần báo riêng.


## Checkpoint R07 đã đóng băng cho lượt native toàn tuyến

Builder SHA256: `4abedb324554a016c28d36a2646bb47596934e304ed6b2dce8d62f74935c582b`.
Face generator SHA256: `1955b9d5655ec4fd9d15a79995747ab5c3420d3e66fb40dc3942749f2b44321f`.

Bản này đã sửa bề mặt floor theo geometry thật, foot height theo pavement/road tại vị trí actor, gait theo quãng đường, tiếp xúc broom/cars/machinery, camera từng shot, timing cleanup và highfive. Cơ chế aux được kiểm bằng scene bake599 thực, tránh FCurves cũ ghi đè stage tách hero/background. Các bản diagnostic MP4 và ảnh chỉ là bằng chứng sửa; video final phải lấy từ lượt599frame hoàn chỉnh.

Tất cả tác động silhouette cuối dùng sửa tọa độ vertex/radial width trên mesh casual-walker có sẵn. Không bổ sung model nhân vật tự dựng. Các lần chỉnh width không đổi xương/anchor/head; pose và foot targets tiếp tục được kiểm độc lập. Kích thước mask đỏ gần nguồn hơn không có nghĩa khuôn mặt, cổ/hood hay chiều dài áo đã khớp.

Các hạn chế còn thấy: mái ruin có lỗ tam giác/sky xanh khác nguồn, chưa có volumetric dust/window shafts tương đương, xe phế liệu/kiến trúc nhà xuất phát từ source khác, một số chuyển động montage còn nhanh/cứng và camera highfive vẫn có chi tiết bố trí khác. Không ghi các điểm này là thành công chỉ vì renderer chạy được.


### Narrow jump/landing correction after freeze review

Source`5b6382299ad4fab761e7975de46866026107fe97f572ff9e4f281c6308b9f29c` supersedes4abedb only in the jump282–291 and kneel292–293 branches. `jump_landing_final_r07/frame_0287.png` shows the existing broom angled up-left and airborne legs bent; dark broom remains low contrast against mottled ceiling. `frame_0293.png` shows kneeling next to the car before machine294. These two actual probes are supplemental evidence; the earlier motion clip is not relabeled as this final freeze.


## Đếm model chỉnh sửa bằng so sánh với nguồn gốc

Lượt audit read-only mở scene5b638229… rồi import mới từng39model từ GLB pristine/decoded đã kiểm hash. Kết quả:23model nguồn có thay đổi theo các tiêu chí công bố;12geometry hoặc chọn/bỏ component nguồn,20shader/material,1rig. Các nhóm chồng nhau nên không cộng thành33.16model không phát hiện thay đổi ở ba tiêu chí này. Không tính object placement/scale, instance hay pose animation. Pixel-only texture changes chưa được đo riêng nên đểnull; hai face atlas khai riêng. Report đầy đủ với hash/model baseline tại `packaging/metadata/MODEL_MODIFICATION_COMPARISON.json`. File scene được audit không thay đổi hash.

Gói asset chuẩn bị chỉ39model+1sky,39GLB nguyên bản và36GLB decoded khác byte. NSX/mansion/modern-house dùng trực tiếp file gốc, không tạo bản trùng. Model đã chỉnh nằm trong native.blend; GLB gốc/decoded được giữ pristine. `package_release.py` chỉ tạo ZIP sau khi được chỉ định native.blend và qua gate nguồn5b,1080×1920/24fps/599frame,rig/camera bake1–599,sourceactions vàtexturepacked. Probe no-bake đã được thử và bị gate từ chối đúng. Source repository Python không đóng vào asset artifact; source GitHub được dẫn riêng.
