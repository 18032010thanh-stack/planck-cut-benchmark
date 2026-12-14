# R12Y — kiểm tra độc lập bảy ảnh native thực tế và các cổng V01 còn mở

## Kết luận

**V01_ENV vẫn OPEN. Không ảnh nào trong bảy canary đủ để chấp nhận toàn cảnh hoặc chuyển sang V02.** Các ảnh chứng minh hình native hiện tại truy cập được và có chi tiết thật; chúng cũng cho thấy sai lệch hình ảnh còn đáng kể. Không chứng nhận độ tương đồng 90%, chuyển động, âm thanh hoặc vòng QA toàn video.

Review bởi /root/v01_spec_audit, 14/12/2026. Không sửa production, không chạy Blender cục bộ, không tạo ảnh bằng AI. Việc chưa có nhân vật, lời thoại phụ thuộc nhân vật và watermark không được tính là lỗi môi trường.

## Phạm vi và provenance

- Repo/branch: 18032010thanh-stack/planck-cut-benchmark / car-references-v1v2-20261213.
- Source commit: 3c01d8ec2c92807d6a13a7794984d251f9d591a7.
- Actions run/attempt: 49197079754 / 1.
- Native samples: F36, F52, F181, F300, F309, F316, F329; 720×1280. Đây là ảnh canary, không phải đầu ra final 1080×1920.
- Mỗi ZIP đối chiếu SHA256 và kích thước với GitHub artifact metadata, kiểm CRC, đọc đúng một PNG. File R12Y_DOWNLOAD_VERIFICATION.json lưu hash ZIP/PNG và artifact ID.
- Reference SHA256: f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92; file MP4 được băm lại khớp.
- Reference được giải mã bằng FFmpeg select theo **frame zero-based chính xác**, không seek timestamp gần đúng. 1080×1920 giảm đồng nhất xuống 720×1280 cho so sánh; native giữ nguyên. Không crop/warp riêng một bên.
- Xem từng cặp cùng frame/time, đủ cả bảy cặp. Các cặp PRIVATE_COMPARE_Fxxxxxx.jpg có pixel gốc chỉ nằm ngoài repository và không được public.
- Đây là visual still audit. Không giả lập việc mở lại .blend hoặc đọc từng job receipt; các proof native/packed scene là nhiệm vụ khác. Không tính thêm vòng whole-video QA.

## 1. Các sai lệch quan sát trực tiếp ở R12Y

| Frame / shot | Phần giữ lại | Sai lệch còn rõ | Hướng phân tách nguyên nhân |
|---|---|---|---|
| F36 / S03 | Xe, bánh, khe cản, các lớp cây/cột điện/đường đều có hình native; vị trí chung của cảnh có thể đọc. | Vùng bạc nhạt trên hood rộng, màu thân và highlight khác nguồn đỏ. Headlamp/fog lamp, wheel/rim/fender và đường viền cản vẫn khác. Đăng ký phần bánh/xe ở F36 kém hơn F52. Hình dáng/cành/tán cây, cấu trúc cột điện và vạch nền không tương đương. | Tách joint camera/rigid car pose khỏi material/light. Không chữa registration bằng RGB hoặc scale từng chiều. So hai frame trước khi áp thay đổi shared optics. |
| F52 / S03 | Holdout gần hơn về vị trí bánh so với F36; front optics đang dựng đúng một cấu trúc có chiều sâu. | Hood còn bạc; màu/chi tiết rim, headlamp, fog lamp và intake/bumper silhouette vẫn khác. Ground markings và tree silhouette/density khác nhiều. | Optics candidate không đủ giải appearance toàn xe và context. Cần camera/shape witness riêng, sau đó reflection/direct-light separation. |
| F181 / S08 | Xe ở gần vùng và kích thước tổng thể cần thiết; native SUN/headlamp/cabin/road có mặt. | Nguồn có cloud morphology thưa, khác hướng/khối; native có lớp mây lớn và bầu trời sáng vàng rộng. Nguồn đường nâu đỏ; native đường xám/nâu và vạch vàng đậm hơn. World skyline, camera/road roll và tương quan xe–đường còn khác. Hood vẫn nhạt và rộng hơn cảm nhận nguồn. | AOV/world reflection là một nhánh; joint camera/world/road và camera-sky morphology là nhánh khác. Tránh đổi exposure toàn cảnh để bù shape/world. |
| F300 / S16 | Horizon, palm positions và vị trí mặt trời có cơ sở gần nguồn; rear-car/native world có mặt. | Mây nguồn có cấu trúc trắng/gold rộng qua upper/middle sky; native nhiều vùng trống và dải rất mảnh. Native rear window nhìn như mảng xám kín hơn, ít thấy cabin; tail-light tối hơn; near rear-wheel/body contour khác. Mặt nền xám, đồng đều và chân trời phẳng hơn nguồn. | Không kết luận ngay là glass shader: cần tách reflection/transmission/occluder identity và relative camera/car view. RGB camera-radiance không sửa field morphology hoặc cabin geometry. |
| F309 / S16 | Hướng/mốc mặt trời tương đối gần; phong cảnh và xe giữ continuity hình thể so F300. | Vẫn thiếu khối/độ phủ mây so nguồn. Native hậu xe sáng đỏ và mặt nền xám; nguồn chịu ánh ấm và cabin tối với cấu trúc rõ. Rear-window/tail-light/body silhouette tiếp tục lệch. | Giữ solar position đã gần; kiểm warm direct/world contribution và surface normals/material riêng với camera sky. |
| F316 / S16 | Holdout giữ vị trí mặt trời gần nguồn và silhouette set ổn định. | Nguồn có ánh lóe/tint vàng cam lan qua mép xe và cảnh; native vẫn là điểm trắng tương đối cục bộ và thân xe đỏ sạch hơn. Cloud morphology và rear-window/taillight vẫn chưa khớp. | Đây là thất bại visual của holdout, không phải bound số học. Nghiên cứu nguồn sáng/halo/finishing cùng lớp vật liệu; không chỉ tăng exposure hoặc đổi ngưỡng tùy ý. |
| F329 / S16 | Dusk palette chuyển sang tím/cam; bản này giữ camera-link cũ theo scope R12X/Y. | Hậu xe/cabin/tail-light vẫn lệch; ground/horizon quá phẳng và mảng chuyển đỏ/tím tại chân trời sắc/đều hơn nguồn. | Là holdout bảo toàn baseline, không coi vấn đề của F329 là regression do early radiance candidate khi hook giữ link cũ. Chưa có motion proof qua dusk. |

Các nhận xét hình ảnh trên không quyết định chính xác vật liệu, tiêu cự hay rig của tác giả. Đó là phần cần chẩn đoán tiếp theo. Đặc biệt không dùng việc source khác shape để cho phép warp xe hoặc pixel reference.

## 2. Bản đồ source hữu ích cho bước sửa kế tiếp

Mọi đường dẫn dưới đây tương đối với car_references/video01/.

| Nhóm | Source chính | Scope kiểm |
|---|---|---|
| Front/clean hero material & pose | environment.py (S03 camera/pose), vehicle.py, clean_front_optical_refinement.py, clean_front_fascia.py, front_intake_geometry.py, body_normal_refinement.py | F36/F52 là cặp đã có; thêm đầu/cuối S03 và một góc chính diện khi thực sự đổi shared geometry/optics. |
| Lookout world | location_lookout_context.py, opening_context_refinement.py, lookout_surface_details.py, lookout_sky_refinement.py, photo_return_refinement.py | S01–S07 và S17–18 có dependency khác nhau; không invalidate mọi shot chỉ vì tên set chung. |
| Sunset-road | environment.py (_sunset_road_state), location_sunset_context.py, sunset_physical_sky_alignment.py, sunset_sky.py, clean_reflection_environment_refinement.py | F181 actual; canary joint early/late và full144–185 + transition143–152. |
| Coastal sky/material/context | coastal_radiance_refinement.py, layered_cloud_refinement.py, coastal_atmosphere.py, coastal_palette.py, beach_camera_refinement.py; vehicle.py cho glass/lights/body | F300/309/316/329 actual; chỉ tiếp tục full293–332 khi các lỗi lớn đã sửa và guard vẫn đúng. |
| Dirty car/mall/garage | dirty_kidney_winding_refinement.py, dirty_state_material_refinement.py, dirty_paint_refinement.py, mall_*; garage_* | W195/210/226 đã review và winding save/reopen được bảo toàn. S09 zoom188–200, S10 202–217, S11 219–232, S12 234–246. |
| Phone & FX | listing_phone_motion_refinement.py, photo_phone_refinement.py, photo_return_camera_motion.py, currency_optical_layer.py, currency_motion.py; infra/render_job.py | F387 failure cần sửa nguyên nhân thật; proof integrated + packed reopen rồi span382–402, S07 crossfade143–152 riêng. |
| Cabin & city | cabin_overhead_refinement.py, cabin_inner_trim_refinement.py, cabin_housing_visibility_refinement.py, cabin_surface_bindings.py, day_light_refinement.py, location_city.py | W410/456/466 still còn geometry/trim/exterior P1; toàn393–499 và cuts phải kiểm sau sửa. |
| Departure | departure_pose_diagnostic.py, departure_metric_camera.py, location_city.py, approach_yaris_refinement.py, departure_contact_history.py, departure_smoke_vdb.py | U500/508/515/522/530 chỉ STATIC_OPTICS; chưa có production curve mới được chấp nhận. |
| Crash/reaction | crash_debris.py, crash_atmosphere_refinement.py, crash_preimpact_smoke.py, reaction_world_details.py, environment.py |534–622, đặc biệt558–566,570–606; hai wheel IDs, door/plate/hood và contact phải giữ danh tính. |

## 3. Các cổng ưu tiên, tránh lặp vô ích

1. **Tiêu thụ bằng chứng đã có trước khi mở batch mới.** Bảy PNG Y hiện đã review; W và U review đã có trên GitHub. F290 component beauty là nhánh deferred cần mở sau native gate; không re-run bảy Y chỉ vì F387 fail.
2. **Khôi phục integrated F387 riêng.** Đọc lỗi thật, sửa đúng producer/resource cause, giữ guard. Một integrated canary cần có phone capture/FX/main linear, alpha/masks và packed reopen; native construction success riêng chưa đủ.
3. **Sửa có giới hạn theo nguyên nhân nhìn thấy.** R12Y clean optics/reflection/coastal giải từng nhánh nhưng không xóa hết lỗi world/camera/hero asset. Nên chốt mỗi family bằng cùng risk + holdout; sau hai sửa không tiến bộ, đổi phương pháp theo yêu cầu user. Không tiếp tục fit màu scalar khi cloud placement/geometry sai.
4. **S23 cần joint re-evaluation trước smoke.** U actual review cho thấy F500 residual khác dấu theo các phần xe, world/traffic chưa đăng ký, hatchback quá to/lệch và thiếu xe tải đỏ F522/530. Hai họ curve vật lý trước bị bác; static42mm là hypothesis. Không dùng nội suy của năm pose làm production, và không nới landmarks đồng loạt để ép đạt.
5. **Sau still sửa đúng, render clip liên tục của scope ảnh hưởng.** Không render mọi623 mỗi khi sửa một module. Các phạm vi chủ chốt:0–35;36–124;125–185 bao transition;188–246;249–290;293–332;335–402;393–499;500–533;534–622. Mỗi shot/cut vẫn có gate riêng; lựa chọn reuse phải chứng minh source dependencies tương đương.
6. **Chốt V01 environment bằng đủ623 frame ở1080×1920/24FPS.** Timeline zero-based,15 blackframes giữ title và crossfade144–151. Ba vòng là image / actual motion at source speed / integrated continuity, không phải ba lần full rerender. Chỉ sau ENV_PASS thật mới mở sản xuất V02.

## 4. Cảnh báo về dữ liệu trạng thái hiện tại

- car_references/qa/V01_R12_SHOT_STATUS.json tồn tại; file cùng tên trong spec/r12 không tồn tại.
- Registry này vẫn mang active_candidate R12P_PENDING_PUBLISH và nhiều pending đã được Y/W native giải. Nó là danh sách defect hữu ích, không phải trạng thái head cập nhật.
- CHECKPOINT.md có tiêu đề R12X nhưng R12Y nằm cuối; head/source và run receipts phải thắng heading cũ.
- X/Y native checks không phải visual/motion pass. W dirty save/reopen được giữ nguyên khi sửa material; không nới tolerance geometry/normals để sửa màu.
- Thông số source: V01623frames,1080×1920,24FPS,25.958333s hình; không áp599frames của Dream House.
- Các ảnh đối chiếu PRIVATE, source MP4/audio không được thêm vào public GitHub khi chưa có quyền phân phối.

## Kết quả bàn giao của audit này

- R12Y_DOWNLOAD_VERIFICATION.json: artifact IDs, SHA256/size/CRC verification và PNG hashes.
- frame_000036/000052/000181/000300/000309/000316/000329.png: native-only, có thể dùng để review.
- reference_*.png và PRIVATE_COMPARE_*.jpg: evidence riêng tư ngoài repo.
- Báo cáo này có thể được root chắt lọc vào checkpoint công khai; bản gốc nguồn và so sánh không đi kèm.

visual_pass=false; motion_pass=false; environment_pass=false; full_current_video_QA_rounds=0.
