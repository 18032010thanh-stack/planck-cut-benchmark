# NHÂN VẬT A/A+B VÀ VIDEO 2 — ĐẶC TẢ GIAI ĐOẠN SAU

## 1. Thứ tự và phạm vi

Hiện tại chỉ hoàn thiện môi trường Video 1, gồm các chuyển động phi nhân vật và chuẩn bị tương tác. Không phát triển final character của bất kỳ video nào trước khi cả hai môi trường đạt. Locator, mannequin cấu trúc, dữ liệu tư thế và kiểm tra tiếp xúc là công cụ hỗ trợ môi trường, không phải nhân vật final. Sau VIDEO_01_ENVIRONMENT_PASS mới nghiên cứu đầy đủ Video 2, dựng/kiểm môi trường V02, rồi khóa hai môi trường. Đây là quy tắc người dùng đã giao; không tự đổi thứ tự để né cảnh khó.

## 2. Hợp đồng môi trường ↔ nhân vật (thực hiện ngay từ V01)

Mỗi tương tác thực sự xuất hiện trong video phải có registry theo shot và frame: object_id, parent_id, role, frame_start/end, matrix_world/local, camera và projection, normal/tangent của bề mặt, mặt đỡ, điểm neo/đường chuyển động, thứ tự depth/occluder, trạng thái vật thể và status. Dùng chính mesh thật; không tạo locator đặt gần vật thể rồi coi là tiếp xúc. Kiểm tra world units và axis (vehicle native forward −Y, left +X; chuyển đổi canonical nếu cần). Lưu hash source/scene và frame chứng minh.

| Tương tác thực tế | Dữ liệu bắt buộc | Kiểm chứng môi trường |
|---|---|---|
| Người lái/người ngồi trong xe | Ghế, điểm hông, khoảng đầu, pedal, wheel center/rim, tay nắm cửa, aperture, mirror/pillar | Proxy đúng tỉ lệ không xuyên ghế/mái; camera nhìn đúng các phần cơ thể dự kiến; cửa/kính có chiều sâu |
| Tựa khuỷu lên bậu cửa | Sill plane, vị trí khuỷu/cẳng tay, mặt cửa, vai/hông dự kiến | Bậu cửa thật chịu điểm tì; độ sâu phân biệt tay ngoài cửa với thân trong xe |
| Đứng cạnh xe, chụp ảnh | Mặt đất, lối đi, điểm chân, vị trí cúi/ngồi, điện thoại, hướng camera phụ | Proxy có chân trụ trên mặt đỡ; không xuyên hood; phone screen có hình camera tương ứng |
| Cầm phone/chạm shutter | Body ID/axis, contact edges, palm/thumb target, trigger frame | Điện thoại không đổi kích thước, có không gian tay cầm; screen/shutter khớp thời điểm |
| Quỳ sửa xe bằng drill | Đầu gối/chân trụ, hốc bánh, điểm tool tip F226, grip/trigger drill | Tool đúng công năng và khoảng với tay; nhân vật dự kiến có điểm tựa và chiều dài tay hợp lý |
| Đẩy/lăn bánh S12 | Bánh rời ID, đường tiếp xúc sàn, vị trí grip trên lốp, hub/strut/giá đỡ | Bánh lăn theo mặt đất, proxy tay bám trên và không phải kéo dài cơ thể để theo kịp |
| Ngồi cạnh xe ở biển | Mặt đỡ, hông, chân, điểm chạm rear panel, không gian quanh xe | Cùng vị trí qua đoạn đổi ánh sáng; không dùng root float hoặc xuyên thân xe |
| Tiền trong đối thoại | Bundle geometry, band, grip, hướng mặt nhìn | Có thể cầm thật, đúng khoảng cách giữa hai người; không dùng hình tiền 2D độc lập trượt theo camera |
| Khói và mảnh xe cuối | Seller stand, proxy silhouette, depth/surface/volume, ID vật thể | Smoke/debris có occlusion đúng chiều sâu, mặt đường đúng cao độ; không xóa vật thể chỉ vì source bị nhân vật che |

Dùng A+B mannequin/locator chỉ ở frame/interval hành động thật cần kiểm; không tạo test rig không xuất hiện trong phim. Chạy canary đủ đại diện và contiguous proof khi vị trí thay đổi. Môi trường final không chứa proxy. Khi tích hợp nhân vật, các interaction được verify lại trên hình vẽ thật; ENV_PASS không tự chuyển thành ACTOR_PASS.

## 3. Character Bible theo hai video thật

Sau khi hai môi trường khóa, đọc lại hai MP4; phân tích nhận diện từng nhân vật, tỷ lệ đầu/thân/chân, tóc, trang phục, line weight, color palette, shading, miệng/mắt/tai/mũi, góc nhìn chính diện/3/4/nghiêng/sau/cao thấp chỉ ở những góc cần trong timeline. Chọn style 2D nét vẽ đã chốt cho Dream House; không nhầm góc nhìn đa hướng là nhân vật 3D final. Không lấy nhân vật cũ rồi kéo co giãn để giả góc nhìn mới. Được phép reuse path và thư viện pose đã chứng minh phù hợp, nhưng phải vẽ mới khi silhouette, cấu trúc hoặc hướng mặt thay đổi.

### A — hình vẽ trực tiếp

Blender Bézier/Grease Pencil hoặc hệ thống vector tích hợp thực sự với scene. Dựng silhouette, khối cơ thể, trục đầu, hình gốc, fill, contour, các nét nội bộ, nếp áo và bàn tay theo góc nhìn. Không bóp tỉ lệ, tạo nét thừa, cắt ghép cơ học bộ phận. Phân biệt hoodie/mũ/nếp gấp với tay. Duy trì độ dày nét, đường cong tự nhiên và phối cảnh. Không cần dựng mọi góc 360 độ nếu không xuất hiện.

### B — hỗ trợ pose trước khi vẽ (kết hợp với A)

Khung cấu trúc 3D ẩn hoặc phác thảo xác định hướng đầu, cổ, vai, ngực, hông, khớp, chiều dài chi, trọng tâm, điểm tựa, độ thu ngắn phối cảnh, lực và liên hệ depth với vật thể. Chiếu điểm world qua camera (ví dụ `world_to_camera_view`) rồi vẽ silhouette 2D có chủ đích; xác định joint trước, vẽ contour sau. Không gắn nét 2D cứng vào mannequin nếu làm mất thẩm mỹ; thay pose drawing tại góc khó. B chỉ là công cụ, không xuất hiện final. Loại bỏ C — nhân vật 3D hoàn chỉnh NPR/Pixar/anime.

### Vẽ bàn tay, mặt và tiếp xúc

- Chuỗi vai → khuỷu → cẳng tay → cổ tay → lòng bàn tay → ngón; xác định tay trái/phải, ngón cái, hướng lòng/mu, kiểu nắm và mặt tiếp xúc. Không vạch từng ngón máy móc nếu source giản lược. Khi tay quá dài hoặc cổ tay vẹo, sửa cả tư thế/camera relation, không kéo tay tới anchor.
- Trục mặt thống nhất theo góc: mắt gần/xa, mũi, miệng, tai, jaw và tóc cùng phối cảnh. Hướng nhìn theo đối tượng thật, không nhìn thẳng camera sai ngữ cảnh. Không có mắt dư, miệng trượt khỏi đầu khi xoay.
- Chân trụ trên mặt đỡ, đầu gối quỳ đúng chỗ, hông/ngực/trọng tâm phù hợp. Kiểm phần chìm/che khuất và bóng tiếp xúc; không dùng ellipse giả để che người nổi. Khi trong xe, seat/door/window/pillar/wheel thực sự occlude cơ thể. Nếu pose không thể chạm prop, chỉnh lại pose hoặc interface có lý do, không phá chiều dài chi.

## 4. Animation và nghiệm thu nền tảng nhân vật V01

Thực hiện đúng nhịp của reference: key pose, held drawings, chuyển hình tại nhịp cắt, chuyển động liên tục khi thực sự có. Không mặc định càng mượt càng tốt. Dùng action registry có frame, body orientation, pose_id, facial expression, grip/contact/phase, prop state, occluder, camera và timing. Giữ đường nét ổn định giữa frame, không flicker hay kéo cong limb bất thường. Dùng biểu cảm, miệng theo âm tiết và ngữ cảnh, không chỉ amplitude. Tách việc đánh giá kỹ thuật và chất lượng thị giác.

Kiểm chứng chính những cảnh khó V01: F36–124 (phone, mặt 3/4, cúi/chụp); F219–246 (quỳ khoan, đẩy bánh thật); F293–332 (ngồi/tựa); F393–499 (cabin, vô lăng, khuỷu tì cửa, tiền, đối thoại); F500–622 (depth khói, phản ứng). Tận dụng chính clip cần cho final, không dựng thêm demo. Chọn mốc dựa trên action rủi ro và render chuỗi ngắn liền frame; chỉ nhân rộng drawing/rig sau khi pose, tiếp xúc, mặt và chuyển động được xem trên native scene. Nếu hai lượt sửa một nhóm phương pháp không tiến bộ rõ, thay cấu trúc drawing/support, không chắp vá.

Được phép hoàn thiện các cảnh độc lập sau gate nền tảng phù hợp. Giữ environment lock; nếu actor integration phát hiện lỗi mặt đỡ/camera/occlusion thật, mở lại đúng scene phụ thuộc, tạo revision, kiểm lại environment + actor. Không coi lock là cấm sửa lỗi.

## 5. Video 2: That Friend Who Drives Like We Respawn

Metadata đã xác minh từ MP4 được đóng gói: 1080×1920, 24 FPS, 1086 frame F0000–F1085; video 45.250000s, container/audio 45.325351s, 1952 audio packets/frames theo ffprobe. Hash trong INPUT_MANIFEST.json. **Chưa phân tích đầy đủ shot hoặc nghiệm thu V02 trong bộ bàn giao này.** Không tự áp timeline V01, không suy đoán số cảnh, thiết kế xe, tình huống hay chuyển cảnh từ tên video.

Chỉ khi môi trường V01 PASS: phân tích chính MP4 V02, detect shot cuts, lấy mẫu thích ứng, đọc adjacent frames, tạo `VIDEO_02_SHOTS.json`, environment spec và action/interaction registry. Xác định đúng model/kiểu xe qua silhouette và camera, cabin cần thiết, POV, vị trí camera trong/ngoài xe, ghế, vô lăng, cửa, bậu, kính và hệ tọa độ. Đối chiếu thật các chuyển động xe, bánh, steering, body roll, camera tracking, motion blur, ánh sáng và hiệu ứng xuất hiện. Không xây mô phỏng vật lý dư thừa nếu animation trực tiếp tái tạo đúng. Mọi hiệu ứng khói/bụi/va chạm chỉ triển khai theo những gì thực sự có trong video; không áp máy móc S23/S24 của V01.

Reuse những phần đã đạt của V01: asset import/lock, vehicle axes/ground, native camera/path, phone/props khi phù hợp, material helpers, field volume có quality proof, interaction registry, assembly, QA. Không reuse model hay shader sai style hoặc kích thước chỉ vì đã có. Lập gate từng shot và hoàn thành 1086-frame môi trường ở chuẩn final, đối chiếu 3 vòng. Sau cả hai ENV_PASS, tích hợp nhân vật V01 rồi V02. Với V02, không dùng lại mặt/pose V01 nếu nhân vật, tư thế hoặc góc nhìn khác; dùng nền tảng vẽ/anchor và các hình vẽ thực sự phù hợp.

## 6. Final cả hai phim

Đối chiếu mỗi video với chính reference của nó cùng frame, tốc độ, hành động và audio. Hoàn chỉnh đầy đủ 623 và 1086 frame ở 1080×1920, 24 FPS, nội dung gốc, âm thanh hợp lệ, không clip/dropped/duplicated frame ngoài chủ ý source. Nhân vật được kiểm định ở tốc độ thật, từng đoạn cận/interaction và cả phim. Bàn giao MP4 từng phim, 2 bản gốc–render chạy cạnh nhau, board lớn, QA ba vòng và source native có thể tái sản xuất. Đích khoảng 90% không phải điểm tự chấm vô căn cứ. Không tuyên bố đạt nếu còn lỗi tay vẹo, người nổi, sai action, sai depth, sai camera hay sai nội dung nghiêm trọng.
