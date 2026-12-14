"""Remove overlapping outline regions from the retained OFL UI typeface.

This is licensed vector-font preparation, not a Blender run or raster asset.
Requires fonttools and skia-pathops. No image is used by the derived font.
"""
from pathlib import Path
import hashlib,json,sys
from fontTools.ttLib import TTFont
from fontTools.ttLib.removeOverlaps import removeOverlaps
import fontTools,pathops

ROOT=Path(__file__).resolve().parents[3]
SOURCE=ROOT/'shared/fonts/Montserrat_700Bold.ttf'
OUTPUT=ROOT/'car_references/assets/derived_ui/CarReferenceUI-Bold.ttf'
QA=Path(__file__).resolve().parent
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
font=TTFont(SOURCE,recalcTimestamp=False);before=TTFont(SOURCE,recalcTimestamp=False)
metrics=dict(font['hmtx'].metrics);upem=font['head'].unitsPerEm;cmaps=[dict(t.cmap) for t in font['cmap'].tables]
labels=['SellRaze','6:39','47','Capture item','UPLOAD','ROTATE','Photo','Video','A']
chars=sorted(set(''.join(labels)));mapping=font.getBestCmap()
contours_before={c:font['glyf'][mapping[ord(c)]].numberOfContours for c in chars if ord(c) in mapping}
# Every glyph is normalized; fail on a failed boolean rather than retaining
# a broken glyph silently. Hinting is dropped consistently as documented.
removeOverlaps(font,removeHinting=True,ignoreErrors=False)
metric_rounding=[{'glyph':k,'before':v,'after_boolean':font['hmtx'].metrics[k]} for k,v in metrics.items() if v!=font['hmtx'].metrics[k]]
assert all(row['before'][0]==row['after_boolean'][0] and abs(row['before'][1]-row['after_boolean'][1])<=1 for row in metric_rounding)
# PathOps rounds a handful of unrelated glyph bounds by one font unit.
# Restore their original side bearings; no font advance or layout is changed.
font['hmtx'].metrics=dict(metrics)
assert metrics==font['hmtx'].metrics and upem==font['head'].unitsPerEm
assert cmaps==[dict(t.cmap) for t in font['cmap'].tables]
# Give this modified font its own family/full/PostScript/unique names.
values={1:'Car Reference UI',2:'Bold',3:'Car Reference UI Bold; outlines merged 20261214',4:'Car Reference UI Bold',6:'CarReferenceUI-Bold',16:'Car Reference UI',17:'Bold'}
for record in font['name'].names:
 if record.nameID in values:record.string=values[record.nameID].encode(record.getEncoding(),errors='strict')
font['name'].setName('Modified from the retained Montserrat Bold: overlapping contours merged for native Blender 4.3.2 fill. Same advances and kerning. SIL OFL 1.1.',10,3,1,0x409)
OUTPUT.parent.mkdir(parents=True,exist_ok=True);font.save(OUTPUT)
loaded=TTFont(OUTPUT);assert dict(loaded['hmtx'].metrics)==metrics
assert (font['GPOS'].compile(font) if 'GPOS' in font else None)==(before['GPOS'].compile(before) if 'GPOS' in before else None)
assert (font['GSUB'].compile(font) if 'GSUB' in font else None)==(before['GSUB'].compile(before) if 'GSUB' in before else None)
record={'schema':'CAR_R13_MERGED_UI_OUTLINE_FONT','source_path':str(SOURCE.relative_to(ROOT)),'source_sha256':H(SOURCE),'derived_path':str(OUTPUT.relative_to(ROOT)),'derived_sha256':H(OUTPUT),'derived_bytes':OUTPUT.stat().st_size,'fonttools_version':fontTools.__version__,'pathops_version':pathops.__version__,'family':'Car Reference UI','style':'Bold','license':'SIL Open Font License 1.1','original_authors':'The Montserrat Project Authors','source_project':'https://github.com/JulietaUla/Montserrat','license_file':'car_references/assets/derived_ui/OFL.txt','operation':'Merge overlapping and self-intersecting vector contours with the nonzero fill rule; no rasterization, new typeface design or glyph spacing change.','metric_rounding_restored':metric_rounding,'all_hmtx_GPOS_GSUB_cmaps_unitsPerEm_preserved':True,'hinting_removed':True,'font_names_changed':True,'native_blender_version_unchanged':'4.3.2','contours_before':contours_before,'contours_after':{c:loaded['glyf'][mapping[ord(c)]].numberOfContours for c in chars if ord(c) in mapping},'primary_references':['https://fonttools.readthedocs.io/en/latest/ttLib/removeOverlaps.html','https://projects.blender.org/blender/blender/issues/42071','https://projects.blender.org/blender/blender/pulls/152964'],'native_glyph_pass':False,'visual_pass':False}
(QA/'FONT_DERIVATIVE_PROVENANCE.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'font':str(OUTPUT.relative_to(ROOT)),'sha256':record['derived_sha256'],'bytes':record['derived_bytes'],'R_contours':[contours_before['R'],record['contours_after']['R']],'native_pass':False}))
