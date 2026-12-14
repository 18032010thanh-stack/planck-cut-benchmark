# Actual R13D — base IOR factor chưa giải quyết mảng hood nhạt rộng

Ngày: **2026-12-14, Asia/Bangkok**. **Cả ba PNG52/181/290 đã được xem đúng frame, đối chiếu source và B. Có thay đổi nhỏ nhưng hood vẫn nhạt rộng hơn source; không đạt hình ảnh hoặc chuyển động. Dừng hướng giảm tiếp coat/IOR.**

| Bản | Commit | Run | Yếu tố paint |
|---|---|---|---|
| B | `f24bc76649843667c93203403d6eed8040614b2c` | `49222482007` | coat0.12, base Specular IOR Level0.5 |
| D | `5868b5f35edd556f4e98f82bd76e2453ed03632f` | `49224353182` | coat0.12, base Specular IOR Level0.25 |

Profile nội bộ D vẫn mang tên `V01_R13C_CLEAN_PAINT_BASE_IOR_LEVEL_025`; bằng chứng actual là **run D phía trên**, không phải run C.

## Bind và phạm vi suy luận

Đã đọc/giải mã đủ26 EXR FLOAT32 native của F181, kiểm SHA/size/header của26 EXR và4 JSON bằng analyzer có producer pin đúng. Component receipt D SHA256 là `348acec11fde2f46d8672285016421b79aa28afc73b2ab8841330ce86a81a2b0`; producer SHA256 là `3e2c51c8762f9e9fca93014fe8280516f360f8ede025dfd8dfb97f4d4f4902f9`. Native PNG D181 SHA256: `a546fed177c8457e391d20decf88014719db8c6575de00a2a2ae69fab79a09be`.

Actual B/D giữ nguyên camera, lights, World, view/display, render, Cycles, compositor và body mesh fingerprints. Trong objects chỉ khác process pointers và ba paint material aliases. Native paint node graphs chỉ khác đúng input `Specular IOR Level`, từ0.5 sang0.25; các node/link còn lại khớp. Không dùng khác biệt tên profile làm bằng chứng thay đổi vật lý.

Có5339 hood-core pixels mỗi bản. Mask chung với Y/B/D loại mixed coverage, giữ vị trí cách tam giác hood trung tâm không quá5mm, loại vùng cách hướng phản xạ SUN dưới10°. Còn4711pixels; tập1423pixels vốn nhạt trong Y được giữ **cố định** cho mọi phép so sánh. Đây là pixel native đã đăng ký giữa các canary, không phải mask source hay điểm tương đồng.

## Actual component tại cùng1423pixels

| Đại lượng | Y | B | D |
|---|---:|---:|---:|
| Median luminance linear trước compositor | 0.608885 | 0.501980 | 0.470339 |
| Median luminance PNG đã encode | 0.736198 | 0.697189 | 0.683489 |
| WORLD / tổng light-group energy | 87.62% | 87.02% | 85.87% |
| Glossy / (diffuse+glossy) energy | 97.52% | 96.62% | 96.25% |
| Glossy direct / tổng glossy | 97.61% | 97.62% | 97.62% |

B→D giảm median linear **6.30%**, nhưng PNG chỉ giảm **1.96%**. Đây là mức thay đổi của vùng đo, không phải mức tiến bộ chất lượng. Source cũng có vùng phản xạ xám; lỗi còn lại là phạm vi, hình thái và tương quan màu/vật thể, không phải phải loại toàn bộ reflection.

Nguồn Glossy AOV gộp base dielectric, metallic và coat; chưa đo riêng năng lượng từng lobe. WORLD và BSDF là hai cách phân rã độc lập, không được cộng/nhân chúng thành một lobe giả. Position B/D khác tối đa≈22.4µm, Normal pass khác thành phần tối đa≈0.00217 do sampling/shading output; body geometry/normal fingerprint không thay đổi.

## Hướng nghiên cứu tiếp có căn cứ

Trong vùng nhạt, góc giữa shading normal và hướng nhìn có median **78.24°**, p05–p95 **75.25–81.06°**. Hướng phản xạ lý tưởng nhìn lên median20.51° và azimuth114.87° theo `atan2(Y,X)` world. Vì vậy giảm reflectance gần normal không loại được phản xạ ở góc xiên này. Công thức Fresnel của một mặt dielectric nhẵn cho median≈0.3325 ở eta1.5 và≈0.2905 ở eta1.3294; đây chỉ là kiểm nguyên lý, không dự đoán chính xác layered rough BSDF.

Đã đọc camera S08 mới `sunset_camera_r13.py` mà không chỉnh sửa. Trên **cùng world points/normals D**, candidate181 đưa median incidence78.24→78.14°, elevation reflection20.51→19.58°, azimuth114.87→122.59°. Nó gần như không giảm grazing của tập này, nhưng đổi phần bối cảnh được phản xạ. Chưa render candidate camera; không suy ra màu hoặc visibility mới từ phép chiếu số này.

Bước tiếp theo là kiểm field World theo cùng world direction: camera sky có palette/clouds riêng, physical sky dùng Nishita và cloud modulation; xác định mismatch chromaticity/radiance và phần bối cảnh phản xạ còn thiếu. Giữ các giảm năng lượng đã đo, kiểm các vật thể khác cùng scene và actual camera canary. Không giảm tiếp coat/IOR để ép hood thành đỏ phẳng, không tạo per-ray material hoặc reflector theo pixel.

## Hồ sơ kèm theo

- `ACTUAL_D181_PROBE_PROVENANCE.json`: producer/source/run, checksum và index26 EXR+4 JSON, restoration guards, paint graph diff.
- `B_D_HOOD_COMPONENT_AND_GRAZING_RESEARCH.json`: mask cố định, mọi quantile/energy, so sánh Y/B/D và incidence từ camera mới.

Source movies, source PNG và private triples không nằm trong Git. Không chạy Blender local, không thêm render ngoài native pass sẵn có, không dùng ảnh AI. **Visual pass=false; motion pass=false; quality percentage chưa được xác lập.**
