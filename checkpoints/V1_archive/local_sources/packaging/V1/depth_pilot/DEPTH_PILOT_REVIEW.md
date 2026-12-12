# Một pilot hậu kỳ theo depth 3D — V1 frame 287

## Kết luận quan sát

Candidate cải thiện rõ hai sai khác đã nhắm tới so với raw: bầu trời xanh ở các lỗ mái trở thành vùng trắng sáng có glow nhẹ, và phần sâu trong kho có lớp haze ấm hơn phần tiền cảnh. Nhân vật, màu áo và viền đen giữ nguyên. Khác với hai preset màu trước, hiệu ứng này gắn với khoảng cách và sky visibility của scene Blender thật.

Candidate đủ hữu ích để root cân nhắc phương pháp này cho các shot kho, nhưng chưa đủ điều kiện áp dụng toàn timeline. Nó không tạo được light shafts có bóng che hoặc tán xạ nhiều lần; các khác biệt architecture, camera, hình lỗ mái, xe và pose vẫn còn. Phần wall xa giảm contrast thấy rõ, cần xem native và chuyển động để kiểm có quá mù hoặc bị nhấp nháy cạnh mask không. Chưa áp dụng bất kỳ thay đổi nào vào builder, scene canonical, pipeline hậu kỳ hoặc video.

## Nguồn dữ liệu và cách làm

Mở trực tiếp packed `project/V1/evidence/release_r20/DREAM_HOUSE_V1.blend` bằng Blender 4.3.2, disable autoexec, không chạy embedded builder. Evaluate frame 287 bằng keyframe đã bake. Render Z, Mist và Object Index ở 360×640, Cycles CPU4, 1 sample, không denoise. One-sample beauty bị bỏ; màu candidate lấy từ raw R20 16-sample đã có.

Actor ID được gán cho mesh/curve dưới chín rig instance V1; frame 287 chỉ rig `HERO_RENOVATE_BACK` hiện. Actor mask được dilate 1 pixel và feather nhẹ phía ngoài để bảo vệ silhouette/ink.

Sky chỉ được xác định bằng Z vô cực, không qua hue, ảnh tham chiếu hoặc AI. Haze tuân theo `1 − exp(−0.018 × max(Z − 2.5m, 0))`, chặn ở 0,24, có airlight ấm cố định. Mask sky được đưa về trắng, cộng hai glow Gaussian nhẹ có bán kính cố định theo kích thước 360px. Công thức và thông số chỉ có **một** bộ; không fit theo reference và không chỉnh lại sau xem candidate.

Reference chỉ được đặt ở cột riêng trong ảnh đối chiếu. Không pixel hoặc thống kê nào từ reference tham gia tạo candidate.

## Sửa một lỗi kỹ thuật của auxiliary pass

Lần pass đầu giữ volume scattering gốc. Ở 1 sample, Z chứa 142 pixel vô cực giả trên sàn/tường, tạo đốm trắng khi dùng làm sky mask. Pass đó không hợp lệ cho phân loại sky, được bảo toàn trong `initial_volume_affected/` để ghi nhận chi phí và nguyên nhân.

Pass đã sửa chỉ thay link Volume của material `physical renovation dust haze` bằng Volume Absorption density 0 trong **scene tạm, không save**. Geometry, camera, animation, các surface material và beauty gốc giữ nguyên. Đây là surface-depth pass để tránh stochastic medium events; không phải một preset màu thứ hai. Candidate dùng cùng công thức trên pass đã sửa, đã kiểm trực quan hết các đốm giả đó.

Hash `.blend` trước và sau cả hai lần giống nhau:
`8a4cd89f367b5213993051d4e99ae442a4a59310168a2ebadd63a7ccf042a3a0`.

## Số đo thực tế

| Chỉ tiêu | Kết quả |
|---|---:|
| Pass hợp lệ: render walltime | 3,793 s |
| Pass hợp lệ: tổng load/hash/render/export | 6,063 s |
| Pass bị loại: render walltime | 4,050 s |
| Pass bị loại: tổng load/hash/render/export | 5,962 s |
| Tổng thời gian render hai pass | 7,843 s |
| Tổng thời gian Blender đo được hai lần | 12,025 s |
| Peak RSS cao nhất | 1.497.804 KiB, khoảng 1,43 GiB |
| Toán composite hợp lệ | 0,300 s |
| Khoảng cách finite geometry | 2,495–18,391 m |
| Sky pixel hợp lệ | 2.133/230.400, khoảng 0,93% |
| Pixel actor được bảo vệ sau dilate | 2.667 |
| Sai khác kênh màu trong vùng actor bảo vệ | 0/255 |
| Pixel mới clip ngoài mask sky | 0 |
| Haze opacity median / P90 / max | 0,0477 / 0,1738 / 0,24 |

Các chi phí trên là một frame diagnostic 360×640, không được ngoại suy thành thời gian native GitHub hoặc toàn phim.

## Các điều kiện cần nếu root chọn triển khai

- Mỗi phương án phải dùng chính native scene và Z/ID của mình; không tái dùng depth V1 cho V2.
- Pass phải khớp đúng frame, camera, pixel aspect và kích thước beauty. Không mặc định upscale mask 360 lên native là đạt chất lượng.
- Auxiliary surface-depth cần vô hiệu scattering chỉ ở scene tạm; beauty tiếp tục dùng render hợp lệ đang có.
- Giữ nguyên màu actor bằng own-ID, kiểm viền và tiếp xúc bằng clip thật. One-sample pass chưa được xác nhận ổn định thời gian.
- Chỉ cân nhắc phạm vi shot kho phù hợp. Không áp fog/skywhite này vào cảnh công viên hoặc garage sạch.
- Bản `.blend` và source vẫn giữ nguyên; nếu chọn hiệu ứng, cần giao thêm dữ liệu/pass + phép toán hậu kỳ để tái lập final.

## File

- `REFERENCE_RAW_DEPTH_CANDIDATE.jpg`: reference | raw Blender | candidate.
- `V1_R20_0287_DEPTH_CANDIDATE.png`: đúng một candidate cuối của phương pháp.
- `PASS_MASKS.jpg`: Z, actor protection, sky mask, haze opacity.
- `depth_0287.exr`, `mist_0287.exr`, `actor_0287.exr`: các pass Blender float thật.
- `PASS_RENDER_METRICS.json`, `COMPOSITE_METRICS.json`: hash, thông số và chi phí thực tế.
- `render_depth_passes.py`, `composite_once.py`: công cụ tái lập pilot, không được gọi từ pipeline canonical.
