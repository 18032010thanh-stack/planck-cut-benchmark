# S19 — camera nhìn cạnh rim và chuyển động camera còn thiếu

Ngày: **2026-12-14, Asia/Bangkok**. Trạng thái: **candidate để kiểm trên GitHub; chưa có native render của camera mới, chưa đạt hình ảnh hoặc chuyển động**.

## Bằng chứng và nguyên nhân

Đã xem source đúng F401/F410, sau đó F418/F422; đối chiếu actual R13 F401 và W F410. PNG hai lần native đều bind đúng SHA với receipts. W410 và R13 F401 có camera giống nhau hoàn toàn, cùng producer housing/trim. Đây là lỗi trong camera đang được dùng, không phải đọc nhầm bản render cũ.

| Bản actual | Source commit / run | Frame | PNG SHA256 |
|---|---|---:|---|
| R13 | `2e08be8296743076966b79fed4ead8dcd316d611` / `49221066081` | 401 | `c0ab66d291bfdaaad23f6edb6990b54ac003843c1389a53afa1fb16bedaa0180` |
| W | `04d4b51599271cf09eeb7bd2e16c6c85f419ca27` / `49195323633` | 410 | `56e7c05cfe321a9a9dd3e6d5f4e1bcac08d6f2eece661e7c61f65d889a0cd064` |

Source V01: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`, 1080×1920, 24fps, frame zero-based. GLB E46 được đọc thực tế và kiểm SHA `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`. Phép chiếu thuần Python khớp matrix native F401 với sai số phần tử lớn nhất **1.863×10⁻⁷**.

Rim/column là `Object_186` (`Momo_leather`); gear là `Object_192` (`Plastic_int_matt`). Không lấy actor anchor làm tâm wheel. Hai điểm X cực trị thật của rim cùng có Y≈−0.370643m, Z≈0.884175m; anchor Y=−0.4425m không biểu diễn mặt rim.

Fit torus trên 177 vertices thuộc nửa trên rim cho tâm xấp xỉ `(0.345355, −0.364102, 0.869511)`m, normal `(0, 0.916073, 0.401011)`, rake trục **23.64°** trên phương ngang. Median residual≈0.54mm, p95≈1.52mm, tube radius≈17mm. Trục từ cụm đầu shaft tới tâm fit nghiêng≈20.15°. Đây là phép đo một mesh có độ dày và hình dạng không hoàn toàn tròn, không phải CAD chính xác; chưa có bằng chứng cần thay rake/import hoặc xoay toàn bộ column.

Camera baseline `(-.48,-.50,1.09)` nhìn chỉ **2.39° khỏi mặt phẳng rim**, vì vậy hai nhánh rim gần chồng lên nhau. Camera candidate nhìn ở **7.96°** tại F401. Chỉ dịch camera về Y=+0.1m mà giữ target cũ làm gear đi từ x≈510 đến≈996px, housing từ x≈420 đến≈724px và housing bị nhìn cạnh. Phương án đó đã bị loại ở nghiên cứu số.

## Candidate camera và chuyển động có căn cứ

`video01/cabin_camera_r13.py` trả pose tuyệt đối cho **S19 F393–422**, giữ nguyên S21. Seed F401:

| Thuộc tính | Giá trị |
|---|---|
| Camera location | `(−0.574872, −0.567405, 1.004988)`m |
| Lens / vertical sensor | 27.499673mm / 36mm |
| Azimuth / pitch / local optical roll | 0.366210 / 0.010542 / −0.063453rad |
| Dolly theo optical axis | 0.0295371m mỗi9frame |
| Tốc độ / tổng quãng393–422 | 0.0787655m/s / 0.0951750m |

Nguồn có chuyển động phối cảnh: F401→410, đỉnh gear đi xuống khoảng38px trong khi đáy housing đi lên17px và bề ngang các vật gần tăng. Một fit XYZ tự do cho delta `(27.716,10.223,.012)`mm, chỉ lệch khỏi optical axis0.484mm. Vì vậy candidate dùng **một scalar dolly**, giữ lens, yaw, pitch, roll cố định. Không thêm zoom, orbit hoặc sửa vật thể theo từng frame.

Sai số lớn nhất của các dịch chuyển contour401→410 là **3.42px**, nằm dưới độ bất định đọc contour6–15px. Con số này chỉ kiểm mô hình chuyển động của các mốc; không phải điểm tương đồng hay nghiệm thu video. F393–400 sử dụng đoạn ngoại suy vận tốc không đổi ngắn qua wipe đang có; đoạn này cần kiểm native riêng.

| Mốc 1080×1920 | Baseline tĩnh | Candidate401 | Source401 | Candidate418 / source418 | Candidate422 / source422 |
|---|---:|---:|---:|---:|---:|
| Right rim tại y1000 | 840.74 | 895.38 | ≈895±12 | 916.04 / chưa lấy pin chắc | 921.25 / chưa lấy pin chắc |
| Đỉnh gear | 1750.66 | 1710.85 | ≈1706±6 | 1783.64 / ≈1778±6 | 1802.82 / ≈1799±6 |
| Đáy housing | 607.08 | 611.16 | ≈604±8 | 584.36 / ≈571±8 | 577.45 / ≈563±8 |

F418/F422 được dùng làm kiểm tra phép chiếu ở cuối shot, không đưa vào tối ưu dolly. Các điểm source vẫn là số đọc thủ công có độ bất định; file JSON giữ cả residual tốt và xấu.

Ray qua mesh thật tại seed F401 gặp windshield phía trước sau≈178mm, glazing phía passenger sau≈125mm và phía trên sau≈95mm; điểm phía dưới cách mặt native≈117mm. Các ray tương ứng ở F393/F422 cũng không đặt camera xuyên mặt cửa/kính. Đây là các witness về khoảng cách hình học, không phải chứng minh mọi va chạm/che khuất của scene hoặc optics Cycles.

## Những phần còn sai và không được gọi PASS

- **Housing:** contour trên trong source cao/dày hơn rõ rệt. Fit lower envelope không sửa được hình dạng này. Đáy housing ở422 vẫn sai≈14.45px. Không dịch hoặc squash housing để bù camera.
- **Pillar:** các ray qua body, window border và inner trim tại x850 cho dải baseline y718–792 và candidate y714–790; source đọc khoảng676–787. Tại x950, baseline774–852, candidate758–836, source≈728–839. Candidate cải thiện nhưng mép trên vẫn lệch30–38px. Phân biệt silhouette hình học với vùng tối/vật liệu trong native canary; không bỏ qua residual này.
- **Gear head:** projected left extent còn lệch≈16–19px. Cần kiểm silhouette thật và optics, không chỉ min/max vertices theo một ngưỡng Z.
- **Lower rim:** một phần bị tay/actor che. Candidate có đáy chiếu≈1453px tại401, thấp hơn khoảng48px so với số đọc yếu≈1405px. Chưa dùng điểm này để công nhận hình thể hoặc tương tác.
- **S21:** không áp camera delta S19. Góc nhìn này có crop/occlusion khác, cần các mốc và canary riêng. Chưa có bằng chứng sửa steering assembly sẽ giúp đồng thời cả hai shot.
- Chưa kiểm native candidate PNG, camera/glass/housing self-shadow, scene visibility, chuyển động thật trong movie, tiếp xúc tay/vô-lăng hoặc final resolution. Không chuyển số fit thành90%.

## Bàn giao để tích hợp

Trong nhánh `shot==19`, dùng các trường `location`, `target`, `lens`, `roll`, `shift_y`, `focus` từ `camera_pose(frame)` và lưu receipt revision/pose. Không sửa `environment.py` từ tác vụ nghiên cứu này. Geometry, world, ánh sáng, vật liệu và anchor không được thay trong module.

Canary có ích: **F401, F410 và F422** cùng source timestamp; nếu chúng xác nhận tiến bộ, kiểm đoạn nối393–422 ở tốc độ thật. Rerender chỉ S19 liên quan. Giữ nguyên các phần đã được nghiệm thu trước đó; ba camera canary thành công cũng chưa đủ nghiệm thu toàn cảnh.

Tái lập phép đo bằng `python -m car_references.qa.cabin_r13.audit_camera_candidate --asset <licensed-glb> --records <actual-R13-F401-frame_records.json> --native-png <actual-F401-PNG> --out <proof.json>`. Script chỉ đọc geometry/receipts, giải projection/rays và ghi số liệu; không import bpy, không chạy Blender và không tạo ảnh.

Các file public kèm theo: `CAMERA_CANDIDATE_NUMERIC_PROOF.json`, `W410_ACTUAL_BASELINE_PROVENANCE.json`, `audit_camera_candidate.py`. Source PNG, reference movies và private overlays giữ ngoài Git. Không có ảnh AI hoặc pixel nguồn được đưa vào asset/candidate.
