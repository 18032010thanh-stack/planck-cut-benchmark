# S19/S21 — housing, mái, kính, bối cảnh và các điểm tựa

Ngày bổ sung: **2026-12-14, Asia/Bangkok**. Phạm vi: actual G410/G456, H410/H456/H466, source đúng frame và geometry của E46 có giấy phép. Không chạy Blender hoặc tạo ảnh local.

**Kết luận:** đã xác định một lỗi cấu trúc cụ thể: housing cũ tự che toàn bộ recess trong S21. Candidate mới chỉ kiểm chứng khả năng nhìn thấy một khoang lõm thật trên cùng một assembly cố định. Nó không giải quyết hoặc công nhận camera, vị trí recess, silhouette nguồn, vật liệu hoặc chuyển động đã đạt.

## 1. Bằng chứng và nguồn chính xác

`ACTUAL_EVIDENCE_LOCKS.json` chứa hash PNG, receipt, camera, geometry/material revision và các lần xem VideoTool. Các ảnh nguồn vẫn ở vùng phân tích riêng; thư mục QA này không chứa pixel tham chiếu.

| Bản | Commit / run | Frame đã kiểm | Native |
|---|---|---|---|
| G | `33c333e0321d4af6748cdf200135451bd624a9bc` / `49173772206` | 410, 456 | 720×1280, Cycles32 |
| H | `32db8c57e7504fdb5ba210d3fb77ad794262f3d9` / `49174104829` | 410, 456, 466 recovery | 540×960, Cycles24 |
| Nguồn | SHA256 `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92` | 410/24, 456/24, 466/24 giây | 1080×1920, 24 FPS |

Nguồn được xem đúng một frame mỗi cửa sổ qua `sediment://file_00000000db708206a40e5162d00c23dd`, resolution1080×1920. H466 là holdout theo thời gian; native camera của nó giống H456, vì vậy không phải góc nhìn 3D độc lập thứ ba.

G và H cùng có `V01_CABIN_OBSERVED_OVERHEAD_R12_MATTE_MATERIAL` và `V01_CABIN_NATIVE_UPPER_FRAME_TRIM_R12G`. Camera, transform xe, housing parameters và trim hash trùng nhau. Không được quy lỗi H cho việc thiếu các sửa G.

E46 gốc: `road-bmw-m3-e46.glb`, SHA256 `8f35afdd3e228adbd98364ed56e242ab590788429d417cd873ca048f132bff5e`, CC-BY-4.0. Attribution/manifest đang có được giữ nguyên. Helper mới không tải asset, không đổi source mesh, không có texture nguồn hoặc AI.

## 2. Root cause đã xác định: recess nằm sau mặt housing

`audit_cabin_rays.py` tái dựng các triangle gốc từ đúng GLB, loại đúng driver-window island đang mở, thêm lining, trim và overhead bằng các hàm geometry đang dùng. Nó không gọi bpy và không tạo render.

| Camera actual | Recess cũ, 40 centroid | Vật đầu tiên chắn tia | Độ sâu chắn |
|---|---:|---|---:|
| G410 | 40/40 nhìn được theo geometry | Recess | 0 |
| G456 | 0/40 nhìn được | `V01_CABIN_OBSERVED_ROUNDED_HOUSING` | 34,588–53,352mm trước recess |

Native G456/H456/H466 cũng cho thấy một oval trơn ở vùng này, trong khi nguồn có chi tiết tối trên mặt housing. Thay roughness không thể làm lộ một miếng bị geometry của chính housing chắn. QA overhead cũ đã kiểm mái/kính/lining nhưng bỏ sót self-occlusion này.

Điều đó không chứng minh mọi dark mark nguồn là cùng một lỗ. Hai tâm vùng tối đọc xấp xỉ tại source410=(408,443), source456=(743,229), sai số đọc khoảng10px, tạo hai tia cách nhau **39,570mm** trong camera hiện tại. Midpoint hai tia chiếu về (438,944;474,614) và (712,598;180,196). Sai số lớn hơn độ chắc chắn đọc điểm; có thể sai identity hoặc camera chưa khớp. Không ép hai điểm thành một phép triangulation chính xác, không thêm hai recess để làm vừa hai ảnh.

## 3. Phân loại bề mặt: không dùng mái để bù bối cảnh qua kính

Các kết quả dưới đây là hit hình học theo đường truyền. Fresnel có thể đóng góp phản xạ khác lên cùng pixel; đây không phải pass object-ID hoặc radiance native.

| Frame / pixel1080 | Kết quả geometry | Hệ quả phạm vi |
|---|---|---|
| 410 / (100,500) | Lining gốc được dẫn xuất từ roof | Nội thất thật; giữ geometry và material G |
| 410 / (150,100) | Window border gốc | Không phải housing hoặc building |
| 410 / (900,150), (900,500) | Windshield rồi shell building | Không sửa lining để đổi mảng nhìn qua kính |
| 410 / (820,750) | Inner roof rail trim G | Giữ trim đã chứng minh theo source triangles |
| 456 / (200,200), (200,500) | Lining | Không phải sky/roof hở |
| 456 / (1000,100), (1000,350) | Windshield; tia cao hơn near-wall hiện có | Mảng kiến trúc xa còn OPEN riêng |
| 456 / (1000,600), (1000,750) | Windshield rồi near-wall | Tường ngoài, không phải housing |
| 456 / (800,800) | Inner rail trim | Không bóp A-pillar theo silhouette actor |

Near-wall gốc có mặt X=5,45m và đỉnhZ=4,616m. Tia S21(1000,100) cắt mặt ấy ởZ=6,521m; S21(1000,350) ởZ=5,164m. Cùng hai điểm này nằm ngoài frame S19. Vì vậy một góc tường đã khớp ở S19 không khóa toàn bộ phần cao của building trong S21. Candidate không đổi wall, roof hoặc camera để che giới hạn này.

Các vùng 410(300,1250) và 456(300,1260)/(300,1320) là interior gốc nhưng bị thân/cánh tay actor che nhiều trong nguồn. 410(450,900) và456(550,1000) phần lớn là building ở sau actor. Không thu/phóng ghế hoặc đổi camera chỉ vì native chưa có nhân vật làm lộ các vùng đó.

## 4. Điểm tựa và quan hệ wheel–sill–camera

`CABIN_SURFACE_RAY_AUDIT.json` giữ14 projection từ native surface candidates, có object, triangle, tọa độ, normal và camera actual. Các điểm này là surface witnesses, chưa là pose/anatomy PASS.

| Surface | Tọa độ car-local m, làm tròn | Native witness |
|---|---|---|
| Driver cushion | (0,344999;0,076086;0,405000) | Object200, triangle680 |
| Driver back | (0,344827;0,283364;0,748723) | Object200, triangle553 |
| Rim phía +X | (0,502466;−0,420398;0,957292) | Object186, triangle875 |
| Rim phía −X | (0,188192;−0,420578;0,957658) | Object186, triangle26 |
| Driver sill/forearm | (0,825388;−0,099889;0,837012) | Object12, triangle156 |

Locator `driver_seat` cao hơn cushion khoảng75mm có thể là tâm pelvis, không được tự dịch xuống surface. Mép cửa nhìn trong ảnh cũng không đồng nhất với forearm query point. S21 một phần rim ở ngoài frame; cushion phần lớn nằm ngoài hoặc bị actor che. Không dùng các mốc mơ hồ đó để đổi ghế, wheelbase, steering hoặc camera. Candidate giữ toàn bộ native contact và registry hiện tại.

## 5. Candidate cố định và phạm vi sửa

Module: `car_references/video01/cabin_housing_visibility_refinement.py`.

- Giữ tâm, orientation và analytic envelope cũ. Phần vai/lưng vẫn là ellipsoid cũ; mặt phía camera được cắt vào bên trong thành một dome nông có opening, thành khoang và đáy thật. Không có mặt opaque phủ qua opening.
- Một recess, opening9,6×11,6mm, sâu0,8mm. Đây là prior cấu tạo vật lý cho canary; chưa đo được độ sâu thật từ nguồn.
- Giữ quy ước tâm theo trục dài của recess cũ, không fit qua hai dark mark chưa xác định identity.
- Rear seam dùng lại đúng vertices/faces/material cũ. Housing/recess/support dùng lại material slots G, không sửa shader nodes, ánh sáng hoặc exposure.
- Support giữ đường đi chính và radius9mm; đầu trên nối vào centerline pad gốc tại (0,060;−0,248879;1,266607)m, chỉnh bend lân cận để tạo một phần thể tích giao thật. Đầu dưới vẫn ở trong housing. Chưa công nhận support silhouette đã giống nguồn.
- Chỉ ẩn bốn object authored cũ: rounded housing, lower rim, dark recess và curved support. Giữ nguyên narrow roof pad, nguồn E46, lining, trim và mọi object khác. Thêm đúng ba mesh mới, không có actor.
- Hàm geometry không nhận frame. Cùng một assembly dùng tại393–422 và456–474. Frame ngoài scope là no-op trước khi import bpy.

### Số học đã kiểm; chưa phải hình ảnh đạt

`HOUSING_VISIBILITY_CANDIDATE_NUMERIC.json` và script đi kèm chứng minh:

| Chỉ số | Kết quả |
|---|---|
| Housing | 1154vertices,1216polygons,2304triangles; tất cả2368edges có đúng2face, winding nhất quán |
| Metric envelope | Mọi vertex nằm trong ellipsoid gốc; normalized radius tối đa1,0000000000000033 do floating point |
| Dịch biên chiếu housing410/456/466 | Tối đa1,159px ở1080×1920 |
| Recess floor nhìn theo geometry | 410:64/64;456:37/64;466:37/64centroid |
| Các centroid còn bị che ở456 | Bị mép/mặt khoang che theo góc nhìn; không tăng emissive để bù |
| Hai đầu support | Cùng điểm thể tích nằm trong support và pad/housing; các tia thoát±Z có normal hướng ra ngoài |
| Source/camera/world/contact mutations | 0 |

Tâm đáy candidate chiếu410≈(455,494;484,027),456≈(710,117;217,103). So với hai vùng tối nguồn chưa xác định identity, residual vector lần lượt (+47,494;+41,027) và(−32,883;−11,897)px. Các residual này được giữ công khai. **Không gọi candidate là fit vị trí recess.** S19 housing vẫn có khác biệt độ dày/silhouette đọc được; canary này không được gán PASS toàn cụm.

## 6. Hook và guard native bắt buộc

Root hook sau hai hook overhead và inner trim, trước export metadata/title:

```python
from .cabin_housing_visibility_refinement import refine_cabin_housing_visibility
receipt['cabin_housing_visibility'] = refine_cabin_housing_visibility(frame, vehicle)
```

Thêm scene key `cabin_housing_visibility_refinement_json` vào danh sách export diagnostics nếu cần. Không đổi registry/contact API.

Native helper bắt buộc kiểm geometry cũ khớp generator, geometry mới khớp float32 native, pad cũ nguyên vẹn; hash geometry/transforms/topology/UV/material-slot của các object cũ không đổi; camera và lights không đổi; chỉ đúng bốn object đổi hide_render. Sau đó raycast mesh evaluated thật qua tất cả mesh xe đang được render, kiểm ít nhất16/64 floor centroid nhìn được. Guard này chỉ xác nhận visibility, không xác nhận nguồn/ánh sáng/appearance. Các ray khác kiểm hai đầu support cùng nằm trong hai solid tương ứng. Không dùng `Scene.ray_cast` để tránh nhầm hide_render với viewport visibility.

Các native guards này **chưa chạy**, chỉ được chạy trên GitHub. Nếu fail, giữ artifact/trace để sửa nguyên nhân, không hạ guard để gọi pass.

Canaries **410/456**, temporal holdout **466**. So trực tiếp với source và G/H ở cùng timestamp/resolution; cần xem hình khối, recess visibility, rim, support, self-shadow, nhiễu và thứ tự che khuất. Không suy từ số centroid thành %tương đồng. Sau canary mới quyết định sửa tiếp hoặc bảo toàn.

## 7. Reproduction và giới hạn còn mở

Chạy từ root repo, chỉ Python/NumPy:

```sh
python -m car_references.qa.cabin_r12.audit_housing_visibility_candidate
```

Script dùng camera/PNGhash trong `ACTUAL_EVIDENCE_LOCKS.json` và đúng GLB có giấy phép. GLB phải được fetch theo manifest đã có; không tải bản khác. Decoder `qa/fit_v01_s24_debris_numeric.py` và các helper nguồn đã tracked; `FROZEN_FILES.json` kê dependency hashes. Các script đọc artifact/reference cần đúng bytes theo locks; không có reference pixels trong Git.

Camera micro motion/parallax được tách trong `H404_463_MICROMOTION_ADDENDUM.md/.json`. Camera, recess identity/position, support silhouette, housing appearance, building qua kính, anatomy và contact actor đều OPEN. Không thực hiện local Blender, không dispatch runner, không sửa environment/common/registry/infra, không cộng vòng QA toàn video, không đưa candidate thành final.
