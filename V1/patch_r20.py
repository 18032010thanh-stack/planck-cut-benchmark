from pathlib import Path
import hashlib
p=Path(__file__).with_name('build.py');s=p.read_text()
Path(__file__).parent.joinpath('evidence/release_r19/build_frozen.py').write_text(s)
def rep(a,b):
 global s
 assert a in s,a[:100];s=s.replace(a,b,1)
rep("elif gesture=='jump':aa=[2.9,-2.65];ff=[.08,-.15];legs=[-.3,.35]", "elif gesture=='jump':aa=[2.57,-.55];ff=[1.423,-.65];legs=[1.1,-1.05]\n        elif gesture=='land':aa=[2.0,-.25];ff=[.8,-.3];legs=[1.05,-1.05];tilt=.10")
s=s.replace("if gesture in ['sweep','kneel']:","if gesture in ['sweep','kneel','land']:",1)
s=s.replace("walking_shins[i] if gesture in ['sweep','kneel'] else", "walking_shins[i] if gesture in ['sweep','kneel','land'] else (-1.3 if i==0 else 1.3) if gesture=='jump' else",1)
s=s.replace("if gesture in ['sweep','kneel'] else 0,0))", "if gesture in ['sweep','kneel','land','jump'] else 0,0))",1)
s=s.replace("(gesture=='jump' and i==1)","(gesture in ['jump','land'] and i==0)",1)
a="""    elif f<=293:
        u=(f-284)/9;pos=(G+.5,7.7-1.7*u,1.85*math.sin(math.pi*u))
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5);hero_work_back.pose(f,pos,0,'jump',phase,1.1);vis=[hero_work_back]
        kf(broom,f,loc=(pos[0]+.7,pos[1]-.14,pos[2]+2.0),rot=(0,.1,0))"""
b="""    elif f<=293:
        u=max(0,min(1,(f-283)/9));pos=(G+.5,7.7-1.7*u,1.85*math.sin(math.pi*u) if f<292 else 0)
        cam_key(f,(G-1,-2.5,2.4),(G+.8,7.5,2.5),18.5);hero_work_back.pose(f,pos,0,'jump' if f<292 else 'land',phase,1.1);vis=[hero_work_back]
        # Anchor the unchanged existing broom geometry to the actual posed hand.
        # Reading freshly assigned control transforms avoids stale frame evaluation.
        chain=[];node=hero_work_back.hands[0]
        while node is not None:chain.append(node);node=node.parent
        hand_matrix=Matrix.Identity(4)
        for node in reversed(chain):hand_matrix=hand_matrix@Matrix.Translation(node.location)@node.rotation_euler.to_matrix().to_4x4()@Matrix.Diagonal((*node.scale,1))
        grip=hand_matrix@Vector((0,-.015,-.045));angle=2.45+.40*smooth((f-288)/5);rot=Matrix.Rotation(angle,4,'Y')
        base=grip-(rot@Vector((0,0,1.50)));kf(broom,f,loc=base,rot=(0,angle,0))"""
rep(a,b);p.write_text(s);print('R20_SHA256',hashlib.sha256(s.encode()).hexdigest())
