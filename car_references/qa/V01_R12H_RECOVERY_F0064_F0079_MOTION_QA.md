# R12H recovery — kiểm định chuyển động F0064–F0079

**Kết luận: chưa đủ điều kiện khóa môi trường.** Đã xem đủ16frame theo lưới24FPS; giữ được cutF70 và các nhịp chính của điện thoại. Hình thể đầu xe, bánh xe và chất lượng bối cảnh còn sai lệch rõ. Đây là kiểm định một đoạn0,666667giây, không phải một vòng kiểm định toàn video.

## Bằng chứng và giới hạn

- Source render: `119f2ab7067bbd1b232f15dc3ce7e9b6e4f92082`; run49182728123, attempt1.
- Video nguồn bên trái; render GitHub thật bên phải. Native540×960, pair1080×960,24FPS. **Chưa kiểm định final1080×1920.**
- Frame64 tại2,666667s; frame79 tại3,291667s; hết đoạn ở3,333333s.
- Comparison SHA256: `a36ba7d041d2b7ce9cfdcb08f53b3c0c98844d1921e4e52ae1e9a09037051c30`.
- Assembly JSON SHA256: `a4db51fc2089509f8765fd6eed2e4d489c063c722e9b8149e3b40b689e140eff`.
- Đã xác minh16PNG, hai `job_receipt.json`, nguồn commit, SHA theo từng frame và timestamp `frame/24`. Trường `receipt_sha256` trong assembly là hash của `job_receipt.json`, không phải `frame_records.json`.
- VideoTool source: `sediment://file_00000000e6fc82069d6a92bc84498fad`. Xem đủ8trang,16ảnh, cursor cuối null; không bỏ ảnh/trang. Các timestamp và toàn bộ hashPNG nằm trong JSON đi kèm.
- Clip chủ ý không có âm thanh. Nhân vật chưa tích hợp: không đánh dấu nhân vật vắng mặt là lỗi render, đồng thời không công nhận tay/chân/điểm tiếp xúc đã đạt.

## Nhịp đã giữ được

| Frame | Quan sát cùng frame và theo chuỗi24FPS |
|---|---|
|64–66|Cả hai giữ low front-quarter view; không có cut bất thường hay vật thể biến mất.|
|67|Điện thoại đổi tư thế trên cùng nhịp cử chỉ nhìn thấy ở nguồn. Tay/điểm tựa vẫn chưa được kiểm định.|
|70|Cut sang góc hông/bánh trước đúng frame ở cả hai phía; clip-local0,250000s, source2,916667s.|
|70–79|Drift liên tục của xe/bối cảnh và điện thoại; không thấy một frame reset tư thế hoặc thiếu ảnh. Không suy ra phần còn lại củaS04 đã đạt.|

## Sai lệch cần giải quyết

| ID / mức | Phạm vi | Quan sát trực tiếp | Hướng truy nguyên |
|---|---|---|---|
|REC64-CAR-01 /P1|64–69|Miệng cản, splitter và độ gãy bề mặt khác nguồn; mảng sáng nhạt rộng và một số crease làm mất hình mảng đỏ. Headlamp native tối/đục hơn reflector nguồn.|Giữ riêng vấn đề model/normal và BRDF/ánh sáng. Kế thừa front/AOV đã có; không đổi camera hoặc exposure để che.|
|REC64-WHEEL-02 /P1|64–79|Mâm gần đen, cấu trúc nan/viền và độ lộ caliper khác wheel tông bronze/tối có hardware ấm của nguồn. Sai lệch giữ qua cut70.|Audit vật liệu/normal/model. Clip recovery không có bằng chứng áp dụng caliper refinement mới.|
|REC64-CONTEXT-03 /P1|64–79|Tán cây native thành các khối đơn giản, thân sáng và tầng bụi thưa; đồi, nhà thấp, hàng rào và bờ đường ít chi tiết, thiếu chiều sâu và biến thiên bóng ấm.|Bối cảnh/material thực; bố trí thô có nhưng chưa phải world lock.|
|REC64-SIGNS-04 /P2|70–79|PARK HERE/MILK/dairy/drinks đã hiện đúng vùng tổng thể; font, độ dày chữ, dòng phụ và tỷ lệ panel còn khác.|Chi tiết bảng hiệu, giữ world-space và kiểm tra nhiều frame.|
|REC64-GROUND-05 /P2|64–69|Vạch gần camera vàng hơn và đường chéo màn hình thoải hơn vạch ochre nguồn; hoa văn nền/bóng khác.|Đối chiếu vạch3D và camera cùng nhau; không chỉ fit một ảnh.|
|REC64-PHONE-06 /gate tiếp xúc|64–79|Giữ được điện thoại và nhịp đổi tư thế, nhưng chưa có bàn tay/diễn xuất để chứng minh tiếp xúc.|Dùng trajectory làm candidate cho actor integration, chưa đóng gate.|

## Trạng thái các sửa đổi mới

Receipt64/70/79 có `clean_front_fascia_refinement`, không có `front_intake_geometry` hoặc caliper diagnostics. Trước khi freeze, root đã fetch object119f…; git diff chỉ ra environment.py giữ nguyên H, còn physical_phone.py chuẩn hóa quaternion sau nội suy và thêm diagnostics/guard. Pose keys, vị trí, góc và timing không đổi. Recovery không bao gồm các candidate front-intake/caliper mới. Các canary construction củafront/caliper về sau không thay thế bằng chứng hình ảnh cho64–79.

Không sửa source production, request, checkpoint hay Git. Không render Blender cục bộ. **VISUAL_PASS=false; MOTION_PASS=false ở cấp nghiệm thu; whole_video_qa_round_increment=0.** Kết quả giữ lại là cut/gesture/continuity cục bộ, không phải chứng nhận toàn cảnh hoặc final.
