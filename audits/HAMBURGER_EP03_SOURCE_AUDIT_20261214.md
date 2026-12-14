# EP03 HAMBURGER — KIỂM TOÁN SOURCE VÀ ĐẶC TẢ HIỆU CHỈNH

Ngày 14/12/2026. Source được kiểm toán: de2121e5b39780188978e174358a1226d0cac526.
Trạng thái: REFERENCE_MISSING / SOURCE_AUDIT_COMPLETE / VISUAL_NOT_APPROVED.
Không dùng đây làm bằng chứng đã tái tạo video Hamburger.

## 1. Phạm vi và bằng chứng thực tế

- Đã rà danh mục MP4/MOV/WebM trong Library, tài liệu cuộc trò chuyện và lịch sử dự án; chưa tìm được MP4 EP03 Hamburger. Tìm công khai theo tiêu đề/creator cũng không tìm được video phù hợp. Không thay thế bằng WILLFORGE EP03 hoặc Kay.
- Hai video gốc thực sự truy cập được: Cutting-a-Strawberry-in-Half-Until-the-Planck-Length (YouTube ID f-OCjtMLCRo), 3246 frame; Cutting-a-Watermelon-in-Half-Until-the-Planck-Length (ID KjDnfJ_6ILE), 3224 frame. Cả hai 1080x1920, 60 fps. Đã mở contact sheet các mốc hình ảnh và đo tín hiệu âm thanh từ MP4 gốc.
- Hamburger run 49237118418 còn asset-plan queued ở thời điểm kiểm toán, chưa có artifact nhập GLB hoặc frame Blender. Không có cơ sở đo sai lệch pixel, nhịp dao, camera hoặc độ giống EP03 Hamburger.
- Grab3D trang công bố https://grab3d.com/models/food/burger/: CC0, 28160 tam giác, 2K, kích thước xấp xỉ 0.13 x 0.13 x 0.10 m, kiểu stylized. Chưa tải được binary trong môi trường hiện tại; manifest, license origin và SHA của file thực phải được kiểm tra trước khi sử dụng. Đây chỉ là ứng viên asset sẵn có, không phải asset đã nghiệm thu.
- Không đổi renderer hoặc workflow của run đang chạy, không khởi chạy batch mới trong lượt kiểm toán này. Commit tài liệu ở audits/ không khớp push trigger hamburger/** hoặc production/pipeline.json. Hai video trái cây không bị thay đổi.

## 2. Đặc tả cảnh hiện hành và chênh lệch cần giải quyết

Các mốc dưới đây là timeline trong code kế thừa Watermelon, KHÔNG phải mốc đo từ EP03 Hamburger.
| Frame / giây | Cut count | Hình học, vật liệu, nội dung | Chuyển động, camera, ánh sáng, hiệu ứng cần khóa từ tham chiếu |
|---|---:|---|---|
| 0–25 / 0–0.43 | 0 | Asset burger nguyên vẹn. Giữ UV, PBR, sesame, bun/patty/cheese/rau/cà chua/hành theo asset thực tế. | Khóa silhouette, góc nhìn, độ chiếm màn hình, tiếp xúc bàn. Không giả sử hình tròn giống dưa hấu. Bố cục HUD trên/dưới và bàn gỗ ấm. |
| 26–221 / 0.43–3.70 | 1–8 | Cắt Y/X/Z trên mesh thật. Mặt cắt mỗi nguyên liệu có vật liệu riêng, không thay màu cả atlas. | Đường dao phải qua mặt phẳng cắt thực, tách khối chỉ sau giao cắt; khối loại bỏ có quỹ đạo riêng. Xác định lại vị trí giữ lại từ EP03. Dựng lại camera theo khối burger thấp, nhiều tầng. |
| 222–621 / 3.70–10.37 | 9–26 | Ruột bánh và lỗ khí, theo phương án code hiện tại. Bắt đầu từ chính phần bánh đã chọn, rồi mở rộng trường lỗ khí. | Không nhảy từ bề mặt burger sang cube vật liệu không liên quan. Duy trì đường zoom và cạnh chung tại handoff. Lỗ khí lớn phải có độ sâu/thể tích, không chỉ bump. |
| 622–851 / 10.37–14.20 | 27–38 | Bread matrix -> starch granules theo phương án hiện tại. | Trường hình học có hạt và miền vật liệu ổn định qua các lần cắt. Chuyển từ màu ấm sang nền trung tính. Xác minh nội dung khoa học và đường zoom đúng tham chiếu. |
| 852–1263 / 14.20–21.07 | 39–62 | Inside granule -> starch structure. | Không bê nguyên những mặt cell wall của dưa hấu. Vật liệu nhiều lớp/miền vi mô độc lập, độ nổi và phản xạ đúng chất. Dao thép tiếp tục cắt trong mặt phẳng. |
| 1264–1447 / 21.07–24.13 | 63–74 | Starch polymers. Hiện chỉ recolor trường cellulose. | Thay cấu trúc sợi cellulose bằng dạng polymer tinh bột phù hợp nếu EP03 thật đi theo tuyến này. Giữ hệ thống cắt/zoom đã kiểm chứng, màu xanh trung tính -> xanh đậm. |
| 1448–1542 / 24.13–25.72 | 75–80 | Chains of glucose; chuyển từ chất rắn sang mô hình phân tử. | Handoff hình học và độ trong suốt có chung miền, không để phân tử xuất hiện tùy tiện. Chuyển từ dao thép sang tia xanh đúng thời điểm thực. |
| 1543–1721 / 25.72–28.70 | 81–92 | Glucose; native clusters 6 C / 6 O / 12 H, carbon đen/xanh, oxygen đỏ, hydrogen nhạt. | Giữ layout/controller nếu thật sự phù hợp EP03. Xác nhận carbon được chọn và trajectory của khối bỏ đi, các reflection. |
| 1722–2073 / 28.70–34.57 | 93–134 | Carbon atom -> mostly empty space. | Khung dây và đám mây electron minh họa; fade liên tục và lộ dần hạt nhân. Tia sáng trên mặt cắt, nền xanh đậm/tím. |
| 2074–2240 / 34.57–37.35 | 135–143 | Nucleus -> proton, hạt nucleon màu đào/xanh nhạt. | Giữ từng hạt qua các cut owner; không biến mất/recenter đột ngột. Kiểm tra hai sphere remnant và tia cắt. |
| 2241–2598 / 37.35–43.32 | 144–188 | Quarks/gluons -> zoom vào quark, volume emissive. | Giữ field vật liệu cùng miền qua mỗi nửa cắt, tránh teleport. Màu, sáng và đường camera phải kiểm tra từ EP03. |
| 2599–2814 / 43.32–46.92 | 189–302 | Unknown scale, lớp mây tối và khung dây. | Tăng tốc theo frame thật. Không mô tả quark/quantum foam là hình ảnh quan sát thực. |
| 2815–2858 / 46.92–47.65 | 303–339 | Quantum foam?; lần cắt cuối. | Giữ nhịp tăng tốc và continuity đến khối cuối. Không dùng số cut tùy ý chỉ để khớp nhãn. |
| 2859–3223 / 47.65–53.73 | 339 | Khối Planck giữ ổn định, final card. | Giữ thời điểm chuyển HUD, diễn giải lý thuyết, bố cục chữ, camera cuối và âm nhạc kết. Chỉ là thông số đề xuất. |

Không có nhân vật người trong hai tham chiếu Planck hiện có. Nhân vật chính là vật thể và dao/tia sáng. Không thêm người nếu EP03 không có.
Về kích thước: code giả định width .134 m, mỗi 3 cut giảm chiều dài danh nghĩa còn một nửa. ceil(log2(.134/1.616255e-35))=113 chu kỳ, 339 cut; .134/2^113=1.290373e-35 m. Đây là quy ước mô phỏng khối lập phương, không phải mô tả việc cắt nguyên tử/quark bằng dao thật. Kích thước cuối của phép chia và hằng số Planck khác nhau; ghi rõ trong HUD nếu giữ cách tính này.

## 3. Kiểm toán cấp code

P0 — Chưa có tham chiếu EP03 và chưa nhập asset.
- hamburger/render_burger.py L17-21: WIDTH, END, FRAMES, FINAL_GEOMETRY, FINAL_START đều là giả định thiết kế.
- L56-76 BurgerTimeline gọi super().__init__('watermelon'), giữ cut clock Watermelon đến count339.
- L78-98 BurgerHUD đọc label_state('watermelon'), mượn fade opening/outro, chỉ thay nhãn.
- hamburger/plan.py L14-29 tải manifest/license/GLB và kiểm tra SHA/metadata. Chưa có lock thành công, không đánh dấu asset imported.
- .github/workflows/planck-hamburger.yml L36-70: preflight kiểm tra state và render bốn still (0,59,158,222), tự mở full matrix nếu bước thành công; đó là gate kỹ thuật, không phải visual gate EP03.
Yêu cầu trước khi coi là replica EP03: có MP4 gốc, khóa SHA nguồn, duration/fps, bảng cut index, stage labels, camera/framing, asset/ingredient target và audio timings.

P1 — Phụ thuộc hệ Watermelon quá sâu.
- render_burger.py L241-254: args.film='watermelon'; super().__init__ tải camera, bokeh, environment, steel controller và late beam controller của Watermelon. Thay timeline không tách được reference-specific overrides.
- render_burger.py L344-351: super().update(frame) chạy toàn bộ pipeline; thay lens ở cuối và update lại HUD. Điều này có thể làm các hiệu chỉnh cutter/bokeh đã tính trước đó lệch với camera cuối.
- production/render.py L678-1003: micro cut signs, material domain, old fragment poses, lighting, reflection, late beam projection, nucleon calibration theo self.film. Ví dụ L775-776, 816, 875-914, 970-979.
- Không xóa tùy tiện controller dùng chung. Tách calibration profile: abstract cut/history/zoom mechanics chung; data camera, fragment pose, knife projection, stage anchors và materials riêng từng film. Với Hamburger, chỉ dùng các override late-stage thực sự còn tương thích sau đối chiếu.
- Sửa thứ tự update: chọn geometry owner -> stage/material -> camera cuối -> roots/contact -> knife/beam thật -> HUD và background theo đúng camera -> render. Mọi frame cần seek độc lập và nhất quán với render tuần tự.

P1 — Geometry/ingredient fidelity.
- render_burger.py L184-239: asset_geometry nhập mesh, giữ texture, weld seam; role() suy luận từ tên object/material và cao độ nếu không nhận dạng được.
- L213-225: mixed atlas xác định bằng độ trải chiều cao; L323-341 dùng z cao độ để chọn cut cap trên mixed mesh. Nếu asset gộp nhiều component hoặc không kín, có thể nhận dạng nhầm mặt cắt cheese/patty/bun. Chưa có bằng chứng lỗi hình ảnh vì chưa nhập GLB.
- Cần lập component inventory từ mesh islands/material slots/UV; đối chiếu preview đủ góc với asset thực; xác định cụ thể các vòng cap kín và plane chung; kiểm tra lượng mặt hở và contact.
- L282-310 chọn điểm target trong top bun theo AABB. Chỉ là giả định, chưa xác minh tuyến EP03. Target phải nằm bên trong phần nguyên liệu thực, không rơi vào không khí hoặc vừng. Giữ điểm chọn qua đủ ba trục.
- production/render.py L430-474: macro clip native shape, khi chuyển stage sang unit cube không có explicit burger geometry bridge. Handoff frame221->222 cần so continuity của camera và silhouette; tránh thay khối ngay khi counter lên9 mà không giữ miền nguyên liệu.
- Cấm tự dựng lại burger. Chỉ edit asset nhập, topology repair/real caps và micro geometry cần thiết. Nếu asset không đủ topology hoặc không hợp style, chọn asset có quyền khác.

P1 — Vi mô chỉ là đổi shader, chưa đủ đặc tả.
- render_burger.py L116-163: crumb_material tạo noise/Voronoi/bump trên mặt cube; không tạo lỗ rỗng thể tích. Các scale .9 / 78 / 2200 được đổi theo material, không phải một trường lỗ khí/hạt liên tục.
- L257-277: tissue/cells/cell_wall dùng cube tự tạo với vật liệu bread/matrix/starch. Bánh và các cấp độ vật chất cần nguồn hình học/trường riêng, không chỉ đổi caption.
- L164-181: starch_palette đổi input RGB trên node có sẵn; field_progress dùng lại hệ cellulose. Đây là khác biệt màu, chưa phải thay đổi cấu trúc polymer.
- Giữ shader chi tiết cấp nguyên tử/hạt nhân/quark đã có nếu phù hợp. Không mặc định các R25–R27 của fruit đã đạt visual final.
- Mô hình glucose hiện có 24 atom/cluster; dùng lại hợp lý về mô hình minh họa, kiểm tra transition từ polymer tới glucose. Không khẳng định mọi cấp độ mô phỏng là chính xác về thực nghiệm.

P1 — Âm thanh.
- hamburger/assemble_burger.py L9-43: tone sequence + beat cố định .48s (125 BPM), transients theo cut clock, bỏ bớt transient khi dày hơn 55ms. Đây là bản nhạc mới, không khớp EP03 đã đo.
- Đã đo RMS mono 16kHz từ nguồn gốc: W toàn track -12.72 dBFS; S -13.92 dBFS. W 0–5s -14.35; 30–35s -11.19; 35–40s -8.54; 40–45s -12.00. S tương ứng -17.09 / -11.66 / -9.36 / -14.60. Đây là mức tín hiệu, không phải LUFS hoặc đánh giá nghe chủ quan.
- Hai video có tăng cường năng lượng rõ ở pha hạt nhân/proton, không chỉ click nhanh. Đo beat/onset theo nguồn EP03; bố trí sound effect theo điểm dao thực cắt, tiếng chuyển beam, cao trào, tail. Chỉ sử dụng nhạc/asset âm thanh có quyền; không đưa audio nguồn riêng tư lên repo.

## 4. Các phần nên bảo toàn

- Native mesh clipping BMesh; UV/PBR từ asset có sẵn, không AI hình ảnh.
- Engine Blender 4.3.2, Cycles 16, 1080x1920/60fps, frame sharding và hash locks.
- Cut roots retain/discard, history, easing biến tốc, molecular motion và volume field continuity, native HUD fonts với OFL, final concat exact PTS, AAC stereo.
- Không tạo repository mới, giữ branch riêng; không ảnh hưởng run fruit.
- Chỉ render lại lỗi có bằng chứng. Chưa xác minh quyền/tải asset thực thì không tạo asset giả.

## 5. Điều kiện chất lượng cho triển khai theo EP03

A. Reference intake: nguồn MP4 đọc được, hash, đúng video, frame count/timing, audio. Tạo bảng mọi cut events và stage boundaries. So từng cảnh/shot, không dùng timecode Watermelon giả làm EP03.
B. Model intake: tải GLB/BLEND có quyền, verify license/origin/size/hash; kiểm kê hình học/material/UV, các component và mặt cắt. Không gán asset sẵn là đạt chỉ vì số tam giác.
C. Scene calibration: khóa camera, ánh sáng, môi trường, HUD, đoạn macro-to-micro, trục/mặt phẳng và target giữ lại. Thay các override không phù hợp; dùng lại phần chung. Chạy preflight tích hợp với một tập điểm đại diện trên toàn tuyến và chuyển động liền mạch ở handoff quan trọng.
D. Full production: chỉ xuất candidate sau khi đủ bằng chứng cơ bản, tối đa runner trong quota thực, không lặp nhiều revision vài frame. Không trộn các bản render khác source identity khi chưa đánh giá ranh giới.
E. Kiểm định 3 vòng: (1) hình học/material/ánh sáng/độ tương đồng bằng ảnh cùng frame; (2) motion, camera, nhịp cắt, handoff, history, seam trên clip; (3) toàn MP4, chính xác frame/PTS, audio AAC, sync, continuity và sửa đoạn lỗi. Technical_PASS không phải visual_ACCEPTED.
F. Final chỉ sau khi review thực tế. Không ghi bừa phần trăm giống hoặc khẳng định đạt khi thiếu MP4 EP03.

## 6. Kết luận

Source hiện tại là bản adaptation dựa trên Watermelon, không phải bản tái tạo đã so khớp EP03 Hamburger. Mấu chốt: thu hồi đúng tham chiếu trước khi cố định tuyến zoom, camera, shader và audio. Đề xuất giữ kiến trúc render chung và thay dữ liệu/asset/scene calibration riêng, không viết lại toàn bộ. Tài liệu này không sửa hoặc hủy job hiện hữu. 
