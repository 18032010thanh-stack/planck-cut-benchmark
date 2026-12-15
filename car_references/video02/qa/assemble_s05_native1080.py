"""Assemble25 original native1080 S05 frames without another render."""
from pathlib import Path
import hashlib,io,json,math,os,shutil,stat,struct,subprocess,urllib.request,zipfile,zlib

SOURCE='e2dae0b453dad537dc5bcff0ef87b1f383dec882cb08cb80776433eaa86528f6'
REPO='18032010thanh-stack/planck-cut-benchmark'
FRAMES=list(range(102,127))
CONFIG=Path('car_references/video02/qa/s05_native1080/integration.json')

def require(value,message):
    if not value:raise ValueError(message)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def canonical(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

class ArtifactRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        require(newurl.startswith('https://'),'Artifact redirect is not HTTPS')
        result=super().redirect_request(req,fp,code,msg,headers,newurl)
        if result is not None:result.remove_header('Authorization')
        return result

def archive(artifact,inputs,token):
    opener=urllib.request.build_opener(ArtifactRedirect())
    url=f"https://api.github.com/repos/{REPO}/actions/artifacts/{artifact['id']}"
    headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28'}
    with opener.open(urllib.request.Request(url,headers=headers),timeout=120)as response:metadata=json.load(response)
    require(all(metadata.get(k)==artifact[k]for k in('id','name','size_in_bytes','digest'))
            and metadata.get('expired')is False,'Pinned artifact identity changed')
    require(metadata['workflow_run']['id']==artifact['run_id']
            and metadata['workflow_run']['head_sha']==artifact['git_sha'],'Pinned artifact producer changed')
    with opener.open(urllib.request.Request(url+'/zip',headers=headers),timeout=180)as response:data=response.read()
    require(len(data)==artifact['size_in_bytes']and 'sha256:'+hashlib.sha256(data).hexdigest()==artifact['digest'],
            'Actual downloaded artifact size/hash differs')
    z=zipfile.ZipFile(io.BytesIO(data));require(z.testzip()is None,'Artifact ZIP CRC failed')
    names=z.namelist();require(len(names)==len(set(names)),'Duplicate archive member')
    for member in z.infolist():
        p=Path(member.filename)
        require(not p.is_absolute()and'..'not in p.parts and not stat.S_ISLNK(member.external_attr>>16),
                'Unsafe archive path or symbolic link')
    directory=inputs/str(artifact['id']);directory.mkdir(parents=True,exist_ok=True);z.extractall(directory)
    return directory

def png_info(path):
    data=Path(path).read_bytes();require(data[:8]==b'\x89PNG\r\n\x1a\n','Native PNG signature differs')
    offset=8;compressed=[];header=None;ended=False
    while offset+12<=len(data):
        length=struct.unpack_from('>I',data,offset)[0];kind=data[offset+4:offset+8]
        require(offset+12+length<=len(data),'Truncated native PNG')
        payload=data[offset+8:offset+8+length]
        require(zlib.crc32(kind+payload)&0xffffffff==struct.unpack_from('>I',data,offset+8+length)[0],'Native PNG CRC differs')
        if kind==b'IHDR':header=struct.unpack('>IIBBBBB',payload)
        elif kind==b'IDAT':compressed.append(payload)
        offset+=12+length
        if kind==b'IEND':ended=True;break
    require(ended and offset==len(data)and header==(1080,1920,8,2,0,0,0),'Native1080 RGB PNG profile differs')
    raw=zlib.decompress(b''.join(compressed));stride=1080*3+1
    require(len(raw)==stride*1920 and all(raw[i*stride]<=4 for i in range(1920)),'Native PNG scanline decode failed')
    return {'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'width':1080,'height':1920}

def verify_original(row,record_dir,png=None):
    """Check original producer records and source snapshots; no current-source substitution."""
    frame=row['frame'];record_path=record_dir/f'F{frame:06d}/frame_record.json';chunk_path=record_dir/'chunk_record.json'
    require(sha(record_path)==row['record_sha256']and sha(chunk_path)==row['chunk_record_sha256'],'Original record bytes changed')
    r=read(record_path);chunk=read(chunk_path)
    require(chunk['schema']=='V02_GITHUB_NATIVE_CHUNK_RECEIPT_R01'and chunk['git_sha']==row['git_sha']
            and str(chunk['run_id'])==str(row['run_id'])and chunk['job_id']==row['job_id']
            and chunk['request_sha256']==row['request_sha256'],'Original chunk source/request differs')
    require(chunk['frames']==row['chunk_frames']and len(chunk['results'])==len(chunk['frames'])
            and {x['frame']for x in chunk['results']}==set(chunk['frames']),'Original chunk partition differs')
    result=[x for x in chunk['results']if x['frame']==frame]
    require(len(result)==1 and result[0]['process_exit_code']==0
            and result[0]['native_status']=='NATIVE_CANARY_RENDERED_UNREVIEWED'
            and result[0]['native_record_sha256']==row['record_sha256']
            and result[0]['native_png_sha256']==row['png_sha256'],'Original selected frame process/record failed')
    require(r['schema']=='CAR_VIDEO_02_NATIVE_CANARY_RECEIPT_R01'and r['status']=='NATIVE_CANARY_RENDERED_UNREVIEWED'
            and r['frame']==frame and r['source_sha256']==SOURCE and r['shot_id']=='V02_S05'
            and r['source_frame_count']==1086 and r['fps']==24 and r['technical_render_complete']is True
            and r['actual_individual_scene_save_reopen']is True and r['blender_build_hash']=='32f5fdce0a0a'
            and r['execution_environment']=='GITHUB_ACTIONS_CPU'
            and str(r['github_actions_run_id'])==str(row['run_id']),'Original native frame/executor/source identity differs')
    profile=r['render_profile']
    require(tuple(profile[k]for k in('engine','device','samples','threads','width','height'))==('CYCLES','CPU',32,4,1080,1920),
            'A720 canary or changed render profile cannot enter native1080 assembly')
    require(r['png']['source']=='ACTUAL_BLENDER_NATIVE_RENDER'and r['png']['file']==f'frame_{frame:06d}.png'
            and r['png']['sha256']==row['png_sha256']and r['png']['bytes']==row['png_bytes']
            and (r['png']['width'],r['png']['height'])==(1080,1920),'Original native PNG declaration differs')
    inputs=r['input_sha256'];require(inputs==row['input_sha256'],'Original producer input catalog changed')
    source_root=record_path.parent/'source_snapshot';checked={}
    for relative,digest in inputs.items():
        p=Path(relative);require(not p.is_absolute()and'..'not in p.parts and p.parts[:2]==('car_references','video02'),
                                 'Original input path is outside V02')
        if '/assets/' in relative:continue
        actual=source_root/p;require(actual.is_file()and sha(actual)==digest,'Original source snapshot bytes differ: '+relative)
        checked[relative]=digest
    require(checked and 'car_references/video02/render_canary.py'in checked,'Original renderer snapshot missing')
    actor=r['native_actor'];contacts=actor.get('native_surface_contacts',[])
    require(actor['frame']==frame and actor['source_sha256']==SOURCE and actor['source_images_in_scene']is False
            and len(contacts)==5 and len({x['landmark']for x in contacts})==5
            and all(math.isfinite(x['actual_reprojection_error_canvas_px'])and x['actual_reprojection_error_canvas_px']<.05
                    and x.get('object')and x['polygon']>=0 for x in contacts),'Original native prop contact/reprojection evidence differs')
    support=actor['native_seat_support_receipt']
    require(support['schema']=='V02_NATIVE_SEAT_TROUSER_SUPPORT_R03'and support['seat_before_trousers_after']==0
            and support['seat_geometry_or_visibility_changed']is False and support['source_path_changed']is False
            and support['source_projection_preserved']is True,'Original native seat/body support evidence differs')
    require(r['native_typography']['frame']==frame,'Original native typography frame differs')
    actual=png_info(png)if png is not None else None
    if actual is not None:
        require(actual['sha256']==row['png_sha256']and actual['bytes']==row['png_bytes'],'Actual selected native PNG differs')
    return {'frame':frame,'original_record_sha256':row['record_sha256'],'original_chunk_record_sha256':row['chunk_record_sha256'],
        'producer_run_id':row['run_id'],'producer_git_sha':row['git_sha'],'producer_job_id':row['job_id'],
        'original_native_status':r['status'],'actual_png':actual,'input_sha256':inputs,
        'copied_source_snapshot_count_checked':len(checked),'drawing_id':actor['drawing_id'],
        'source_exposure':actor.get('source_exposure'),'native_render_seconds':r['render_seconds'],
        'new_render_or_quality_acceptance':False}

def validate_config(cfg):
    require(cfg['schema']=='CAR_V02_S05_NATIVE1080_EXACT_INTEGRATION_R01'and cfg['frames']==FRAMES
            and cfg['source_sha256']==SOURCE and cfg['fps']==24 and cfg['resolution']==[1080,1920],
            'Only the exact25-frame native1080 S05 review is admitted')
    require([r['frame']for r in cfg['frame_sources']]==FRAMES,'Missing/duplicated/reordered selected frame')
    artifacts={a['id']:a for a in cfg['artifacts']};require(len(artifacts)==len(cfg['artifacts'])==14,'Original fourteen archive pins required')
    for row in cfg['frame_sources']:
        expected=('86ce237b837057ca394e90157a9c42d2c519c575',49544438129)if row['frame']==126 else('0816655fd1c59ef7d48ec097b0ed18ed4e153c59',49544823638)
        require((row['git_sha'],row['run_id'])==expected,'An original immutable producer was replaced')
        for k in('image_artifact_id','record_artifact_id'):
            a=artifacts[row[k]];require((a['git_sha'],a['run_id'])==expected,'Image/record archive belongs to a different producer')
    return artifacts

def main():
    require(os.environ.get('GITHUB_ACTIONS')=='true','This assembly requires an honest GitHub executor identity')
    require(sha(CONFIG)==os.environ['CAR_S05_INTEGRATION_SHA256'],'Frozen assembly integration changed')
    cfg=read(CONFIG);artifacts=validate_config(cfg);root=Path.cwd();inputs=root/'s05_inputs';out=root/'s05_review'
    inputs.mkdir(exist_ok=True);out.mkdir(exist_ok=True);frames=out/'frames';frames.mkdir(exist_ok=True)
    paths={i:archive(a,inputs,os.environ['GH_TOKEN'])for i,a in artifacts.items()};evidence=[]
    for row in cfg['frame_sources']:
        frame=row['frame'];image_dir=paths[row['image_artifact_id']]
        candidates=list(image_dir.glob(f'**/frame_{frame:06d}.png'));require(len(candidates)==1,'Original native image missing or ambiguous')
        png=candidates[0];evidence.append(verify_original(row,paths[row['record_artifact_id']],png))
        shutil.copy2(png,frames/f'frame_{frame:06d}.png')
    movie=out/'CAR_V02_S05_NATIVE1080_F102_F126_REVIEW_SILENT.mp4'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-framerate','24','-start_number','102',
        '-i',str(frames/'frame_%06d.png'),'-frames:v','25','-c:v','libx264','-threads','4',
        '-preset','medium','-crf','15','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(movie)],check=True,timeout=180)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_frames',
        '-show_entries','stream=codec_type,width,height,r_frame_rate,nb_read_frames:frame=best_effort_timestamp_time',
        '-of','json',str(movie)]))
    require(len(probe['streams'])==1,'Silent review unexpectedly contains another stream')
    video=probe['streams'][0];require((video['codec_type'],video['width'],video['height'],video['r_frame_rate'],int(video['nb_read_frames']))==
        ('video',1080,1920,'24/1',25),'Native review output dimensions/count/fps differ')
    times=[float(r['best_effort_timestamp_time'])for r in probe['frames']]
    require(len(times)==25 and all(abs(t-i/24)<.000001 for i,t in enumerate(times)),'Frame timestamps duplicate, drop or drift')
    sheet=out/'CAR_V02_S05_ALL25_NATIVE_CONTACT_SHEET.jpg'
    filters=r"scale=180:320,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='F%{eif\:n+102\:d}':x=8:y=8:fontsize=17:fontcolor=white:box=1:boxcolor=black@0.8,tile=5x5"
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-framerate','24','-start_number','102','-i',str(frames/'frame_%06d.png'),
        '-vf',filters,'-frames:v','1','-q:v','2',str(sheet)],check=True,timeout=120)
    proof={'schema':'CAR_V02_S05_NATIVE1080_ASSEMBLY_PROOF_R01','source_sha256':SOURCE,'source_frame_range':[102,126],
        'source_frame_count':1086,'selected_frame_count':25,'fps':24,'resolution':[1080,1920],
        'archive_size_digest_crc_and_original_producer_checked':True,'all25_png_and_original_record_hashes_checked':True,
        'original_source_snapshot_hashes_checked':True,'original_producers':evidence,'artifact_pins':cfg['artifacts'],
        'retained_distinct_F126_producer':True,'new_render_calls':0,'reference_pixels_or_audio_in_output':False,
        'movie_sha256':sha(movie),'movie_bytes':movie.stat().st_size,'contact_sheet_sha256':sha(sheet),
        'timestamps_seconds':times,'assembly_run_id':os.environ['GITHUB_RUN_ID'],'assembly_commit':os.environ['GITHUB_SHA'],
        'actual_dense_visual_review_complete':False,'actual_dense_motion_review_complete':False,'full_video_final_pass':False,
        'scope':'Only the native1080 S05 shot is assembled; original unreviewed producer labels are retained. No new render, whole-film quality or audio listening claim.'}
    (out/'S05_NATIVE1080_ASSEMBLY_PROVENANCE.json').write_text(json.dumps(proof,indent=2)+'\n')
    print(json.dumps({'native_frames':25,'resolution':[1080,1920],'new_renders':0,'movie_sha256':sha(movie)}))

if __name__=='__main__':main()
