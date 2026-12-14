"""Native chef-knife passes recovered from source optical trajectories.

The controller has one continuous clock per owner cut. Vertical blades go
down and return upward; a counter change is the reversal, not a teleport to
a different pass. Optical center-line controls are unprojected into the real
native cutting plane. They therefore remain in that plane when a separately
calibrated fruit profile/camera changes. No reference image is loaded.
"""
from bisect import bisect_right
from math import cos, sin

AXES=(1,0,2)
# Curve x is normalized owner progress:1 is the owner counter event. The
# return uses the next observed interval; the tangent at the reversal is0.
X_CURVE=((.20,-1200),(.36,-500),(.4666666667,-142),
         (.6315789474,326),(.7058823529,551.74469135),
         (.8888888889,993),(1.,1290),(1.1111111111,1060),
         (1.2222222222,580),(1.35,-100),(1.45,-500))
Y_CURVE=((.20,-950),(.35,-180),(.4482758621,180),
         (.6666666667,470),(.8888888889,913),(.9230769231,1085),
         (1.,1190),(1.1111111111,930),(1.1851851852,650),
         (1.2592592593,370),(1.40,-180),(1.50,-550))
FIRST_Y_CURVE=((0.,-1300),(.30,-200),(.50,400),(.6923076923,850),
               (.7692307692,1020),(1.,1300),(1.10,1100),
               (1.25,550),(1.40,-150),(1.45,-500))
# Exact early owner trajectories. Each is a sparse optical line fit to the
# supplied source, interpolated with a shape-preserving cubic. Values are
# center-line y at x540 in the1080×1920 source (owner4 uses the
# unobscured right-hand anchor x1000), not individual mesh offsets.
SOURCE_PASSES={
 'strawberry':{
  2:((42,-1500),(48,-900),(54,-180),(60,641.74874837),(64,1004.27),
     (68,1214.94),(72,1014.81),(76,551.04),(78,291.23),
     (81,-63.71),(84,-220.97),(87,-600)),
  4:((117,-250),(120,296),(126,710.5),(132,1436),
     (135,1684.5),(138,1366.25),(140,1004.1),(142,552),
     (146,35),(148,-400)),
  5:((146,-180),(148,68.75),(150,181.11),(156,704.66),
     (160,1145.15),(162,1288.54),(164,1172.22),(166,911.55),
     (168,575.38),(170,160.33),(172,-85.36),(174,-650)),
 },
}

# S3's visible edges constrain a horizontal strip in the fixed native cutting
# plane. The source pass travels behind the quarter, then withdraws rapidly;
# the generic Y-only sweep placed the whole blade in the foreground. These
# sparse native-pose controls use both observed edges at96/102/108 and the
# unobscured pointed end at114. Z remains the actual fruit cut plane.
STRAWBERRY_Z3_STRIP=(
 (96.,.2013765859,-2.0229145111,-.2003842876,1.2330020303),
 (102.,.4312190861,-.7871676383,-.2310181380,1.0982666001),
 (108.,.9307129998,.8954874382,-.3215528664,1.1289646758),
 (114.,-.0434219599,6.2725092471,-.1530306235,2.0644514223),
)

# Measured center-line deviations for the first broad wall Y pass. Endpoints
# rejoin the existing approach/return law with zero additional displacement.
STRAWBERRY_Y34_CORRECTION=((.30,0.),(.35,0.),(.4482758621,-50.73945040),
 (.5862068966,-48.89039069),(.7241379310,40.47685808),
 (.8620689655,66.06706242),(1.,0.),(1.10,0.))

# The exposed Y55 heel and its silver end face are visible in the source
# at1194/1197/1200. The prior distance-relative heel sat inside the block.
# These are observed front-face heel endpoints in source pixels. Their
# monotone downward continuation follows the source exit at1203–1206;
# this particular pass does not reverse upward through the retained block.
STRAWBERRY_Y55_HEEL=(
 (1194.,1056.,397.,1017.,833.),
 (1197.,1019.,786.,984.,1166.),
 (1200.,944.,1205.,918.,1519.),
)

def _endpoint(h0,h1,d0,d1):
    m=((2*h0+h1)*d0-h0*d1)/(h0+h1)
    if m*d0<=0:return 0
    if d0*d1<0 and abs(m)>abs(3*d0):return 3*d0
    return m

def curve_value(knots,t):
    """C1 shape-preserving cubic; a measured reversal has zero velocity."""
    xs=[float(p[0])for p in knots];ys=[float(p[1])for p in knots]
    h=[b-a for a,b in zip(xs,xs[1:])]
    d=[(b-a)/q for a,b,q in zip(ys,ys[1:],h)]
    if len(xs)==2:m=[d[0],d[0]]
    else:
        m=[_endpoint(h[0],h[1],d[0],d[1])]
        for i in range(1,len(xs)-1):
            if d[i-1]*d[i]<=0:m.append(0.)
            else:
                a=2*h[i]+h[i-1];b=h[i]+2*h[i-1]
                m.append((a+b)/(a/d[i-1]+b/d[i]))
        m.append(_endpoint(h[-1],h[-2],d[-1],d[-2]))
    if t<=xs[0]:return ys[0]+m[0]*(t-xs[0])
    if t>=xs[-1]:return ys[-1]+m[-1]*(t-xs[-1])
    i=min(len(xs)-2,bisect_right(xs,t)-1);q=(t-xs[i])/h[i]
    return ((2*q**3-3*q*q+1)*ys[i]+(q**3-2*q*q+q)*h[i]*m[i]
            +(-2*q**3+3*q*q)*ys[i+1]+(q**3-q*q)*h[i]*m[i+1])

def blade_profile(name,material):
    """Closed native steel mesh with a curved cutting edge and dropped point."""
    from common import mesh
    p=[(-4.,-.44),(2.1,-.44)]
    # A smooth belly joins the straight cutting edge to the pointed tip.
    for i in range(1,17):
        t=i/16;u=1-t
        p.append((u*u*2.1+2*u*t*3.35+t*t*4.,
                  u*u*(-.44)+2*u*t*(-.44)+t*t*.28))
    p.extend(((1.5,.44),(-4.,.44)))
    n=len(p);v=[(x,y,z)for z in(-.0135,.0135)for x,y in p]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,(i+1)%n+n,i+n)for i in range(n))
    ob=mesh(name,v,faces,material)
    bevel=ob.modifiers.new('Fine_native_steel_bevel','BEVEL')
    bevel.width=.008;bevel.segments=3
    ob['native_chef_profile']=True
    return ob

class SteelKnifeController:
    def __init__(self,film,cut_frames):
        self.film=film;self.frames={int(k):float(v)for k,v in cut_frames.items()}

    def owner_state(self,frame,count):
        start=self.frames.get(count,float(frame));end=self.frames.get(count+1,start+30.)
        phase=(float(frame)-start)/max(1.,end-start)
        previous_axis=AXES[(count-1)%3] if count>0 else None
        switch=.35 if previous_axis==2 else .45
        owner=count if count>0 and phase<switch else count+1
        axis=AXES[(owner-1)%3]
        event=self.frames.get(owner,end)
        before=self.frames.get(owner-1,event-30.)
        after=self.frames.get(owner+1,event+max(1.,event-before))
        progress=((frame-before)/max(1.,event-before)if frame<event
                  else 1.+(frame-event)/max(1.,after-event))
        return {'owner_cut':owner,'axis':axis,'event_frame':event,
                'progress':progress,'display_phase':phase,'outgoing':owner<=count}

    def _normal_plane(self,film,owner,axis,count,stage):
        if stage=='fruit':
            planes=getattr(film,'fruit_display_planes',film.fruit_planes)
            i=min(len(planes)-1,max(0,owner-1))
            return ((planes[i]-film.base_center[axis])*film.source_scale
                    *film.retain.scale[axis]+film.retain.location[axis])
        if owner>count:
            return (sum(v[axis]for v in film.retained_box)*.5
                    *film.retain.scale[axis]+film.retain.location[axis])
        return (-film.base_center[axis]*film.source_scale*film.retain.scale[axis]
                +film.retain.location[axis])

    @staticmethod
    def _calibration(depth,axis):
        if axis==2:
            width=.6827633262*depth/(5.7942667748*85/86.1124191284)
            return max(.40,min(2.8,width)),.4149725134*width/.6827633262,-.02233589513,.35
        width=.7518406085+.16242772*(depth-5.6604215441)
        shift=-.0948394791+.06875142*(depth-5.6604215441)
        roll=.0061452265-.00448858*(depth-5.6604215441)
        return max(.40,min(2.8,width)),shift,max(-.04,min(.04,roll)),1.

    def apply(self,ob,frame,count,film,stage,progress):
        from mathutils import Vector,Matrix
        st=self.owner_state(float(frame),int(count));axis=st['axis'];owner=st['owner_cut']
        norm=Vector((0,0,0));norm[axis]=1
        sweep=Vector((0,0,0));sweep[2 if axis!=2 else 1]=1 if axis!=2 else-1
        long=sweep.cross(norm);basis=Matrix((long,sweep,norm)).transposed()
        plane=self._normal_plane(film,owner,axis,count,stage)
        camera=film.cam;camrot=camera.rotation_euler.to_matrix();inv=camrot.transposed()
        focal=1080*camera.data.lens/camera.data.sensor_width
        if axis==2:
            # Keep the source-tested horizontal sweep, including W150. The
            # important early correction is its actual asymmetric Z plane.
            if st['outgoing']:
                center=film.retain.location-film.recenter_vector*film.retain.scale.x*progress
                loc=center+sweep*(.44-4.*st['display_phase']/.35)
            else:
                lo,hi=film.retained_box
                center=(lo+hi)*(.5*film.retain.scale.x)+film.retain.location
                loc=center+sweep*(.44+2.4*(1-st['display_phase']))
            loc[axis]=plane
            depth=-(inv@(loc-camera.location)).z*85/camera.data.lens
            width,shift,roll,ambient=self._calibration(depth,axis)
            loc+=sweep*((width-.88)*.5+shift)
        else:
            keys=SOURCE_PASSES.get(self.film,{}).get(owner)
            if keys:target=curve_value(keys,float(frame));mode='source_owner_curve'
            else:
                curve=FIRST_Y_CURVE if owner==1 else X_CURVE if axis==0 else Y_CURVE
                target=curve_value(curve,st['progress']);mode='source_axis_curve'
            if self.film=='strawberry' and owner==34 and .35<st['progress']<1.:
                target+=curve_value(STRAWBERRY_Y34_CORRECTION,st['progress'])
            anchor_x=1000. if self.film=='strawberry' and owner==4 else 540.
            if self.film=='strawberry' and owner==5:
                # A vertical-only fit put the entire blade below the board
                # at162. The observed thin edge remains on the board. As the
                # stroke reaches it, withdraw toward the camera in the normal
                # direction while preserving that measured optical edge. This
                # modifies only the knife return path, never the cutting mesh.
                span=curve_value(((146.,350.),(150.,350.),(156.,339.44),
                                 (164.,339.44),(166.,346.28),(168.,414.14),
                                 (170.,420.),(174.,420.)),float(frame))
                rr=camrot@Vector(((anchor_x-540.)/focal,
                                 (960.-target+span/2.)/focal,-1.))
                upper=camera.location+rr*((plane+.0135-camera.location[axis])/rr[axis])
                clearance=-1.06;gap=clearance-upper.z
                if gap>0.:
                    contact=camera.location+rr*((clearance-camera.location.z)/rr.z)
                    q=min(1.,gap/.06);blend=q*q*(3.-2.*q)
                    plane+=(contact[axis]-.0135-plane)*blend
                    st['board_return_withdrawal']=True
            ray=camrot@Vector(((anchor_x-540.)/focal,(960.-target)/focal,-1.))
            factor=(plane-camera.location[axis])/ray[axis]
            hit=camera.location+ray*factor
            loc=Vector((0,0,0));loc[axis]=plane
            roll=0.;width=.88;shift=0.;ambient=1.
            # Preserve the old measured width law's pre-shift depth. Solving
            # the small implicit correction avoids changing good S60/S900
            # width/angle calibrations while moving the owner trajectory.
            for _ in range(8):
                b=basis@Matrix.Rotation(roll,3,'Z');along=b.col[0]
                other=1 if axis==0 else 0
                k=hit[other]/along[other]
                loc.z=hit.z-k*along.z
                d_final=-(inv@(loc-camera.location)).z*85/camera.data.lens
                direction=-(inv@sweep).z*85/camera.data.lens
                depth=d_final-direction*((width-.88)*.5+shift)
                width,shift,roll,ambient=self._calibration(depth,axis)
            if self.film=='strawberry' and owner in (4,5):
                if owner==4:
                    span=curve_value(((120.,500.),(126.,503.),(142.,450.),(148.,450.)),float(frame))
                else:
                    span=curve_value(((146.,350.),(150.,350.),(156.,339.44),(164.,339.44),
                                      (166.,346.28),(168.,414.14),(170.,420.),(174.,420.)),float(frame))
                # During the bottom of a macro pass the board occludes the
                # lower blade edge. Fit its observed upper line, retaining the
                # full blade span inferred from unoccluded approach/return.
                for _ in range(5):
                    b=basis@Matrix.Rotation(roll,3,'Z');side=b.col[1]
                    points=[]
                    for yy in (target-span/2,target+span/2):
                        rr=camrot@Vector(((anchor_x-540.)/focal,(960.-yy)/focal,-1.))
                        points.append(camera.location+rr*((plane+.0135-camera.location[axis])/rr[axis]))
                    width=(points[0]-points[1]).dot(side)
                    loc.z=((points[0]+points[1])*.5).dot(side)/side.z
                    d_final=-(inv@(loc-camera.location)).z*85/camera.data.lens
                    direction=-(inv@sweep).z*85/camera.data.lens
                    depth=d_final-direction*((width-.88)*.5+shift)
                    _,shift,roll,ambient=self._calibration(depth,axis)
                st['source_span_px']=span
            st['target_center_y']=target;st['anchor_x']=anchor_x;st['motion_mode']=mode
        if self.film=='strawberry' and owner==3:
            loc.x=curve_value(tuple((r[0],r[1])for r in STRAWBERRY_Z3_STRIP),float(frame))
            loc.y=curve_value(tuple((r[0],r[2])for r in STRAWBERRY_Z3_STRIP),float(frame))
            roll=curve_value(tuple((r[0],r[3])for r in STRAWBERRY_Z3_STRIP),float(frame))
            width=max(.40,curve_value(tuple((r[0],r[4])for r in STRAWBERRY_Z3_STRIP),float(frame)))
            st['motion_mode']='source_z3_horizontal_strip'
        ob.location=loc
        ob.rotation_euler=(basis@Matrix.Rotation(roll,3,'Z')).to_euler()
        # Native tip length follows camera distance as the fruit is magnified.
        # The straight blade body still uses the measured cross-blade width.
        macro_end=9 if self.film=='strawberry' else 18
        optical_blend=max(0.,min(1.,(owner-(macro_end-3))/3.))
        optical_blend=optical_blend*optical_blend*(3-2*optical_blend)
        length_factor=.44-(.18*optical_blend if axis==0 else 0.)
        half_length=max(1.4,min(6.5,length_factor*depth))
        if self.film=='strawberry' and owner==3:half_length=6.5
        if self.film=='watermelon' and owner==6:half_length=max(half_length,3.8)
        if axis==1 and optical_blend:
            # In the source microscopic Y passes the square heel is visible
            # near x930; the pointed end is beyond the opposite frame edge.
            ob.location+=(basis@Matrix.Rotation(roll,3,'Z')).col[0]*(.30*depth*optical_blend)
        if self.film=='strawberry' and owner==34:
            # Source820/824/828/832 heel endpoints independently recover
            # X=1.59…1.63. Keep that finite native heel fixed during the pass;
            # the previous length-relative offset put it about250px too far
            # left. The Y cutting plane and optical center line are unchanged.
            ob.location.x=1.60-half_length*cos(roll)
        if self.film=='strawberry' and owner==55:
            # Unproject the two actual front-face heel endpoints into the
            # unchanged native Y cutting plane. Preserve that front plane
            # while giving the observed exposed end face its measured depth.
            points=[]
            for column in (1,3):
                xx=curve_value(tuple((r[0],r[column])for r in STRAWBERRY_Y55_HEEL),float(frame))
                yy=curve_value(tuple((r[0],r[column+1])for r in STRAWBERRY_Y55_HEEL),float(frame))
                rr=camrot@Vector(((xx-540.)/focal,(960.-yy)/focal,-1.))
                points.append(camera.location+rr*((plane-.0135-camera.location[axis])/rr[axis]))
            side=points[0]-points[1]
            from math import atan2
            roll=atan2(-side.dot(basis.col[0]),side.dot(basis.col[1]))
            width=side.length
            rotation=basis@Matrix.Rotation(roll,3,'Z')
            ob.rotation_euler=rotation.to_euler()
            ob.location=(points[0]+points[1])*.5+norm*.0135+rotation.col[0]*half_length
            st['motion_mode']='source_y55_front_heel_downward_pass'
            st['source_heel_endpoints_px']=[
                [curve_value(tuple((r[0],r[c])for r in STRAWBERRY_Y55_HEEL),float(frame)),
                 curve_value(tuple((r[0],r[c+1])for r in STRAWBERRY_Y55_HEEL),float(frame))]
                for c in (1,3)]
        # Reset the closed profile every update, including backward seeks.
        # Microscopic heel thickness is scoped to fiber stages below.
        # Reset base profile for every backward/forward seek.
        profile_count=len(ob.data.vertices)//2
        back=.0135
        front=-.0135
        # R25 source S1014/S1068 and W1116/W1160 already show the
        # extruded brushed heel before the cellulose stage. Preserve all
        # earlier macro profiles and the previously calibrated fiber cutter.
        wall_micro=(stage=='cell_wall' or
                    (stage=='cell_wall_early' and owner >= (43 if self.film=='strawberry' else 52)))
        micro=stage in ('cellulose','chains_transition') or wall_micro
        if micro:
            # The source shows a visible dark extruded heel at microscopic scale.
            # Keep one face on the cut plane: the lower Z thickness and the
            # opposite-Y thickness are actual native mesh depth, not a fake cube.
            if axis==2:front=-.33
            else:back=.33
            if axis==2:
                # Source S1176/S1233/S1279/S1324 and matching watermelon
                # cuts expose the heel to the right; the generic Y sweep
                # left a huge diagonal strip below the cube. Fit a physical
                # heel corner to sparse, phase-normalized optical anchors.
                p=st['progress']
                if wall_micro:
                    # S1068 (owner 48 at p=.875) exposes the upper heel
                    # near x890/y1320; S1070/71 continue toward the right.
                    # Use a continuous physical heel sweep, not a thin sheet.
                    xx=curve_value(((.25,-1600.),(.625,-430.),(.82,550.),(.875,890.),(.9375,1070.),(1.,1260.),(1.18,1830.),(1.35,3200.)),p)
                    yy=curve_value(((.25,1510.),(.625,1510.),(.82,1385.),(.875,1320.),(1.,1300.),(1.18,1100.),(1.35,950.)),p)
                else:
                    xx=curve_value(((.25,-1600.),(.625,-430.),(.82,360.),(1.,945.),(1.18,1830.),(1.35,3200.)),p)
                    yy=curve_value(((.25,1510.),(.625,1510.),(.82,1385.),(1.,1300.),(1.18,1100.),(1.35,950.)),p)
                rotation=basis@Matrix.Rotation(roll,3,'Z')
                ray=camrot@Vector(((xx-540.)/focal,(960.-yy)/focal,-1.))
                if abs(ray[axis])>1e-7:
                    hit=camera.location+ray*((plane+back-camera.location[axis])/ray[axis])
                    ob.location=hit-rotation@Vector((-half_length,width*.5,back))
                    ob.rotation_euler=rotation.to_euler()
                st['motion_mode']='R11_source_micro_Z_heel'
                if wall_micro:
                    from cutter_projection_r27 import fit_steel
                    measured=fit_steel(film,ob,float(frame),owner,plane,basis,half_length,back)
                    if measured is not None:
                        width,roll=measured
                        st['motion_mode']='R27_source_both_Z_heel_corners'
            elif axis==1:
                # Y55 anchors measured on the source S1194/1197/1200;
                # normalize to owner progress for matching repeated fiber passes.
                anchors=((.45,1100.,-280.,1060.,180.),(.6923077,1056.,397.,1017.,833.),(.8076923,1019.,786.,984.,1166.),(.9230769,944.,1205.,918.,1519.),(1.,930.,1450.,900.,1760.),(1.30,900.,2140.,880.,2440.))
                points=[]
                for a,b in ((1,2),(3,4)):
                    xx=curve_value(tuple((r[0],r[a])for r in anchors),st['progress'])
                    yy=curve_value(tuple((r[0],r[b])for r in anchors),st['progress'])
                    ray=camrot@Vector(((xx-540.)/focal,(960.-yy)/focal,-1.))
                    if abs(ray[axis])>1e-7:points.append(camera.location+ray*((plane+front-camera.location[axis])/ray[axis]))
                if len(points)==2:
                    side=points[0]-points[1]
                    from math import atan2
                    roll=atan2(-side.dot(basis.col[0]),side.dot(basis.col[1]))
                    width=max(.35,min(2.8,side.length));rotation=basis@Matrix.Rotation(roll,3,'Z')
                    ob.rotation_euler=rotation.to_euler()
                    ob.location=(points[0]+points[1])*.5-rotation@Vector((-half_length,0.,front))
                st['motion_mode']='R11_source_micro_Y_heel'
            ambient=.12
        for i,v in enumerate(ob.data.vertices):
            lo,hi=front,back
            if micro:
                # The reference heel is a broad slab with a tapered cutting
                # edge below it, rather than R12's rectangular solid block.
                t=max(0.,min(1.,(v.co.y+.44)/.26))
                thickness=.06+.94*t
                if axis==2:lo=hi+(lo-hi)*thickness
                else:hi=lo+(hi-lo)*thickness
            v.co.z=lo if i<profile_count else hi
        if len(ob.data.materials)>1:
            for polygon in ob.data.polygons:
                polygon.material_index=1 if micro and polygon.index>=2 else 0
        ob.data.update()
        ob.scale=(half_length/4.,width/.88,1.)
        material=ob.data.materials[0]
        principal=next((n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED'),None)
        if principal:
            principal.inputs['Base Color'].default_value=(.115,.112,.100,1) if micro else (.55,.58,.61,1)
            principal.inputs['Roughness'].default_value=.53 if micro else .34
            principal.inputs['Metallic'].default_value=.72 if micro else .86
            principal.inputs['Specular IOR Level'].default_value=.25 if micro else .50
        node=material.node_tree.nodes.get('BRUSHED_AMBIENT_STRENGTH')
        if node:node.outputs[0].default_value=ambient
        ob['steel_owner_cut']=owner;ob['steel_owner_progress']=st['progress']
        ob['steel_normal_plane']=plane;ob['steel_trajectory']=st.get('motion_mode','source_horizontal_sweep')
        ob['measured_width']=width;ob['measured_sweep_offset']=shift
        st.update({'normal_plane':plane,'width':width,'half_length':half_length,
                   'location':tuple(ob.location),'roll':roll})
        return st
