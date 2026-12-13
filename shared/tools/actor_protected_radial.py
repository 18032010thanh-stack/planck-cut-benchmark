"""S09 background zoom smear using own native geometry and own render pixels.

The actor is excluded from every resampling contribution and restored exactly
inside its coverage. No reference image, inpainting or generated picture is used.
"""
import base64,hashlib,json,math,zlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageFilter


class ActorProtectedRadial:
    def __init__(self,size,config):
        self.size=tuple(size);self.config=config;self.records=[]
        path=Path(__file__).resolve().parents[2]/config['native_actor_masks']
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=config['native_actor_masks_sha256']:
            raise ValueError('S09 native actor mask geometry changed')
        data=json.loads(raw)
        if (data['kind']!='PROJECTED_OWN_BLENDER_CURVE_COVERAGE_NOT_REFERENCE_PIXELS'
                or data['native_source_id']!=config['native_source_id']
                or tuple(data['size'])!=self.size or data['fps']!=24
                or data['rendered_locally'] is not False):
            raise ValueError('S09 native coverage provenance/resolution differs')
        self.rows={int(r['frame']):r for r in data['frames']}
        self.strength={int(k):float(v) for k,v in config['zoom_spread_by_frame'].items()}
        if set(self.rows)!=set(range(186,193)) or set(self.strength)!=set(self.rows):
            raise ValueError('S09 smear scope must be exactly186–192')
        self.receipt={'native_geometry_sha256':hashlib.sha256(raw).hexdigest(),
                      'native_source_id':data['native_source_id'],
                      'frames':self.records,'method':'Normalized masked zoom sampling; own Blender actor coverage and original GitHub pixels only; typography follows effect',
                      'inference':config['inference']}

    def applies(self,frame):return frame in self.strength

    def coverage(self,frame):
        row=self.rows[frame];raw=zlib.decompress(base64.b64decode(row['coverage_zlib_base64']))
        if len(raw)!=row['coverage_bytes'] or hashlib.sha256(raw).hexdigest()!=row['coverage_sha256']:
            raise ValueError('Projected actor geometry failed integrity check')
        mask=Image.frombytes('L',self.size,raw)
        # The geometry includes rendered stroke bevels. Four more pixels
        # protect antialiasing/denoising at the outer black line, not new art.
        mask=mask.filter(ImageFilter.MaxFilter(9))
        return np.asarray(mask,dtype=np.float32)/255

    def process(self,picture,frame):
        if not self.applies(frame):return picture
        if picture.mode!='RGB' or picture.size!=self.size:
            raise ValueError('S09 blur requires exact native RGB dimensions')
        protect=self.coverage(frame);valid=1-protect
        rgb=np.asarray(picture,dtype=np.float32)
        sources=[Image.fromarray(rgb[:,:,c]*valid,mode='F') for c in range(3)]
        weight_image=Image.fromarray(valid,mode='F')
        numerator=np.zeros_like(rgb);denominator=np.zeros(valid.shape,dtype=np.float32)
        width,height=self.size;cx=self.config['center_normalized'][0]*width;cy=self.config['center_normalized'][1]*height
        count=int(self.config['samples']);spread=self.strength[frame]
        if not 49<=count<=129 or not 0<spread<=.35:raise ValueError('Unbounded S09 blur settings')
        for i in range(count):
            t=i/(count-1)-.5;scale=1+t*spread
            weight=.5+.5*math.cos(2*math.pi*t)
            if weight<1e-8:continue
            transform=(1/scale,0,cx-cx/scale,0,1/scale,cy-cy/scale)
            warped=weight_image.transform(self.size,Image.Transform.AFFINE,transform,Image.Resampling.BILINEAR,fillcolor=0)
            denominator+=np.asarray(warped,dtype=np.float32)*weight
            for c,source in enumerate(sources):
                sample=source.transform(self.size,Image.Transform.AFFINE,transform,Image.Resampling.BILINEAR,fillcolor=0)
                numerator[:,:,c]+=np.asarray(sample,dtype=np.float32)*weight
        blurred=numerator/np.maximum(denominator[:,:,None],1e-6)
        missing=denominator<1e-5;blurred[missing]=rgb[missing]
        # Feather outward from an exactly restored core. Actor pixels never
        # enter the background sum, preventing red/black radial ghosts.
        feather=np.asarray(Image.fromarray(np.uint8(protect*255)).filter(ImageFilter.GaussianBlur(1.2)),dtype=np.float32)/255
        keep=np.maximum(protect,feather)
        result=np.round(np.clip(blurred*(1-keep[:,:,None])+rgb*keep[:,:,None],0,255)).astype(np.uint8)
        core=protect>.5;original=np.asarray(picture);result[core]=original[core]
        delta=int(np.abs(result[core].astype(np.int16)-original[core].astype(np.int16)).max()) if core.any() else 0
        if delta!=0:raise ValueError('S09 effect changed protected actor pixels')
        self.records.append({'frame':frame,'zoom_spread':spread,'sample_count':count,
                             'protected_actor_pixels':int(core.sum()),'actor_max_channel_delta_8bit':delta,
                             'changed_background_pixels':int(np.any(result!=original,axis=2).sum())})
        return Image.fromarray(result,'RGB')
