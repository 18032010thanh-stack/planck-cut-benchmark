"""Independent chocolate scale/cut design. Pure Python, no renderer dependency.

Choose longest current physical edge until a thin tablet becomes a compact
region; thereafter each triplet halves all dimensions. The first cuts MUST
NOT inherit a watermelon-sized cube or stretch the imported chocolate.
"""
import math
PLANCK=1.616255e-35
FPS=60
TARGET_LENGTH=.19
STAGES=[
 ('macro','A CHOCOLATE BAR',1e-2,'#eab17a'),
 ('solid','INSIDE THE CHOCOLATE',1e-3,'#e4b281'),
 ('granules','COCOA AND SUGAR PARTICLES',2e-5,'#e9cc99'),
 ('crystal','SUGAR CRYSTALS',2e-7,'#f5d6ac'),
 ('molecular','SUCROSE MOLECULES',1e-9,'#69c9ff'),
 ('atom','ONE CARBON ATOM',1e-10,'#83acff'),
 ('empty','MOSTLY EMPTY SPACE',1e-13,'#a8a1ff'),
 ('nucleus','THE NUCLEUS',5e-15,'#ffb957'),
 ('proton','ONE PROTON',1e-15,'#ff8b54'),
 ('quarks','QUARKS AND GLUONS',1e-16,'#ff83cf'),
 ('unknown','UNKNOWN AT THIS SCALE',1e-20,'#c9bcff'),
 ('planck','QUANTUM FOAM?',1e-31,'#ffdd65')]
def physical_plan(extent,focus=(.43,.57,.46)):
    assert len(extent)==3 and min(extent)>0 and max(extent)/min(extent)<30
    dims=[x*TARGET_LENGTH/max(extent) for x in extent]
    lo=[0.,0.,0.];hi=list(dims);point=[v*u for v,u in zip(dims,focus)]
    rows=[{'count':0,'extent_m':dims[:],'size_m':max(dims),'axis':None}]
    n=0
    while max(dims)>PLANCK:
        # Deterministic choice; on ties prefer series' Y,X,Z axis order.
        axis=max((1,0,2),key=lambda i:dims[i])
        # Store world-independent dyadic fractional coordinates so no
        # double precision cancellation is possible at the Planck scale.
        # Near macro focus can be used as evidence, late coordinates use
        # integer ownership and symbolic dyadic extent, never real Planck meshes.
        n+=1;dims[axis]*=.5
        row={'count':n,'axis':axis,'extent_m':dims[:],'size_m':max(dims)}
        if n<=18:
            p=(lo[axis]+hi[axis])*.5;negative=point[axis]<=p
            row.update(plane_m=p,keep_negative=negative)
            if negative:hi[axis]=p
            else:lo[axis]=p
            row['retained_bounds_m']=[lo[:],hi[:]]
        rows.append(row)
        assert n<400
    assert all(b['size_m']<=a['size_m'] for a,b in zip(rows,rows[1:]))
    assert rows[-1]['size_m']<=PLANCK<rows[-2]['size_m']
    return rows
def stage_for(size):
    result=STAGES[0]
    for row in STAGES[1:]:
        if size<=row[2]:result=row
    return result
def assign_story(extent,focus=(.43,.57,.46)):
    rows=physical_plan(extent,focus)
    for row in rows:
        stage=stage_for(row['size_m'])
        row.update(stage=stage[0],label=stage[1],color=stage[3])
    return {'physical_size_rule':'longest retained edge, not cube assumption',
            'max_edge_m':TARGET_LENGTH,'planck_m':PLANCK,'cuts':rows,
            'total_cuts':rows[-1]['count'],'final_extent_m':rows[-1]['extent_m'],
            'final_size_m':rows[-1]['size_m'],'timing':'adapt measured two-film pacing; pending shot fit',
            'scientific_scope':'illustrative scale model; molecular and subatomic objects are not literally sliced'}
