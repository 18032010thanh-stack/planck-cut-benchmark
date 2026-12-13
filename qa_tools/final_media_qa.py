#!/usr/bin/env python3
"""Validate delivery timestamps, complete source audio and full media decode.

This performs no rendering and never changes the source or delivery MP4.
Visual acceptance is deliberately separate from these technical checks.
"""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess


def run_json(argv):
    return json.loads(subprocess.check_output(argv, timeout=180))


def probe(path):
    return run_json(['ffprobe','-v','error','-show_streams','-show_format',
                     '-of','json',str(path)])


def packets(path, stream):
    return run_json(['ffprobe','-v','error','-select_streams',stream,
                     '-show_packets','-show_entries',
                     'packet=pts,dts,duration,size,side_data_list',
                     '-of','json',str(path)])['packets']


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def audio_hash(path):
    return subprocess.check_output([
        'ffmpeg','-v','error','-i',str(path),'-map','0:a:0','-c:a','copy',
        '-f','hash','-hash','sha256','-'],timeout=180).decode().strip()


def timed_packet_signature(rows, base):
    return [(str(Fraction(int(row['pts']))*base),
             str(Fraction(int(row.get('duration',0)))*base),
             int(row['size']),row.get('side_data_list',[])) for row in rows]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--original',type=Path,required=True)
    p.add_argument('--native',type=Path,required=True)
    p.add_argument('--expected-frames',type=int,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    report={'schema':'planck-fruit-final-media-qa/1',
            'native_file':a.native.name,'original_file':a.original.name,
            'technical_status':'STARTED','visual_status':'REQUIRES_SEPARATE_REVIEW',
            'checks':{}}
    try:
        source,delivery=probe(a.original),probe(a.native)
        sv=next(s for s in source['streams'] if s['codec_type']=='video')
        sa=next(s for s in source['streams'] if s['codec_type']=='audio')
        v=next(s for s in delivery['streams'] if s['codec_type']=='video')
        audio=next(s for s in delivery['streams'] if s['codec_type']=='audio')
        assert [v['width'],v['height']]==[1080,1920]
        assert Fraction(v['avg_frame_rate'])==60
        assert int(v['nb_frames'])==a.expected_frames==int(sv['nb_frames'])
        vp=packets(a.native,'v:0');base=Fraction(v['time_base'])
        pts=sorted(Fraction(int(row['pts']))*base for row in vp)
        expected=[Fraction(i,60) for i in range(a.expected_frames)]
        assert pts==expected,'Missing, duplicated, shifted or nonuniform video PTS'
        report['checks']['video']={'frames':len(pts),'size':[1080,1920],
                                   'fps':60,'every_pts_exact':True,
                                   'time_base':v['time_base']}
        for field in ('codec_name','sample_rate','channels','channel_layout'):
            assert audio.get(field)==sa.get(field),f'Audio changed: {field}'
        native_audio_hash,source_audio_hash=audio_hash(a.native),audio_hash(a.original)
        assert native_audio_hash==source_audio_hash,'Source AAC packet data changed'
        ap,sp=packets(a.native,'a:0'),packets(a.original,'a:0')
        assert timed_packet_signature(ap,Fraction(audio['time_base']))==timed_packet_signature(sp,Fraction(sa['time_base'])), 'Audio packet timing, duration, padding or size changed'
        report['checks']['audio']={'compressed_packet_hash':native_audio_hash,
                                   'packet_count':len(ap),'all_source_packets_identical':True,
                                   'timestamps_and_padding_identical':True,
                                   'source_duration':sa.get('duration'),
                                   'delivery_duration':audio.get('duration')}
        subprocess.run(['ffmpeg','-v','error','-xerror','-err_detect','explode',
                        '-i',str(a.native),'-f','null','-'],check=True,timeout=180)
        report['checks']['complete_decode']='PASS'
        report.update(technical_status='PASS',bytes=a.native.stat().st_size,
                      file_sha256=sha(a.native),source_sha256=sha(a.original))
    except Exception as exc:
        report.update(technical_status='FAIL',error=str(exc))
        raise
    finally:
        a.out.parent.mkdir(parents=True,exist_ok=True)
        a.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'file':a.native.name,'technical_status':'PASS',
                      'visual_status':report['visual_status']}))


if __name__=='__main__':
    main()
