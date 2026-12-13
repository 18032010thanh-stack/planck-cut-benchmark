# DREAM HOUSE V2 — đặc tả sửa V4 và kế hoạch thực thi

## 1. Phạm vi, mốc gốc và bằng chứng

Chỉ tiếp tục V2 trên `dream-house-dual-20261212`; bảo toàn V1 và lịch sử. HEAD tiếp quản: `873c97b4901941c3f4c50ae83be57968be3b90cb`. Bộ ảnh thực tế dùng kiểm toán: GitHub run [49018237855](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49018237855), builder `V2/foundation/build_v3.py`, render commit `f045eb80d2d654e7618a87eaddd8ed1631f52389`. Đây là 34 ảnh 540×960, 24 samples, chưa phải video cuối. Mọi lỗi dưới đây được đối chiếu lại với bộ ảnh đúng frame, không tự kế thừa nhận xét cũ.

Đầu ra cuối: 599 picture frame, 24 FPS, 1080×1920; giữ 23 cảnh, subtitle/title, dissolve, renovation flash, high-five impact và âm thanh đầu vào. F1 = decoded index0; timestamp = (F−1)/24. Âm thanh có thể dài hơn picture khoảng 0.05s; không cắt mất tail AAC để ép container bằng picture.

Nguồn bằng chứng: handoff `FRAME_PAIR_MANIFEST.json`, 34 cặp ảnh, 5 ảnh người dùng đánh dấu; reference MP4 có SHA256 `edf32e522b2791bbf5b9ebe9f69cda1f0f50ab259db08e43feaff5dbadce7ac4`; kiểm trực tiếp MP4 và exact-frame sheet F333–351. Native S12/S14/S15 được khôi phục từ artifacts 16634874744 và 16635782786, không dựng baseline giả. `qa/takeover/baseline_s12_geometry.json` và `baseline_s14_geometry.json` chỉ là đo dữ liệu scene, không phải render/visual PASS. Bounds curve có thể chứa handles nên không dùng như pixel segmentation.

81 file V1/archive được khóa hash trong `audit/takeover_20261213/V1_PRESERVATION_SHA256.json`. Không chỉnh các file này.

## 2. Nguyên nhân nền tảng và phương pháp được chọn

### C1 — khuôn mặt, hướng nhìn và nhiều góc (P0)

**Hiện trạng:** F60/F100 vẫn gần frontal khi đầu cần xoay; F255 đỏ nhìn camera; F395 đỏ không nhìn xanh, xanh thiếu khối mặt; F80 đầu sau bị nén.
**Nguyên nhân:** `poses.head()` lấy lại contour được gọi “threequarter”, nhưng `face()` đặt gần như mọi expression trên một lưới frontal 200×280. Affine scale thay đổi kích thước nhưng không tạo mắt gần/xa, sống mũi, cằm và che khuất đúng.
**Giữ:** nét Bézier, chất liệu emission, front F24/F194, profile high-five, native shape keys, dữ liệu thời gian.
**Thay:** feature map frontal áp cho mọi góc bằng thư viện view-specific nguyên bản `art_v3/views.py`: silhouette đầu, tai, tóc, mắt gần/xa, mũi, miệng và gaze có ngữ nghĩa.
**Triển khai:** `poses.py` chọn view theo shot/pose; expression phải dùng cùng hệ tọa độ mặt, mouth nằm trên plane miệng và eye direction hướng về đối tượng. Giữ nguyên transform uniform của đầu; không nén cả đầu để giả high-angle. Các view có thể thay nét ở điểm đổi pose; chỉ nội suy shape keys tương thích topology.
**Ảnh hưởng:** S02/04/05/06/08/09/11/12/14/15/16/17/19/23. Kiểm F24 regression,60,80,100,175,194,255,281,305,395,423,440,461,588–599.
**QA:** không mắt nhìn camera ở cảnh đối thoại bên; tỷ lệ đầu/cổ nhất quán; không lộ mắt xa xuyên silhouette; nét môi không trượt khỏi mũi/cằm; xem cả transition.

### C2 — tay, pose, điểm bám và sàn (P0)

**Hiện trạng:** F255 tay trái tách khỏi sleeve; các bàn tay F60/F100 dài/cứng; F395 hai actor mất phần chân; F461 actor nhỏ và lơ lửng.
**Nguyên nhân:** đường cuff và wrist không chia cùng anchor; artwork được scale độc lập; S14 thiếu sole anchor nên fallback vào camera focus_distance, làm hình vẽ xuyên mặt sàn. Ground solver cũ chỉ chấp nhận ray hướng xuống nên không giải được contact dầm cao hơn camera.
**Chọn:** cuff/hand contour có điểm bám chung, bàn tay giản lược theo silhouette; semantic sole/knee/grip anchors; giao ray camera với mặt phẳng tiếp xúc thật có thể ở sàn hoặc dầm. Không dời sàn hoặc cắt chân để che lỗi.
**Triển khai:** `poses.py`, `film_actors.py`, `motion.py`; ground contact dựa sole thật, props remote/broom cùng nhóm bàn tay, near/far hands có layer riêng. S17 remap từ exact source bbox; S13 chia trạng thái đứng/dầm/ẩn mái/treo/quỳ/sửa tường.
**QA:** không khoảng hở sleeve–wrist quá 2 pixel tại native frame; khớp và silhouette liên tục; sole world-contact lệch sàn không quá 0.02m khi đang trụ, ngoại trừ jump có chủ đích; contour không bị mặt sàn cắt ngang. Palm impact F589 và recoil598 phải đọc được trong clip24FPS.

### E1 — đường, cây, nhà phụ và khoảng không (P1)

**Hiện trạng:** S01/03/05 ít lớp cây; S15 có nhà hộp rời rạc và vùng đất trống; S08 thiếu nhịp nền cột/tín hiệu.
**Nguyên nhân:** ground cũ kết thúc trước vị trí nhà đối diện; nhà phụ là primitive block; shader foliage đen/backface và phân bố lặp.
**Chọn:** mặt đất liên tục, đường/vỉa hè/cây có lớp gần–giữa–xa; dùng `modern-house` và `red-cottage` CC0 đã có lock. Giữ topology, UV và source materials; chỉ cân màu xa. Thin-leaf translucency giữ alpha ngoài shader mix.
**Source:** `street_v3.py`, `exteriors_v3.py`, `film_environment.py`, material nodes; thêm đúng asset vào closure, không gom asset hàng loạt.
**F45:** gỡ cầu thang trắng và ashlar grid xấu. Asset mansion đã có được xem trực tiếp: mái hông/portico khác hẳn facade hiện tại. Giữ facade tái sử dụng đã hợp silhouette sau khi dọn phần thêm xấu; lưu candidate “licensed” nguyên bản với vật liệu cân trắng để so khi cần. Không gọi facade custom là asset tải. Quyết định này phải được thể hiện bằng ảnh F45 mới.
**QA:** không chân nhà lơ lửng/sky gap; không cây xuyên nhà; bóng đổ và vỉa hè đọc được; nhà phụ thật có provenance; F36/45/80/135/423/428 được đối chiếu toàn bố cục.

### E2 — phế thải và diễn biến dọn dẹp (P0/P1)

**Hiện trạng:** F220 quá xám/green; F305 đỏ đẩy vào chỗ trống; F318 mất máy cần xử lý; sàn quá sạch trước sửa.
**Nguyên nhân:** vật liệu quá đồng nhất; chuyển động xe/máy tách khỏi actor và bắt đầu quá sớm; floor sạch nằm dưới rubble, lộ ra ngay khi ẩn debris; tất cả machine_parts bị một visibility interval chung, gồm cả gạch tường.
**Chọn:** phân tông kim loại gỉ ấm, bê tông và gỗ riêng; dùng maps gốc hợp lệ; giữ địa hình/mảnh đã có; animation props theo hành động quan sát.
**Triển khai:** near rose wreck giữ còn ở F305, thoát308; far wreck kết thúc309. Lathe còn ở vị trí làm việc tại318, rời319–321. Near engine rời314, rear flywheel/props rời325; masonry tồn tại đến lúc tường được sửa. Floor bẩn riêng còn tới355. Giữ debris dày281 và hết283 theo source đã kiểm.
**Source:** `ruin_v3.py`, `materials/materials.py`, `film_environment.py`, actor work states.
**QA:** tay có vật thể thật để tác động; chuyển động xe cùng actor theo frame; không vật biến mất trước lúc xử lý; không bao phủ mọi thứ bằng màu đồng; dirty floor/roof/walls trạng thái nhất quán F281–350.

### E3 — sửa mái, tường, sàn, đèn (P0)

**Hiện trạng:** baseline F340 đã sạch toàn phòng, actor treo trước mái cũ; F350 actor còn treo khi nguồn đã đứng cuối nhà.
**Nguyên nhân:** một switch F340 bật tất cả clean_copies; roof/vines bị giữ tới348; một state HANG335–350.
**Chọn:** state machine theo từng cấu kiện, native keys lưu trong blend, không Python frame handlers.
**Đặc tả exact:** F335 actor lên dầm;336–338 mái mở;339–340 slab trước che actor;341–342 còn lộ actor nhỏ ở dầm sau;343–345 treo/sửa tường;346–348 quỳ sau phòng;349–351 đứng sửa tường. Tường trái đổi343, sau345, phải/window349; conduits354, đèn356, floor356; flash hậu kỳ giữ theo reference_effects.
**Source:** `film_environment.py`, `build_v3.py`, actor state table. New ceiling chạy từ front span70% tại339–342 tới full343; oldroof ẩn336. Thông số geometry là giả thuyết tái dựng và phải xem clip.
**QA:** đúng thứ tự lộ khe trời/đóng mái/sửa tường/sửa sàn; không bật đèn trước lắp; không xuyên dầm; clip336–365 đủ24FPS.

### E4 — remote/cửa cuốn và nội thất phần thưởng (P0/P1)

**Hiện trạng:** remote bị trụ che, actor rộng nhỏ/lơ lửng, F461 không lộ xe; nội thất quá tối.
**Nguyên nhân:** depth actor và shutter state thiếu kiểm integrated; camera cao và ngửa khiến ray sole575 đi tới31m, kéo actor ra sau nhà và che xe dù doorstate0.7m hợp lý; setup ánh sáng “exterior” cho S17 bỏ ánh sáng nội thất; ceiling quá tối và practical35W.
**Chọn:** cùng một shutter/room layout cho S14–S23, remote đen/nút đỏ gắn tay; reveal light gồm ngoại thất và trong kho; nâng ceiling/practical/soft reflection có kiểm clipping.
**Triển khai:** camera S17 thấp0.72m gần nằm ngang, lens23; giữ shutter446 bắt đầu,452=.20m,461=.70m,475=1.10m rồi giữ; các giá trị phải hiệu chỉnh từ native probe. Cân vật liệu tường/sàn/trần và ánh sáng lớn thay vì tăng exposure toàn cảnh. Giữ hero-car normals, kích thước vật lý hai xe, gym, bed cloth, desk asset.
**QA:** F440 remote/nút/bấm đọc rõ, F461 cả hai xe có vùng thấy dưới cửa, S19 cùng door-state; các xe có highlight/silhouette đúng, rear gym/desk đọc được; không cháy trắng chăn/tường, không đổi thương hiệu tự ý.

### P1 — render, hậu kỳ, âm thanh và tính toàn vẹn

**Giữ:** Blender4.3.2, Cycles, native frame/timing, post-effect spec, font đã có quyền, immutable source IDs.
**Nâng:** chunk theo scene để tránh rebuild vô ích; clip24FPS tự sinh cho probe liên tiếp; hoàn thiện trên GitHub từ picture master, 29 auxiliary plates mới, title/captions/effects/audio. Gỡ hạn chế auxiliary lỗi thời chỉ trong stage đã qua gate; không gỡ visual gate.
**Audio:** trích copy AAC từ user reference, hash toàn bộ payload/timing/priming, mux lại không encode lại. Không tuyên bố đã nghe nếu công cụ không cung cấp audio perceptible.
**QA:** đủ599 PNG unique; exact source_id/quality; decode video toàn bộ; đúng599frames/24fps/native1080; audio packet identity; không cache lẫn quality/commit; artifacts có SHA256 và run URL.

## 3. Đặc tả từng cảnh

Mọi dòng đều có trạng thái **CHỜ RENDER/ĐỐI CHIẾU**, không phải PASS từ source. Hình ảnh trước lấy từ run baseline đã nêu. Phương pháp và file chi tiết theo nhóm C/E/P ở trên.

| Cảnh / khoảng | Bằng chứng và lỗi cần xử lý | Triển khai và điều kiện đạt cụ thể |
|---|---|---|
| S01 1–11 | F7 cottage và actor lưng; nền thiếu chiều sâu | E1+C1. Giữ cottage/pop native, thêm context; head sau đủ chiều cao, không cây che hero. Kiểm1/3/7/11 và camera settle. |
| S02 12–35 | F24 là front đã tốt; giữ grin/closed eyelids | C1+C2 regression. Giữ contour và pose cross; tay grip bắp tay liên tục, lip state theo cue12–35; không đổi biểu cảm đúng24. |
| S03 36–53 | F36/41/45: mansion rơi, bậc trắng xấu | E1. Bỏ geometry thêm xấu, preserve drop/pullback39–42; F41 đúng đang trên không; kiểm landing/sky/bbox36/41/45/50. |
| S04 54–68 | F60 bàn tay ngửa cứng, face thiếu góc | C1+C2. View34, palm cupped/short fingers, gesture shoulder-elbow-wrist; mouth theo speech không lệch ra mép. |
| S05 69–85 | F73/80 whip; đầu sau nén | C1+E1. Dáng đầu rear mới, giữ whip71–78 và motion blur; không kéo đầu theo nonuniform body bbox. |
| S06 86–117 | F100 shrug hai tay và ngón dài | C1+C2. Giữ86–88 cross, shrug89–117; layer cổ tay/tay áo liền, hướng palm lên; camera medium không lệch. |
| S07 118–154 | F135 facade/đường/cây; dissolve bắt đầu141 | E1+P1. Giữ measured warehouse camera/wires, cải thiện street; own heroRGBA141–161 và warehouse continuation không dùng pixels gốc. |
| S08 155–185 | F175 cây tối, cần smiling hero/pole depth | C1+E1+P1. Giữ smile đúng; cân leaf alpha/backface, park depth; kiểm dissolve finish161 và caption162–180. |
| S09 186–199 | F194 grimace đã cải thiện; entry/shutter | C1 regression+E1. Giữ grimace/đầu, kiểm ra vào bóng entry, face không bị gate che; camera retreat đúng. |
| S10 200–248 | F220 ruin quá xám, thiếu chất ấm và tương phản | E2. Phân gỉ/wood/concrete, irregular roof/vines, car/machine đúng lớp; không áp tint đồng toàn cảnh. |
| S11 249–262 | F255 tay trái đứt, frontal sai gaze | C1+C2+E2. Head34 nhìn chéo phải, hai palms chạm temples; knee/ankle tiếp đất/rubble, không float. |
| S12 263–335 | F281/288/305/318 cleanup sai contact/state | C2+E2. Sweep263–283, jump284–294, push xe295–309, machine310–325, wall329–334; các props hiện đúng; so continuous294–329. |
| S13 336–366 | F340/350/358 stage sai và nhân vật treo | C2+E3. Thay whole-room switch bằng exact staged states; clip336–365 và crosscheck335 boundary. |
| S14 367–413 | F395/413 mất chân, mắt sai, facephẳng | C1+C2+E1. Sole anchors thật, hero nhìn xanh, xanh nhìn đỏ, camera low-angle và lower-body còn liền xuống crop; không sàn cắt đùi. |
| S15 414–432 | F423/428 high-angle trống, nhà hộp | C1+C2+E1. Nhà phụ imported, ground liền, trees/shadows, friend tỉ lệ xa; hero rear che bởi cửa có chủ đích. |
| S16 433–445 | F440 remote bị che giống tay mở cửa | C1+C2+E4. Remote prop gắn tay, nút đỏ thấy được trước press, cửa phụ không thao tác; clip434–445 nối shutter446. |
| S17 446–475 | F461 actor nhỏ/float, cửa che xe | C2+E4. Ground + correct canvas size, camera/sole/door đồng bộ và reveal light, hai xe hiện phía dưới, cùng shell và state nối476. |
| S18 476–505 | F489 GT-R rear showcase tối | E4. Giữ modified source car/normal repair; reflection dài, đèn hậu/cánh gió/diffuser đọc, gym/desk phía sau đủ sáng. |
| S19 506–531 | F516 paircars/open-top red seats/cửa | E4+C2. Giữ proportions/depth, hai nhân vật ngoài cửa tiếp sàn, raised edge liên tục với475, convertible seats không che sai. |
| S20 532–548 | F540 rack/weights/mat thiếu sáng | E4. Giữ shared gym layout và mat extensions; rear wall đủ chi tiết, foreground car không che rack, blackmetal còn đường viền. |
| S21 549–564 | F555 bed/cloth và trần tối | E4. Giữ cloth simulation/pillows/platform, fill mềm và wallmaterial, không overexpose duvet hoặc trắng xóa sàn. |
| S22 565–581 | F574 desk/chair/monitor/window | E4. Giữ monitor/phone/speakers/plant source, nâng light và contact; chair hướng bàn, màn hình không casing triangle. |
| S23 582–599 | F588 trước chạm,589 impact; cảnh đã có chuyển động nền | C2+E4+P1. Giữ profile attack/recoil, kiểm palm589, ground/bench/weights/cars; picturemaster riêng và finishedburst589–597, normalcolor598. |

## 4. Kế hoạch, phụ thuộc và quản lý chi phí

1. **Tiếp quản**: hash input, HEAD, provenance baseline, frozen V1 hashes; đọc và xem đủ23shot. Hoàn thành khi source/run/frame identity rõ, không có mốc lệch1frame.
2. **Song song C và E/P**: sửa art+contact, environment+materials, infra+audio. Root tích hợp staging/props/camera; phân quyền file tránh agent ghi đè nhau.
3. **Tích hợp và cold preflight**: AST/import/dependency closure, source snapshot gồm module mới, asset lock cho nguồn thật; không test bằng render local. Native Blender chỉ dùng inspection không render.
4. **Vòng QA1 — đồ họa**: native1080×1920/32samples, mỗi shot tối thiểu1 ảnh và các frame rủi ro. Đọc artifact ngay khi job xong, gửi ảnh. Lỗi xuất hiện ở hệ thống thì sửa hệ thống và render lại đúng shot. Technical SUCCESS chưa được đánh visualPASS.
5. **Vòng QA2 — chuyển động**: clips thật24FPS gồm294–329,434–445,336–365,582–599; thêm36–53 hoặc69–85 nếu transition bị ảnh hưởng. Kiểm contact/occlusion/state/continuity; giữ request ≤48frame khi foundation chưa qua gate.
6. **Chuyển phase có bằng chứng**: sau graphics+motion của đúng source identity, ghi review records và mở preview phase theo production_scope. Không bỏ guard, không claim PASS bằng inspectsource.
7. **Native full preview**:599frame cùngfinalquality, chunk theo scene, cache dependency và render state, theo dõi jobs/artifacts, recoveryfailedonly; auxiliary mới và finish trên GitHub. Không dùng frame540×960 làmnativefinal.
8. **Vòng QA3 — toàn video và audio**: xem cả finishedvideo, so từng cảnh/transition; kiểmpicturecount/timestamps/audioidentity/caption/flash. Nếu cần sửa thì tạo reuseproof chỉ cho frames không bị ảnh hưởng, render phần bịảnhhưởng, quay lại gate thực tế.
9. **Final**: khi được kiểm định, gắn nhãnfinal vào video đãđạt, xuất artifact/index/hash và checkpoint; không renderfull lần nữa chỉ để đổi tên.

Ngưỡng hoàn thành: không P0 còn mở, tất cả23shot có bằng chứng mới và review, có3 vòng QA nêu rõ phép kiểm/nhận xét, finalMP4 đãdecode và source/asset/provenance/ảnhclip truy xuất được trênGitHub. Bất kỳ giới hạn thực sự nào phải được ghi theo hành động đã thử và nguyên nhân, không viết “hoàn thành” khi mới có preview.

## 5. Nghiên cứu kỹ thuật và quyết định tái sử dụng

- [Blender shape key introduction](https://docs.blender.org/manual/en/5.0/animation/shape_keys/introduction.html): curves hỗ trợ shape keys; áp dụng cho thay đổi nét có topology giữ nguyên. Runtime vẫn khóa4.3.2; kiểmbằng nguồn/probe thật, không nâng Blender theo tài liệu mới.
- [Blender shape key workflow4.2](https://docs.blender.org/manual/en/4.2/animation/shape_keys/workflow.html): tách base shape và các deformation; không dùng affine head scaling để thay góc.
- [Blender Grease Pencil overview](https://docs.blender.org/manual/en/latest/grease_pencil/introduction.html): phương án2D nằm trong không gian3D phù hợp về nguyênlý. Không migrate wholesale sangGreasePencil vì phải thay native curve library đã có, tăng chi phí và nguycơ mất style. Chọn nhiều viewBézier + layerdepth + semantic anchors.
- Mô hình3D fullhead/toonrig được cânnhắc cho xoay tựdo nhưng không cần cho23shot hữuhạn này và dễ đổi nét đãđạt; chưa chọn.
- Nhà phụ dùng nguồnCC0 cólock sẵn, không dựng hộp mới. Xe/gym/desk/bed/trees giữ asset đã kiểm và sửa vậtliệu/camera theo bằngchứng.
- Phương pháp rootcause và cutoffstates dựa trực tiếp source và reference; không tuyênbố biết công nghệ/rig nguyênbản.

Báo cáo chi tiết của từng nhánh: `audit/character_v4.md`, `audit/environment_v4.md`, `audit/infra_v4.md`. Tất cả decision/range phải được cập nhật nếu render mới bác bỏ giả thuyết.

