"""G60 • drawing primitives for the camera-facing animation planes."""
import cairo as _c, re as _re, math as _m, contextlib as _ct, functools as _ft
from PIL import Image as _I,ImageFilter as _F
_C=None
def ctx():return _C
@_ft.lru_cache(maxsize=8192)
def _rgb(s):
    if isinstance(s,tuple):return s if len(s)==4 else (*s,1.0)
    s=s.strip('#')
    if len(s) in [3,4]:s=''.join(a+a for a in s)
    if len(s)==6:s+='ff'
    return tuple(i/255 for i in bytes.fromhex(s))
def alpha(color,a):return (*_rgb(color)[:3],min(1,max(0,a)))
def _source(s):
    if isinstance(s,_c.Pattern):_C.set_source(s)
    else:_C.set_source_rgba(*_rgb(s))
def _stops(g,colors):
    for i,s in enumerate(colors):
        p=i/max(len(colors)-1,1)
        if isinstance(s,tuple) and len(s)==2:p,s=s
        g.add_color_stop_rgba(p,*_rgb(s))
    return g
def linear(x1,y1,x2,y2,*colors):return _stops(_c.LinearGradient(x1,y1,x2,y2),colors)
def radial(x,y,r,*colors):return _stops(_c.RadialGradient(x,y,0,x,y,max(r,.01)),colors)
def _draw(fill,stroke,sw):
    if fill is not None:
        _source(fill)
        if stroke is not None and sw>0:_C.fill_preserve()
        else:_C.fill();return
    if stroke is not None and sw>0:
        _source(stroke);_C.set_line_width(sw);_C.stroke()
    else:_C.new_path()
def rect(x,y,w,h,fill,stroke=None,sw=1,r=0):
    if r<=0:_C.rectangle(x,y,w,h)
    else:
        r=min(r,abs(w)*.5,abs(h)*.5)
        for i,(a,b) in enumerate([(x+w-r,y+r),(x+w-r,y+h-r),(x+r,y+h-r),(x+r,y+r)]):_C.arc(a,b,r,(i-1)*_m.pi/2,i*_m.pi/2)
        _C.close_path()
    _draw(fill,stroke,sw)
def _points(points):
    it=iter(points);p=next(it,None)
    if p is None:return
    _C.move_to(*p)
    for xy in it:_C.line_to(*xy)
def poly(points,fill,stroke=None,sw=1):
    _points(points);_C.close_path();_draw(fill,stroke,sw)
def line(points,color,sw=1):
    _points(points);_draw(None,color,sw)
def ellipse(cx,cy,rx,ry,fill,stroke=None,sw=1):
    if not rx or not ry:return
    _C.save();_C.translate(cx,cy);_C.scale(rx,ry);_C.arc(0,0,1,0,2*_m.pi);_C.restore();_C.close_path();_draw(fill,stroke,sw)
def circle(cx,cy,r,fill,stroke=None,sw=1):
    if r<=0:return
    _C.arc(cx,cy,r,0,2*_m.pi);_C.close_path();_draw(fill,stroke,sw)
@_ft.lru_cache(maxsize=2048)
def _tokens(s):return tuple(_re.findall(r'[MLQCZ]|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?',s.upper()))
def _path(s):
    t=iter(_tokens(s));cmd='M'
    for a in t:
        if a in ('M','L','Q','C','Z'):
            cmd=a
            if a=='Z':_C.close_path();continue
            a=next(t)
        x=float(a);y=float(next(t))
        if cmd=='M':_C.move_to(x,y);cmd='L'
        elif cmd=='L':_C.line_to(x,y)
        elif cmd=='Q':
            u,v=_C.get_current_point();p,q=float(next(t)),float(next(t))
            _C.curve_to((u+2*x)/3,(v+2*y)/3,(p+2*x)/3,(q+2*y)/3,p,q)
        elif cmd=='C':_C.curve_to(x,y,*[float(next(t)) for k in range(4)])
def path(s,fill=None,stroke=None,sw=1):_path(s);_draw(fill,stroke,sw)
def text(x,y,s,size,fill,align='center',bold=True,font='DejaVu Sans'):
    _C.save();_C.select_font_face(font,_c.FONT_SLANT_NORMAL,_c.FONT_WEIGHT_BOLD if bold else _c.FONT_WEIGHT_NORMAL);_C.set_font_size(size);s=str(s)
    ext=_C.text_extents(s);_C.move_to(x-{'left':0,'center':.5,'right':1}.get(align,0)*ext.x_advance,y);_source(fill);_C.show_text(s);_C.new_path();_C.restore()
def glow(x,y,r,color,strength=.65):
    if r<=0 or strength<=0:return
    c=_rgb(color);a=strength*c[3]
    circle(x,y,r,radial(x,y,r,(0,alpha(c,a)),(.33,alpha(c,.49*a)),(.70,alpha(c,.1*a)),(1,alpha(c,0))))
@_ct.contextmanager
def transform(x=0,y=0,sx=1,sy=None,angle=0):
    _C.save();_C.translate(x,y);_C.rotate(_m.radians(angle));_C.scale(sx or 1e-8,(sx if sy is None else sy) or 1e-8)
    try:yield
    finally:_C.restore()
@_ct.contextmanager
def clip(points):
    _C.save()
    if isinstance(points,str):_path(points)
    else:_points(points)
    _C.clip()
    try:yield
    finally:_C.restore()
@_ct.contextmanager
def opacity(a):
    _C.push_group()
    try:yield
    finally:_C.pop_group_to_source();_C.paint_with_alpha(min(1,max(0,a)))
@_ct.contextmanager
def blur(r):
    if r<.25:yield;return
    _C.push_group()
    try:yield
    finally:
        g=_C.pop_group();s=g.get_surface();s.flush()
        if s.get_width()>0 and s.get_height()>0:
            im=_I.frombuffer("RGBA",(s.get_width(),s.get_height()),s.get_data(),'raw','RGBA',s.get_stride(),1)
            s.get_data()[:]=im.filter(_F.GaussianBlur(r*_W/960)).tobytes()
            s.mark_dirty()
        _C.set_source(g);_C.paint()
def canvas(fn,w=960):
    global _C,_W
    _W=w;h=round(w*9/16);surface=_c.ImageSurface(_c.FORMAT_ARGB32,w,h);_C=_c.Context(surface)
    _C.scale(w/960,w/960);_C.set_line_cap(_c.LINE_CAP_ROUND);_C.set_line_join(_c.LINE_JOIN_ROUND);fn();surface.flush()
    return surface
def preview(fn,file,w=960):canvas(fn,w).write_to_png(file)
