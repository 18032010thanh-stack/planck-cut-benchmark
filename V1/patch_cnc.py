from pathlib import Path
import json,hashlib
p=Path(__file__).with_name('build.py');s=p.read_text();a=s.index('machines=[]\n');b=s.index('# Fresh structural elements',a)
s=s[:a]+'''machines=[]
# Extract the original lathe + pillar drill from CC0 cnc-machine-set, removing the
# modern enclosed CNC cabinet by original spatial bounds, without replacing tools.
import bmesh
lathe_set=import_asset('cnc-machine-set',(0,0,0),0,1)
bpy.context.view_layer.update()
for ob in list(descendants(lathe_set)):
    if ob.type!='MESH':continue
    me=ob.data.copy();ob.data=me;bm=bmesh.new();bm.from_mesh(me)
    remove=[v for v in bm.verts if (ob.matrix_world@v.co).x>1.30]
    bmesh.ops.delete(bm,geom=remove,context='VERTS');bm.to_mesh(me);bm.free()
    if not len(me.vertices):bpy.data.objects.remove(ob,do_unlink=True)
lathe_set.location=(G+3.3,6.7,.01);lathe_set.rotation_euler.z=math.pi/2;lathe_set.scale=(.8,)*3
machines.append(lathe_set)
lathe_two=clone_hierarchy(lathe_set,'second lathe and drill',(G-1.5,9.7,.01),0)
machines.append(lathe_two)

'''+s[b:]
s=s.replace("'industrial machinery','broom'","'CC0 industrial machinery adaptation','broom'")
p.write_text(s)
mp=p.with_name('assets_manifest.json');d=json.loads(mp.read_text())
for a in d:
 if a.get('slug')=='nissan_skyline_r34':a['status']='rejected_alternate';a['rejection_reason']='Verified R35 source found; R34 is wrong generation.'
 if a.get('slug')=='cnc-machine-set':a['status']='used';a['modifications']='Retain existing lathe and pillar drill geometry; remove modern CNC cabinet by original bounds; rescale and place two independent copies.'
a={'slug':'nissan_gtr_r35','name':'Nissan Skyline GTR r35','author':'Black Snow','source':'https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2','download':'https://www.hotwheelsaua.com/models/gtr.glb','license':'CC-BY-4.0','license_url':'https://creativecommons.org/licenses/by/4.0/','license_evidence':'assets/nissan_gtr_r35_SOURCE.json','attribution':'Nissan Skyline GTR r35 by Black Snow, licensed CC BY 4.0. Modified for this recreation.','file':'assets/nissan_gtr_r35.glb','sha256':hashlib.sha256((p.parent/'assets/nissan_gtr_r35.glb').read_bytes()).hexdigest(),'status':'used','modifications':'Lossless buffer/texture compatibility decode; silver paint, physically smoked glass, wing width adjustment, custom lower red trim. Original car geometry, wheels, interior and lights preserved.'}
d=[x for x in d if x.get('slug')!='nissan_gtr_r35']+[a];mp.write_text(json.dumps(d,indent=2))
r=p.with_name('README.md');z=r.read_text();z+='\n## Revision R07\nR35 Black Snow CC BY 4.0 replaces the earlier R34 alternate. Corrected original closed-eye grin and dedicated native crossed-arm silhouette. Original side-profile artwork supports the final high-five camera toward the right window wall. Existing CC0 lathe/drill meshes replace simple machine proxies. Source cut367 starts the exterior. See attribution files and manifests for required credits.\n';r.write_text(z)
a=p.with_name('V1_ASSET_SOURCES.md');z=a.read_text();z+='\n### Final R35 model\nNissan Skyline GTR r35 by Black Snow, CC BY 4.0, commercial use allowed with credit. Primary: https://sketchfab.com/3d-models/nissan-skyline-gtr-r35-7b142ea3376e4811a326256c59bbc7a2 . Verified credited mirror: https://www.hotwheelsaua.com/models/gtr.glb . Original, compatibility-decoded derivative and complete attribution retained. R34 and Spectral are rejected alternates.\n\n### Existing lathe and pillar drill\nCC0 cnc-machine-set from https://tevy.dev/models/cnc-machine-set . V1 extracts its lathe/drill geometry and omits the modern enclosed CNC cabinet.\n';a.write_text(z)
