# Đặc tả tái tạo Dream House — dùng chung cho V1 và V2

## 1. Phạm vi và cách đọc bằng chứng

Nguồn duy nhất để xác định nội dung là MP4 người dùng cung cấp. Dữ liệu kỹ thuật được đọc từ chính file: 1080 × 1920, 24 fps, 599 hình, phần hình dài 24,958333 giây; AAC stereo 44.100 Hz dài 25,007891 giây. Hai bản dựng giữ toàn bộ 599 hình và toàn bộ track âm thanh. Frame trong tài liệu là **1-based**, thời điểm đầu frame bằng `(frame − 1) / 24`; đầu mốc kế tiếp là mốc kết thúc độc quyền của cảnh trước.

`reference_spec.json` là timeline máy đọc; `reference_effects.json` chứa các giá trị chuyển cảnh đo được; `source_identity.json` xác định file nguồn bằng SHA-256. Các ảnh tham chiếu trong bảng đối chiếu được ghi nhãn riêng. Chúng không đi vào material, compositor hoặc picture master của hai video.

### Quan sát trực tiếp

- Nhân vật có màu phẳng, viền đen, tóc góc cạnh, nét mặt được vẽ rõ và hai mức sáng/tối trên áo. Bàn tay, lông mày và góc miệng có vai trò kể chuyện lớn.
- Bối cảnh có phối cảnh ba chiều, texture bề mặt, bóng tiếp xúc, phản xạ trên xe, foliage nhiều lớp và độ sâu trường ảnh. Bối cảnh chi tiết hơn nhân vật rất nhiều.
- Nội dung là chuỗi từ chối ba kiểu nhà, chấp nhận kho hoang, dọn/cải tạo nhanh, khoe garage và đập tay. Các cú cắt và thay đổi cỡ cảnh tạo nhịp; không phải một camera đi xuyên suốt một không gian.
- Nhà kho hoàn thiện vẫn là phòng bê tông thô, không biến thành showroom bóng bẩy. Xe, gym, giường và bàn máy tính là những cụm nội dung riêng, đều phải xuất hiện.

### Điều chưa xác định được từ MP4

Không có bằng chứng xác định phần mềm, renderer, asset gốc, kỹ thuật rig gốc hoặc việc nhân vật gốc là sprite 2D, mesh 2.5D hay mesh toon 3D. Vì vậy, “nhân vật toon trong môi trường 3D” là chiến lược tái tạo được thử bằng render thật, không phải kết luận về dây chuyền sản xuất gốc. Tên lời thoại dưới đây được đọc từ caption; không suy diễn lời nói ngoài caption khi chưa nghe được âm thanh qua công cụ.

## 2. Quy chuẩn toàn video

### Nhân vật và rig

**Hero:** da đào nhạt, tóc nâu đậm có đỉnh và chân tóc gãy khúc, áo hoodie đỏ với mảng bóng đỏ sẫm, quần xám rộng, giày trắng viền đen. Khuôn mặt lớn và vai áo mềm; không biến đầu thành hình hộp hay các khớp thành các miếng giáp. Mắt nhắm ở frame24 đi cùng nụ cười trắng rộng. Frame194 là nghiến răng/nhăn mắt, không phải miệng tròn ngạc nhiên. Frame255 có nụ cười kín và hai tay chạm thái dương.

**Friend:** da nâu ấm hơn hero, tóc nâu có độ phồng, áo polo xanh lá với cổ bẻ nhọn và tay ngắn, quần xám, giày trắng. Cần giữ khác biệt màu da, tóc và cổ áo; không chỉ đổi màu chiếc hoodie đỏ. Khi đối thoại, mắt và thân hướng về người đối diện. Trong high-five, cả hai ở góc nghiêng, tay dùng lấy đà cũng là tay chạm nhau.

V1 dùng hệ nhân vật 2.5D tự dựng, các bộ phận và nét mặt được keyframe trong `Cartoon`. V2 nhập rig `casual-walker`, chỉnh tỷ lệ, màu, contour và biểu cảm trên geometry có sẵn. Hệ điều khiển V2 gồm `character`, `arm_target`, `pose`, `crouch_contact`, `stage` và `bake`. Các action gốc được giữ lại khi phù hợp để tái sử dụng. Biểu cảm bằng texture tự viết từ code là shader/texture chỉnh sửa; không phải ảnh AI và không phải frame nguồn.

### Ánh sáng, vật liệu và camera

Ngoại cảnh cần ánh sáng ngày, bóng có hướng, mặt đường có thay đổi roughness và hàng cây tạo nhiều lớp xa/gần. Khu hoang có trần thấp, mảng vữa đen/xanh loang lổ, lỗ thủng không quá đều, dây leo và bụi mờ. Không chiếu sáng kho hoang như căn phòng sạch. Khu hoàn thiện có bê tông xám trung tính, dây/ống đen, đèn thanh trắng, bóng mềm dưới xe và đồ đạc. Các bề mặt phải phân biệt được kính, cao su, sơn xe, kim loại, vải chăn và vữa; không dùng chung một màu xám/phản xạ cho tất cả.

Camera ở mỗi cảnh có vị trí, tiêu cự và mục tiêu riêng. Quy mô người đứng tiền cảnh ở cảnh nhà đầu tiên không được tái dùng máy móc cho hai lần lướt sang nhà tiếp theo. Shot423 phải nhìn từ cửa ra ngoài, thấy hero bị cắt ở mép trái và cây phía bên kia đường; một góc gần thẳng đứng chỉ thấy gạch lát là sai bố cục. Shot588 phải có ghế tập/dumbbell thấp ở tiền cảnh, không để thanh rack cắt qua mặt hai người.

### Chữ, chuyển cảnh và âm thanh

Tiêu đề “GUY’S DREAM HOUSE:” là chữ đen đậm trên bảng vàng bo góc. Vị trí gần x540/y326 trong khung1080×1920. Chữ được typeset lại bằng font có giấy phép; không cắt bitmap từ nguồn. Caption trắng, viền đen, gần x540/y1285. Kích thước được đối chiếu bằng glyph thực; cỡ ASS54 ban đầu nhỏ hơn nguồn, nên đã hiệu chỉnh về78 sau probe.

Hero fade-in141–150 và background dissolve152–161 là **hai quá trình riêng**: cần21 hero RGBA, một park không có người và7 warehouse tail. Alpha có dữ liệu đo trong JSON; layer phải được xem bằng mắt, không chỉ kiểm có kênh alpha. White flash357–367 phủ cả chữ, trắng hoàn toàn364–365. Impact589–597 tác động lên cảnh trước khi đặt chữ; bình thường trở lại598. Shader impact gốc chưa biết; posterization và tia xuyên tâm được ghi rõ là tái tạo gần đúng.

Hai bản dùng cùng track AAC của file đầu vào với packet payload giữ nguyên để tách khác biệt hình ảnh/asset. Việc này không chứng minh có quyền thương mại đối với audio. File final phải giữ cả đuôi audio25,007891 giây, không cắt theo độ dài phần hình.

## 3. Đặc tả từng cảnh

Các phương án dưới đây mô tả cách triển khai, không phải lời xác nhận rằng mọi chi tiết đã đạt. Trạng thái đạt/chưa đạt nằm trong hồ sơ QA có gắn revision và render thực tế.

### S01 — Nhà cottage xuất hiện · frame1–11 · 0,000–0,458s

Hero nhìn từ sau ở mép trái, qua đường tới lô đất; cottage trắng hiện lên nhanh. Nhà có mái đúng chiều, front gable, cửa sổ cong và phần hiên bên phải. Cây/fence không bị biến mất trong cú pop. Hero lớn ở tiền cảnh nhưng không che toàn bộ căn nhà.

V1 dựng cottage bằng `cottage`, cửa cong bằng `arched_window`, lắp foliage tải sẵn. V2 dùng `red-cottage`, sơn lại trắng và chỉnh tỷ lệ/geometry mái-hiên từ model gốc. Đường và fence V2 từ model có giấy phép; V1 được phép dựng. Kiểm frame1/7/11 để xác nhận reveal, hướng mái, tỷ lệ cửa và bóng; kiểm bóng/scale không giật ngoài chủ ý pop.

### S02 — “Nah / too small” · frame12–35 · 0,458–1,458s

Chân dung trước cây mờ; hero khoanh tay cao theo đường chéo, mỗi bàn tay ôm bắp tay đối diện. Mắt nhắm và miệng cười trắng rộng tại24. Cổ hoodie, silhouette tóc và bàn tay phải đọc được; không khoanh thấp thành một thanh ngang và không xòe tay rời bắp tay.

V1 điều khiển bộ phận 2.5D; V2 dùng rig nhập và mục tiêu cổ tay/khuỷu. Cả hai giữ camera/perspective người so với cây. Caption “Nah”12–25, “too small”26–40, nên chữ sau cố ý đi qua cú cắt36. Kiểm tiếp xúc hai tay, khuỷu không nhọn như giáp và đường viền không tự chồng thành vết đen.

### S03 — Cottage sang mansion · frame36–53 · 1,458–2,208s

Quan sát sửa ngày13/12/2026 từ các frame36–47: cảnh qua vai ở bên trái; mansion rơi từ trên xuống ở40–42, đồng thời camera lùi và nhân vật nhỏ lại. Cottage còn hiện phía dưới qua41 rồi mất khi mansion chạm đất42. Đây không phải whip-pan. Biệt thự nhiều ô cửa cong, chi tiết cornice/pilaster, mansard/dormer và balustrade; không thay bằng khối nhà trắng không có tỷ lệ cửa đúng.

V1 dựng kiến trúc riêng với mái/dormer/balustrade. V2 chỉnh mansion tải sẵn, có thể lắp module arched-window-wall tải sẵn nếu provenance được ghi đầy đủ. Cây/đèn/đường giữ liên tục trong pan. Kiểm cỡ đầu hero thấp hơn S01, mặt tiền không méo do scale, mansion rơi đúng40–42, nền đường liên tục và không lộ khoảng trống ngoài set.

### S04 — “too big” · frame54–68 · 2,208–2,833s

Trở về chân dung; hero đưa một tay để gạt bỏ lựa chọn. Bàn tay cần ở trong khung và có hành động tương ứng nét mặt. Giữ cùng trang phục và hướng ánh sáng với S02. V1 dùng pose/đường cong tay, V2 dùng rig và vị trí cổ tay. Kiểm đầu-cuối hành động, độ rõ của ngón tay và caption54–68.

### S05 — Mansion sang villa · frame69–85 · 2,833–3,542s

Whip-pan khoảng76 tới villa hai tầng màu trắng, các khối hộp, kính lớn và mảng ốp gỗ. Hero nằm thấp ở trái, không che mặt tiền. V1 dựng villa với `modern`; V2 chỉnh `modern-house`. Kiểm cửa kính, bóng mái và tỷ lệ chiều ngang/cao; không xem việc asset mang tên modern-house là đủ để đạt tương đồng.

### S06 — “not my style” · frame86–117 · 3,542–4,875s

Hero shrug bằng hai tay mở ra ngoài; lòng bàn tay đọc được. Caption86–106 rồi mất, pose tiếp tục. Hai tay không dựng cứng sát đầu và không xuyên thân. V1/V2 dùng cùng nhịp keyframe nhưng rig riêng. Kiểm các frame đầu/giữa/cuối để tránh giữ một pose suốt cả1,33 giây.

### S07 — Kho công nghiệp và hero fade · frame118–154 · 4,875–6,417s

Nhìn chéo góc kho xám từ bên kia đường: cửa cuốn lớn, cửa người hẹp, cửa sổ nhà máy cao, cột/dây điện và cây. Camera tiến/lướt nhẹ. Hero xuất hiện dần141–150, trong khi kho vẫn tồn tại phía sau. V1 dựng shell đúng layout; V2 ghép/sửa warehouse tải sẵn, không dùng balcony pit-garage khác cấu trúc.

Kiểm frame135 và các frame141/145/150/154. Layer hero phải chỉ có người, transparent bên ngoài; clean park phải không có người. Những hide_render F-curve không được ghi đè phép cô lập khi render. Dữ liệu alpha đúng nhưng hình sai vẫn là FAIL.

### S08 — “It’s perfect” · frame155–185 · 6,417–7,708s

Park thay kho tới161, hero đã đục hoàn toàn; nhân vật cười hài lòng, tay ở cạnh người. Cột/crossing signal ở hậu cảnh hỗ trợ nhận diện vị trí. V1/V2 có camera S08 và hero plate tương ứng, không dùng ảnh tham chiếu làm nền. Caption162–180. Kiểm không nhân đôi hero hoặc xuất hiện một hình người mờ phía sau do park plate chưa sạch.

### S09 — Bước vào, nhăn mắt · frame186–199 · 7,708–8,292s

Nhìn từ trong cửa ra ngoài; hero khá gần, đầu và thân chiếm phần lớn khung, mắt siết và răng nghiến, hai tay thấp. Nền thấy phần shutter/đường/cây, không chỉ một bức tường trong kho. V1 đổi vị trí camera và facial pose; V2 đổi rig expression và camera trên scene độc lập. Kiểm exact194; fullbody xa với một tay ngang được ghi là sai cảnh, dù vẫn có nhân vật và kho.

### S10 — Kho hoang · frame200–248 · 8,292–10,333s

Máy nhìn rộng hơi tiến vào: hai xe rỉ bên trái, máy cũ bên phải/phía sau, rubble dày trên sàn, cửa sổ công nghiệp bên phải, trần mốc thủng và dây leo. Caption từng từ “oh”200–210, “my”211–221, “God”222–233. Phần còn lại giữ thời gian nhìn vào chi tiết.

V1 dựng shell rồi nhập xe hỏng/rubble/máy thật; V2 sửa `abandoned-warehouse` và các model tải sẵn. Cả hai cần kiểm số lớp rubble, chỗ bánh xe chạm sàn, kính/vữa/rỉ khác vật liệu, cửa sổ không thành mảng đen kín. V2 bắt buộc đo mặt sàn từ mesh: floorZ khác0 từng làm mất chân/rubble; không chỉ kiểm actorrootZ=0.

### S11 — “jackpot!” · frame249–262 · 10,333–10,917s

Hero quỳ gần camera, hai bàn tay ở thái dương. Một đùi/knee kéo xuống rõ, đùi kia nghiêng ngang, bàn chân gập phía sau không lộ như tư thế ngồi xổm. Có xe hỏng và đổ nát bao quanh. Nụ cười kín, brows nâng. V1 dùng silhouette quỳ phù hợp; V2 chỉnh pose chân trên rig gốc, không tạo chân thay thế từ V1. Kiểm exact255, độ dài đùi, mặt sàn thực và tiếp xúc tay-đầu. Caption kéo sang264.

### S12 — Dọn sạch tốc độ cao · frame263–335 · 10,917–13,958s

Đây là đoạn động lực học chính, không được thay bằng debris tự biến mất trong khi hero đứng yên. Mốc quan sát:263 gần với chổi;269 lùi giữa phòng;275 xa phía sau;281 trở lại phải tiền cảnh;287 nhảy cùng chổi và rubble đã hết;299 ở máy bên phải;305 đẩy xe cũ ra trái;311 trở lại máy;323 sau-trái;329 bên trái;335 đã bắt đầu thay mái.

Rubble còn dày281 và hết287: khoảng xóa/chuyển có chủ đích282–287. Hai tay bám cán chổi, đầu chổi ở cao độ sàn phù hợp. Khi đẩy xe/máy, tay, thân và vật thể dùng các quỹ đạo tương thích, có vào/ra tiếp xúc và chuyển trọng tâm. V1 dùng `sampled_path`, V2 dùng `path_at`/`arm_target`; không lấy một curve trượt của đồ vật rồi bỏ chuyển động người. Kiểm clip24fps toàn263–335, không chỉ ảnh270. Hành động nhanh có thể phi thực tế theo nguồn, nhưng vật thể không được xuyên người/người đứng ngoài cuộc.

### S13 — Cải tạo mái, tường, đèn · frame336–366 · 13,958–15,250s

Mái cũ tách/lên, hero ở thanh cao, mái mới lắp, tường/sàn sạch, conduit đen và đèn thanh trắng hình thành. Mốc đầu mái được thấy ngay335 của cảnh trước; không ép đợi336 làm chậm1frame. Ánh sáng sạch dần khác khu hoang. Flash bắt đầu357;364–365 trắng.

V1 dựng mái/đèn/ống theo scene; V2 dùng ceiling panel, wall, pipe và LED lấy từ model có sẵn với provenance. Tắt/bật theo timeline bằng keyframe có bake để mở .blend vẫn chạy đủ. Kiểm mesh mái không xuyên mặt hero, đèn xuất hiện đúng giai đoạn, môi trường không biến sạch trước hành động.

### S14 — Friend chất vấn · frame367–413 · 15,250–17,208s

Góc ngoài kho, friend xanh bên trái, hero đỏ bên phải gần cửa. Friend ra dấu và nói “BRO!”367–372, “You said”373–388, “you got a new house!”389–413. Hero có thái độ tự tin. Frame367 còn flash nhạt rồi368 rõ.

Cả hai rig điều khiển riêng; gaze hướng vào nhau; cửa cuốn còn đóng tối phía sau. Không giữ một pose/miệng cười cố định suốt đoạn. Kiểm mặt nhìn đúng hướng, bàn tay vào khung, bóng chân và tỷ lệ tiền cảnh/hậu cảnh. Asset nhà kho dùng lại từ cảnh trước sau cải tạo, không đổi kiến trúc vô cớ.

### S15 — Góc từ cửa nhìn xuống · frame414–432 · 17,208–18,000s

Hero lưng bị cắt ở trái sau mép cửa, friend dưới thấp ở giữa-phải, đường và hàng cây phía trên. Friend mở tay, “What IS this?!”417–432. Góc cao nhưng vẫn có khoảng xa và hàng cây, không phải nhìn vuông góc xuống nền gạch.

V1/V2 dùng vị trí camera mới và bố trí actor phù hợp. Kiểm bbox friend, headtop≈42%height/feet≈70%height trên exact423 và silhouette hero trái; đây là mốc bố cục tương đối, không thay cho nhìn ảnh. Door edge chỉ che hero trái theo nguồn, không che mất toàn bộ đối thoại.

### S16 — Nút remote · frame433–445 · 18,000–18,542s

Cận hero cầm thiết bị đen có nút đỏ, ngón tay nhấn; biểu cảm tự tin. V1 tự dựng remote nếu cần; V2 dùng smartphone/thiết bị có sẵn, chỉnh hình và vật liệu. Tay phải bám thiết bị, mặt nút hướng vào camera, thao tác nhấn diễn ra trước cửa mở. Kiểm contact tay-thiết bị, không dùng một khối đen lơ lửng.

### S17 — Cửa cuốn nâng · frame446–475 · 18,542–19,792s

Ngoại cảnh chính diện rộng; shutter nâng để lộ garage và hai xe. Hero gần cửa người bên phải. Cửa phải che đúng xe khi thấp, không xuyên trần/khung và không làm xe hiện trước đúng lúc. V1 dựng lam cửa; V2 sửa cửa model gốc. Kiểm446/461/475 và clip để thấy cao độ tăng liên tục, không một bước nhảy duy nhất.

### S18 — Đuôi GT-R · frame476–505 · 19,792–21,042s

Xe bạc tiền cảnh trái, cánh gió, bốn đèn tròn, bánh đen, điểm đỏ, phản xạ cửa sổ; gym và desk ở xa. Model R35 có giấy phép của BlackSnow, dùng độc lập ở cả hai phương án. V1 dựng cánh gió phù hợp khi bản mirror thiếu; V2 lấy wing từ model electric-gt tải sẵn rồi chỉnh. Không thay R35 bằng một xe bất kỳ cùng màu.

Kiểm xe không bị cắt sai phía, wing cân đối, tail lamps không tối đen do texture bị gán nhầm, kính/tire/sơn phân biệt được. Camera và ánh sáng cần giữ chi tiết trên sơn bạc, không cháy thành trắng.

### S19 — Đầu cả hai xe · frame506–531 · 21,042–22,125s

GT-R bạc trái, NSX trắng targa phải với ghế đỏ, hai người ở cửa phía sau. Dùng NSX1990 của Lexyc16 có giấy phép. V1 chỉnh mái và làm ghế; V2 chỉnh mái của NSX và lấy ghế từ R35. Kiểm thứ tự xe, màu và cửa mui; vị trí người không nằm xuyên kính/xe; whiteNSX không bị phơi sáng mất mặt trước.

### S20 — Góc tập · frame532–548 · 22,125–22,833s

Rack đen, loaded barbell, bench, plate, rack dumbbell hai tầng, dumbbell rời và sàn cao su. Các cụm có hình dáng và cỡ thật, không chỉ vài cylinder. V1/V2 dùng free power-rack, weight-bench, dumbbell-rack; V1 có thể bổ sung chi tiết tự dựng, V2 chỉ sửa/nhân bản bộ phận có sẵn. Kiểm thanh tạ nằm trên gối đỡ, bench không xuyên rack và cỡ weights thống nhất.

### S21 — Giường · frame549–564 · 22,833–23,500s

Giường thấp đế tối, chăn xám nhăn, hai gối, tường bê tông. Dùng rumpled-bed tải sẵn chỉnh tỷ lệ và materials độc lập. Kiểm không còn mảng cam/wood trên chăn hoặc bề mặt phẳng như tấm ván. Giữ nếp vải và tiếp xúc gối/chăn/đệm; không biến thành một loại nội thất khác vì asset nguyên bản khác màu.

### S22 — Bàn máy tính · frame565–581 · 23,500–24,208s

Bàn chân đen, màn hình cong với hình abstract teal tự dựng bằng shader/code, hai loa đen, bàn phím/mouse/deskpad, điện thoại, mug/books, cây nhỏ, ghế đen. V1/V2 dùng desk/monitor/chair tải sẵn, chỉnh các thành phần theo quyền của từng phương án. Kiểm màn hình không bị viền/casing cũ xuyên thành tam giác/stripe, ghế không che hết bàn, hood xe không lấp khu desk. Texture màn hình không được lấy từ frame nguồn.

### S23 — High-five và impact · frame582–599 · 24,208–24,958s

Hai người nghiêng đối diện, lấy đà582–586, swing587–589;588 chưa chạm,589 bắt đầu tiếp xúc và impact. Hai root tiến gần, thân có lean và đầu gối phản ứng;598 trở lại màu với tay gần mặt và cơ thể đã follow-through. Không đổi tay giữa lấy đà và chạm.

Cả hai kiểm cả clip không effect để thấy tiếp xúc thật, rồi clip có effect để xem nhịp. Lowbench/dumbbells ở tiền cảnh, desk/windows sau trái, R35 sau phải. Rack không chắn mặt. Tia impact không dùng để che animation sai. Contact589–597 được đối chiếu theo hình, không suy ra chỉ từ tọa độ target; tay có thể đúng target nhưng rig evaluation sai.

## 4. Kiểm định và giới hạn so sánh

Vòng1 đối chiếu26 timestamp chung, đồng thời xem bổ sung frame có rủi ro. Vòng2 dùng clip24fps cleanup, shutter, high-five và các chuyển cảnh; kiểm pose, contact, camera, tiến trình và tính liên tục. Vòng3 xem toàn MP4, xác minh599frame/24fps/native1080×1920, đúng23cảnh, đầy đủ audio, không mất file/texture/decode. Render thành công chỉ là technicalpass. Mỗi nhận xét phải gắn revision; R15 sửa lỗi không làm R10 tự động trở thành PASS.

Hai phương án có cùng timeline, tiêu chuẩn, postproduction và cấu hình render chung. Chi phí source nghiên cứu, reference, hạ tầng và thử renderer được tách khỏi V1/V2. Những lần thất bại cũng được ghi; job retry không xóa chi phí thử trước. Tổng thời gian runner khác thời gian lịch vì chạy song song và chờ queue. Các native foundation đời đầu có adaptive threshold khác nhau, nên không dùng chúng để tuyên bố phương pháp nào nhanh hơn. Token, credit và tiền billed không có telemetry thì để trống/ghi rõ không được cung cấp.

Nguồn model, file tải, SHA-256, giấy phép và thông tin quy đổi nằm trong asset lock/manifest từng phương án. Mesh V2 cần truy về model gốc; một model tải rồi không dùng không được tính vào “asset sử dụng”, và một model decode không được tính thành hai asset. Source đã tạo, scene packed, camera, rig, action và shader được giữ lại cho việc thay câu chuyện sau này.
