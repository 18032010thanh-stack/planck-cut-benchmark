# V1 — định nghĩa 23 nhóm tự dựng và 8 original models có chỉnh sửa

**Đơn vị đếm:** một original model là một source ID; một nhóm tự dựng là một đơn vị thiết kế được liệt kê dưới đây. Hai đơn vị không tương đương1:1, vì một GLB có thể chứa cả bộ đạo cụ. Không cộng mesh/curve, rig controls, light/camera, shader, keyframe hoặc instance thành số model.

## 23 nhóm tự dựng

| # | Nhóm | Phạm vi được tính là một nhóm |
|---:|---|---|
| 1 | Nhân vật áo hoodie đỏ | Một thiết kế nhân vật, gồm artwork front/back/profile, mesh/curve viền, biểu cảm và control rig; bảy instance cảnh vẫn tính một thiết kế. |
| 2 | Nhân vật áo polo xanh | Một thiết kế nhân vật, gồm artwork và rig; hai instance cảnh vẫn tính một thiết kế. |
| 3 | Cottage mái đầu hồi | Một nhóm kiến trúc: clapboard, hai gable, cửa sổ vòm, porch, bậc và spring reveal. |
| 4 | Biệt thự tân cổ điển | Một nhóm kiến trúc: facade vòm, mansard, dormer, pediment, balcony và balustrade. |
| 5 | Villa hiện đại | Một nhóm kiến trúc gồm hai tầng hộp, kính, wood battens, fascia và boundary/gate. |
| 6 | Mặt ngoài warehouse | Một nhóm shell ngoài gồm shutter, cửa người có hinge, jamb/lintel và pavement liên quan. |
| 7 | Shell garage cũ và mới | Một hệ kiến trúc nội thất với tường/sàn, cửa sổ, trần hỏng, beam/column và trạng thái sửa mới. Hai trạng thái không tính thành hai model. |
| 8 | Đường, vỉa hè và ground site | Một nhóm mặt bằng đường, sidewalk, road markings và ground planes của bối cảnh. |
| 9 | Cột điện, dây và tín hiệu | Một bộ thiết kế hạ tầng lặp lại; street-lamp nhập ngoài được tính trong original models. |
| 10 | Chổi | Một prop handle/head/bristle; mọi pose và chuyển động grip cùng dùng model này. |
| 11 | Remote shutter | Một prop thân remote và nút, gắn vào control bàn tay. |
| 12 | Wing và lower trim R35 | Một nhóm geometry bổ sung tự dựng cho assembly xe; không phải một original R35 thứ hai. |
| 13 | Ghế đỏ NSX | Một nhóm ghế tự dựng, hai chỗ ngồi là instance/bộ phận của cùng nhóm. |
| 14 | Gối và bệ giường | Một nhóm geometry bổ sung gồm hai gối và low plinth; phần giường nhập ngoài được đếm riêng. |
| 15 | Loa bàn | Một thiết kế loa, hai vị trí là bản lặp của cùng nhóm. |
| 16 | Điện thoại | Một prop điện thoại trên bàn. |
| 17 | Cốc gốm | Một prop cốc bổ sung trên bàn. |
| 18 | Chồng sách | Một nhóm sách nhỏ với màu/placement khác nhau; không đếm từng hộp mesh thành asset riêng. |
| 19 | Cây để bàn | Một nhóm chậu, thân và lá thủ tục; không bao gồm các cây thư viện nhập ngoài. |
| 20 | Tạ tay rời | Một thiết kế tay cầm và bánh tạ, được đặt hai lần. |
| 21 | Ống kỹ thuật trần | Một nhóm đường ống dọc/ngang; mỗi cylinder không được tính là model riêng. |
| 22 | Đèn treo | Một nhóm hình học fixture/LED lặp lại; light datablocks và các thông số chiếu sáng không được tính thành model. |
| 23 | Dây leo | Một nhóm stem/leaf thủ tục được lặp nhiều lần; mỗi lá/curve không phải một asset. |

## 8 original models có chỉnh sửa

Chỉ thay vị trí, góc xoay, scale instance hoặc pose không được tính là sửa model. Geometry original được chỉnh/loại component ở3ID; material được chỉnh ở8ID. Có3assembly chứa geometry bổ sung tự dựng, đã ghi trong23nhóm bên trên để người đọc biết phần nào là original và phần nào là bổ sung.

| Original model | Geometry original/component selection | Material | Geometry bổ sung tự dựng | Chỉnh sửa thực tế |
|---|:---:|:---:|:---:|---|
| Nissan Skyline GTR r35 | Giữ | Có | Có, đếm riêng | Giữ geometry body/wheels/cabin/lights của original. Đổi sơn bạc và cabin glass. Wing/trim tự dựng được ghi riêng trong authored group r35_extensions. |
| Honda NSX 1990 | Có | Có | Có, đếm riêng | Chỉnh geometry roof/glass thành targa, sơn body trắng. Ghế đỏ tự dựng được ghi riêng trong authored group nsx_seats. Không khẳng định model/trim chính xác của xe trong video nguồn. |
| CNC Machine Set | Có | Có | Không | Loại cabinet CNC hiện đại theo bounds; giữ lathe và pillar drill từ original, đổi các bề mặt sáng sang màu công nghiệp tối. Hai instance cùng một original. |
| Single Bed with Rumpled Bedding | Có | Có | Có, đếm riêng | Loại phần frame cao và pillow original; sửa màu frame/duvet/sheens. Gối và low plinth tự dựng được ghi riêng trong authored group bed_extensions. |
| Office Desk | Giữ | Có | Không | Giữ geometry desk và monitor có sẵn; đổi material màn hình thành shader teal thủ tục. Không dùng ảnh tham chiếu hoặc AI làm wallpaper. |
| Office Chair | Giữ | Có | Không | Giữ geometry; thay Base Color và roughness thành tông ghế đen. |
| Large Rubble Heap | Giữ | Có | Không | Giữ geometry, UV và texture gốc; thêm Hue/Saturation với saturation0.35, value0.95 để giảm sắc đỏ. Cloning/placement/animation không tự làm tăng số model sửa. |
| Small Rubble Heap | Giữ | Có | Không | Giữ geometry, UV và texture gốc; thêm Hue/Saturation với saturation0.35, value0.95 để giảm sắc đỏ. Cloning/placement/animation không tự làm tăng số model sửa. |

Các geometry/material derivatives được giữ trong native `.blend` và được tái tạo bởi frozen source. Asset bundle giữ original và bản chuyển đổi tương thích Blender; không gọi các file pristine đó là model đã được repaint/edit.
