# Bổ sung H404–463: chuyển động nhỏ/parallax của nguồn S21

Ngày: **2026-12-14, Asia/Bangkok**. Đây là addendum riêng; không sửa hai file QA H404–463 đã frozen.

| Bản gốc được bổ sung | SHA256 giữ nguyên |
|---|---|
| `V01_R12H_F0404_F0463_MOTION_QA.md` | `c9884cf6f001e2dcaf4aa71722a3aac7fff1333f2b3201f0c2cee52e86bd4d86` |
| `V01_R12H_F0404_F0463_MOTION_QA.json` | `896010f077d168fd86f05e9320d97be69d6b14f74b1b94e1e64e649a765d4ad0` |

**Kết luận preview cũ vẫn đúng:** không thấy pop/slide lớn hoặc chuyển cảnh sai trong60frame404–463 đã xem. Tuy nhiên, kết luận đó không xác nhận camera nguồn đứng yên ở mức pixel. Việc native giữ camera cố định là dữ liệu của H; nó không chứng minh nguồn cũng như vậy.

Nguồn456 và466 được xem đúng timestamp bằng VideoTool ở1080×1920. F466 nằm ngoài coverage gốc404–463 và được dùng ở đây như nghiên cứu tiếp nối, không hồi tố thành60frame coverage khác. Source video SHA256 vẫn là `f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92`. PNG456 SHA `317b3608636a00418e3a15ef387d6241cf12c13aab4d1a123e836396bdd700e8`; PNG466 lưu từ image block VideoTool SHA `40de228c1778aca62cb977dd4231bf2dfb905d8f85348dd51dc2847a3cbcecf6`. Metadata lượt xem trong `ACTUAL_EVIDENCE_LOCKS.json`; pixels không được đóng gói vào QA/public repository.

`measure_source_patch_motion.py` chỉ tính association dịch chuyển2D bằng normalized cross-correlation trong vùng±60px. Không fit camera, không đổi production. `SOURCE456_466_PATCH_DIAGNOSTIC.json` giữ rectangles, score và vùng near-peak; đây không phải confidence interval thống kê.

| Patch nguồn456→466 | Dịch chuyển tốt nhất1080px | NCC | Giới hạn |
|---|---:|---:|---|
| Housing upper shoulder | (−3,+30) | 0,9465 | Biến thiên gần rõ; edge/shape association chưa thành vertex identity |
| Housing recess region | (−13,+11) | 0,8128 | Score thấp hơn, gần title; chưa là3Dpin |
| Roof material phía trái | (+6,+9) | 0,9812 | Near-peakdx5..7,dy6..11; texture patch, không phải rigid corner |
| Far wall | (−1,+1) | 0,9705 | Gần tĩnh ở vùng đã đọc; chưa khóa absolute optics |
| Side rail | (−48,−18) | 0,9581 | Ambiguous: dx−60..−29,dy−24..−8; không dùng làm camera pin |
| Door top | (+16,−7) | 0,9630 | Ambiguous: dx2..18; không dùng làm camera pin |
| Upper rim | (−13,0) | 0,9864 | Đường cong/cạnh có aperture ambiguity; chưa là3Dvertex |

Near patches đổi nhiều hơn far-wall patch. Điều đó cần điều tra chuyển động nhỏ/parallax; riêng hai frame và association này không tách được camera motion, object motion và compositing. Native H456/H466 có cùng camera và vehicle transform. Không gọi sự khác biệt đó là pop môi trường hoặc tự bịa motion path.

**Camera motion giữ OPEN.** Trước khi tạo candidate camera, cần ít nhất ba near-landmark độc lập, xác định feature identity rõ ở nhiều frame, cùng far-wall track; báo uncertainty/occlusion và kiểm cùng metric wheel–sill–roof. Các patch texture hiện tại không tự đáp ứng điều kiện này. Không ghép camera candidate vào sửa housing. Một assembly fixed được kiểm visibility riêng; residual vị trí và parallax vẫn công khai.

Không đổi coverage60/60, không thêm vòng QA toàn video, không sửa source/render. Addendum có JSON tương ứng để root theo dõi trạng thái mà giữ ổn định hash của QA gốc.
