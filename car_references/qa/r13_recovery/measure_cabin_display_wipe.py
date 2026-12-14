from pathlib import Path
import argparse,hashlib,subprocess,json,numpy as np
parser=argparse.ArgumentParser();parser.add_argument('--source',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
source=Path(args.source)
if hashlib.sha256(source.read_bytes()).hexdigest()!='f701eeaa109f6028aebedc38080ac2d405a55349e1764bc169cba1db9ef1af92':raise ValueError('Wrong V01 reference bytes')
r=subprocess.run(['ffmpeg','-v','error','-i',str(source),'-vf','select=between(n\\,393\\,398)','-vsync','0','-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True)
frames=np.frombuffer(r.stdout,dtype=np.uint8).reshape(6,1920,1080,3).astype(np.float64)
b=frames[-1]; stable=np.max(abs(frames[-2]-b),axis=2)<=2
# Exclude nearly white plateaus that do not constrain the edit alpha.
x=255-b;norm=np.sum(x*x,axis=2); stable &= norm>3*45**2
out={}
for i,f in enumerate(range(393,396)):
 t=frames[i];alpha=np.sum((t-b)*x,axis=2)/np.maximum(norm,1)
 residue=np.max(abs(t-(b+alpha[:,:,None]*x)),axis=2)
 keep=stable&(residue<=2)&(alpha>=-.02)&(alpha<=.95)
 hist,edges=np.histogram(alpha[keep],bins=1000,range=(-.025,.975));index=int(np.argmax(hist));mode=(edges[index]+edges[index+1])/2
 selected=keep&(abs(alpha-mode)<.015)
 for _ in range(4):
  a=float(np.sum((t[selected]-b[selected])*x[selected])/np.sum(x[selected]**2))
  selected=stable&(np.max(abs(t-(b+a*x)),axis=2)<=2)
 a=float(np.sum((t[selected]-b[selected])*x[selected])/np.sum(x[selected]**2))
 out[str(f)]={'display_white_alpha':a,'support_pixels':int(selected.sum()),'baseline_frame':398,'stability_frame':397,'stable_bound_px255':2,'fit_max_channel_residual_px255':2,'modal_initial_alpha':float(mode),'alpha_selected_p05_p95':np.percentile(alpha[selected],[5,95]).tolist()}
print(json.dumps(out,indent=2))
Path(args.output).write_text(json.dumps(out,indent=2)+'\n')
