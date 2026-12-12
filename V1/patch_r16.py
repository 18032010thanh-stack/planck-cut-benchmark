from pathlib import Path
p=Path(__file__).with_name('build.py');s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a[:100]
 s=s.replace(a,b,1)
rep('self.mouth=None;self.frown=None;self.calm=None','self.mouth=None;self.frown=None;self.calm=None;self.grimace=None')
rep("            self.calm=empty('closed gentle smile'",'''            self.grimace=empty('squeezed eyes clenched teeth',(0,-.09,0),self.head)
            for side in [-1,1]:
                poly('squeezed eyelid',[(side*(.05+x),.32+z)for x,z in [(0,.02),(.09,-.01),(.14,.005),(.10,.04),(.02,.065)]],BLACK,0,self.grimace,False)
            poly('clenched mouth outline',[(-.145,.20),(-.13,.265),(-.095,.28),(-.04,.25),(0,.235),(.045,.25),(.10,.28),(.14,.255),(.15,.21),(.125,.145),(.03,.15),(-.04,.15),(-.125,.145)],BLACK,0,self.grimace,False)
            poly('clenched teeth',[(-.115,.205),(-.108,.253),(-.07,.235),(0,.215),(.07,.235),(.115,.254),(.122,.21),(.10,.17),(.02,.175),(-.03,.175),(-.105,.17)],WHITE,-.006,self.grimace,False)
            line('tooth tense crease',[(-.11,-.009,.19),(-.08,-.009,.207),(-.04,-.009,.214)],BLACK,.005,self.grimace)
            line('tooth tense crease',[(.11,-.009,.19),(.08,-.009,.207),(.04,-.009,.214)],BLACK,.005,self.grimace)
            self.calm=empty('closed gentle smile' ''')
rep("if self.mouth:kf(self.mouth,f,scale=(.001,.001,.001) if gesture=='headkneel' else", "if self.grimace:kf(self.grimace,f,scale=(1,1,1) if gesture=='grimace' else (.001,.001,.001))\n        if self.mouth:kf(self.mouth,f,scale=(.001,.001,.001) if gesture in ['headkneel','grimace'] else")
rep("kf(eye,f,scale=(1,1,1 if closed else .7))", "kf(eye,f,scale=(.001,.001,.001) if gesture=='grimace' else (1,1,1 if closed else .7))")
rep("cam_key(f,(G,-1.8,2.0),(G,1.5,2.0),44);hero_work.pose(f,(G,1.5,0),0,'grimace',phase,1.15)", "cam_key(f,(G+2,3,2.0),(G+2,-.3,2.0),44);hero_work.pose(f,(G+2,-.3,0),math.pi,'grimace',phase,1.15)")
# Counts describe designed objects, not mesh pieces or duplicated instances.
rep("(OUT/'build_metrics.json').write_text(json.dumps(summary,indent=2))",'''summary['authored_model_groups']=['cartoon male red hoodie design and rig','cartoon male green polo design and rig','gable cottage','classical mansion','modern box villa','warehouse facade','detailed garage shell','road and sidewalk','utility poles and cables','broom','shutter remote','R35 wing and lower trim','NSX red seats','bed pillows and low plinth','desk speakers','smartphone','ceramic mug','stacked books','desk plant','loose dumbbells','ceiling service pipes','pendant lights','hanging ivy']
summary['authored_model_group_count']=len(summary['authored_model_groups'])
summary['authored_count_definition']='Distinct designed object groups, excluding duplicate instances, shader graphs, camera, animation and imported source geometry.'
summary['modified_imported_original_models']=['nissan_gtr_r35','honda_nsx_1990','cnc-machine-set','rumpled-single-bed','office-desk','office-chair']
summary['modified_count_definition']='Original model IDs with geometry or material edits; placement, rotation and uniform instance scaling alone do not count.'
(OUT/'build_metrics.json').write_text(json.dumps(summary,indent=2))''')
p.write_text(s)
print('R16 expression and camera written')
