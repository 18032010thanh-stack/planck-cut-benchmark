"""Diagnostic: displacement of red garment and relative overlap. Not a similarity score."""
import subprocess,sys,os,csv,json
import numpy as np
def red(path):
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',path,'-an','-vf','scale=135:240','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-'])
    a=np.frombuffer(raw,np.uint8).reshape(599,240,135,3).astype('int16')
    r,g,b=a[:,52:,:].transpose(3,0,1,2)
    return (r>95)&(r>2*g)&(r>2*b)&(r-g>66)
def compare(orig,test):
    i=(orig&test).sum((1,2));u=(orig|test).sum((1,2))
    def centers(a):
        y,x=np.indices(a.shape[1:])
        n=a.sum((1,2));return np.stack([(a*v).sum((1,2))/np.maximum(n,1) for v in (x,y)],axis=1)
    e=(centers(test)-centers(orig))*8
    return np.column_stack([orig.sum((1,2)),test.sum((1,2)),i/np.maximum(u,1),np.linalg.norm(e,axis=1),np.r_[0,np.linalg.norm(np.diff(e,axis=0),axis=1)]])
if __name__=='__main__':
    orig=red(sys.argv[1])
    with open('qa/track.csv','w') as f:
        w=csv.writer(f)
        w.writerow(['version','frame','reference_red_area','red_area','intersection_over_union','offset_px','delta_error_px'])
        for label,path in zip(['R1','R2','R3','Astra'],sys.argv[2:]):
            m=compare(orig,red(path))
            for i,z in enumerate(m):w.writerow([label,i+1,*z.round(3)])
            for a,b in [(1,117),(151,199),(249,262),(263,366),(367,445),(582,588)]:
                z=m[a-1:b]
                k=np.min(z[:,:2],axis=1)>13
                print(label,a,b,k.sum(),np.median(z[k,2:],axis=0).round(2))
