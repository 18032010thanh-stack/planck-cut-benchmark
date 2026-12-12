"""Manual reference-landmark camera fit. No source image is used as scene data."""
from pathlib import Path
import sys,json,hashlib
BASE=Path(__file__).resolve().parent
sys.path.insert(0,str(BASE.parents[2]/'shared/tools'))
from calibrate_layout import fit

observed={
 'S01_F007':{
  'frame':7,'description':'Grey clapboard cottage, main gable, projecting left arched-window wing and recessed front porch.',
  'points':[[-2.6,-1.6,4.35],[-4.3,-1.6,2.8],[-.9,-1.6,2.8],[-4.1,-1.6,.2],[-1.1,-1.6,.2],[0,0,6.5],[4.3,0,3.0],[4.3,-1.4,.2]],
  'pixels':[[400,803],[282,939],[521,938],[305,1095],[499,1099],[574,650],[840,900],[834,1105]],
  'initial':[3,-20,1.9,-.10,.01,0,29],
  'bounds':([-.1,-50,.8,-.6,-.25,-.08,16],[12,-10,4.5,.15,.25,.08,70])},
 'S03_F045':{
  'frame':45,'description':'Two-floor white classical mansion, raised stone plinth, three arched central bays, mansard and ornamental rail.',
  'points':[[-7,1.4,10.1],[7,1.4,10.1],[-7,0,8.0],[7,0,8.0],[-7,-.2,.3],[7,-.2,.3],[-7,-.2,4.6],[7,-.2,4.6]],
  'pixels':[[175,556],[886,486],[25,704],[928,647],[15,1180],[1035,1216],[48,899],[971,877]],
  'initial':[7,-27,2.0,-.24,.06,0,36],
  'bounds':([0,-60,.7,-.8,-.2,-.1,18],[20,-12,5,.0,.3,.1,80])},
 'S05_F080':{
  'frame':80,'description':'White cantilevered left two-storey box with recessed dark balcony/glazing, lower wood panel, narrower right wood/glass wing.',
  'points':[[-5,0,6.6],[2.5,0,6.6],[2.5,0,3.25],[-3.7,1,.25],[2.5,1,.25],[2.5,4.5,6.6],[6.5,3.6,5.4],[6.5,3.6,.25]],
  'pixels':[[74,639],[639,600],[666,900],[186,1065],[649,1074],[743,711],[1005,703],[1022,1080]],
  'initial':[7,-22,1.8,-.22,.03,0,31],
  'bounds':([0,-60,.7,-.8,-.25,-.08,15],[20,-10,5,.1,.25,.08,90])}}
result={'schema':1,'reference_native_resolution':[1080,1920],
        'coordinates':'Z up; main front Y=0; building extends in +Y; dimensions are inferred metric hypotheses.',
        'scope':'V2 new foundation backgrounds only; character excluded; not a final match claim.',
        'shots':{}}
for name,obs in observed.items():
 solved=fit(obs['points'],obs['pixels'],obs['initial'],obs['bounds'],priors=[(5,0,70)])
 result['shots'][name]={**solved,'frame':obs['frame'],'description':obs['description']}
 print(name,json.dumps({k:solved[k]for k in ['position_m','lens_mm','rms_landmark_error_px','max_landmark_error_px']}))
(BASE/'OPENING_HOUSE_CAMERA_MEASUREMENTS.json').write_text(json.dumps(result,indent=2)+'\n')
