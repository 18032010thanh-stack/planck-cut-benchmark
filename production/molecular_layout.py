"""Native clustered C/O/H illustration, matching the supplied sugar stage.

Each 24-atom cluster has a puckered six-member heavy-atom ring, an external
carbon branch, five hydroxyl-like groups, and small attached hydrogen lobes.
The reference is a space-filling illustration; this is not a validated chemical
conformer or a molecular simulation. All coordinates are native editable data.
"""
import math
from molecular_reprojection import calibrated_atom

FOCUS_CENTER=(-0.4375, -0.8125, -0.0625)
RADII={'C':.150,'O':.130,'H':.092}  # R13 source ROI: red coverage too low, pale coverage high

def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _mul(a,s):return tuple(x*s for x in a)

def cluster_template(conformer=0):
    atoms=[];bonds=[]
    def atom(kind,p,parent=None):
        i=len(atoms);atoms.append({'kind':kind,'position':tuple(p)})
        if parent is not None:bonds.append((parent,i))
        return i
    ring=[]
    for i in range(6):
        angle=i*math.pi/3
        ring.append(atom('C' if i<5 else 'O',(.152*math.cos(angle),.152*math.sin(angle),.035*(-1)**i)))
    bonds.extend((ring[i],ring[(i+1)%6]) for i in range(6))
    for i in range(4):
        angle=i*math.pi/3;rad=(math.cos(angle),math.sin(angle),0.)
        tangent=(-rad[1],rad[0],0.)
        p=atoms[ring[i]]['position'];sign=(-1)**i
        twist=.13*math.sin(conformer*1.73+i*1.1)
        oxygen=atom('O',_add(p,_add(_mul(rad,.162),_add(_mul(tangent,.035*math.sin(twist)),(0,0,-.060*sign)))),ring[i])
        atom('H',_add(p,_add(_mul(rad,.018),(0,0,.132*sign))),ring[i])
        op=atoms[oxygen]['position']
        atom('H',_add(op,_add(_mul(rad,.063),_add(_mul(tangent,.043*math.cos(twist)),(0,0,-.047*sign)))),oxygen)
    # External C branch on the fifth ring carbon.
    rad=(math.cos(4*math.pi/3),math.sin(4*math.pi/3),0.)
    tangent=(-rad[1],rad[0],0.);p=atoms[4]['position']
    carbon=atom('C',_add(p,_add(_mul(rad,.173),(0,0,.045))),4)
    atom('H',_add(p,_add(_mul(rad,.018),(0,0,-.132))),4)
    cp=atoms[carbon]['position']
    oxygen=atom('O',_add(cp,_add(_mul(rad,.169),(0,0,-.065))),carbon)
    for sign in (-1,1):atom('H',_add(cp,_add(_mul(tangent,.105*sign),(0,0,.082))),carbon)
    atom('H',_add(atoms[oxygen]['position'],_add(_mul(rad,.069),(0,0,-.055))),oxygen)
    assert len(atoms)==24
    return atoms,bonds

def _rotate(p,q):
    # Quaternion q=(w,x,y,z), evaluated without runtime dependencies.
    w,x,y,z=q;px,py,pz=p
    return ((1-2*(y*y+z*z))*px+2*(x*y-z*w)*py+2*(x*z+y*w)*pz,
            2*(x*y+z*w)*px+(1-2*(x*x+z*z))*py+2*(y*z-x*w)*pz,
            2*(x*z-y*w)*px+2*(y*z+x*w)*py+(1-2*(x*x+y*y))*pz)

# Optimized rigid cluster poses. Replacing a pose changes a whole bonded
# cluster, not independent cosmetic atom jitter. Focus cluster is index13.
_POSES=[
    ([-0.5870049308349148, -0.6246545179819701, -0.54694856385679], [0.15381421361241976, 0.05815014788340656, 0.9093439898154667, -0.382169146031465], 0),
    ([-0.8027665462886765, -0.44631986650144434, 0.16607923502052385], [-0.43532898967529127, 0.570877234729621, -0.42129007823735487, 0.5541683170251751], 1),
    ([-0.6521053255139496, -0.5876369250218959, 0.5936286277032439], [-0.042985578406353565, 0.8824555152762742, 0.07967488042365992, -0.4616020115175324], 2),
    ([-0.37210915070300804, -0.24879036342920768, -0.5083548107044601], [0.7594495978719282, -0.03713172386747748, -0.3240858007522721, -0.562872931597847], 3),
    ([-0.5804539283495017, 0.07888363585633175, 0.008524250277350714], [0.2792177578589741, 0.265982580418214, 0.8798991335810651, 0.27761164480901507], 4),
    ([-0.6392415408697937, -0.01795838580267059, 0.6474266267770794], [-0.4939752981800748, 0.5094531915621419, -0.10060650452898107, 0.6973694728345325], 0),
    ([-0.5539750646081992, 0.5417670440777731, -0.564042801790658], [0.17394992511457208, 0.5465900771749307, 0.8146102864241891, -0.08596971756635487], 1),
    ([-0.627554010091409, 0.7391331044979741, -0.06093293887271038], [0.25938817650444435, -0.19596499176833934, -0.19734901974896013, 0.9248615357420041], 2),
    ([-0.5201817959736421, 0.5955141420461365, 0.47674159889008677], [0.3751820051853084, -0.2946397432049325, 0.5490636813702917, 0.6862615816941565], 3),
    ([-0.05102092807982646, -0.7609918337797684, -0.6010128489906914], [-0.29938399553110323, 0.5716537932468606, 0.5886517368343783, 0.48689865126962284], 4),
    ([-0.03239875469934779, 0.01693085236615212, 0.13411994358541868], [0.7748661613587704, -0.2645586512282263, 0.24828467441437038, -0.517634883380531], 0),
    ([-0.08251424474351018, -0.47681021422850645, 0.5883901969684278], [0.5884042968372525, -0.3141788935334953, 0.714238437774913, 0.2119798583035157], 1),
    ([-0.028058887698003458, 0.03246372725040397, -0.675094530419147], [0.3457968445896749, -0.3812461868130283, -0.22916387276156636, 0.8261717779815952], 2),
    ([-0.3799965580299074, -0.6979025013473934, 0.026324363010145], [0.32213208136112176, -0.3580046313243807, 0.856266479144003, -0.18673864839014626], 3),
    ([0.08053584350970314, -0.05114479164585099, 0.741353291696841], [0.27262031086993077, 0.7221557701351959, -0.6328104264933586, -0.060993228172623634], 4),
    ([0.011126640495426039, 0.5976992168447148, -0.5561586171337963], [-0.47644484048669444, -0.28216057557114904, 0.8033723766967316, -0.21904006009771587], 0),
    ([-0.06652420728831608, 0.5306624469839072, 0.02893414466939346], [0.12127773418279948, -0.19194670349248236, 0.8378589296777501, -0.4964278277545594], 1),
    ([0.12877305394667085, 0.48572629207131635, 0.45357191245363243], [-0.03170691054351317, -0.5927569083983664, 0.30164130802494094, 0.7460874215953508], 2),
    ([0.500501483156249, -0.5060514234657553, -0.555172533989168], [0.8364257175624767, 0.028752108323767626, -0.1576550672417503, 0.5241280521399646], 3),
    ([0.4643919320942348, -0.6538274865041598, -0.0775004174558849], [-0.4474624695506296, 0.688664348536467, -0.14720895074063814, 0.5512243447275671], 4),
    ([0.49738242496349117, -0.6256882208177592, 0.5261486218502583], [0.3990655926956014, 0.808363294815504, -0.18545915636377103, 0.3910247276610126], 0),
    ([0.6372806119926285, 0.10273981884995773, -0.5844070016297553], [-0.26937162382254426, 0.5711457391493813, 0.7051314922160112, 0.32252294742534826], 1),
    ([0.729271746040478, -0.06413537711759335, 0.007534819897418118], [-0.41906813941039783, 0.8037677031114295, -0.19571800703073503, 0.37421095078845745], 2),
    ([0.6072834118080291, 0.14720377350243535, 0.4430960750047033], [0.5732380475462736, -0.4338857626380832, 0.690565868949304, -0.07912058182039507], 3),
    ([0.5174091551554812, 0.6547112677560558, -0.7011993635207001], [0.5576664382186368, 0.012964578574316118, 0.6746717821810648, 0.48338188807148696], 4),
    ([0.5683898276522712, 0.539144676958062, -0.02296708925710848], [-0.15395456145655229, 0.45320397240989324, -0.4865072975686793, 0.7308999943980257], 0),
    ([0.6557121620475619, 0.5022371831125187, 0.528163964099345], [0.8587371014119766, 0.32067143003981624, 0.3677307228817102, 0.15657119806551476], 1),
]

def molecular_layout(film='strawberry'):
    result=[]
    for cluster,(center,quaternion,conformer) in enumerate(_POSES):
        atoms,bonds=cluster_template(conformer)
        neighbors={i:[] for i in range(len(atoms))}
        for a,b in bonds:neighbors[a].append(b);neighbors[b].append(a)
        for i,a in enumerate(atoms):
            p=_add(center,_rotate(a['position'],quaternion));focus=cluster==13 and i==0
            if focus:p=FOCUS_CENTER
            # The attached hydrogen lies behind the final carbon in the
            # source and leaves with the preceding Y fragment. R06 put it
            # in the following X fragment, covering the atom-entry shot.
            # This is one fixed native bond pose, not a frame visibility fix.
            if cluster==13 and i==7:p=_add(FOCUS_CENTER,(.040,-.112,-.060))
            radius=.073 if cluster==13 and i==7 else (.110 if cluster==13 and a['kind']=='O' else RADII[a['kind']])
            p,radius=calibrated_atom(cluster,i,a['kind'],p,radius)
            result.append({'kind':a['kind'],'position':p,'radius':radius,
                           'molecule_id':cluster,'atom_id':i,'bonded_to':neighbors[i],
                           'focus':focus})
    return result
