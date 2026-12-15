"""Source-observed native prop details on the retained licensed meshes.

The cup illustration is independently drawn line geometry. No source image,
source texture crop, or generated image is loaded into the Blender scene.
"""
import math


def apply(scene, phone, cup):
    import bpy
    from canary_geometry import material,cube,cylinder,line
    case=material('V02 driver dark bronze phone back',(.035,.026,.022),metallic=.62,roughness=.33)
    body=next(o for o in phone.children_recursive if o.type=='MESH' and o.name=='body')
    body.data.materials.clear();body.data.materials.append(case)
    rim=material('V02 phone camera black metal rim',(.015,.014,.014),metallic=.75,roughness=.24)
    glass=material('V02 phone camera coated glass',(.004,.009,.018),metallic=.48,roughness=.12)
    flash=material('V02 phone camera flash',(.60,.57,.49),metallic=.2,roughness=.24)
    def attach(obj,root):
        obj.parent=root;obj['v02_native_source_observed_prop_detail']=True
        return obj
    attach(cube('V02 triple camera raised plate',(.015,.0085,.122),(.041,.004,.046),case,.004),phone)
    for index,(x,z) in enumerate([(.026,.133),(.026,.111),(.006,.122)]):
        attach(cylinder('V02 camera lens rim '+str(index),(x,.0125,z),.0084,.003,rim,(0,1,0),48),phone)
        attach(cylinder('V02 camera optical glass '+str(index),(x,.0142,z),.0065,.0011,glass,(0,1,0),48),phone)
    attach(cylinder('V02 camera flash',(.006,.0095,.140),.0032,.001,flash,(0,1,0),32),phone)
    ink=material('V02 cup native purple mascot ink',(.085,.010,.13),roughness=.58)
    def on_cup(x,z):
        radius=.032+(.0449-.032)*z/.1174
        return (x,-math.sqrt(max(.00002,radius*radius-x*x))-.0006,z)
    # Editable chibi contour, ear tufts, fringe, eyes, mouth and cheek ticks.
    paths=[
        [(-.022,.064),(-.026,.074),(-.024,.086),(-.030,.087),(-.020,.095),(-.022,.103),(-.012,.100),(-.005,.109),(0,.102),(.012,.107),(.010,.099),(.024,.096),(.020,.091),(.028,.084),(.023,.081),(.025,.069),(.019,.064)],
        [(-.021,.078),(-.019,.065),(-.010,.058),(0,.055),(.011,.058),(.020,.066),(.022,.079)],
        [(-.021,.082),(-.010,.094),(-.011,.082),(-.004,.090),(.002,.079),(.006,.091),(.015,.084),(.020,.077)],
        [(-.019,.079),(-.017,.091),(-.022,.087)],
        [(.020,.078),(.022,.092),(.016,.089)],
        [(-.015,.074),(-.015,.070),(-.013,.068),(-.010,.069),(-.009,.073),(-.010,.077),(-.013,.078),(-.015,.074)],
        [(.006,.074),(.006,.070),(.009,.068),(.012,.069),(.013,.073),(.012,.077),(.009,.078),(.006,.074)],
        [(-.004,.066),(-.003,.061),(0,.060),(.003,.061),(.004,.066),(-.004,.066)],
        [(-.021,.069),(-.019,.066)],[(-.018,.069),(-.016,.066)],
        [(.016,.068),(.018,.065)],[(.020,.070),(.022,.067)],
        [(-.010,.058),(-.013,.052),(-.020,.051)],[(.010,.058),(.013,.052),(.020,.051)],
    ]
    for index,path in enumerate(paths):
        attach(line('V02 authored cup mascot stroke '+str(index),[on_cup(x,z)for x,z in path],.00042,ink),cup)
    label=bpy.data.objects.get('V02 editable cup author text')
    if label:
        label.location=(0,-.044,.032);label.data.size=.014
        label.data.materials.clear();label.data.materials.append(ink)
    return {'schema':'V02_NATIVE_DRIVER_PROP_DETAILS_R02','phone_original_mesh_preserved':True,
            'phone_three_native_camera_lenses':3,'cup_independent_native_line_strokes':len(paths),
            'source_pixels_or_generated_images_used':False,'actual_visual_pass':False}
