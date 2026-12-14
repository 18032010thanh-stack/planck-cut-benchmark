# R12Q — Kiểm định actual component: mảng sáng rộng trên sơn xe sạch

**Trạng thái: đã phân tích dữ liệu render thực tế; chưa đạt visual pass.** Không sửa sơn, ánh sáng, camera, hình học hoặc compositor. Không render thêm và không chạy Blender cục bộ. Đây là kiểm định hai canary F181/F290, không tăng số vòng kiểm định toàn video.

## Kết luận có thể sử dụng để quyết định bước tiếp theo

Mảng nhạt rộng trên hood đã có từ **phản xạ bóng nhận ánh sáng môi trường trước glare**. Glare khuếch đại mảng này, nhưng không phải nguyên nhân duy nhất. Điểm lóe nhỏ hướng về mặt trời là một thành phần riêng; cộng năng lượng toàn hood khiến điểm lóe đó lấn át kết luận về phần rộng của bề mặt.

Trong vùng hood nhìn sáng, nhạt màu ở native PNG và có tia phản xạ lệch hướng SUN trên 10°, WORLD cung cấp **93,20% tại F181** và **87,27% tại F290** năng lượng scene-linear Y. Phản xạ glossy chiếm **97,86%** và **91,65%**. Đây là hai phân rã biên độc lập: không nhân các phần trăm này để suy một pass “WORLD × coat”. Các bảng AOV chỉ chứa native ở thư mục `clean_paint_r12/actual_q` cho thấy dải sáng còn rõ ở WORLD marginal và trước glare.

Các pass hiện tại gộp phản xạ nền và coat. **Chưa xác định được một tỷ lệ coat phải giảm**, cũng chưa chứng minh đổi một thông số BRDF chung sẽ phù hợp mọi góc. Sai khác hình thể, camera và bố cục vật thể phản chiếu vẫn tồn tại giữa nguồn và render; không được dùng kết quả AOV này để gọi model/intake/camera đã đạt hoặc dùng biến dạng xe để che sai khác ánh sáng.

## 1. Nguồn dữ liệu và tính toàn vẹn

| Mục | F181 — S08 | F290 — S15 |
|---|---|---|
| Frame / thời gian nguồn | 181 / 7,541666667 s | 290 / 12,083333333 s |
| Native | 720 × 1280, Blender 4.3.2 | 720 × 1280, Blender 4.3.2 |
| Receipt artifact | `car-receipts-49183610489-1-v01-002-000181-000181` | `car-receipts-49183610489-1-v01-005-000290-000290` |
| SHA256 component receipt | `2cfa91952cdeafd74749a94d60bb64e9a2dac7020f02d6ad1f534526ba8606a2` | `efa758a9e1b2966b4a966062e741b132ca177002e1d1da676c86ff0e3d316ccf` |
| Motion blur | Giữ bật như production | Giữ tắt như production |

Cả hai thuộc source `6682b411b5e07eb15c18cf05691506623e4081b4`, run `49183610489`, attempt 1. Root đã xác minh SHA/CRC của archive. Processor kiểm lại SHA, kích thước và header của 26 EXR FLOAT32 RGBA ZIP, bốn sidecar và fingerprint phục hồi production. Mọi pass được ghi trong **cùng render beauty**, không phải render nối từ các phiên bản khác nhau. Toàn bộ 26 pass RGBA đều hữu hạn. Composite, view, camera, nguồn sáng và vật liệu được bảo toàn.

Đã tái sử dụng nguyên processor `analyze_native_components.py`, SHA `43c0c4ae6a5988be4a24ebc54cf49ec485fc2b9c6f07f3b7e0c0a932af5053cf`; không viết decoder mới. Decoder FFmpeg đã kiểm bằng fixture HDR, giữ giá trị âm, lớn hơn 1 và thứ tự G/B/R/A. Supplement xác minh lại SHA của 52 cache float đã giải mã trước khi đo không gian. Dữ liệu đầy đủ nằm trong [F181_COMPONENT_ANALYSIS](clean_paint_r12/actual_q/F000181_COMPONENT_ANALYSIS.json), [F290_COMPONENT_ANALYSIS](clean_paint_r12/actual_q/F000290_COMPONENT_ANALYSIS.json) và [SPATIAL_COMPONENT_ANALYSIS](clean_paint_r12/actual_q/SPATIAL_COMPONENT_ANALYSIS.json).

Nguồn tham chiếu đã được xem trực tiếp bằng VideoTool tại đúng hai timestamp trên. SHA video nguồn: `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. Reference chỉ dùng để đối chiếu riêng, không tạo mask, shader, texture hay geometry.

## 2. Công thức và giới hạn mask

Tái dựng radiance từ các pass:

`DiffuseColor × (DiffuseDirect + DiffuseIndirect) + GlossyColor × (GlossyDirect + GlossyIndirect) + TransmissionColor × (TransmissionDirect + TransmissionIndirect) + VolumeDirect + VolumeIndirect + Emission + Environment`.

Tổng được so với **Noisy Image**. Combined đã denoise là phép so riêng. WORLD/SUN/OTHER cũng là một phép phân rã riêng, không cộng vào tổng BSDF. Công thức và Lightgroup có nguồn primary Blender 4.3.2 tại [SOURCE_INDEX](clean_paint_r12/analysis_primary/SOURCE_INDEX.json), gồm `cycles_film_read.h`, `cycles_film_light_passes.h` và `cycles_pass.cpp`. Relative RGB L1 của phép tái dựng BSDF trên hood là `1,0877e-7` / `1,1411e-7`; lightgroup là `5,3554e-8` / `8,2557e-8`. Sai số nhỏ này hỗ trợ việc diễn giải các phần năng lượng. Sai số toàn ảnh cũng được báo, không mặc định mọi transparency/boundary đều tái dựng tuyệt đối.

Paint core dùng material Cryptomatte RGB ≥ 0,99 và alpha Combined ≥ 0,99; không nhầm alpha của pass đóng gói với coverage. Hood chọn Position thực tế nằm trong 693 triangle native, sai số mặt tối đa 5 mm, loại contact face 5479.

| Mask | F181 | F290 |
|---|---:|---:|
| Paint core | 58.696 px | 53.542 px |
| Vị trí trong bounds hood trước kiểm mặt | 23.856 px | 20.213 px |
| Hood core đạt kiểm mặt | 5.339 px | 17.310 px |
| Pixel bị loại sau kiểm mặt | 18.517 px | 2.903 px |

F181 có motion blur: Position là mẫu đầu không lọc, còn mesh receipt ở thời điểm trung tâm và Normal đã được lọc. Vì vậy mask F181 thưa; tỷ lệ phần trăm diện tích của mask này **không phải tỷ lệ toàn hood**. Giữ nguyên ngưỡng 5 mm thay vì nới để có nhiều pixel. F290 ổn định hơn: median khoảng cách mặt khoảng `2,25e-8 m`. Các ảnh mask công khai giúp nhìn rõ pixel được chọn và pixel bị loại.

## 3. Phân biệt điểm lóe và dải sáng rộng

Hood tổng thể có glossy Y 99,09% / 94,84%; SUN Y 66,32% / 71,57%. Không dùng hai tổng này để kết luận cả hood sáng do SUN: chỉ một vùng rất nhỏ đạt radiance cực cao đã chi phối tích phân.

Glint candidate của processor yêu cầu Y tuyến tính ≥ 1, góc tia phản xạ tới SUN ≤ 2° và tỷ phần SUN ≥ 75%. Nó có **9 px ở F181, 89 px ở F290**, nhận 98,28% / 98,84% năng lượng từ SUN. Đây là điểm lóe có lời giải theo hướng phản xạ thực của scene; chưa phải bằng chứng điểm lóe khớp vị trí hoặc độ mạnh trong reference. Cone 2° là tiêu chí chẩn đoán, không phải ranh giới vật lý của lobe GGX.

Ngưỡng “bright low chroma” tuyến tính cũ Y ≥ 1 và minRGB/maxRGB ≥ 0,4 chọn 0 px ở F181 và 44 px ở F290. Nó bỏ sót màu ấm bị AgX nén thành hồng/trắng. **Không được diễn giải con số này là “không có mảng trắng”.** Supplement vì thế công khai một ROI theo native PNG: encoded-sRGB weighted Y ≥ 0,65, minRGB/maxRGB ≥ 0,65, cùng mask hood và góc phản xạ > 10°. Ngưỡng này mô tả một vùng để đo, không là metric chất lượng hoặc thị giác chuẩn hóa.

| Vùng nhạt rộng, ngoài 10° | F181 | F290 |
|---|---:|---:|
| Pixel đo | 2.200 | 2.110 |
| WORLD / SUN / OTHER, phần năng lượng Y | 93,20% / 6,80% / 0,00015% | 87,27% / 12,73% / 0,00114% |
| Glossy / Diffuse | 97,86% / 2,14% | 91,65% / 8,35% |
| Median Y tuyến tính trước glare | 0,6947 | 0,6690 |
| Median góc phản xạ tới SUN | 21,53° | 14,10° |
| Glare: ΔY / Y đầu vào, cùng mask | +28,17% | +22,85% |
| Pixel đã nhạt trước glare theo cùng tiêu chí hiển thị | 2.129 / 2.200 = 96,77% | 1.956 / 2.110 = 92,70% |
| Denoise: ΔY / Noisy Y, cùng mask | −6,70% | +0,176% |

Ma trận độ nhạy 27 lựa chọn mỗi frame đã lưu trong JSON. Khi thay hai ngưỡng hiển thị từ 0,60 đến 0,70 và giữ loại cone 10°, WORLD vẫn là 92,45–93,66% ở F181 và 85,91–88,25% ở F290. Glossy vẫn là 97,57–98,15% và 90,30–92,82%. Cone 20° để lại một tập nhỏ hơn và khác bề mặt; F290 có thể còn 94–567 pixel, nên không đánh đồng các mask nhỏ đó với toàn dải sáng. Không chọn một ngưỡng sau khi thấy kết quả để che sự phụ thuộc của mẫu.

## 4. Glare, denoise và màu hiển thị

Actual compositor là `Render Layers → Exposure 0 → FOG_GLOW → Composite`, threshold 1,7, mix 0, quality HIGH, size 7. Input glare bằng Combined byte dữ liệu; không có biến đổi trung gian ẩn. Trên toàn hood được chọn, glare tăng Y 72,62% / 69,94%, nhưng phần lớn mức tăng tập trung ở glint rất mạnh. Trên phần rộng, mức tăng chỉ còn 28,17% / 22,85%; khi lấy toàn hood ngoài 20°, còn khoảng 3,33% / 3,82%.

Bảng trước/sau glare từ EXR chứng minh mảng rộng vẫn tồn tại trước hiệu ứng. Vì vậy giảm glow có thể thu hẹp vùng lóe, nhưng chưa giải quyết phần phản xạ môi trường. Denoise không tạo mức tăng sáng tổng thể đủ giải thích dải rộng; tại F181 nó giảm tổng Y trên mask đo. Đây không phải tuyên bố mọi nét nhỏ sau denoise đều đúng.

Preview dùng đúng AgX, Medium High Contrast, sRGB, exposure 0, gamma 1 và config đã kiểm từ Blender 4.3.2; nguồn/config hash đối chiếu tại [R12F sky pipeline audit](V01_R12F_S16_SKY_PIPELINE_AUDIT.md). So preview của actual glare output với native PNG trên hood: mean absolute RGB khoảng 0,00191, max dưới 0,00681. Có dither và khác biệt xử lý float nên không khẳng định byte-identical. Mọi phép đo năng lượng vẫn dùng scene-linear EXR, độc lập preview này. Không cộng các tile WORLD/SUN sau AgX vì phép hiển thị phi tuyến.

## 5. Scene graph và normals: nguyên nhân đã tách được

**Lỗi SUN/Nishita cũ không còn là lời giải cho Q.** Cả hai physical Nishita đều `sun_disc=false`. Hướng lấy từ RNA và SUN matrix khớp trong `8,19e-6°` ở F181, `1,66e-5°` ở F290; Vector input không bị mapping khác. [PHYSICAL_SKY_GRAPH_FACTS](clean_paint_r12/actual_q/PHYSICAL_SKY_GRAPH_FACTS.json) chứa phép đối chiếu. OTHER có năng lượng không đáng kể trên mask nhạt rộng; không đổ lỗi cho emissive solar mesh hoặc headlamp chỉ từ độ sáng của ảnh.

Tuy vậy, **môi trường nhìn thấy và môi trường được phản xạ vẫn khác nhau**:

- F181: nhánh không-camera dùng `S08 physical Nishita aligned to actual SUN → Low sunset sky lighting`, strength 0,4. Nhánh mây/gradient nhìn thấy qua camera không đi vào physical background đó. Phản xạ môi trường vì thế thiếu cấu trúc mây của bầu trời đang thấy và tạo một dải rất trơn. Đây là sự khác biệt graph có thể kiểm lại, không chỉ suy từ PNG.
- F290: nhánh chiếu sáng dùng HDR cap 1,2, warm tint, trộn Nishita 22%, multiplier S15 `(2,47, 1,90, 1,216)` rồi Background strength 0,42. Camera dùng bầu trời teal/mây và halo khác. Hai recipe không có cùng chi tiết góc và radiance. AOV chỉ rõ nhánh WORLD có vai trò lớn; dữ liệu chưa xác lập một scalar giảm sáng tối ưu.

Reference F290 còn có phản chiếu cây rõ trên hood; native có dải mịn hơn nhiều. Vị trí cây, hình hood và camera cùng quyết định chi tiết phản chiếu, nên không suy mọi khác biệt đó là một lỗi màu vật liệu. Source F181 cũng có highlight mềm riêng trên hood; mục tiêu không phải loại toàn bộ phản xạ.

Native paint graph chỉ là Principled nối Surface, Base Color `(0,62, 0,006, 0,008)`, metallic 0,36, roughness 0,18, coat 0,48, coat roughness 0,12. Không có emission, bump/normal texture hoặc node màu trắng được nối vào paint. Pass Emission/Transmission/Volume bằng 0 trên paint core. Median lệch Normal pass với mặt triangle hood gần nhất là 1,97° / 2,28°; trên mask nhạt rộng là 1,78° / 1,47°. Có 4 / 11 pixel >90° trên toàn mask hood; face IDs đã ghi để kiểm boundary/motion riêng. Không sử dụng những outlier đó làm bằng chứng toàn hood bị đảo normals, và không thay normals để làm mất phản xạ hợp lệ.

## 6. Hành động được đề xuất, chưa triển khai

Ưu tiên kiểm soát **trường sáng phản xạ môi trường và sự nhất quán của sky graph** theo từng scene, giữ SUN đã căn đúng, geometry, camera và nguồn sáng có bằng chứng. Cần đối chiếu cả dải hood, cửa và vật liệu môi trường để tránh đạt một ROI bằng cách làm tối toàn ảnh. Không tiếp tục sửa exposure, ngẫu nhiên giảm coat hay triệt phản xạ kính/paint.

Nếu root cần quyết định thay BRDF sau khi kiểm world branch, dùng một thử nghiệm native giới hạn đúng F290, chỉ thay một yếu tố material và giữ scene khác tuyệt đối. Thử coat=0 chỉ là kiểm độ nhạy của một shader phân lớp; hiệu số không phải “coat pass” thuần vì nó đồng thời đổi lượng ánh sáng tới lớp dưới. Actual 26 pass hiện tại chưa cung cấp coat/base separation. Không cần render lại toàn video để giải quyết câu hỏi đó.

Sai khác bumper/intake, độ rộng splitter, optics và góc nhìn ghi nhận trên source/native vẫn là các hạng mục hình học/camera riêng. Báo cáo này không đóng các gate đó. Chưa có shader candidate được tạo; chờ root đọc và quyết định phạm vi tiếp theo.

## 7. Phân phối bằng chứng

Public commit chỉ chứa báo cáo, code QA, dữ liệu số và bảng **own-native/AOV/mask**. Hai bảng `SOURCE_NATIVE_COMPONENTS` có pixel reference nằm ngoài repository tại `evidence/r12q/paint_components_private`; manifest liệt kê hash và đánh dấu cấm public commit. Không đưa source crop, frame gốc hay reference audio lên Git. Generator có guard từ chối private preview directory nằm trong production repository.

Danh sách file public cố định và SHA nằm trong `clean_paint_r12/actual_q/ACTUAL_Q_PUBLIC_FROZEN_FILES.json`. Mọi filename chứa `SOURCE_NATIVE_COMPONENTS` là bằng chứng riêng bị loại, không phải deliverable production.
