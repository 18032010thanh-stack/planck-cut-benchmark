from pathlib import Path
import json,csv
base=Path(__file__).resolve().parent
rows=[
('hero_red_hoodie','cartoon male red hoodie design and rig','Nhân vật áo hoodie đỏ','Một thiết kế nhân vật, gồm artwork front/back/profile, mesh/curve viền, biểu cảm và control rig; bảy instance cảnh vẫn tính một thiết kế.','HERO_'),
('friend_green_polo','cartoon male green polo design and rig','Nhân vật áo polo xanh','Một thiết kế nhân vật, gồm artwork và rig; hai instance cảnh vẫn tính một thiết kế.','FRIEND_'),
('cottage','gable cottage','Cottage mái đầu hồi','Một nhóm kiến trúc: clapboard, hai gable, cửa sổ vòm, porch, bậc và spring reveal.','cottage'),
('mansion','classical mansion','Biệt thự tân cổ điển','Một nhóm kiến trúc: facade vòm, mansard, dormer, pediment, balcony và balustrade.','mansion'),
('modern_villa','modern box villa','Villa hiện đại','Một nhóm kiến trúc gồm hai tầng hộp, kính, wood battens, fascia và boundary/gate.','modern'),
('warehouse_facade','warehouse facade','Mặt ngoài warehouse','Một nhóm shell ngoài gồm shutter, cửa người có hinge, jamb/lintel và pavement liên quan.','warehouse'),
('garage_shell','detailed garage shell','Shell garage cũ và mới','Một hệ kiến trúc nội thất với tường/sàn, cửa sổ, trần hỏng, beam/column và trạng thái sửa mới. Hai trạng thái không tính thành hai model.','garage'),
('road_site','road and sidewalk','Đường, vỉa hè và ground site','Một nhóm mặt bằng đường, sidewalk, road markings và ground planes của bối cảnh.','street'),
('street_infrastructure','utility poles and cables','Cột điện, dây và tín hiệu','Một bộ thiết kế hạ tầng lặp lại; street-lamp nhập ngoài được tính trong original models.','utility pole'),
('broom','broom','Chổi','Một prop handle/head/bristle; mọi pose và chuyển động grip cùng dùng model này.','broom'),
('remote','shutter remote','Remote shutter','Một prop thân remote và nút, gắn vào control bàn tay.','remote'),
('r35_extensions','R35 wing and lower trim','Wing và lower trim R35','Một nhóm geometry bổ sung tự dựng cho assembly xe; không phải một original R35 thứ hai.','V1 GT-R'),
('nsx_seats','NSX red seats','Ghế đỏ NSX','Một nhóm ghế tự dựng, hai chỗ ngồi là instance/bộ phận của cùng nhóm.','V1 red sport seat'),
('bed_extensions','bed pillows and low plinth','Gối và bệ giường','Một nhóm geometry bổ sung gồm hai gối và low plinth; phần giường nhập ngoài được đếm riêng.','V1 horizontal pillow'),
('speakers','desk speakers','Loa bàn','Một thiết kế loa, hai vị trí là bản lặp của cùng nhóm.','desktop speaker'),
('phone','smartphone','Điện thoại','Một prop điện thoại trên bàn.','smartphone'),
('mug','ceramic mug','Cốc gốm','Một prop cốc bổ sung trên bàn.','ceramic mug'),
('books','stacked books','Chồng sách','Một nhóm sách nhỏ với màu/placement khác nhau; không đếm từng hộp mesh thành asset riêng.','stacked book'),
('desk_plant','desk plant','Cây để bàn','Một nhóm chậu, thân và lá thủ tục; không bao gồm các cây thư viện nhập ngoài.','desk plant'),
('loose_dumbbells','loose dumbbells','Tạ tay rời','Một thiết kế tay cầm và bánh tạ, được đặt hai lần.','V1 loose dumbbell'),
('ceiling_services','ceiling service pipes','Ống kỹ thuật trần','Một nhóm đường ống dọc/ngang; mỗi cylinder không được tính là model riêng.','ceiling service'),
('pendant_fixtures','pendant lights','Đèn treo','Một nhóm hình học fixture/LED lặp lại; light datablocks và các thông số chiếu sáng không được tính thành model.','pendant'),
('hanging_ivy','hanging ivy','Dây leo','Một nhóm stem/leaf thủ tục được lặp nhiều lần; mỗi lá/curve không phải một asset.','hanging roof ivy')]
mods=[
('nissan_gtr_r35','Nissan Skyline GTR r35','CC-BY-4.0',False,True,True,'Giữ geometry body/wheels/cabin/lights của original. Đổi sơn bạc và cabin glass. Wing/trim tự dựng được ghi riêng trong authored group r35_extensions.','Black Snow'),
('honda_nsx_1990','Honda NSX 1990','CC-BY-4.0',True,True,True,'Chỉnh geometry roof/glass thành targa, sơn body trắng. Ghế đỏ tự dựng được ghi riêng trong authored group nsx_seats. Không khẳng định model/trim chính xác của xe trong video nguồn.','Lexyc16'),
('cnc-machine-set','CNC Machine Set','CC0-1.0',True,True,False,'Loại cabinet CNC hiện đại theo bounds; giữ lathe và pillar drill từ original, đổi các bề mặt sáng sang màu công nghiệp tối. Hai instance cùng một original.','Tevy'),
('rumpled-single-bed','Single Bed with Rumpled Bedding','CC0-1.0',True,True,True,'Loại phần frame cao và pillow original; sửa màu frame/duvet/sheens. Gối và low plinth tự dựng được ghi riêng trong authored group bed_extensions.','Tevy'),
('office-desk','Office Desk','CC0-1.0',False,True,False,'Giữ geometry desk và monitor có sẵn; đổi material màn hình thành shader teal thủ tục. Không dùng ảnh tham chiếu hoặc AI làm wallpaper.','Tevy'),
('office-chair','Office Chair','CC0-1.0',False,True,False,'Giữ geometry; thay Base Color và roughness thành tông ghế đen.','Tevy'),
('rubble-heap-large','Large Rubble Heap','CC0-1.0',False,True,False,'Giữ geometry, UV và texture gốc; thêm Hue/Saturation với saturation0.35, value0.95 để giảm sắc đỏ. Cloning/placement/animation không tự làm tăng số model sửa.','Tevy'),
('rubble-heap-small','Small Rubble Heap','CC0-1.0',False,True,False,'Giữ geometry, UV và texture gốc; thêm Hue/Saturation với saturation0.35, value0.95 để giảm sắc đỏ. Cloning/placement/animation không tự làm tăng số model sửa.','Tevy')]
auth=[dict(zip(['id','builder_group_name','label','definition','native_name_hint'],r))for r in rows]
modified=[dict(zip(['id','label','license','existing_geometry_or_component_selection_changed','material_changed','authored_additions_present','modifications','author_or_library'],r))for r in mods]
catalog={'schema':1,'variant':'V1','definitions':{'downloaded_original':'One distinct source model ID, regardless of instance count or number of mesh parts within its GLB.','authored_group':'One explicitly named designed model group; this grouping is not a one-to-one unit with a downloaded GLB, which may itself contain a set of props.','modified_original':'An original source ID with geometry/component selection or material changes. Placement, uniform scale, instances and scene poses alone are excluded.','not_counted_as_models':['individual mesh/curve objects','rig control empties','camera/light datablocks','shader graphs','animation keys','duplicate instances']},'authored_groups':auth,'modified_original_models':modified,'counts':{'authored_groups':len(auth),'modified_original_union':len(modified),'existing_geometry_or_component_selection_changed':sum(x['existing_geometry_or_component_selection_changed']for x in modified),'material_changed':sum(x['material_changed']for x in modified),'assemblies_with_authored_additions':sum(x['authored_additions_present']for x in modified),'imported_rigs_rebuilt':0},'evidence':'Frozen V1 R20 builder plus actual build_metrics.json. Final native audit will confirm imported provenance IDs; counts do not derive from mesh-object totals.'}
(base/'AUTHORING_CATALOG.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2))
for name,data in [('AUTHORED_GROUPS.csv',auth),('MODIFIED_MODELS.csv',modified)]:
 with (base/name).open('w',newline='',encoding='utf-8-sig')as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
md=['# V1 — định nghĩa 23 nhóm tự dựng và 8 original models có chỉnh sửa','','**Đơn vị đếm:** một original model là một source ID; một nhóm tự dựng là một đơn vị thiết kế được liệt kê dưới đây. Hai đơn vị không tương đương1:1, vì một GLB có thể chứa cả bộ đạo cụ. Không cộng mesh/curve, rig controls, light/camera, shader, keyframe hoặc instance thành số model.','','## 23 nhóm tự dựng','','| # | Nhóm | Phạm vi được tính là một nhóm |','|---:|---|---|']
md +=[f'| {i} | {a["label"]} | {a["definition"]} |'for i,a in enumerate(auth,1)]
md +=['','## 8 original models có chỉnh sửa','','Chỉ thay vị trí, góc xoay, scale instance hoặc pose không được tính là sửa model. Geometry original được chỉnh/loại component ở3ID; material được chỉnh ở8ID. Có3assembly chứa geometry bổ sung tự dựng, đã ghi trong23nhóm bên trên để người đọc biết phần nào là original và phần nào là bổ sung.','','| Original model | Geometry original/component selection | Material | Geometry bổ sung tự dựng | Chỉnh sửa thực tế |','|---|:---:|:---:|:---:|---|']
for a in modified:md.append(f'| {a["label"]} | {"Có"if a["existing_geometry_or_component_selection_changed"]else"Giữ"} | Có | {"Có, đếm riêng"if a["authored_additions_present"]else"Không"} | {a["modifications"]} |')
md+=['','Các geometry/material derivatives được giữ trong native `.blend` và được tái tạo bởi frozen source. Asset bundle giữ original và bản chuyển đổi tương thích Blender; không gọi các file pristine đó là model đã được repaint/edit.']
(base/'AUTHORING_TABLES.md').write_text('\n'.join(md)+'\n')
print('Authored',len(auth),'modified',len(modified))
