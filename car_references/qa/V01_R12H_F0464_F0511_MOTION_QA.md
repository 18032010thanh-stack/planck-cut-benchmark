# R12H — kiểm định chuyển động F0464–F0511

**Kết luận: S22 chưa đạt nhịp xuất phát; môi trường chưa được khóa.** Render bắt đầu trôi xe trái ởF491, trong khi source giữ đếnF494 rồi chuyển động từF495. Render lại giảm tốc cuối cảnh khi nguồn đang tăng tốc mạnh. Cut475/500 khớp; chuyển động van được giữ phần lớn. Khói, màu sơn, đèn hậu và bối cảnh còn sai lệch.

## Phạm vi và bằng chứng

Đã xem đủ48frame ở24FPS: S21tail464–474, toànS22 475–499, S23head500–511. Native540×960; comparison1080×960, source bên trái, render bên phải. Đây là đoạn2,000000s; source19,333333s đến21,291667s, hết tại21,333333s. Chưa kiểm định512–533 hoặc full1080×1920, âm thanh và diễn xuất.

- Render commit `32db8c57e7504fdb5ba210d3fb77ad794262f3d9`, run49174104829/1.
- ComparisonSHA `9b552a8efd1da53c8a4e45df13f436acfdf42a22a523a04489b80df8d1a89ad0`.
- AssemblyJSON SHA `2721c50c43ae882929a1986cacdda9460396e3a9a7710a6e2f9769fc3809f6ea`.
- VideoTool `sediment://file_000000008a888206919c0a3020dc7e6b`;22trang,48ảnh, cursor cuối null. ẢnhF477 tại0,541666667s từng bị budget đầu ra loại ởtrang5; đã emit lại từ kết quả lưu và xem riêng trước khi tiếp tục. **Không còn ảnh/trang thiếu.**
- Hash48PNG,3 `job_receipt.json`, per-frame SHA/source/timestamp được xác minh. `receipt_sha256` chỉ `job_receipt.json`; hash `frame_records.json` được ghi riêng trong JSON.
- Native render lặp pixel ở đoạn hold465–472 không tự chứng minh mất frame: nền/camera đứng yên và actor đang vắng mặt. Không dùng điều đó để công nhận diễn xuất.

## Nhịp được giữ lại

| Mốc | Quan sát |
|---|---|
|464–474|Giữ cabin shot, không cut/teleport bất thường. Housing/trim còn sai hình thể.|
|475 /19,791667s|Cut sang cửa bên đúng frame ở hai phía.|
|475–488|Van trắng chạy phải→trái ở cả hai. Native hết thân xe khỏi khung ở487; source còn mép nhỏ487 và hết488: lệch endpoint khoảng1frame, chưa phải timing hoàn toàn chính xác.|
|500 /20,833333s|Cut sang rear-three-quarter đúng frame. Pose/spin499→500 liên tục số học nhưng vận tốc chưa đúng.|
|500–511|Có hành động xe lùi xa theo phối cảnh và xoay vào đường, cùng các xe nền. Không công nhận full drift hoặc khói đã đạt từ12frame này.|

## P1 — launch curve S22 sai nhịp và dạng tăng tốc

Landmark đo trong từng nửa540×960 bằng normalized cross-correlation ởactualclip, sau khi đã xem chuỗiVideoTool. Baseline490. Tay nắm nằm ngoài vùng nhân vật che; cộtB sớm xác nhận độc lập. Các centre thuộc hai template khác nhau nên đánh giá **độ dịch chuyển trong từng phía**, không coi khác biệt centre tuyệt đối là pin3D tương ứng.

| Frame | Source handleX | SourceY | Native handleX | NativeY | NCC source/native |
|---|---:|---:|---:|---:|---:|
|488|448|644|440|646|0.974/1.000|
|489|448|644|440|646|0.994/1.000|
|490|448|644|440|646|1.000/1.000|
|491|448|644|435|646|0.997/0.971|
|492|448|644|418|647|0.988/0.963|
|493|448|644|395|648|0.988/0.902|
|494|449|644|367|649|0.974/0.801|
|495|440|650|335|651|0.981/0.791|
|496|410|661|308|652|0.943/0.763|
|497|354|670|284|653|0.958/0.724|
|498|268|671|266|654|0.913/0.711|
|499|147|654|261|654|0.917/0.681|

Source giữx448±1 qua494 rồi đi−9,−30,−56,−86,−121px/frame ở495–499. Native đi−5px ngay491, lên khoảng−32px/frame ở495 rồi giảm về−5px/frame ở499. CộtB source giữx506±1 qua494, native baseline riêng là522 và đi517 ở491,503 ở492,483 ở493,455 ở494; không đồng nhất absolutecentre hai phía. Các match cộtB native495–499 và source498–499 bị loại vì thay đổi pattern/tọa độ và NCC thấp; không dùng chúng làm bằng chứng. Tay nắm muộn native có NCC0,68–0,79 nên số nguyên cuối dùng để corroborate xu hướng đã nhìn thấy, không làm calibration độ chính xác cao.

Nền xa source giữx379 ở490–499; native x490→497, theo camera dolly hiện hành. Đây là drift nền nhỏ có thật, không phải chuyển động nhân vật.

### Curve hiện hành và bằng chứng code

BlockS22 hiện hành byte-identical vớiH; SHA256:
`7cc32df01e0a372f0c321342c71cc86ef8e3bc81c1dc03783958346e528ad8f2`.

H `environment.py`669–686; local tại thời điểm review788–805:

```python
q = clamp((frame - 490) / 9, 0, 1)
e = q*q*(3 - 2*q)
travel = .72*e
position = (0, -travel, 0)
spin = travel/.3208
camera_y = -.139956 - .34*e
target_y = .089120 - .34*e
```

Camera theo xe0,34m; dịch chuyển xe tương đối camera chỉ0,38m. Smoothstep buộc vận tốc về0 ở499, trái với tăng tốc nguồn ở cuối shot.

| Frame | Travel xe m | CameraY m | Travel tương đối m | Vận tốc analyticS22 m/s |
|---|---:|---:|---:|---:|
|490|0.000000|-0.139956|0.000000|0.000000|
|491|0.024691|-0.151616|0.013032|1.137778|
|492|0.090864|-0.182864|0.047956|1.991111|
|493|0.186667|-0.228104|0.098519|2.560000|
|494|0.300247|-0.281739|0.158464|2.844444|
|495|0.419753|-0.338173|0.221536|2.844444|
|496|0.533333|-0.391808|0.281481|2.560000|
|497|0.629136|-0.437048|0.332044|1.991111|
|498|0.695309|-0.468296|0.366968|1.137778|
|499|0.720000|-0.479956|0.380000|0.000000|

F499/F500 đều position(0,−0,72,0), spin2,244389rad. Tuy nhiên S22 có đạo hàm endpoint0; S23 right-derivative của segment đầu là(1,3152,−3,9408,0)m/s, yaw−1,6374rad/s theo PCHIP `location_city.sample_street_motion`. Cùng pose không bảo đảm cùng vận tốc. Cutcamera là chủ ý; lỗi là timing và curve xe/camera, không phải sự tồn tại của cut.

**Không sửa curve trong nhiệm vụ này.** Chờ canaryS23 500/508/515/522/530; sau đó giải chung hold475–494, tăng tốc495–499, endpoint pose/velocity, wheel phase và birth history khói. Không chỉ kéo key để làm khớp một ảnh.

## Các sai lệch hình ảnh/chuyển động khác

| ID /mức | Frame | Quan sát và giới hạn nguyên nhân |
|---|---|---|
|H464-CABIN-02 /P1|464–474|Mirror/overhead native là oval/slab trơn, khác housing/support/detail nguồn; đường A-pillar và mép trên cửa khác. Door top native cao hơn khoảng30px trong panel diagnostic. Camera agent đã nhận finding, sở hữu candidate assembly mới; báo cáo chỉ mô tảH, không kết luận candidate chưa render.|
|H464-CLEAN-03 /P1|475–511|Xe native sáng cam hơn, roof/door có sheen trắng rộng; nguồn giữ đỏ sâu và reflection cục bộ. Đèn hậu native nâu tối thay red/white rõ; cản sau có gợn và widebody silhouette khác. Cần AOV/model audit, chưa đủ bằng chứng đổi shader/đèn/exposure.|
|H464-SMOKE-04 /P1|500–511|Nguồn đã có puff trắng rõ500–503, wake tách cụm và kéo dài. Native bắt đầu haze xám yếu rồi phát triển thành màn thấp trơn, thiếu độ trắng/tách lobe. ReceiptH là analytic sparseVDB cohort-dilutionR02; không suy candidate mới đã sửa.|
|H464-WORLD-05 /P1|475–511|Khối nhà hồng/teal và palm có, nhưng facade, cửa sổ, cây, weathering tường, nền/bóng thiếu đặc trưng. NativeS23 có khecurb gần đen kéo dài, nềnxámphẳng; nguồn có bờđườngấm/texture/bóng phânmảng.|
|H464-S23-POSE-06 /P1 chờcanary|500–511|Recede/turn có nhưng tốc độ đổi vị trí roof/trunk/rear và silhouette chưa khớp; rear native thấp hơn màn hình ởgiai đoạnđầu503–506. Modelwidebody khác cùng tồn tại nên không thể chữa bằng một bboxscale. Không chạy optimizer mới.|

## Gate giữ mở

Đây làactualH32db8c, trước các sửaI–Q/S. S22 hiện hành đã xác minh vẫn giữ đúng block gây lỗi; các hệkhác phải xem bằngactual riêng. Không có character/contact/audio/full-video pass. Dirty material/winding đã frozen không bị thay đổi. Không sửa source, request, Git haycheckpoint; không renderlocalBlender.

**VISUAL_PASS=false; MOTION_PASS=false; whole_video_qa_round_increment=0.** JSON đi kèm giữ pagecoverage,48 frame mapping,hash,fullcurve và số đo thô có đánh dấu rejectedmatches.
