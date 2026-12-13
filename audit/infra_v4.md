# DREAM HOUSE V2 — Kiểm toán và phương án hạ tầng / hậu kỳ

Ngày kiểm toán: 13/12/2026. Baseline nhận bàn giao: `873c97b4901941c3f4c50ae83be57968be3b90cb`; ảnh kiểm chứng của run `49018237855`, source `f045eb80d2d654e7618a87eaddd8ed1631f52389`.

## 1. Phạm vi và kết luận có thể kiểm chứng

Chỉ V2 được phép tạo render mới. V1 và toàn bộ bằng chứng lịch sử được giữ nguyên. Công việc này chuẩn bị đường chạy GitHub từ probe đến video 599 frame; không tự chứng nhận đồ họa hoặc chuyển động đạt.

Đường render hiện có là nền tảng hợp lệ để giữ lại: Blender 4.3.2 được khóa SHA, assets tải đúng SHA và số byte, nguồn scene được khóa theo dependency closure, mỗi frame có hash, bản picture master dùng RGB lossless và được giải mã kiểm đủ toàn bộ pixel. Không thay renderer và không hạ chất lượng để tăng tốc.

Những lỗi hạ tầng thực sự tìm thấy:

| Nhóm | Bằng chứng source / hiện trạng | Nguyên nhân | Thay đổi được triển khai | Tiêu chuẩn kiểm định |
|---|---|---|---|---|
| Chặn hậu kỳ foundation mới | `build_v3.py` có `render_auxiliary()` dùng nhân vật Bézier mới; `infra/foundation_v3.py` vẫn cấm mọi `auxiliary_render` | Guard được viết trước khi có đường auxiliary mới | Giữ cấm 29 auxiliary plates trong bounded probe. Preview/final đã qua scope gate được dùng native plates mới | Probe có auxiliary bị từ chối; preview/final vẫn cần source-bound graphics/motion PASS; 21 hero + 1 park + 7 warehouse plates phải đủ và đúng kích thước |
| GitHub chưa có video hoàn chỉnh | Workflow chỉ chạy `infra/assemble.py`, tạo `PICTURE_MASTER_V2.mp4` không tiếng | Finisher tồn tại nhưng chưa được nối vào workflow | Thêm `infra/finish_delivery.py` sau assembly cho preview/final, cài đúng post dependencies | 599 frame, 24 FPS, native1080 đối với final; title/captions/transition/impact; audio packet hash và timing khớp; status vẫn candidate chờ QA |
| Thiếu soundtrack ở checkout mới | File reference chỉ có trong bàn giao cục bộ | Workflow không có nguồn audio tái lập | Trích AAC lossless vào `shared/audio/REFERENCE_AUDIO.m4a`, tạo `SOURCE_AUDIO.json` | 405547 byte; 1077 packet, PTS/DTS/duration/size/priming và payload khớp MP4 được cung cấp; không dùng pixel hình tham chiếu |
| Nhà phụ / biệt thự không nằm closure mới | Lock lịch sử có mansion/modern-house/red-cottage, nhưng foundation lock không chọn | Quyết định dựng nhà foundation cũ không còn hợp yêu cầu F45/S15 mới | Bổ sung đúng ba asset đã được root chọn vào foundation model lock, giữ original SHA và CC0 provenance | Cả ba tải, giải mã và xác minh SHA thành công; vẫn cần quan sát render về bố cục và chất lượng |
| Tên plan artifact xung đột khi rerun toàn bộ | Plan artifact cũ không có `run_attempt`, upload-artifact v4 immutable | Mọi attempt dùng cùng tên | Tên mới có run ID + attempt, truyền tên qua plan output; recovery vẫn đọc plan tên cũ | Chọn đúng plan attempt mới nhất; rerun failed jobs dùng output của plan gốc; không ghi đè evidence cũ |
| Job chứa nhiều scene không cần thiết | Planner chia toàn timeline theo số frame bất kể cut | Một chunk có thể build nhiều scene và tải lại bối cảnh | Thêm tùy chọn `chunk_by_shot: true` | Dãy frame trước/sau chia chunk khớp tuyệt đối; mỗi job nằm trong đúng một shot |
| Retention ngắn | Workflow đặt 30 ngày | Có thể mất các native scene và PNG sau khi kết thúc | Nâng artifact retention thành 90 ngày | GitHub hiển thị artifact thật và ngày hết hạn; 90 ngày vẫn không phải lưu vĩnh viễn |
| Test đường dẫn từ workspace cũ | `test_foundation_v3.local()` dùng `WORKSPACE/project` | Script chưa thích nghi checkout canonical | Sửa về `WORKSPACE / relative` | Test đọc đúng dependency từ root repo; thiếu binary phải báo thiếu thật |

## 2. Đo lường run đã bàn giao và dự toán có giới hạn

`handoff/02_GITHUB_RENDER/delivery_receipt.json` cho biết 34 frame 540×960, samples24 được tạo trong 12 job. Tổng `wall_seconds` của các job là **1248.015s**, không phải wall time toàn workflow và cũng không phải số credit. Job ba frame từ **57.39s đến 165.54s**; job riêng F589 là **51.67s**. Máy đo được có 4 CPU; peak child RSS lớn nhất **2505548KiB** (~2.39GiB). Những con số này gồm build/pack và render; không thể coi là thời gian render một frame thuần.

Native1080 có bốn lần số pixel; samples32 so với24 cho hệ số tuyến tính tối đa đơn giản 5.33× trước các khác biệt adaptive sampling, build amortization và scene mới. Ngoại suy thô toàn599 frame là khoảng **25–33 runner-hours** trước tối ưu build; chia cho20 runner đồng thời khoảng **1.3–1.7h render thuần**. Đây là ước lượng lập lịch, không phải cam kết thời gian hay đảm bảo cấp đủ20 runner. Chỉnh dự toán ngay sau native probes đầu tiên.

Đề xuất sau khi có số đo mới: chunk12–20 frame, `chunk_by_shot: true`, CPU4, max_parallel12–20 theo queue thực tế, timeout90–120 phút/chunk. Giữ Cycles CPU, OIDN RGB/Albedo/Normal, bounces hiện hành, seed cố định và persistent data. Các pose/animation được bake trong scene; không cắt simulation chưa bake.

## 3. Quy trình chuyển phase không hạ gate

1. Root chốt source sửa nhân vật/môi trường/staging; khai báo mọi module mới vào `foundation_v3_dependencies.json`.
2. `python infra/plan.py` kiểm closure từ checkout lạnh trước khi push request. Probe có native1080×1920/samples32 và cùng `variant_config` dự kiến final giúp tránh lệch quality identity.
3. Push thay đổi `infra/render_request.json` vào branch `dream-house-dual-20261212` tạo run. Workflow không tự chạy khi chỉ commit báo cáo hoặc source.
4. Xem và gửi actual frame khi từng job đã upload; sửa theo evidence trước khi nhân rộng. Bounded motion probes dùng dãy frame liên tiếp tại24 FPS; không gọi một tập ảnh rời là bằng chứng chuyển động.
5. Chỉ khi graphics/motion được trực tiếp quan sát và đạt, root cập nhật gate, evidence, source ID và `foundation_stage_only` theo quyền user đã giao. Không sửa guard để lách kết quả FAIL.
6. Chạy full preview đủ599 frame có29 auxiliary plates. Finisher được gọi trên GitHub và giữ bản picture master riêng để phân biệt hình học với hiệu ứng.
7. Nếu preview có lỗi, giữ PNG chưa ảnh hưởng theo cơ chế exact source hoặc `approved_reuse` có dependency proof; chỉ render lại phạm vi bị tác động.
8. Full preview đạt mới có final stage. Nếu preview đã native1080 đúng profile, có thể tái sử dụng chính xác frame bytes khi gate và source ID giữ nguyên; không cần render lại vô ích. `render_frames` hiện cần ít nhất một frame mới nên root có thể chọn việc encode/read-only finishing và kiểm định bản native đủ599 thay vì dispatch lại full chỉ để đổi nhãn.

`variant_source_id` gồm dependency bytes **và** fps/width/height/samples/variant_config. Đổi từ540 sang1080 hoặc đổi samples không tự thừa hưởng gate. Evidence motion ở quality khác chỉ là bằng chứng bổ sung cùng code; phải ràng buộc đúng revision và có native graphics review của cấu hình dùng sản xuất.

## 4. Recovery và bằng chứng phải giữ

Tất cả frame artifacts đều giữ run ID, job ID, run attempt, SHA từng PNG, source ID và git commit. Jobs độc lập không fail-fast. Khi một job lỗi setup/transient, đọc log rồi rerun chính job đó; không chạy lại cả599 frame. Lỗi source/asset hash phải sửa nguyên nhân và tạo request mới, không retry y nguyên vô hạn.

`fetch_prior.py` chỉ tải frame artifacts đã được request chọn, xác minh ZIP SHA/bytes/CRC và provenance; giữ cơ chế này. `assemble.py` phải đủ picture frames, đúng quality và đúng nguồn mới được encode. Nếu thiếu frame, báo missing list và giữ delivery receipt, không gọi thành final.

Workflow giữ90 ngày tối đa cho public artifact theo tài liệu GitHub. Khi bàn giao cuối, cần root lưu checkpoint/index/hash, QA reports và selected evidence vào repo, đồng thời bảo đảm final MP4 và native scenes có đường truy xuất thực tế. Không ghi “vĩnh viễn” chỉ vì có artifact90 ngày.

## 5. Âm thanh, typography và hiệu ứng

Giữ các quyết định hậu kỳ đã có trong `shared/reference_effects.json` và `POSTPRODUCTION.md`: hero fade141–150; background dissolve152–161; wash357–367 với364–365 gần trắng; burst589–597 và trả màu598. Cần xem actual plates mới: alpha đúng chưa đủ, phải đúng nhân vật/park/warehouse và camera. Không lấy hình tham chiếu làm texture hoặc plate.

Nguồn audio được trích stream-copy, không tái mã hóa. `SOURCE_AUDIO.json` ràng buộc SHA MP4 gốc `edf32e...7ac4`, audio SHA và toàn bộ1077 packet. Finisher mux riêng sau encode để giữ tail25.007891s, trong khi599 picture frames dài24.958333s. File final vẫn phải nghe/xem trực tiếp để xác nhận cảm xúc, nhịp và lip-sync; packet identity không tự chứng minh animation sync.

Audio được người dùng cung cấp để làm reconstruction/comparison trong nhiệm vụ này. Không suy ra quyền thương mại độc lập từ việc file có sẵn. File chỉ giữ soundtrack, không copy picture từ reference vào video render.

Ba vòng QA cần ghi bằng chứng tách biệt: (1) graphics/tiểu tiết đúng frame; (2) motion/contact/cut continuity ở24 FPS; (3) full finished video, effects, typography, audio. Không cần render full ba lần.

## 6. Kiểm tra đã thực hiện

`audit/first_probe_request.json` đề xuất26 native frame của23 shot; hai file `audit/motion_probe_a_request.json` và `audit/motion_probe_b_request.json` mỗi file có48 frame liên tiếp theo các khoảng hành động. Motion chia6 frame/job để tận dụng khoảng8–9 runner cùng lúc thay vì chỉ4–5 job nếu chunk12. `assemble.py` tạo MP424FPS từ từng chuỗi liên tiếp, không thêm frame nội suy; clip chỉ có picture, không phải finished video có âm thanh.

`audit/INFRA_V4_TECHNICAL_VERIFICATION.json` chứa:

- Closure44 file không thiếu tại thời điểm kiểm,43 local imports phân giải hợp lệ; chưa coi source đang được các agent sửa là frozen.
- Native probe planner không render:34 frame,24 job khi chia theo shot; không thiếu/lặp frame và không job nào đi qua cut.
- Probe cố thêm29 plates bị từ chối; final trước gate bị từ chối.
- Recovery tìm đúng plan tên legacy và plan có attempt.
- Postprocessing synthetic599 frame kiểm đúng dissolve, flash, impact repeated pairs và trở về màu bình thường. Chỉ là kiểm tra kỹ thuật, không dùng làm bằng chứng video thật.
- Audio packet timing/payload kiểm riêng và đúng.

Chưa thực hiện ở bước infra: native render mới, full preview hoặc nghe/xem video mới. Các trạng thái này do root cập nhật sau actual GitHub evidence.

## 7. Nguồn kỹ thuật chính thức

- [Blender4.3 — Cycles Performance](https://docs.blender.org/manual/en/4.3/render/cycles/render_settings/performance.html): persistent data giữ dữ liệu render để giảm build lặp, đổi lại tốn bộ nhớ.
- [actions/upload-artifact](https://github.com/actions/upload-artifact): artifacts v4 immutable; tên phải riêng cho các outputs bất biến.
- [GitHub retention policy](https://docs.github.com/en/organizations/managing-organization-settings/configuring-the-retention-period-for-github-actions-artifacts-and-logs-in-your-organization): public repository retention1–90 ngày, còn chịu cap của tổ chức.

Không dùng nguồn thứ cấp để thay đổi thuật toán render hoặc quyền truy cập.

## 8. Kết quả chạy native R01 và kiểm toán đường full video

Run GitHub `49062803298`, commit `ee402e5b524739af9952c3147e2deb5ede2c3a23`, đã hoàn tất ngày 13/12/2026 lúc 10:56:18 giờ Bangkok: **26/26 jobs thành công**, gồm 23 jobs render của 23 cảnh. Từ lúc bắt đầu đến hoàn tất là **14 phút 50 giây**. Toàn bộ **29 ảnh 1080×1920, samples32** đã được tải từ artifact thật; từng ZIP được xác minh SHA/size/CRC, từng PNG được đối chiếu hash, kích thước và toàn bộ RGB pixel với ledger assembly. Bằng chứng nằm ở `qa/takeover/R01_INFRA_RECEIPT.json`. Đây là technical success; root và các chuyên trách đã tìm thấy lỗi đồ họa và đang sửa R02, nên không có blanket visual PASS.

Tổng thời gian render thực của 29 frame là **4220.49 giây**; tổng wall time riêng từng render job là **4431.59 giây**. Peak child RSS **4061016 KiB** (~3.87 GiB). Dùng trung bình thực của từng cảnh, nhân đúng số frame của cảnh đó, ngoại suy 599 picture frames cần **25.21 runner-hours**; mức lý tưởng 12 runner là **2.10 giờ**, 20 runner là **1.26 giờ**. Ngoại suy chưa bao gồm auxiliary, setup, queue, lỗi cần sửa và khác biệt persistent data. Không dùng số này làm cam kết thời gian hoặc credit. Các chunk production 12–20 frame cần timeout90–120 phút; probe3 frame vẫn có thể dùng45 phút.

R01 chỉ chứa các frame rời, không có hai frame liền nhau; assembly không tạo clip giả bằng kéo dài hoặc nội suy ảnh. Những probe R02 mới có các đoạn liên tiếp ngắn chỉ được ghi đúng độ dài thực. Motion gate vẫn cần chuỗi chuyển động đủ dài ở24 FPS.

### Đường complete 599 +29

Full preview dùng đúng quality/config đã kiểm định. Job chứa F155 tạo 21 RGBA hero plates F141–161, một clean park F155 và bảy warehouse continuation plates F155–161. Khi tái dùng native probes cùng source, giữ F155 trong danh sách render mới để auxiliary thực sự được sinh. Auxiliary loop của nhân vật đã được kiểm data-only trên native Blender: cả21 frame đều có warm grin/teeth, không bật alternate speech mouth và không giấu actor; bằng chứng `qa/takeover/auxiliary_actor_visibility.json`. Kết quả này chưa thay thế kiểm ảnh alpha thực khi plates được render.

`assemble.py` kiểm đủ599 PNG cùng source/quality, đầy đủ29 auxiliary plates, hash từng file và kích thước. Sau encode RGB lossless master, toàn bộ599 decoded RGB frames được so với manifest. `infra/finish_delivery.py` mới chạy tiếp khi assembly hoàn chỉnh. Các layer hậu kỳ gồm title, caption, hero/background dissolve, renovation wash và impact burst. Audio được mux stream-copy riêng, giữ1077 packet và tail25.007891s; video có599 frame/24FPS =24.958333s. Finisher kiểm hash payload, toàn bộ packet timing/priming, kích thước, fps, số frame và full decode.

Các gate kỹ thuật vẫn từ chối preview/final khi foundation-only chưa được đóng, graphics/motion chưa đạt hoặc source ID khác. Final cần thêm full-preview PASS và evidence. Không có tự động gán PASS sau encode. Final native có thể dùng `reuse_run_ids` của full preview cùng source và `render_frames: {"V2": [1]}`: render một frame kiểm chứng mới, tái dùng598 picture frames và29 auxiliary plates có cùng byte identity; không chạy lại599 frame vô ích.

### Ràng buộc hậu kỳ và lưu trữ cuối

`variant_source_id` cố ý chỉ khóa nguồn scene và quality, không khóa fonts/finisher/effects để cho phép encode lại mà không render lại. Vì vậy full-preview review và final phải giữ nguyên snapshot SHA của `shared/finish_video.py`, `shared/tools/post_effects.py`, `shared/reference_effects.json`, `shared/reference_spec.json`, fonts và audio. Snapshot sau R01 đã được ghi trong receipt hạ tầng. Nếu thay snapshot hậu kỳ sau khi xem full preview, phải xem lại finished video mới; không lấy scene-ID giống nhau làm bằng chứng hậu kỳ giống nhau.

Artifacts thực R01 hết hạn **13/03/2027**. Repo giữ source, lock, reports và checkpoint; final MP4 cùng native files vẫn cần một đường lưu GitHub thực tế ở thời điểm bàn giao. Retention90 ngày không đồng nghĩa với bản lưu vĩnh viễn.

### S17/S20 — đo native geometry, không render cục bộ

Đọc packed native S17 cho thấy car widths chỉ116/102px tại preview540 và actor sole nằm sau right pier. Giải pháp camera lùi + lens dài duy trì doorway projection và đưa foreground actor lên trước facade; root đã chọn camera mới và tự sở hữu chỉnh sửa.

Đọc packed native S20 xác nhận camera khớp source spec, không bị motion override. Power cage gần đúng, nhưng dumbbell rack projected bbox x173–290, office chair x610–915 nằm ngoài canvas540, bed x400–783 lấn bên phải. Car geometry cắt camera plane, nên nhận xét “lamp jointly fitted” cũ không còn mô tả layout chung hiện tại. Không đổi camera theo một fit thiếu constraints. Candidate translate riêng stand + toàn bộ dumbbells (-0.037,-1.419,0) cho bbox x68–198, y459–575; cage/bench/shared cars không di chuyển. Root quyết định phương án bố trí chung và kiểm native R02 trước khi chấp nhận.
