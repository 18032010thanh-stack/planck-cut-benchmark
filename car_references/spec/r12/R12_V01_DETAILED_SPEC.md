# ĐẶC TẢ KỸ THUẬT V01 — R12: HOÀN THIỆN MÔI TRƯỜNG, KHÔNG LÀM LẠI TỪ ĐẦU

## 0. Nguồn, phạm vi và mức độ chắc chắn

Căn cứ: nhật ký sản xuất gốc; `BAO_CAO_V01_R11.md` và 88 PNG được kiểm toán từ R07/R09/R10/R11; 13 bảng đối chiếu; hai chuỗi R07 liền frame; checkpoint và code GitHub tại commit `63856e4cb6cdb0300d149caf0297a987094b41bc`; `VIDEO_01_SHOTS.json`, `VIDEO_01_ENVIRONMENT_SPEC.md`, `BASE_REUSE_AUDIT.md`, R10 actual review, R11 preflight. Đây là **đặc tả đề xuất** trên bằng chứng hiện có, không phải kết quả sửa R12. Không có bằng chứng QA chuyển động R11 liên tục, toàn bộ R01–R06 chưa được kiểm toán độc lập trong đợt này. Truy xuất bổ sung đúng phạm vi còn thiếu; không cần tải lại mọi revision nếu không còn quyết định kỹ thuật phụ thuộc chúng.

Quan sát ảnh đã đối chiếu là dữ kiện. Lens, hướng mặt trời chính xác, loại shader/rig của tác giả, vật liệu ẩn và đường đi ngoài khung là giả thuyết. Không biến ước lượng thành thông số “gốc”. Nếu có checkpoint mới hơn, đối chiếu bằng artifact thật, chỉ áp dụng phần còn thiếu của đặc tả này.

## 1. Chuẩn timeline, nội dung và chuẩn đầu ra

V01 có 24 cảnh và 623 frame (F0000–F0622, **zero-based**, t=F/24). 15 frame chuyển đen có chủ đích, phần title vẫn tồn tại: 186,187,201,218,233,247,248,262,263,277,278,291,292,333,334. Hình ảnh 25.958333s, container/âm thanh 26.006349s. Không thêm frame 624 để lấp đuôi âm thanh. V01 bản môi trường phải đủ timeline, 1080×1920, 24 FPS, đã hoàn tất camera, vật thể, môi trường, hiệu ứng phi nhân vật và chuẩn bị tương tác. Không lấy việc thiếu nhân vật, bóng/phụ đề thoại thực sự phụ thuộc nhân vật làm lỗi của bản môi trường; nhưng không bỏ qua chỗ trống sai, sai phối cảnh hoặc đạo cụ thiếu. Bản cuối đầy đủ 2D nhân vật, động tác, lời thoại, hậu kỳ và âm thanh; không thay đổi câu chuyện.

Giữ cấu trúc chủ xe chụp xe bán → hồi ức mua/sửa/đi xe/đời sống → bán → chủ mới → xe đi → phản ứng của chủ cũ; giữ mọi cảnh, chuyển đen, chuyển chồng, title, nhịp hiệu ứng đã xác minh. Tỷ lệ 80/20: ưu tiên bám ảnh, kiểm chứng ngữ cảnh và logic đời thường khi ảnh mơ hồ; không dùng để thay 20% nội dung hoặc bỏ 20% chất lượng. Không ép xe méo, tạo đường vô lý, hoặc sai tay để khớp vị trí pixel.

## 2. Quyết định nền tảng: giữ, sửa, thay, không làm

| Hệ thống | Quyết định R12 | Cơ sở và giới hạn |
|---|---|---|
| Dựng native theo frame | GIỮ `environment.py`, world geometry, camera thực, trạng thái xe và registry | Khác Astra 61 plate Cairo: không chuyển lại ghép màn hình. Metadata và render success chưa chứng minh hình ảnh đạt. |
| E46/M3-style | GIỮ asset đã phục hồi bumper/nguyên bản; tinh chỉnh vật liệu, chi tiết thực sự thấy | Sửa camera/tỉ lệ bằng lens, pose và phối cảnh trước; không warp thân xe. ASSET_READY toàn xe chưa được cấp. |
| Thành phố, cây, vỉa hè | NÂNG CẤP bố cục và mật độ; asset thật cho kiến trúc thông thường/cây; tự build đường, địa hình, khu đặc thù | R11 bối cảnh có tiến bộ nhưng nhiều mặt đứng nghèo, lớp xa thưa. Không bắt buộc tìm đúng tòa nhà nếu không đặc thù. |
| Ánh sáng | GIỮ hướng city daylight phía thoáng R11 làm ứng viên có tiến bộ; sửa campus/bridge/cabin, cân vật liệu | R10 nguồn nắng bị chắn bởi nhà; đừng bù bằng exposure. Không áp một ánh sáng cho mọi địa điểm. |
| Phone và screen | GIỮ body/optics native, camera capture, guard và hash; QA liên tục | Không lấy ảnh tham chiếu làm hình trên màn hình. Tư thế tay thuộc stage nhân vật, neo vật thể chuẩn bị trước. |
| Tiền | GIỮ camera-axis fix, mặt giấy có quyền, seed, title Cryptomatte | Sửa riêng tờ gần và đường đi/độ cong; không đảo tất cả mặt/ID. |
| Khói S23 | THAY morphology; giữ tire history, tài nguyên VDB portable nếu hữu ích | R07 màn đặc; R10/R11 hai dải xám. Atlas volume cũ đã chậm/không đạt; không lặp. |
| Khói S24 | GIỮ nguyên tách preimpact/flash/dust; cải thiện cấu trúc & depth | R11 bổ sung haze nhưng độ đều quá cao. Cần proxy thân người để kiểm che khuất. |
| Mảnh xe | GIỮ geometry có nguồn, hai ID bánh, animation deterministic | R11 sửa thời điểm và vai trò; chưa motion pass. Không buộc mô phỏng rigid body. |
| Infra | GIỮ workflow riêng, asset locks, immutable plan, receipt, hash, sidecar, timeout guard, phục hồi từng job | Không đổi runner/renderer vô cớ. Chỉ sửa nếu có blocker thực tế. |
| Nhân vật | CHƯA TRIỂN KHAI final trong stage này; chỉ locator/proxy/registry | Dữ liệu A+B sẽ được dùng sau hai ENV_PASS. Không dùng nhân vật 3D NPR hoặc screen-space cutout lệch chiều sâu. |

## 3. Ma trận nguyên nhân — phương án — kết quả — bằng chứng

### P0-A. Bố cục không gian, camera và vehicle pose (S01–S10, S15, S17, S19–S24)

**Hiện trạng:** F0/14/15/35 R11 vẫn thiếu lớp đô thị, vạch và địa hình chưa hoàn toàn hợp lý; F195 bãi đỗ cải thiện nhưng màu/độ sâu còn khác; S08 có dấu hiệu sai quỹ đạo camera–xe ở R07; R11 chưa có proof S08. Nguồn: boards 01,03,09; checkpoint và `opening_context_refinement.py`. Không kết luận mọi cảnh bị lỗi giống nhau.

**Nguyên nhân cần xác minh:** camera pose/lens và xe được fit riêng gây bù sai tỷ lệ; camera-relative backdrop có thể gây parallax sai; kiến trúc dùng quá nhiều geometry hộp đơn giản; chiều cao và lớp mặt đường/cây không hợp lý. S01/S02 hiện đã dùng fixed-world helper, giữ nguyên nguyên tắc; không kết luận toàn pipeline là ảnh nền.

**Thi công:**
1. Tách camera reference landmarks: đường chân trời, 2–3 nhóm điểm tụ, cạnh cửa/ghế/cabin, tâm bánh, đường curb/vạch, mép khung nhà và các mốc tĩnh xa/gần. Đo bằng normalized screen coordinates nhưng giải pose trong world 3D. Với khung có nhân vật, bỏ vùng che, dùng mốc thực sự quan sát được.
2. Khóa kích thước vật lý của model, mét, ground plane, native axis (vehicle forward −Y/left +X; canonical +X/+Y cần đổi đúng). Fit camera lens/position/target và car root/yaw theo chuỗi, không co giãn từng chiều, không đổi kích thước xe theo frame. Đặt keyframes cùng đường dẫn có kiểm soát vận tốc/roll; preserve chủ ý giữ hình/cắt. Kiểm chiều quay bánh bằng quãng đường và góc lái thực tế; không quay xe đứng yên, không drift giả.
3. Blockout world: road/curb/parking/terrain đúng kích thước, độ dốc và quan hệ mặt đỡ; lớp foreground/mid/background. Dùng asset cây và nhà phù hợp silhouette, khoảng cách, bố cục, chi tiết thấy trong camera; tận dụng thư viện Dream House và asset manifest trước khi tìm mới. Nhà/cửa hàng phụ thông thường ưu tiên asset có sẵn; tự dựng khối đặc thù cần kiểm soát kích thước, dùng module mặt tiền/cửa kính/ban công để bỏ cảm giác hộp trống. Không tự build nội thất không thấy.
4. Từng môi trường có set chung theo thế giới thực: lookout, mall lot, campus, beach, neon street, bridge, garage, city_sale, sunset_road. Không nhân bản một bộ phố rồi đổi màu nếu hình thái khác. Bảo toàn continuity cùng địa điểm; camera chuyển qua các shot dùng chung bố cục world thay vì kéo nền theo màn hình.
5. Bổ sung bề mặt đường/vỉa hè: joints, asphalt/paint độ nhám, biến thiên nhỏ có lý do, bề mặt không lộ plane edge, vạch hợp lý, bóng cây/rail. Không dùng texture ảnh tham chiếu. Vật thể không cần đặc thù không phải cố tìm bản y hệt nếu asset tương đồng chất lượng tốt hơn.
6. Chốt đặc tả camera và asset có proof bằng các đoạn thực sự xuất hiện: F0–35, F36–124 (tập trung 62–70,93–97,106–110), F144–185 (đặc biệt 156–181), F188–217 và các góc cùng set. Với S08 giải chung đường xe + road lines + camera tracking, không điều chỉnh bbox đơn lẻ.

**Nghiệm thu:** video đặt cạnh gốc theo đúng frame; camera không rung/nhảy ngoài source, hình khối xe không biến dạng, mốc foreground/background parallax nhất quán, lốp tiếp đất; silhouette, mật độ, ánh sáng và màu cảm nhận gần nguồn; không có nhà nổi, cây lơ lửng, vỉa hè/rãnh vô lý. Lỗi môi trường lớn phải xử lý trước khi lock. Số đo giúp xác định lỗi, không thay thế đánh giá mắt.

### P0-B. Khói S23: thay cấu trúc, không chỉ chỉnh mật độ (F500–533)

**Bằng chứng:** boards 04,07,12; R07 clip 509–533; source `departure_smoke_vdb.py`, `departure_smoke_refinement.py`; R10 F515/522/530, R11 F530. R07 nhiều dải phủ, R10/R11 hai ống xám. R11 ánh sáng cải thiện nhưng chưa motion proof. Phương án atlas/mesh volume bị loại vì quá chậm hoặc gần như vô hình; phương án R04 mở rộng density wings bị loại trước render vì lấp khoảng hở. Không lặp các giải pháp này.

**Hướng sửa đề xuất:**
- Giữ rear-tire history và world coordinate, chuyển field từ dải liên tục sang nhiều cụm nở theo tuổi (age), với tâm sinh ra theo thời điểm bánh thực sự chuyển động. Đặt hướng kéo, nở, độ xoắn và tan của từng cụm theo quỹ đạo xe, không sinh theo camera. Mỗi cụm: lõi mềm, vùng biên không đồng nhất, độ cao/độ rộng thay đổi, khoảng không giữa cụm; tránh tube, tránh blanket. Biến thiên deterministic seed/time để các frame độc lập không flicker. Không cắt ngưỡng density toàn cục để tạo lỗ trống giả.
- Tách topology khỏi ánh sáng: dùng scene R11 daylight đã sáng hơn; khóa camera, xe, đường, emitter, exposure khi so morphology. Một ứng viên kỹ thuật rõ ràng: sparse VDB với cụm anisotropic/age growth và density noise nhiều cấp, hạn chế các đuôi nối không mong muốn. Nếu chi phí quá cao hoặc hình không đạt, thử cụm volume analytic native có depth và cùng world anchors; không tạo mô phỏng fluid phức tạp nếu keyframe/field đơn giản cho chất lượng cao hơn.
- Chọn witness theo ảnh gốc: vùng nhìn thấy đường rõ, vùng bán trong, vùng plume trắng sáng; không giả định alpha chính xác từ ảnh nén. Kiểm độ rộng hình chiếu, lớp gần/xa, silhouette mềm, highlight, màu, che khuất, sự thay đổi theo thời gian. Dùng đo optical coverage chỉ hỗ trợ, không tuyên bố pass từ số học.
- Bảo toàn VDB `volumes/` sidecar tương đối và loaded `density` grid sau reopen. Giữ proof hash, giới hạn bộ nhớ và timeout. Không làm toàn cảnh chậm chỉ để tăng voxel density vô ích.

**Kiểm chứng theo cấp:** F515/522/530 (đại diện khác nhau) → nếu cải thiện rõ, render chuỗi liền 509–533, bao gồm điểm đầu/kết thúc theo S23 → kiểm trước/sau tại tốc độ 24 FPS. Nếu hai vòng sửa cùng phương pháp không có tiến bộ quan sát được, đổi cấu trúc/technique, không tiếp tục tinh chỉnh số ngưỡng. Chỉ mở render toàn S23 khi canary và chuỗi hành động đã đủ chất lượng.

**PASS:** khói nở/tan và di chuyển đúng nhịp, có cụm trắng mềm và khoảng hở giống logic nguồn, không che sai vùng xe/nền, không pop/flicker, thời gian render phù hợp runner, không có artifact hoặc sidecar mất. Cần xem clip; không PASS vì một frame F530 đẹp.

### P0-C. Khói trước sự kiện, flash, bụi và mảnh xe S24 (F534–622)

**Bằng chứng:** boards 05,06,08,11,13; clip R07 590–609; `crash_preimpact_smoke.py`, `crash_debris.py`, `day_light_refinement.py`, checkpoint. R11 cải thiện thời điểm ca-pô, hai bánh riêng, daylight và preimpact haze; vẫn cần kiểm đường bay, bóng, độ sáng và che khuất. F606 có vật thể ở vùng source bị nhân vật che: đánh dấu CHƯA XÁC ĐỊNH cho đến khi có proxy đúng vị trí, không xóa chỉ vì source không thấy.

**Thi công:** tách layer thời gian: 534–559 khói trắng từ event trước; F560 flash; bụi/ánh sáng nâu sau đó và các vật thể xuất hiện theo nguồn. Duy trì light/key và world depth thay vì overlay alpha toàn ảnh. Giữ hai thùy world của R11 nếu có giá trị, thay biên/mật độ không đều, hướng trôi, vùng rõ/mờ theo adjacent frames; không để khói che lỗi hình học. Dùng proxy seller tại vị trí thật để kiểm các ray/depth; proxy tắt khi xuất bản môi trường. Duy trì hai ID bánh độc lập, ID cửa/mirror, hood và plate; không gộp bánh ở foreground với bánh bay, không thêm plate trùng. Dựng chuyển động keyframe theo những mốc thực sự quan sát, không tự nhận dạng vật thể ngoài khung. Kiểm mặt đường Z0 và sidewalk ở cao độ riêng; vật thể hạ xuống, xoay, chạm, bật và dừng đúng logic. Hidden landing chỉ là suy luận, không ép nếu không thấy.

**Mốc từ source:** impact F560; door/plate/wheels/capo theo shot registry và đoạn dense. Door xuất hiện khoảng 564+, airborne/foreground wheel là hai đối tượng; hood xuất hiện từ khoảng 587 trong bản chỉnh R11. Các mốc này dùng để kiểm, không suy diễn quỹ đạo thật của tác giả. Review 534–559, 558–606 và 574–622, giữ nguyên vai trò và ID trong từng frame. Sửa theo quỹ đạo mảnh độc lập, không chỉnh camera để che vật thể.

**PASS:** timeline khớp, mảnh xe không dịch/đổi ID đột ngột, không xuyên mặt đường/camera, độ lớn theo phối cảnh; khói, bụi, flash phân lớp hợp lý; ánh sáng và bóng không làm vật thể nổi giả. QA cả có và không proxy; bản môi trường không có proxy. Sau tích hợp nhân vật kiểm lại độ che khuất và phản ứng thực tế, không coi ENV_PASS là character pass.

### P1-D. Ánh sáng và vật liệu: xử lý theo nơi chốn, không chỉnh màu bù sai geometry

**F410/432/456 và F572/606:** giữ daylight R11 (city open-side) là baseline tốt hơn R10, không khẳng định đạt. R10 source key bị nhà cao 37m chắn; R11 xoay hướng dựa bóng thật. Kiểm nắng và bóng ở ít nhất 2–3 góc chung city_sale; màu đỏ xe, cabin, vạch/curb, sky, phản xạ vật liệu, nền phố. Nếu mặt xe sai màu, kiểm normals, nguồn sáng, vật liệu và HDR/light contribution trước exposure. Không thêm ánh sáng vô lý làm cháy trần.

**Campus S15 F279–290:** R10 còn lạnh/thiếu nắng ấm, F285 có drift nhưng geometry/windshield chưa đúng; R11 không render lại. Khớp nắng/bóng, cream facade, mặt đất, lớp cây, bầu trời; giải camera drift có mốc world; dùng đúng ảnh liền 279–290. Đừng copy hướng mall/city sang campus.

**Bridge S13 F249–261:** giữ motion native, sửa moon/sky, reflection trắng trên kính và mái bằng kiểm key/fill, light linking hoặc vật liệu theo nguyên nhân thật; tránh phủ màu toàn cảnh. Kiểm cả đoạn vì burnout làm phản xạ thay đổi. S14 neon giữ đèn màu và phản xạ đúng địa điểm; không thêm chuyển động ngoài nguồn.

**Beach S16 F293–332:** giữ vị trí xe/chỗ ngồi, thay đổi màu và hướng ánh sáng theo thời gian dựa F299/311/323/329; thế giới, silhouette và anchor không thay đổi ngẫu nhiên. Độ chuyển sáng mượt theo nhịp nguồn, không đổi background bằng pan/zoom ảnh tĩnh.

**Cabin S19/S21:** giữ đúng cửa, kính, trần, mirror/overhead housing và ghế gốc. Sửa shape dựa frame trước/sau, chưa khẳng định vật thể ẩn là loại phụ kiện cụ thể. Cần nội thất xe thật sự nhìn thấy; không mở rộng nội thất ngoài camera. Kiểm đổ bóng, vật liệu, khoảng đầu, wheel/door/sill, camera F410/456; dùng cùng seat và sill world giữa các góc. S20/S22 ngoài xe vẫn khớp tỉ lệ cabin và owner.

**PASS:** không cháy highlight bất thường, không đen đặc cabin, không che sai thông tin nguồn; vật liệu và ánh sáng nhất quán qua cùng địa điểm và phù hợp cảnh hồi ức. Không chỉ đo RGB trung bình; kiểm vùng đại diện và cảm nhận tổng thể.

### P1-E. Xe cũ, sửa xe, cơ khí (S09–S12)

Giữ asset E46 cùng hình thể qua trạng thái restored/dirty_stock/bare_metal, nhưng mỗi trạng thái phải có geometry/material thực sự khác theo video. R11 mall F195 tiến bộ, paint vẫn khác. Tách bụi/hao mòn theo vùng panel, mép, hood, khe, vết trầy có cấu trúc; không phủ bụi đồng màu làm mọi panel xám. S10 hood/khe bumper là geometry/separation có thật, không vẽ đốm đen giả; không thêm mở nắp nếu nguồn không có. S11 bánh trước vẫn gắn; máy khoan vàng/đen ở mép hốc bánh/đèn/fender như F226, không đưa vào tâm ốc. S12 bánh rời dựng đứng, lăn trên sàn sang trái, hốc bánh trống thấy strut/brake và block đỡ. Không coi bánh đã lắp nếu bản gốc chưa cho thấy. Dữ liệu điểm cầm/đỡ và tool role lưu trong registry ngay; tay và tư thế quỳ vẽ ở stage nhân vật.

**PASS:** phân biệt được 3 trạng thái trong clip đúng trình tự; vật liệu có chiều sâu, khe hở geometry đúng, bánh rời quay theo dịch chuyển trên sàn, máy khoan đúng vị trí công năng. So F188–217,219–232,234–246, đặc biệt F195,211,226,237,242,246; không chỉ ảnh đẹp từng xe.

### P1-F. Điện thoại, màn hình, chuyển cảnh và tiền (S03–S07,S17–S19)

R08/R09 đã sửa dải nền xám và pose phone upright; các frame 66–69,82,95–101,114 có proof scoped. Giữ 1 model vật lý, kích thước thống nhất (source có 20cm candidate, kiểm nếu sai), rear lens, UV, guard normal, camera phụ. Phone screen dùng native render cùng scene/time/camera chụp tương ứng, UI dựng lại có quyền, không dùng reference pixels. Không gắn phone vào camera một cách khiến world pose vô lý; trước khi vẽ tay, lưu anchor mặt cầm, vị trí thumb/shutter, góc screen và frame bắt đầu/kết thúc. S06 bokeh phải từ camera DOF hoặc hậu kỳ có chiều sâu, không che nền sai. Giữ crossfade 144–151 và hand/phone outgoing đến 151 theo registry; F152 sạch. Xác minh bằng contiguous 143–152.

Tiền: R10 sửa camera-axis shader (Blender camera Z/Cycles). Giữ phép đổi trục, source hợp lệ của các mặt tiền, đúng IDs, held frames, seed, opacity, SOLD và mask Cryptomatte. Tờ tiền lớn ở F390/R10 còn phẳng/cứng, F399 tail khác; kiểm F382–402 bằng tracking ID, sửa hình cong/twist/nếp gấp/overlap của tờ cụ thể và đúng việc rơi ra khỏi khung; không nối quỹ đạo tờ khác. White wipe và title phải đúng nhịp. Bảo toàn title cùng beauty cryptomatte không tạo lỗ vàng giả. Tiền cầm trong S19–S22 là bundle có band và stack, không một tờ tiền đơn; final tay cầm tạo ở stage nhân vật.

**PASS:** phone không thay kích thước/đổi model vô cớ, screen view/DOF hợp logic, shot crossover khớp; money có depth, hướng và nhịp, không xuất hiện/biến mất sai ID, title không mất sai. Đối chiếu clip 382–402, ảnh F390/396/399 và đoạn F354–359. Dùng nguồn hợp pháp hoặc tự vẽ UI/tiền khi quyền cho phép.

## 4. Kế thừa Dream House có chọn lọc

Nguồn `car_references/spec/BASE_REUSE_AUDIT.md` đã ghi base Dream House `36c87bd7…`, không phải bản final đã được nghiệm thu tuyệt đối. Giữ kỹ thuật Blender 4.3.2 pinned, asset fetch/hash/import, house/tree routines, world geometry/material helpers, Bézier 2D A/A+B, pose_support native, full-shot animation, provenance và scoped recovery. Ràng buộc code 599 frame/scene cũ không dùng máy móc cho 623/1086; không dùng pose đẩy xe cũ bằng cách kéo dài tay. Chỉ reuse asset/phương pháp có đúng hình dạng, scale, camera và giấy phép. Không sửa nhánh Dream House, không lấy hệ thống ghép Cairo Astra làm nền tảng.

## 5. Quy tắc asset và môi trường hợp lý

Phân theo tác động lên hình: HERO/CLOSE (xe chính, cabin, prop có tương tác) phải đúng silhouette, kích thước, vật liệu, chi tiết, chức năng; STRUCTURE (đường/địa hình/cấu trúc đặc thù) dựng theo kích thước và không gian; SUPPORT/BG (nhà phổ thông/cây, đồ nội thất) chọn asset có sẵn phù hợp camera, không lãng phí xây nội thất ngoài khung. Reuse trước, search theo ảnh và đặc điểm hình thể sau; không chọn vì tên hoặc miễn phí đơn thuần. Kiểm actual import, geometry, texture, origin, metre scale, orientation, material, ánh sáng tại góc thật và khả năng tương tác. Chỉnh sửa asset khi cần và được phép, nhưng không phá một asset đẹp để khớp chi tiết thứ yếu. Khi không tìm được asset đúng, ghi quyết định tự dựng/kết hợp với phạm vi cụ thể, không kéo dài tìm kiếm vô tận.

Mọi asset có provenance: URL, author, license, attribution, hash, source version, quyền dùng thương mại và quyền phân phối lại, trạng thái texture/sidecar/pack. NoAI/giới hạn nguồn: tôn trọng điều khoản; không đưa vào pipeline generative. Không commit binary tài nguyên thiếu quyền public; dùng cơ chế tải hợp lệ và manifest. `ASSET_READY` chỉ khi kiểm thực tế trên camera production; asset đã import chưa đủ.

## 6. Cổng hoàn thành từng cảnh

Xem `V01_SHOT_GATES.md` và `V01_SHOT_STATUS.json`. Mỗi cảnh có `CANDIDATE → TECH_PASS → VISUAL_PASS → MOTION_PASS → ENV_SCENE_PASS`, trạng thái có thể hạ nếu regression. `TECH_PASS` chỉ xác minh source/plan/render và portable .blend. `VISUAL_PASS` là ảnh đúng thời điểm, bố cục và tiểu tiết phù hợp. `MOTION_PASS` là clip toàn cảnh hoặc bằng chứng toàn interval đã xem ở tốc độ gốc, cộng chuỗi frame rủi ro. `ENV_SCENE_PASS` đòi đủ 3 loại bằng chứng + registry neo tương tác và không P0/P1 mở; những sai khác nhỏ có chủ đích phải có lý do và bằng chứng, không lấy điểm tổng bù lỗi nghiêm trọng. Chỉ mark PASS đúng scope/commit/profile.

Không giữ mọi cảnh ở một revision toàn cục và bỏ quên tiến độ từng cảnh. Khi hệ thống dùng chung thay đổi, lập impact graph → chỉ invalidate cảnh/interval bị ảnh hưởng. Nếu không thể chứng minh tương đương, render lại đúng scope. Không khóa ENV_PASS từ 19 frame R11 hoặc bản diagnostic 432×768.

## 7. Điều kiện môi trường V01 đạt trước V02

1. 24 cảnh đúng nội dung, environment/motion/prop/camera/lighting/depth đã nghiệm thu; 15 black dips đúng title/timing. Không còn lỗi nghiêm trọng quan sát được, không có gate dựa vào một ảnh đẹp.
2. Tất cả trạng thái scene native mở lại được; registry object IDs, mặt đỡ, camera, anchor, occluder theo frame thực; unresolved contact được phân loại và sửa nếu có thể ảnh hưởng môi trường. Các cử chỉ/nhân vật còn deferred đúng scope, không tự nhận character pass.
3. Ghép một bản môi trường 623 frame 1080×1920 24 FPS, provenance phù hợp cùng candidate (chỉ reuse frame đã chứng minh hợp lệ), không upscale bản thấp thay final. Đối chiếu cùng timeline, 3 vòng QA, đủ video và large boards, lưu checkpoint `VIDEO_01_ENVIRONMENT_PASS` có sha, frame manifest, gate table, known minor differences, QA receipts.
4. Chuyển sang V02 **chỉ sau** gate trên. Không yêu cầu user nhắn duyệt. Nếu giới hạn thực sự không khắc phục, báo cụ thể và bảo toàn kết quả, không giả PASS.
