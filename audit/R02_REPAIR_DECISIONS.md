# DREAM HOUSE V2 — quyết định sửa sau render R01

## Bằng chứng và trạng thái

R01: commit `ee402e5b524739af9952c3147e2deb5ede2c3a23`, GitHub run `49062803298`. Đã thu29ảnh1080×1920/32samples, đủ23cảnh;26jobs thành công. Reference dùng decoded index F−1, timestamp(F−1)/24. `qa/r01_comparison/` có29cặp cùngframe. R01 chưa đạt chất lượng tổng thể; không dùng build thành công hay phép đo native để gán visual PASS.

Tài liệu này cập nhật những giả định trước đó trong `DREAM_HOUSE_V4_SPEC.md`. Mỗi thay đổi dưới đây được chọn từ bằng chứng hình ảnh và dữ liệu native, cần kiểm định lại trong R02. Code V1 và archive được giữ nguyên.

## Các nguyên nhân và sửa chữa

| Phạm vi | Bằng chứng R01 / nguồn | Nguyên nhân gốc | Thay đổi R02 và tiêu chuẩn kiểm |
|---|---|---|---|
| S01/S03, F7/36/41/45 | Đầu rear dài, thân đi hết khung thay vì thấy eo/quần | Một contour extension dùng chung các mức close/wide | Tách hiệu chỉnh rear S01/S03; giữ F80. Kiểm crown/nape/waist, liên tục camera rơi nhà và silhouette tay khoanh. |
| S02/S04/S06/S08 | Cây gần đen, nền lạnh | AO màu vertex bị nhân thêm bóng vật lý, mặt sau lá quá tối | Giữ UV/alpha, bỏ AO vertex trùng, translucency và sky fill. F24/60/100/175 phải giữ nét lá và nền olive không đen hoặc emissive phẳng. |
| S04/S06/S15 | Chi tiết miệng mất/đi lệch | Group đã tồn tại nhưng shape mới dùng pivot caller khác | shape dùng drawing_pivot thực của group. Kiểm miệng gắn trong mặt ở mọi state và AUX141–161. |
| S11 F255 | Camera nhìn về backwall, nguồn thấy shutter/leftwall; hands tách thái dương | Hướng camera dựng sai; attachment cánh tay | Đảo camera trong cùng room nhìn về góc cửa; bàn tay và cuff cùng attachment; ray sole đến mesh rubble. Cửa cuốn trái, xe hỏng phải, hai tay đúng mặt. |
| S12 F263–334 | Broom/push/kneel và vị trí chuyển sai; F318 đứng thay vì quỳ | Pose state bị suy từ vài still rồi nội suy qua các cut không tồn tại |29interval quan sát trực tiếp; native contour bounds; các pose front/rear/profile/kneel; holds giữa cut. Kiểm clip đủ263–334 và từng prop cue. |
| S12 F263–282 | Đá che chân sâu | Sole dùng mặt phẳng Z.005 trong khi terrain thật cao.34–.62m | Cast đúng mesh địa hình với clearance.005m, không hit props. Native21probes gồmF255 đã xác nhận; ảnh phải thấy hỗ trợ dưới chân và không nổi. |
| S12 props | Xe quay ngang, máy quá xa; tay chạm không khớp | Transform độc lập với source pose và removal state | Fit root transform từ native mesh và source rectangle/grip. Uniform scale, giữ topology. Vị trí xe đẩy chọn phương án không xuyên tường; mẫu point contact .03m nhưng visual còn pending. Lathe xoay theo chiều sâu, tub/engine/flywheel đặt lại; feet/bases thực sự tới slab. |
| S12 removal | Equipment gộp nhóm nên mất cùng lúc | Phân loại theo tên/độ gần thiếu trạng thái | Nhóm rời sidewheel311, tub312, engine314, lathe320, window322, flywheel324, bank326, riser327. Riser dùng đoạn asset steam có sẵn, source UV còn nguyên. Frame366 engine/lathe/flywheel trở lại đúng mộtframe quan sát. |
| S12 vegetation | Vines thành rèm lớn đến335 | Density quá dày, cleanup event sai | Giảm mật độ, giữ cụm treo tại hole; nhóm chính mất289, đuôi mất294. Sau294 nhìn thấy backwall. |
| S13 roof | Không có partial removal334; stages blanket switch | Không mô hình hóa hình học roof state | Clean beams/piers332, partial frontroof334–335, open336, partial replacement339–342, full343. Kiểm roof/beam support, không để nhân vật treo sai. |
| S13 floor/conduit | R01 floor trắng từ356, đường conduit hiện trước khi lắp | Toggle vật liệu quá sớm và old conduit còn hiện | Dirty slab tới363; floorclean364 dướiflash. Old conduit bỏ335, new installed354. Source358 vẫn có vết sàn, không fullwhite ngoại trừflash. |
| S13 action359–366 | R01 dùng chạy liên tục | Mất các cut ở cuối montage | Chạy359–361, trượt362, nằm363–365; kneel366 cùng máy cũ dướiflash. BRO! cue bắt đầuF366, flash364/365 full,366 .6667,367 .3254. |
| S14/S16 F395/440 | Mặt/gaze, bàn tay và framing facade sai | Head gầnfront dùng trong3/4; camera quá xa/sai bên | Head contour/feature axis riêng, palms thu gọn, S16 thâncao hơn18%; camera facade từlandmarks đo ởsource. Kiểm người đủchân, shutter và doorđúng phía, remotegrip giữnguyên. |
| S15 F423 | Không có doorforeground occlusion, slope đường ngược | Camera nhìn sai yaw và đặt cao hơn cửa | Camera thấp hơn, nhìn+X, cửa cùng hinge mởoutward108deg choS14–16. Kiểm mặtfriend thấymiệng, redlegforeshortened, foregroundcheđúng. |
| S17 F461 | Hero bị pierche, xe nhỏ; shutter trắngcháy | Ground solve ởsau facade, view quá gần rộng; portal2300W chiếu mặtngoài | Camera xaY−16.2/lens80, feet trước mặt tiền; không đổi sharedcar positions. Bỏ portal, giảm fill, tăng roughness. Cả2xe và hero nhìn rõ, cửa cóslatskhôngcháy. |
| S18–S23 | Tường/sàn/chăn/xe trắngcháy, window rawHDR | Nguồnbright với Standard + glossy/transmission dùngrawHDR | Dùng sky tonemap cho visual glass/glossyrays, giữHDRdiffuse; giảm/đổi lights, rough shutter, tailreflector xám. Còn texture/tone trên mọi vật liệu, bóng khôngbệt. |
| S20/S21 | Dumbbellstand quáphải, mat lấnbed | Shared prop placement khôngkhớp latest common layout | Giữcamera/rack, dịchstand và toànbộweights(-.037,-1.419,0); matclipworldX−.28 đểcósànlightgiữa bed/gym. Camera-only sửa đãloại vì cóthểphá rack. |

## R02 và lộ trình còn lại

Render48frame native từ cùng profile1080×1920,24FPS,32samples;20jobs tốiđa, scheduler thực tế quyết định. Các frame và priority nằm trong `infra/render_request.json`. R02 phải kiểm các thay đổi hình học/ánh sáng trên output thật. Nếu còn P0, sửa đúng phạm vi và render xác nhận. Sau khi graphic gate đạt, render các đoạn liên tục24FPS để kiểm S12, S13, remote và high-five; không coi chuỗi ảnh rời là motion preview.

Chỉ khi evidence hình ảnh/chuyển động của đúng variant source ID đủ mới mở full599. Full render phải tạo29auxplates cho effects/entrance transition, ghép599frame rồi text/effects và audio nguồn có xác minh packet. Freeze riêng các hashfinisher/fonts/spec/audio; chúng không được đồng nhất với scene sourceID. Ít nhất ba vòng QA phải gồm kết quả render/chuyển động và file cóeffects/audio cuối. Giữ gateFAIL tới khi cóbằngchứng thực; không chờ duyệt người dùng giữa quy trình.
