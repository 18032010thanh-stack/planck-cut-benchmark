from pathlib import Path
import hashlib,json,sys
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
rows=json.load(open('MANIFEST.json'))
covered=[]
for k,v in rows.items():
    p=Path(sys.argv[1] if len(sys.argv)>1 else 'environments')/v['file']
    assert sha(p)==v['sha'],k
    covered.extend(range(v['frames'][0],v['frames'][1]+1))
assert len(rows)==23 and covered==list(range(1,600))
assert rows['S09']['run']==49126809493
print('23 verified environment files and 599 consecutive frames')
