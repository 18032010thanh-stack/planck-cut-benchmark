# KẾ HOẠCH TRIỂN KHAI, CHỐNG LÃNG PHÍ VÀ QA

> CURRENT ORDER UPDATE (2026-12-14): The user superseded the V02-before-actors order below. Follow `../STAGE2_CHARACTER_PRIORITY_20261214.md`: research → V01 environment → V01 actors → V01 final → V02 environment → V02 actors → V02 final. Historical R12 tables below remain evidence of the original plan, not the current dependency order.

## 1. R12: một đợt xử lý tích hợp, khóa theo cảnh

Không coi R12 là lời yêu cầu render lại tất cả ngay. Kiểm tra GitHub head, artifact/job hiện tại; nếu head đã tiến xa hơn, xác minh và tiếp quản đúng tiến độ. Đọc các tài liệu trong handoff và source map. Cập nhật checkpoint R11 đã completed (không còn frozen for dispatch). Không làm lại kiểm toán từ đầu khi bằng chứng đã đủ, không tải hàng trăm artifact không dùng đến. Khi thiếu proof đúng cảnh/commit, khôi phục đúng frame/clip từ run gốc. Nếu có thay đổi cục bộ chưa lưu ở chat cũ thì không giả định đã tồn tại trên GitHub.

| Nhóm | Công việc | Phụ thuộc | Kết quả bắt buộc |
|---|---|---|---|
| R12-0 | Kiểm head, artifacts, registry 24 cảnh, nguồn asset, quyết định giữ/sửa/thay | Không | Ma trận trạng thái có chứng cứ, ưu tiên và phạm vi ảnh hưởng; cập nhật CHECKPOINT |
| R12-1A | Opening/mall/city/campus, camera và world structure; camera-car path S08 | R12-0 | Native fixed-world, asset/shape phù hợp, các đoạn liên tục kiểm đúng timing |
| R12-1B | Smoke S23/S24, ánh sáng dùng chung, vật thể cuối | R12-0; khóa camera/light từng scope | Candidate morphology khác bản thất bại, preimpact/debris proof có depth |
| R12-1C | Dirty car/repair, phone, tiền, bridge/cabin/beach và transition | R12-0; các hệ thống phụ thuộc đã ổn | Sửa nhóm nguyên nhân, preserve IDs/locks/known-good proof |
| R12-2 | Kiểm tra locator, proxy và interaction registry trên chính hành động | Scene/camera/prop đúng | Native matrix/contact/occluder proof; proxy ẩn khi giao environment |
| R12-3 | Gate từng cảnh, fix regression, khóa candidate tích hợp | Phần liên quan R12-1/2 | TECH + VISUAL + MOTION + ENV_SCENE_PASS theo commit/interval, không P0/P1 mở |
| R12-4 | Render/assemble môi trường V01 toàn bộ, QA 3 vòng | 24 cảnh đạt và transition check | V01 environment 623 frame 1080×1920, comparison, VIDEO_01_ENVIRONMENT_PASS |
| V02-env | Nghiên cứu, đặc tả, dựng và hoàn thiện V02 | V01 ENV_PASS | 1086 frame environment 1080×1920 + QA 3 vòng, VIDEO_02_ENVIRONMENT_PASS |
| ACT-01 | Khóa hai môi trường, dựng A/A+B, kiểm nền tảng bằng cảnh thật, hoàn thiện V01 | Cả hai ENV_PASS | Native actor/environment, action clips, V01 candidate final |
| ACT-02 | Hoàn thiện nhân vật V02 dùng nền tảng đã chứng minh | Nền tảng V01 đã kiểm | V02 candidate final, không sao chép pose sai góc |
| FINAL | QA 3 vòng từng video, sửa đúng scope, đóng gói | 2 candidate | 2 video hoàn chỉnh, comparison, boards, source, manifest |

Các task R12-1A/B/C có thể song song nếu không sửa chung source không điều phối. Cùng `day_light_refinement.py` hoặc `environment.py` phải có người tích hợp chịu trách nhiệm, freeze giao diện chung, commit nhỏ có nghĩa. Trong khi runner render, xử lý task độc lập; không đợi vô ích. Không mở V02-env trước V01 ENV_PASS và không mở full character trước hai ENV_PASS. Nếu giới hạn thực sự không thể khắc phục, ghi rõ blocker và phần đã đạt, không đánh dấu giả.

## 2. Phương pháp nghiệm thu theo phạm vi

Mỗi shot có trạng thái và bằng chứng độc lập. `CANDIDATE`: source đã có hoặc đang chỉnh, không phải pass. `TECH_PASS`: artifact decode, đúng frame, resolution/profile, commit/plan, scene portable/reopen. `VISUAL_PASS`: đối chiếu hình ảnh thực tế với cùng frame, camera, shape, môi trường, vật liệu, ánh sáng, prop, effects. `MOTION_PASS`: kiểm clip liên tục đúng 24 FPS ở tốc độ bình thường + các frame rủi ro/phóng to, không trượt, jump, pop, lỗi quỹ đạo. `ENV_SCENE_PASS`: ba loại proof, tương tác dự kiến và continuity qua cut đều đạt; không còn P0/P1. `CHAR_SCENE_PASS`: toàn bộ nhân vật/interaction/acting/occlusion đạt sau stage actor. `FINAL_PASS`: đủ nội dung, audio, timing, QA toàn phim.

Ba mức lỗi: P0 sai phương pháp/hệ thống chung, sai style hoặc sai không gian/interaction nền tảng; P1 sai nghiêm trọng ở cảnh, action, nội dung, camera, prop, motion, ánh sáng/quality có tác động lớn; P2 sai khác nhỏ/tiểu tiết, gom nhóm và sửa hiệu quả. Sai khác nhỏ có chủ đích theo 80/20 có thể được chấp nhận nếu vẫn hợp logic và thẩm mỹ; ghi rõ lý do, evidence, không che lỗi lớn. Không gán một tỷ lệ phần trăm giả từ RGB/IoU/số frame. Mục tiêu ~90% là tổng thể có đối chiếu trực quan, không được dùng điểm trung bình để bù lỗi nghiêm trọng.

Khi sửa một lỗi: lưu failure evidence cùng frame/clip → xác định root cause → mô tả candidate và phần bảo vệ → chọn frame thật có thể phân biệt phương pháp → render GitHub → kiểm trước/sau → nếu cải thiện render đoạn liền frame → lock phạm vi đạt hoặc đổi phương pháp. Không tạo cảnh thử ngoài video. Nếu 2 lượt sửa cùng nguyên nhân không tạo tiến bộ thị giác, dừng cách làm đó, kiểm lại giả định và chuyển hướng; không retry vô hạn hay giảm chất lượng để thông qua. Không yêu cầu render lại toàn bộ chỉ để làm QA lần 2/3. Nếu không còn phương án khả thi, ghi blocker và không PASS.

## 3. Đối chiếu đồng bộ bắt buộc

V01: source và Blender frame 0–622, t=F/24. V02: source 0–1085, t=F/24; verify mapping riêng. Không tự cộng 1 theo quy ước Dream House, không shift timing để làm hình giống hơn. Giữ nguyên độ phân giải/tỷ lệ khung hình, normalize hai phía như nhau để xem; không crop/zoom một phía để che lỗi. Ghi frame/time/commit/revision rõ trên board. Left = reference, right = render; nếu so trước/sau ghi cột riêng. Những ảnh rời R11 không chứng minh motion R11; R07 diagnostic thấp không chứng minh final 1080.

- Mỗi shot: cover đầu/giữa/cuối, các frame khó nhất, thay đổi trạng thái; nếu bất định thì lấy adjacent frames và ngữ cảnh. Không chỉ chọn ảnh đẹp. Với đoạn chuyển động, xem full interval thực tế và dense windows tại các điểm rủi ro. Có thể dùng số đo landmark, object ID, plane depth, silhouette và pixel hash để phát hiện lỗi, không thay kiểm mắt.
- Môi trường: actor-free; không trừ điểm vì thiếu người, bóng/phụ đề thoại phụ thuộc người. Vùng bị người che trong source là UNKNOWN cho nội dung sau lưng, dùng adjacent frames/proxy; không cho PASS giả vì mask lớn. Môi trường vốn thấy rõ phải đạt; không dùng thiếu người để bỏ qua đồ vật, sai nền, sai camera.
- Stage nhân vật: xem cả body/hand/face/foot crops cùng frame, clip 24 FPS, lực và pose. Kiểm cả tiếp xúc và occlusion qua trước-trong-sau hành động. Dùng proxy để đo nhưng final phải là hình vẽ 2D thực sự. 

## 4. Render GitHub: giữ hạ tầng hiện có

Đọc `.github/workflows/car-references.yml`, `car_references/infra/{plan,render_job,setup_dependencies,prepare_assets,assemble_video,assemble_motion,compare_frames}.py`. Reuse immutable plan, frame/timeouts, version locks, provenance và separate receipts. Chỉ render Blender trên GitHub Actions với runner miễn phí, không mua phút chạy hoặc dịch vụ ngoài quyền. Local/container/cloud chỉ được phân tích nguồn, ffmpeg, source/manifest/code/metadata và ghép video, không render Blender để thay native. Nếu tài liệu GitHub có phương pháp kém hiệu quả, điều chỉnh kỹ thuật trong phạm vi nhánh riêng, giữ nguyên các nguyên tắc chất lượng.

Trước batch: khóa commit và asset manifest; kiểm dependency Blender 4.3.2/cấu hình tương thích; kiểm license, import/texture/path, camera/geometry, source compiled, output, quota và runner. Kiểm sớm khoảng 10 frame rủi ro thích ứng với thay đổi (không bắt buộc 10 nếu scope nhỏ), dùng chính cảnh cần. Chọn resolution/sample chẩn đoán đủ nhìn lỗi, final 1080×1920; không thay final bằng upscale. Đo runtime thực nghiệm, chia chunk theo chi phí/scope; một scene có stateful sim phải bake hoặc chứng minh frame-independence, không chia bừa. Giữ max 256 matrix jobs theo hợp đồng hiện tại, budget/setup/upload reserve, không tự mở hàng loạt job chưa kiểm nền tảng. Tận dụng nhiều runner song song khi hữu ích. Theo dõi khoảng 5 phút hoặc theo event (không busy-poll), tải artifact thành công sớm, gửi preview thật ngay khi có. Không chờ toàn run kết thúc mới xử lý job lỗi. Retry riêng đúng lỗi, chỉ sau khi xác định nguyên nhân và sửa. Không lặp lỗi deterministic.

Receipt mỗi frame: reference zero-based ID, commit/source hash, asset/scene/profile/quality, plan ID, run ID, run attempt, artifact ID, PNG SHA256, size, decode, render/time, reused_from (nếu có) và equivalence evidence. Không ghép source/profile khác nhau tự động. Giữ manifest chính thức của mỗi final; nếu source mới không ảnh hưởng frame cũ và cùng profile, chứng minh phạm vi, hash và provenance rồi reuse. Nếu không chứng minh được phải render lại đúng phạm vi. 432×768 R07 và 720×1280 R11 không phải nguồn final 1080. Kiểm frame đủ, không trùng hoặc thiếu, theo đúng order; deliberate black dips không bị nhầm lỗi.

Scene portability: save/reopen native, pack resource hợp lệ, verify image pixel hashes, màu, font, sidecar. VDB cần `.blend` + `volumes/` tương đối với loaded density grid; pathless image/generated texture kiểm hash pixel và colorspace sau reopen. Đừng xóa resource đang cần. Quyền phân phối asset công khai khác quyền render sử dụng. Không đưa reference MP4, source audio, comparison chứa frame gốc hoặc tài liệu có quyền hạn chế lên repo public; lưu hash và cách khôi phục được phép.

## 5. Ba vòng QA chính thức cho mỗi môi trường và mỗi final

### Vòng 1 — Hình ảnh/đồ họa
Toàn bộ shot và tiểu tiết có ảnh đúng frame: môi trường, camera, prop, material, color, lighting, depth, asset, effect. Final thêm mặt/tay/chân/hoodie/line weight, silhouette, diễn xuất. Ghi lỗi theo mức độ, frame và source, không chấm pass chung từ vài ảnh.

### Vòng 2 — Chuyển động, tương tác và logic
Hai video chạy cạnh nhau ở tốc độ thật. Xem từng shot đầy đủ, các cut và dense windows (V01 theo shot gates). Camera/xe/bánh/props/khói/debris/phone/tiền, contact/occlusion/foot plant/pose khi có actor. Kiểm mọi thay đổi giữa trước/sau, đúng timeline. Cảnh môi trường chỉ đánh giá movement phi nhân vật và interaction readiness; final kiểm tay chân thật. Sửa lỗi theo root cause và recheck đúng phạm vi ảnh hưởng.

### Vòng 3 — Trải nghiệm toàn phim
Xem toàn bộ file assembled, đối chiếu nội dung, thứ tự cảnh, chuyển cảnh, title, caption, nhịp/cảm xúc và hiệu ứng; final nghe audio, thoại, SFX, nhạc, khẩu hình. Kiểm ffprobe, full decode, frame count/FPS, resolution, duration, tail audio, file hash, quyền sử dụng. V01 source image duration25.958333s, audio26.006349s; V02 image45.25s, audio45.325351s. Nếu có quyền hợp lệ với audio gốc, giữ đúng timing/payload khi khả thi; nếu không dùng audio nguồn hợp pháp tương đương, không mất nội dung/cue. Không nhận packet hash hoặc LUFS là bằng chứng đã nghe. Nếu công cụ không cho nghe/đánh giá, ghi rõ limitation, không tự claim audio perceptual pass. Không tạo video thiếu một frame để khớp audio.

Mỗi vòng có QA receipt: phạm vi, source/hash, clip/board, lỗi, severity, fix, trạng thái sau sửa và những gì chưa kiểm được. Ba vòng QA không đồng nghĩa render toàn bộ 3 lần. Có thể tái dùng bằng chứng đúng version, kiểm lại phần bị thay đổi và đoạn biên. Chỉ kết thúc khi 2 final thực sự có bằng chứng đạt hoặc giới hạn không thể khắc phục.

## 6. GitHub là bộ nhớ dự án, handoff sau mỗi mốc

Cập nhật tài liệu gọn nhưng đủ: `car_references/CHECKPOINT.md`, shot registry/status, source/spec, asset manifest/rights, frame manifest, QA logs, rejected methods, next actions. Mỗi checkpoint có stage, commit, run IDs, attempt, phạm vi đã kiểm, known defects, nguồn artifact và next work. Khi chuyển chat khác, phải khôi phục được từ repo + manifest + reference được người dùng cung cấp. Không copy tất cả các báo cáo trùng lặp; giữ evidence thực tế và quyết định quan trọng. Ghi chính xác thời gian calendar, runner wall/CPU nếu có, token/credit chỉ khi hệ thống cung cấp; không suy đoán chi phí. Không mở rộng sang xây Production Master riêng tốn công; lưu modular source để sau này tái sử dụng. Giữ các source/asset đã đạt của Dream House và dự án cũ, không xóa hay sửa branch khác.

## 7. Bàn giao file

Từng giai đoạn: gửi preview thực tế càng sớm càng tốt, so cùng frame, không dừng chờ duyệt. Final hai MP4 1080×1920,24 FPS (623/1086); hai video gốc–render đồng bộ; một ZIP video và bảng ảnh lớn ghép nhiều ảnh nhỏ (không hàng trăm ảnh rời trong ZIP giao xem); source/assets/native .blend/sidecars và QA documents đóng riêng phù hợp dung lượng, license. Bản môi trường của hai video cũng được giữ lại. Checkpoint có artifact ID/run/attempt/hash và hướng dẫn truy xuất. Không công khai dữ liệu reference/third-party thiếu quyền.
