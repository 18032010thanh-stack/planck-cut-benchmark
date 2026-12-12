# V2 — Nhật ký QA theo checkpoint

Các đánh giá dưới đây dựa trên ảnh Blender thực, không dựa riêng vào việc script chạy thành công.

| Checkpoint | Bằng chứng | Kết quả và nguyên nhân |
|---|---|---|
| `probe` | frame24,220 | FAIL: solver cập nhật parent/child không đồng bộ gây biến dạng tay; paint dựa bone làm áo/mặt rách; kho cao trần/ít rubble |
| `probe_r02` | frame24 | Tay hết lỗi tách khớp sau update depsgraph từng bone; vẫn FAIL hình học/màu mặt/áo và bố cục |
| `probe_cycles` | 24,220,489,588 | Cycles chạy được, nhanh hơn cấu hình Eevee software đã thử; chưa phải thử nghiệm chi phí chuẩn. Xác nhận xe Spectral là buggy từ chính model nguồn, không phải lỗi importer |
| `probe_r03` | 24,220,489,588; `compare_r03_frame24.jpg` | Phân vùng mesh gốc sửa được áo/mặt; nhân vật đặt quá cao, kho và đèn sai, xe nguồn sai. FAIL |
| `probe_r04` | 24,220,489,588 | R35 thật thay buggy; camera nhân vật tiến bộ. Xe nằm sai phía/crop; vật liệu môi trường quá sáng; high-five chưa đúng staging. Chưa PASS |
| `all_shots_r05` | 26 timestamp; `contact_sheet.jpg` | Đã nhìn đủ mọi nhóm cảnh. Phát hiện office-storey của pit garage không đúng, balcony che423, power-rack che588, hai xe bị đảo, bed gỗ/cam, monitor đen, ánh sáng công viên tối. FAIL |
| `checkpoint_r06` | 135,220,423,489,516,555,574,588 | Kiểm tra các sửa nền tảng: exterior modular, R35+NSX, camera thống nhất, bed/desk và pose mới. Một lượt này có trước shader ánh sáng cuối nên phải giữ đúng hash nguồn khi đối chiếu |
| Freeze `559df4…` | Full599 preview trên GitHub và clip motion local | Đã thêm sơn cửa cuốn tối và điều chỉnh daylight/sky sau phát hiện R06 còn tối. Chờ đánh giá video thực tế; không tự gán PASS |
| `checkpoint_r07` | 12 still thực tế | Trần đèn thanh và chăn xám sửa đúng hướng; taillamp còn tối, màn hình còn ba sọc; phát hiện floor shell cao hơn world0 và rác thấp bị chìm. Chưa PASS |
| `checkpoint_r07b` | 10 still thực tế | Tường vòm từ asset mới thay portico; hạ đúng floor giúp rác xuất hiện; taillamp đỏ, high-five đỡ vật cản. S09 vẫn cần reframe, S15 còn cần đưa hero vào crop trái, monitor còn z-fighting. Chưa PASS |
| R07 focused motion + auxiliary | `motion_r07`, `aux_r07`, `r07_final_camera_checks` | Bản sửa tổng hợp theo nguyên nhân; đang kiểm tra toàn đoạn263–335,582–599 và auxiliary đã bake. Không dùng số học hoặc ảnh riêng để tự gán PASS toàn video |

Đoạn motion R06 chẩn đoán dùng360×640/Cycles16. Lượt R07 tập trung frame263–335 và582–599 dùng240×426,24fps,Cycles8 + OIDN; bốn probe chỉnh silhouette cuối dùng360×640/Cycles8. Các lượt này có texture cap1024 để kiểm lỗi chuyển động, không dùng để kết luận chất lượng native1080.

Các lỗi riêng lẻ được gom theo nguyên nhân gốc: classification vật liệu, cập nhật rig, ánh sáng ngoài trời, lựa chọn asset kiến trúc, bố cục/camera và tiếp xúc chuyển động. Source model và kết quả thử hợp lệ được giữ lại; các model không dùng không bị xóa khỏi lịch sử nghiên cứu.

## Các lỗi gốc đã đo được

- Sàn warehouse cũ nằm ở `Z=0.2820935249m`, trong khi rig và rubble nhỏ được đặt quanh0. Bản trước vì vậy bị chìm chân/rubble; sửa bằng hạ toàn shell theo mặt floor đã đo, giữ mái ở4.05m và bù công thức cửa sổ.
- Mặt panel sàn sạch nằm ở `Z=-0.02004271m`; panel grass ở `Z=-0.0400342m`. Đã đưa các mặt lên0, khớp mốc đặt furniture/rig.
- Mặt sidewalk tại vị trí actor ngoài gara khoảng`Z=0.150151m`; mặt đường tại vị trí friend mới trong S15 khoảng`Z=.010000m`. Actor và remote được đặt theo đúng bề mặt, không dùng min/max bbox của cả asset làm cao độ đứng.
- Rig cũ có gap khi gán parent/child pose matrix liên tiếp. Sau cập nhật depsgraph và dùng posed parent matrix cho shoulder, sai số khớp đo được dưới micromet ở các pose kiểm tra. Inherit scale của calf/foot được tách để tránh lỗi co giãn khớp gối.
- Grip chổi local `(-.05,-.42,.015)` và trục `(.12,.18,1)` giữ hai điểm grip trong tầm với bất kể hướng xoay của root. Kiểm tra số học19frame cho sai số dưới một micromet; đây chưa phải chứng nhận hình bàn tay ôm cán đẹp.
- Auxiliary R06 bị baked FCurves ghi đè staging: hero plate chứa đường/cây, park plate có hero. Candidate bỏ runtime action assignments sau beauty/save để pass tách cảnh thực sự đúng nội dung. Ảnh đã bake thực tế `aux_r07` được xem lại: hero145 chỉ có nhân vật/alpha, park155 không người, warehouse157 chỉ có gara. Shared semantic smoke check và kiểm tra trực quan độc lập đều xác nhận đúng nội dung ba pass này.

Các report đo đạc độc lập nằm trong `qa/independent/` của workspace dự án. Những lượt trước giả định mặt đất ở0 phải được đọc cùng phát hiện floor offset ở trên, không dùng để kết luận chân đã tiếp xúc đúng mặt sàn khi ấy.


## R07 — Chốt sửa có kiểm chứng trước native full

- Freeze builder `4abedb324554a016c28d36a2646bb47596934e304ed6b2dce8d62f74935c582b`; face generator `1955b9d5655ec4fd9d15a79995747ab5c3420d3e66fb40dc3942749f2b44321f`.
- `motion_verified_r07/CLEANUP_263_335_R07.mp4`: clip Blender thực được xem bằng video_view. Bảo toàn các frame không bị sửa:263–281 từ gait mới,282–286 từ jump đã có,287–335 từ lượt sửa floor/timing. `FRAME_PROVENANCE.json` ghi chính xác nguồn từng frame. Tách floor mesh gốc khỏi shell để thay floor panel sạch từ287 mà giữ mái/tường cũ. Chuỗi hành động đã đổi thành294–300 máy bên phải,301–310 đẩy xe ra trái,311–318 kéo máy,319–335 về trái phía sau.
- `motion_verified_r07/HIGHFIVE_582_599_R07.mp4`: đã xem đủ đoạn thực, windup giữ qua588, hai tay nối tại589, nhân vật đỏ hạ trọng tâm/đầu gối ở598. Bàn tay/độ nghiêng/camera vẫn không giống tuyệt đối nguồn; không dùng impact hậu kỳ để tự tuyên bố tiếp xúc đẹp.
- Gait: chân có stance/swing theo quãng đường root, không còn chỉ dịch root với hai chân đứng yên. Audit bốn frame trên mặt floor BVH thật cho chain gap tối đa0.00000076m; frame263 ban đầu chân trái xuyên11.99mm. Sửa duy nhất ankle trái ở khởi đầu stride thêm13mm theo falloff quãng đường. Recheck263 cho sole trái cao3.23mm, sole phải xuyên1.20mm, không vertex nào xuyên quá2mm. Đây là kiểm tra số học giới hạn, không phải chứng nhận mọi frame foot contact hoàn hảo.
- `character_final_r07` bốn ảnh24/168/270/589 xác nhận một lần chỉnh rộng torso/upper-arm bằng chính mesh có sẵn, không đổi xương/head/grip. Mask đỏ đo cùng điều kiện ở168: rộng0.672 chiều ngang ảnh so với nguồn0.659; hero plate trước chỉnh0.506. Chiều dài áo, hood/cổ, anatomy/face vẫn có sai lệch. Ảnh589 và270 không xuất hiện lại lỗi đứt tay sau sửa width.
- CameraS09 vàS15 ở `r07_final_camera_checks` đã được xem lại: S09 cận mắt nhăn/tay thấp; S15 hero crop trái, friend đầu khoảng40%/chân70%. Thêm ba instance nhà nguồn đã có ở xa để bớt khoảng trời trắng; không thêm nguồn asset.
- Monitor574 hết ba sọc do z-fighting sau đẩy screen ra khỏi casing; taillamps489 đỏ, chăn555 xám; các sửa được xác nhận từ ảnh thật ở các checkpoint tương ứng.
- Aux đã kiểm bằng scene bake599 thật: `aux_r07/SEMANTIC_AUX_VALIDATION.json`. Hero opaque0.228819, red hoodie0.127014; park red0.0. Kết quả này xác nhận cơ chế isolation; native full phải render lại plate theo camera/silhouette cuối, không dùng lại plate cũ.

Chưa tự gán PASS toàn bộ video. Toàn599frame native cần lượt QA toàn tuyến tiếp theo; các sai khác geometry nguồn, ánh sáng/haze, cửa sổ/mái, mặt/hood và đồ đạc vẫn phải trình bày trong báo cáo so sánh.


### Narrow jump/landing correction after freeze review

Source`5b6382299ad4fab761e7975de46866026107fe97f572ff9e4f281c6308b9f29c` supersedes4abedb only in the jump282–291 and kneel292–293 branches. `jump_landing_final_r07/frame_0287.png` shows the existing broom angled up-left and airborne legs bent; dark broom remains low contrast against mottled ceiling. `frame_0293.png` shows kneeling next to the car before machine294. These two actual probes are supplemental evidence; the earlier motion clip is not relabeled as this final freeze.
