"""Replace S01-S05 and S11-S13 at the IDR boundaries in the approved R2 picture."""
import os,json,subprocess
from pathlib import Path
import action
import imageio_ffmpeg as ff
from edit import Film
assert os.environ.get('GITHUB_ACTIONS')=='true'
action.phon=json.load(open('audio/jaw.json'))
exe=ff.get_ffmpeg_exe()
def run(*args):
    subprocess.run([exe,'-v','error','-y',*args],check=True)
run('-i','picture/Astra.mp4','-an','-c:v','copy','-f','segment','-segment_frames','85,248,366','-reset_timestamps','1','piece%d.mp4')
film=Film('intro.mp4',15)
for f in range(1,86):film.write(action.compose(f))
film.close()
film=Film('part.mp4',15)
for f in range(249,367):
    im=action.compose(f)
    film.write(im)
film.close()
Path('parts.txt').write_text("file 'intro.mp4'\nduration 3.5416666667\nfile 'piece1.mp4'\nduration 6.7916666667\nfile 'part.mp4'\nduration 4.9166666667\nfile 'piece3.mp4'\n")
run('-f','concat','-i','parts.txt','-an','-c:v','copy','-video_track_timescale','12288','joined.mp4')
def decode(path):
    return subprocess.check_output([exe,'-v','error','-i',path,'-map','0:v','-fps_mode','passthrough','-f','framemd5','-']).decode().splitlines()
def frames(p):return [l.split(',')[-1] for l in decode(p) if not l.startswith('#')]
old=frames('picture/Astra.mp4')
new=frames('joined.mp4')
assert len(new)==len(old)==599
assert old[85:248]==new[85:248] and old[366:]==new[366:]
assert frames('intro.mp4')==new[:85]
assert frames('part.mp4')==new[248:366]
print('396 unchanged frames verified, 203 repaired frames verified')
