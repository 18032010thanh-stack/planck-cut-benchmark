# S23: những ràng buộc đang mâu thuẫn

**Chưa có đường production mới.** Camera42mm và năm pose tĩnh đã được khóa
riêng cho canary quang học. Không đổi callback xe, smoke hay deposits của
production. Không tiếp tục thêm họ curve trước khi kiểm native.

## 1. Hai nguyên nhân khác nhau

Đường PCHIP ban đầu có gia tốc đỉnh178.40m/s²; nó đã bị bác. Nhưng phần sai
không chỉ đến từ interpolation: nếu ép qua chính xác các XY suy ra tại
F518/F522/F526 thì mọi đường C² vẫn cần đạt ít nhất70.76m/s². Vì vậy phải xét
lại độ chắc chắn của các vị trí suy ra, không chỉ thay spline.

Tôi đã thử một họ đơn giản: một cubic Bézier XY cố định, tiến triển theo
arc-length, vận tốc đầu được fit, gia tốc tiếp tuyến hằng. Ràng buộc tổng
gia tốc12 hoặc20m/s², gia tốc yaw≤8rad/s², rear slip≤45°. Đây là các **prior
khảo sát**, không phải thông số xe đã đo. Không ép qua key XY; objective dùng
pixel hub/contact gốc và roofF522, giữ front-Y512/518 cùng roof508/512 để đối
chiếu.

| Prior gia tốc | Vận tốc đầu được fit | Tốc độ lớn nhất | F508 rear hub Y | F522 rear hub X |
|---|---:|---:|---:|---:|
| 12m/s² | 14.38m/s | 16.04m/s | −73.26px | −168.62px |
| 20m/s² | 13.81m/s | 18.54m/s | −68.52px | −138.67px |

Cả hai bị bác do sai nguồn lớn. Dense verification thấy đỉnh12.0013 và
20.0026m/s² so với constraint grid12/20; không giấu sai số lấy mẫu nhỏ đó.
Kết quả riêng của họ Bézier/constant-acceleration không chứng minh mọi
nghiệm vật lý đều bất khả thi.

## 2. Kiểm khả thi không phụ thuộc họ đường

Để tách hạn chế của optimizer khỏi mâu thuẫn dữ liệu, tôi dùng một miền
**nới lỏng bảo thủ** cho từng vị trí xe:

1. Backproject toàn bộ rectangle pixel±manual bound của từng hub/contact
   lên cao độ vật lý tương ứng. Bốn góc tạo một quadrilateral trên mặt phẳng;
   các ray đều ở dưới horizon, không có singularity bị bỏ qua.
2. Thêm một đĩa bao mọi góc quay của offset native từ root đến wheel witness.
   Với bánh trước, đĩa còn bao mọi steering angle. Không khóa yaw đã fit.
3. Giao256 halfplane bao ngoài từ các bánh quan sát được. Các bánh thậm chí
   chưa bị buộc dùng cùng yaw; miền này rộng hơn mọi pose rigid hợp lệ.
4. Với F500 root(0,−.72), acceleration second divided difference là hàm tuyến
   tính của hai root sau. Một directional linear program cho lower bound
   của norm gia tốc trên **mọi** đường C² đi qua các miền đó.

Vì các miền đã được nới rộng, lower bound dương không phải do ép curve,
ép yaw hay ép zero-slip. Nó có điều kiện theo camera/feature identities và
native dimensions đang kiểm chứng.

| Ba thời điểm | Lower bound gia tốc có điều kiện |
|---|---:|
| 500 / 508 / 515 | 10.54m/s² |
| 500 / 508 / 518 | 17.31m/s² |
| **500 / 508 / 522** | **20.39m/s²** |
| 500 / 508 / 526 | 18.77m/s² |
| 500 / 508 / 533 | 14.32m/s² |

Ở bộ500/508/522, supporting-LP certificate gap≈5.3e−13, primal inequality
violation bằng0 trong số học đã chạy. Nó không sử dụng window/plate, không
sử dụng late yaw prior533 và không sử dụng front-Y holdouts512/518.

Do đó prior12m/s² không thể thỏa toàn bộ pixel bounds hiện tại trong hệ
camera42/native-wheel hypothesis này. Prior20 chỉ bị loại sát biên0.39m/s²;
không diễn giải sai số nhỏ này thành một kết luận cứng về video gốc.

## 3. Sensitivity: không tự thay đổi dữ liệu đã khóa

| Thay đổi giả định chỉ để khảo sát | Lower bound500/508/522 |
|---|---:|
| Pixel bound gốc | 20.39m/s² |
| Pixel bound×1.25 | 18.69m/s² |
| Pixel bound×1.5 | 17.02m/s² |
| Pixel bound×2 | 13.75m/s² |
| Pixel bound×3 | 7.46m/s² |
| Hub plane thấp hơn0.03m, bounds gốc | 20.42m/s² |
| Hub plane cao hơn0.03m, bounds gốc | 20.37m/s² |

Đây là counterfactual sensitivity; JSON landmark đã khóa không bị sửa và
không có thay đổi bán kính bánh/scale/ground. Tăng bounds đồng loạt gấp ba
không được xem là một cách sửa hợp lệ nếu hình nguồn không chứng minh sai
số nhận dạng lớn như vậy. Thay đổi nhỏ cao độ hub không giải quyết mâu thuẫn.

## 4. Điều cần kiểm trên native trước vòng fit tiếp

- **F500/F508:** vị trí tâm vòng bánh thật, vòng ngoài tire và thế đứng xe
  theo cả ground lẫn roof. Không dùng một red bounding box để hợp thức hóa
  độ sâu, không dùng chân trời nền để suy ra tiêu cự tuyệt đối.
- **F515/F522:** native wheel pair và roof phải đọc đúng dưới42mm trước khi
  tin phép chuyển pixel thành mét. Đặc biệt phân biệt axle/hub cap, tread
  contact và vùng đen do bóng/khói. Camera42 vẫn là hypothesis quang học.
- **F530:** pose late chỉ là diagnostic có holdout; không coi panel width hay
  window bị che là mốc depth độc lập. Không sửa end yaw để che sai path.
- Nếu native xác nhận camera/identity tốt nhưng dynamics vẫn mâu thuẫn,
  báo rõ giới hạn giữa timing của nguồn và prior vật lý. Không tự thay mục
  tiêu/phong cách, không ép body scale hay world warp để xóa residual.

Vẫn giữ source E46, canonical wheelbase/track, roadZ0, owner support và đèn.
Chưa có motion/FX/environment PASS. Ba file core diagnostic đã published ở
R12S không bị sửa trong nghiên cứu này.

## Hồ sơ tái lập

`audit_v01_s23_physical_feasibility.py` tạo
`V01_R12_S23_PHYSICAL_FEASIBILITY.json` từ locked landmark JSON, camera42 và
mesh native. Các polygon, radius, constraints, LP residual và sensitivity
đều được lưu; không cần private source images để chạy lại phép tính.

`audit_v01_s23_bounded_arc_family.py` cùng hai JSON12/20 lưu các thử nghiệm
đã bị bác. Chạy Python thường với numpy/scipy; không chạy Blender local.
Giới hạn hiện tại: manual bounds không phải statistical confidence interval,
native/source geometry identity và camera chưa được image canary xác nhận.
