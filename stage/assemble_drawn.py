"""Only cut and mux existing Blender renders. Does not draw any part of a frame."""
from pathlib import Path
import csv,sys,hashlib,json,subprocess as sp,shutil
D=Path(__file__).resolve().parent
def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def run(*a):sp.run(['ffmpeg','-loglevel','error','-y',*a],check=True)
def video(p):
 v=json.loads(sp.check_output(['ffprobe','-v','error','-of','json','-select_streams','v:0','-show_streams',p]))['streams'][0]
 assert (v['width'],v['height'],v['r_frame_rate'])==(1080,1920,'24/1'),p
 return int(v['nb_frames'])
def join(archive,new,out):
 out.mkdir(exist_ok=True,parents=True)
 proof=out/'frames.tsv';listing=out/'sources.ffconcat'
 plan=json.loads((D/'cut.json').read_text())
 intervals=[]
 for packet,row in plan.items():
  old=packet.startswith('hold_');name=packet.split('_')[1]
  src=(archive if old else new/str(row['run']))/(name+'.mp4')
  assert src.is_file(),src
  start,stop=map(int,name.split('-'))
  if old:assert digest(src)==row['sha256'],src
  frames=src.with_suffix('.tsv').read_text().splitlines()
  assert video(src)==len(frames)==stop-start+1
  for n,q in enumerate(frames,start):
   frame,h,sha,rid,attempt=q.split('\t')
   assert n==int(frame) and sha==row['commit'] and int(rid)==row['run'] and int(attempt)==row['attempt'],(src,n)
  if old and start==100:
   cut=out/'118-140.mp4'
   run('-i',src,'-vf','trim=start_frame=18,setpts=PTS-STARTPTS','-c:v','libx264','-crf','12','-preset','fast','-pix_fmt','yuv420p','-an',cut)
   src=cut;frames=frames[18:];start=118;assert video(src)==23
  if old:assert (start,stop) in [(118,140),(200,248),(476,505),(506,531),(532,564),(565,581)]
  intervals.append((start,stop,src,frames))
 pos=1
 with listing.open('w') as fp,proof.open('w') as log:
  for a,b,p,rows in sorted(intervals):
   assert a==pos,(a,pos)
   fp.write("file '%s'\nduration %.12f\n"%(p.resolve(),(b-a+1)/24))
   log.write('\n'.join(rows)+'\n');pos=b+1
 assert pos==600
 master=out/'Astra-Drawn.mp4'
 run('-f','concat','-safe','0','-i',listing,'-i',D/'mix5/Stereo.wav','-map','0:v','-map','1:a','-c:v','copy','-video_track_timescale','12288','-c:a','aac','-b:a','240k','-movflags','faststart',master)
 assert video(master)==599
 print(master,digest(master))
if __name__=='__main__':join(*map(Path,sys.argv[1:]))
