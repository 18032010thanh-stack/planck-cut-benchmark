# ASTRA • Biên bản kiểm định bản giao

Ngày 13/12/2026, giờ UTC. Mốc bắt đầu 15:34:44. Hai lượt cuối hoàn tất trước 15:57:00. Tính đến khi đóng gói khoảng 25 phút, gồm phân tích, dựng, truyền tệp và kiểm định. Số liệu GitHub ghi trong qa/usage.json gồm 11 lượt, 10 thành công, một lượt so sánh đã hủy khi không nhận được tệp. 23 job cộng dồn 5.272 giây, tương đương 87 phút 52 giây runner do có chạy song song. Đây không phải số tiền tính phí. Không có dữ liệu credit GPT hoặc hóa đơn GitHub. Thời gian và tài nguyên không bao gồm lượt dựng môi trường GPT-6 Pro trước đó hay Per Floor.

**Kết luận**. Đủ phim, âm thanh, tệp sửa được và bằng chứng đối chiếu. Chưa đủ cơ sở xác nhận 90% tương đồng hình ảnh và chuyển động. Đặc biệt cần xem các bảng 7–11 và 16 khi đánh giá động tác nhỏ trong xưởng và high-five. Có chớp trắng ở F0362–0363 và đảo tương phản ngắn từ F0589.

## 1. Nguồn và phạm vi

- [Nhánh Astra](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/astra-ink-599-20261213) và [nhánh lưu môi trường](https://github.com/18032010thanh-stack/planck-cut-benchmark/tree/astra-ink-env-20261213) độc lập. Không sửa nhánh sản xuất hoặc Per Floor.
- Đã tra checkpoint 36c87bd727e44c91f6d178616a97a6524497be0b, bridge 3d59c8bc656662e94616040197357e49d3446b89, báo cáo R03 và biên nhận. Không tìm thấy chính tệp ASTRA_F553_ENVIRONMENT_23_SCENES_QA.zip trong đầu vào truy cập được. MANIFEST.json, SCENE_INDEX.csv và BLEND_DOWNLOADS.md được lập lại từ kết quả Actions. Bản gốc các biên nhận nằm trong qa/receipts.
- Khôi phục [lượt kiểm chứng](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49126024086) và [lượt phục hồi](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49126809493). S09 dùng artifact 16681139749. Đã kiểm 23 SHA-256 khi mở trên runner và kiểm lại khi giải nén gói chuyển giao. Không sử dụng diễn viên, pose, rig, mask hay animation của GPT-6 Pro. MP4 F553 lấy từ lượt 49116913302, băm ở qa/baseline.json, chỉ dùng làm cột giữa.
- Toàn bộ render phim, clip thử, so sánh và bảng ảnh được thực hiện trên GitHub Actions. Workspace chỉ soạn mã, khảo sát nguồn, giải mã để kiểm tra, đo, đóng gói và chuyển tệp. Không dùng AI tạo ảnh hay chèn hình gốc vào Astra. Lượt so sánh dùng bản tham chiếu bỏ âm thanh và mã hóa, khóa bí mật không đưa lên kho. Hai nhánh truyền tạm đã xóa. Bản so sánh rõ giao riêng.

## 2. Cách dựng và giới hạn

Dùng trực tiếp 23 .blend môi trường. [Lượt Cycles](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49128722183) dùng Blender 4.3 qua bpy, 9 samples, denoise, 13 nhóm, 61 mốc nền ở độ phân giải đích. Dựng lại chuyển động theo mốc bằng đổi trạng thái, pan, zoom, tách mép cửa, hòa hình và blur trên nền. Không ray trace riêng 599 nền. Cách này giữ chi tiết khung đã tính và cho phép sửa diễn xuất độc lập. Phần đánh đổi là parallax, độ rung, tốc độ cửa và bóng đổ không trùng toàn bộ với nguyên bản.

Nhân vật dùng đường Bézier 2D trong Cairo và xuất thêm sang Grease Pencil. Blender VSE giữ 23 điểm dựng. Bản phim dùng màu, nét và thứ tự vẽ từ mã vector. Xem SPEC.md và README.md. Những chuyển động nhanh dùng các dáng giữ 1–3 frame, các cận cảnh điều khiển mí, lông mày, hướng mặt và miệng riêng. Một phần khẩu hình bám biên độ giọng mới, một phần dùng mốc vẽ tay. Phối cảnh tay và bóng nhân vật là xấp xỉ trên mặt phẳng ảnh. Bản Grease Pencil là thư viện nét có thể sửa, không phải rig ngược tự giải tiếp xúc 3D.

## 3. Kiểm định thực tế

1. **Đồ họa và nhân vật.** [Sáu đoạn thử](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49129043517) nằm ở qa/tests.mp4. Chúng dùng nền probe gần nhất nên chỉ kiểm dáng và nhịp. [Bản ghép đầu](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49129419648) phát hiện F0151 nhân vật mờ, F0195 miệng cười, F0250 khoanh tay, hình cửa bị hòa hai vị trí. Đã tách hai hệ số chuyển cảnh, vẽ lại răng, đan tay, sửa góc sau và mép cửa. Có đủ 21 lớp F0141–0161 và bảy matte F0186–0192.
2. **Chuyển động.** [Vòng 2](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49130185917) làm lộ giày trước gối và tay cách nắp xe. [Vòng 3](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49130471075) sửa F0249–0366, giữ 481 hình còn lại. Bàn tay vẫn che mắt và tâm áo lệch. Thay đổi cách kiểm bằng đo vị trí và độ phủ mảng áo theo thời gian, kết hợp xem trực tiếp. [Lượt chốt](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49130743813) sửa hai nhóm F0001–0085 và F0249–0366. Đối chiếu framemd5 xác nhận 396 hình ngoài vùng sửa khớp bản R2, 203 hình mới khớp hai đoạn sửa. Tệp Grease Pencil 599 key và VSE 23 strip được mở lại trong Blender, kiểm các khoảng hình. 
3. **Toàn phim và tiếng.** Giải mã hết phim, kiểm tra khoảng thay đổi hình và điểm dựng, đo audio bằng ebur128. 599 timestamp cách nhau 512 đơn vị ở timebase 1/12288. H.264 1080 × 1920, 24/1, dài 24,958333 giây. AAC stereo 48 kHz cùng thời lượng. Mức tổng −14,1 LUFS, true peak −2,5 dB, không có mẫu giải mã vượt 0 dBFS. Không có khung đen toàn cảnh, hai khung rất sáng chủ ý. Kiểm âm bằng số liệu tín hiệu, chưa thẩm âm chủ quan. Nhạc, hiệu ứng, giọng mới khác bản gốc.
4. [Đối chiếu cuối](https://github.com/18032010thanh-stack/planck-cut-benchmark/actions/runs/49130768950) ghép cùng chỉ số từ ba bản 599 hình. Cột trái nguyên bản, giữa F553, phải Astra. 16 bảng 3240 × 2048 chứa 64 mốc, mỗi mốc có số frame và giây theo (F−1)/24. Video 1620 × 1024 không có tiếng. Đã kiểm số frame và giải nén thử toàn bộ bảng.

## 4. Diễn giải số đo

`measure.py` nhận diện mảng đỏ trên bản thu nhỏ, bỏ vùng tiêu đề, quy đổi khoảng cách về pixel của bản 1080. Bảng là trung vị sai lệch tâm mảng đỏ so với nguồn. Chỉ xét những hình có đủ mảng đỏ ở cả hai bản. Vật thể đỏ khác, nhòe và chuyển trắng có thể gây nhiễu.

| Đoạn | Số hình đo được | R1 | R2 | R3 | Bản giao |
|---|---:|---:|---:|---:|---:|
| F1–117 |117|59,1|50,0|50,0|30,3|
| F151–199 |49|17,5|13,5|13,5|13,5|
| F249–262 |14|25,0|55,7|57,4|16,2|
| F263–366 |86|20,4|17,0|16,7|14,1|
| F367–445 |79|28,6|28,3|28,3|28,3|
| F582–588 |7|17,5|18,1|18,1|18,1|

Độ lệch tâm nhỏ vẫn có thể đi cùng sai hình dáng. Trong cảnh dọn xưởng, trung vị IoU mảng đỏ chỉ 0,34. Mức này cho thấy cần xem lại góc thân, độ co tay và chuyển dáng, không thể suy ra phần trăm giống toàn phim. Cuối phim tay hai người gặp nhau nhưng tư thế chờ, khoảng chân, tương phản và điểm che bởi ghế chưa giống hẳn. Ở S14–S15 hướng nhìn, cử động tay áo xanh và góc máy còn khác. Bố trí xe cũ, độ sáng sàn, màu trời và hình mái cũng khác. Không dùng số lượng hình, độ phân giải hay băm tệp để công nhận mục tiêu thẩm mỹ.
