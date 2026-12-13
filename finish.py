"""Transfer the selected picture without video transcoding. Master gain is -2 dB."""
import os,subprocess,pathlib,sys
import imageio_ffmpeg as ff
from pathlib import Path
assert os.environ.get('GITHUB_ACTIONS')=='true'
Path('delivery').mkdir(exist_ok=True)
def run(*args):
    subprocess.run([ff.get_ffmpeg_exe(),'-v','error','-y',*args],check=True)
run('-i','audio/mix.wav','-af','volume=-2dB','-c:a','pcm_s16le','delivery/mix.wav')
run('-i',sys.argv[1],'-i','delivery/mix.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','240k','-movflags','faststart','-metadata','title=Every Guy’s Dream House | Astra','delivery/Astra.mp4')
