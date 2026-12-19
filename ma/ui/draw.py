"""The layout and mouse use design units. Rasterize once at the physical pixel density."""
from functools import lru_cache
from math import pi,cos,sin
from pathlib import Path
import pygame as pg
import cv2
from ma.config import TIME,MAP,PARTS

LAYOUT = (1280,720)
CANVAS = (TIME['ui']['width'],TIME['ui']['height'])
SCALE = CANVAS[0]/LAYOUT[0]
if CANVAS[1]!=round(LAYOUT[1]*SCALE):
    raise ValueError('UI canvas must be 16:9')


def px(value):
    return round(value*SCALE)


def point(x,y):
    return px(x),px(y)


def physical(box):
    x,y,w,h=box
    return pg.Rect(px(x),px(y),px(x+w)-px(x),px(y+h)-px(y))


def stroke(canvas,color,start,end,width=1):
    pg.draw.line(canvas,color,point(*start),point(*end),px(width))


def fill_rect(canvas,color,box):
    pg.draw.rect(canvas,color,physical(box))


def triangle(canvas,color,points):
    pg.draw.polygon(canvas,color,[point(*p) for p in points])


BG = (246,246,243)
INK = (25,26,25)
DIM = (76,78,76)
MUTED = (93,95,92)
EDGE = (197,198,193)
FAINT = (225,226,220)
PAPER = (255,255,253)
ACCENT = (248,77,35)
RED = (187,53,19)
NIGHT = (29,30,30)
FOG = (205,207,206)
LIVE = (142,232,163)
PREVIEW = (36,100,704,528)
LINKS = [(0,1),(1,2),(2,3),(3,4),(0,5),(5,9),(9,13),(13,17),(17,0)]
LINKS += [(j,j+1) for i in (5,9,13,17) for j in range(i,i+3)]


def blend(a,b,f):
    return tuple(int(x+(y-x)*f) for x,y in zip(a,b))


@lru_cache(None)
def font(size,style):
    path=TIME['ui']['font_path']
    files={'mono':'consola.ttf','number':'arial.ttf','brand':'segoeuib.ttf',
           'bold':'msyhbd.ttc','latin':'segoeui.ttf'}
    if style in files:
        candidate=Path(path).with_name(files[style])
        if candidate.is_file():
            path=str(candidate)
    return pg.font.Font(path,px(max(size,16)))


def measure(s,size,style):
    return round(font(size,style).size(s)[0]/SCALE)


@lru_cache(512)
def glyph(s,size,color,style):
    return font(size,style).render(s,True,color)


def text(canvas,s,x,y,size=18,color=INK,style='normal',align='left'):
    img=glyph(str(s),size,tuple(color),style)
    rect=img.get_rect()
    setattr(rect,{'left':'midleft','right':'midright','center':'center'}[align],point(x,y))
    canvas.blit(img,rect)


@lru_cache(128)
def rounded(w,h,fill,radius,border):
    # Supersample small controls once, never the full display.
    out=pg.Surface((4*w,4*h),pg.SRCALPHA)
    out.fill((*(border or fill),0))
    pg.draw.rect(out,fill,out.get_rect(),border_radius=4*radius)
    if border:
        pg.draw.rect(out,border,out.get_rect(),4,border_radius=4*radius)
    return pg.transform.smoothscale(out,(w,h))


def card(canvas,box,color=PAPER,radius=6,border=EDGE):
    rect=physical(box)
    radius=px(radius)
    if rect.height<=px(90) or rect.width<=px(40):
        canvas.blit(rounded(rect.w,rect.h,color,radius,border),rect)
    else:
        pg.draw.rect(canvas,color,rect,border_radius=radius)
        if border:
            pg.draw.rect(canvas,border,rect,px(1),border_radius=radius)


def dot(canvas,x,y,color,r=4):
    pixel_dot(canvas,px(x),px(y),color,px(r))


def pixel_dot(canvas,x,y,color,r):
    canvas.blit(rounded(r*2,r*2,color,r,None),(round(x)-r,round(y)-r))


def bar(canvas,x,y,w,value,color=ACCENT,h=6):
    x,y,w,h=physical((x,y,w,h))
    pg.draw.rect(canvas,EDGE,(x,y,w,h),border_radius=h//2)
    if value>0:
        pg.draw.rect(canvas,color,(x,y,max(1,int(w*min(value,1))),h),border_radius=h//2)


@lru_cache(None)
def mark():
    surface=pg.Surface((160,144),pg.SRCALPHA)
    for i,level in enumerate((14,26,20,30,13)):
        cx=24+i*28
        pg.draw.polygon(surface,ACCENT,[(cx+level-10,72-level*2),(cx+level+10,72-level*2),
                        (cx-level+10,72+level*2),(cx-level-10,72+level*2)])
    return pg.transform.smoothscale(surface,point(40,36))


def key(c,s,x,y,dark=False):
    w=max(22,measure(s,14,'mono')+13)
    card(c,(x,y-11,w,22),NIGHT if dark else BG,4,(96,97,94) if dark else EDGE)
    text(c,s,x+w//2,y,14,PAPER if dark else DIM,'mono','center')
    return w


def rule(c,x,y,w,color=EDGE):
    stroke(c,color,(x,y),(x+w,y))


@lru_cache(97)
def beat_ring(frame):
    size=176
    surface=pg.Surface((size,size),pg.SRCALPHA)
    surface.fill((*EDGE,0))
    pg.draw.circle(surface,EDGE,(88,88),76,8)
    pts=[(round(88+72*sin(i*pi/48)),round(88-72*cos(i*pi/48))) for i in range(frame+1)]
    if len(pts)>1:
        pg.draw.lines(surface,ACCENT,False,pts,10)
    for p in pts:
        pg.draw.circle(surface,ACCENT,p,5)
    return pg.transform.smoothscale(surface,point(44,44))


@lru_cache(4)
def corners(radius):
    # Keep the video opaque, blending only the four small corner tiles.
    mask=pg.Surface((radius*8,radius*8),pg.SRCALPHA)
    mask.fill(BG)
    pg.draw.circle(mask,(*BG,0),(radius*4,radius*4),radius*4)
    tile=pg.transform.smoothscale(mask,(radius*2,radius*2))
    return [(i,j,tile.subsurface((i*radius,j*radius,radius,radius)))
            for i in range(2) for j in range(2)]


def icon(c,name,x,y,col=INK,size=22):
    size=px(size)
    c.blit(symbol(name,col,size),(px(x)-size//2,px(y)-size//2))


@lru_cache(96)
def symbol(name,col,size):
    s=pg.Surface((96,96),pg.SRCALPHA)
    def xy(p):
        return tuple(int(q*4) for q in p)
    def line(*points):
        pts=[xy(p) for p in points]
        pg.draw.lines(s,col,False,pts,7)
        for p in pts:
            pixel_dot(s,*p,col,3)
    def circle(x,y,r):
        pg.draw.circle(s,col,xy((x,y)),r*4,7)
    if name in ('full','shrink'):
        for a in [-1,1]:
            for b in [-1,1]:
                far=21 if a>0 else 3
                end=21 if b>0 else 3
                mid=far-5*a
                edge=end-5*b
                line((mid,end),(far,end) if name=='full' else (mid,edge),(far,edge))
    elif name=='play':
        pg.draw.polygon(s,col,[xy(p) for p in [(6,3),(21,12),(6,21)]])
    elif name=='stop':
        pg.draw.rect(s,col,(18,18,60,60),border_radius=5)
    elif name=='check':
        line((4,12),(10,18),(20,6))
    elif name=='cal':
        for x,y in [(8,7),(16,17)]:
            line((3,y),(x-3,y))
            circle(x,y,3)
            line((x+3,y),(21,y))
    elif name=='guide':
        line((12,6),(8,4),(2,4),(2,18),(8,18),(12,20),(16,18),(22,18),(22,4),(16,4),(12,6),(12,20))
    elif name=='volume':
        line((3,9),(7,9),(12,5),(12,19),(7,15),(3,15),(3,9))
        for r in (6,10):
            line(*[(11+r*cos(i/12),12+r*sin(i/12)) for i in range(-8,9)])
    elif name=='mute':
        line((3,9),(7,9),(12,5),(12,19),(7,15),(3,15),(3,9))
        line((16,10),(21,15))
        line((16,15),(21,10))
    elif name=='loop':
        line((3,11),(3,8),(5,6),(20,6),(17,3))
        line((20,6),(17,9))
        line((21,13),(21,16),(19,18),(4,18),(7,21))
        line((4,18),(7,15))
    elif name=='close':
        line((5,5),(19,19))
        line((5,19),(19,5))
    elif name=='back':
        line((11,5),(4,12),(11,19))
        line((4,12),(21,12))
    elif name=='keyboard':
        pg.draw.rect(s,col,(5,20,86,56),7,border_radius=9)
        for j in range(2):
            for i in range(5):
                pixel_dot(s,20+i*14,35+j*13,col,4)
        line((9,15.5),(15,15.5))
    elif name=='camera':
        pg.draw.rect(s,col,(6,21,57,55),7,border_radius=9)
        line((15,10),(22,6),(22,18),(15,14))
    elif name=='history':
        line((2,4),(2,10),(8,10))
        line(*[(12+9*cos(i/20),12+9*sin(i/20)) for i in range(-57,53)])
        line((12,7),(12,12),(16,14))
    return pg.transform.smoothscale(s,(size,size))


class CameraPanel:
    def __init__(self):
        self.last=None

    def draw(self,c,view,box,status='',zones=False,mask=0):
        x,y,w,h=box
        if view is None or status:
            card(c,box,NIGHT,9,None)
            cx,cy=x+w//2,y+h//2
            keyboard=status=='键盘模式'
            icon(c,'keyboard' if keyboard else 'camera',cx,cy-34,PAPER,40)
            text(c,status or '正在连接摄像头…',cx,cy+14,20,PAPER,'bold','center')
            if keyboard:
                text(c,'按空格键开始，数字键 1–6 切换声部',cx,cy+56,16,FOG,align='center')
            return
        if self.last!=(view.frame.t,box,zones):
            self.last=view.frame.t,box,zones
            pw,ph=point(w,h)
            img=cv2.resize(view.image,(pw,ph),interpolation=cv2.INTER_LINEAR)
            pixels=cv2.cvtColor(img,cv2.COLOR_BGR2BGRA)
            surf=pg.image.frombuffer(pixels,(pw,ph),'BGRA').convert()
            for hand in view.frame.hands:
                color=ACCENT if hand.handedness=='Right' else (104,204,255)
                path=view.trails.get(hand.handedness,())
                for i,((a,b),(u,v)) in enumerate(zip(path,path[1:])):
                    stroke(surf,blend(NIGHT,color,(i+1)/len(path)),(a*w,b*h),(u*w,v*h),1+int(5*i/len(path)))
                pts=[point(a*w,b*h) for a,b,_ in hand.landmarks]
                for i,j in LINKS:
                    pg.draw.line(surf,PAPER,pts[i],pts[j],px(2))
                    pg.draw.aaline(surf,PAPER,pts[i],pts[j])
                for i,p in enumerate(pts):
                    pixel_dot(surf,*p,NIGHT,px(5))
                    pixel_dot(surf,*p,color if i%4==0 else PAPER,px(3))
            r=px(9)
            for i,j,tile in corners(r):
                surf.blit(tile,(i*(pw-r),j*(ph-r)))
            self.panel=surf
        c.blit(self.panel,point(x,y))
        if zones:
            for v in range(12,h-8,12):
                stroke(c,PAPER,(x+w//2,y+v),(x+w//2,y+v+4))
        if view.selection:
            self.selector(c,view,box,mask)

    def selector(self,c,view,box,mask):
        x,y,w,h=box
        cfg=MAP['selector']
        selected={v[1]:v for v in view.selection}
        width,height=int(w*.21),int(h*.14)
        for i,p in enumerate(PARTS):
            row,col=divmod(i,2)
            cx,cy=int(x+w*cfg['columns'][col]),int(y+h*cfg['rows'][row])
            hot=selected.get(i)
            ink=ACCENT
            active=bool(mask&(1<<i))
            rect=pg.Rect(0,0,width,height)
            rect.center=cx,cy
            card(c,rect,PAPER if hot else NIGHT,6,ACCENT if hot else (80,80,80))
            dot(c,cx-27,cy,ink if active else MUTED,5)
            text(c,MAP['parts'][p]['name'],cx+8,cy-1,18,INK if hot else PAPER,'bold','center')
            if hot:
                bar(c,rect.left+8,rect.bottom-7,width-16,hot[2],ink,4)
        for hand in view.frame.hands:
            if any(item[0]==hand.handedness for item in view.selection):
                u,v=hand.palm_center
                pt=(int(x+u*w),int(y+v*h))
                pg.draw.circle(c,NIGHT,point(*pt),px(11),px(3))
                pg.draw.circle(c,PAPER,point(*pt),px(9),px(2))
                dot(c,*pt,ACCENT,4)
        _,index,progress,locked,label=view.selection[0]
        name=MAP['parts'][PARTS[index]]['name']
        action='关闭' if label=='Thumb_Down' or mask&(1<<index) else '打开'
        msg='松开手势后再选' if locked else f'停留{action}{name}'
        card(c,(x+w//2-96,y+h-48,192,34),NIGHT,5,None)
        text(c,msg,x+w//2,y+h-31,15,PAPER,align='center')


def plot(c,rows,field,box,color):
    x,y,w,h=box
    if len(rows)<2:
        return
    x,y,w,h=physical(box)
    step=max(1,len(rows)//w)
    values=[row[field] for row in rows[::step]]
    lo,hi=min(values),max(values)
    if hi-lo<1e-5:
        lo,hi=lo-1,hi+1
    for j in range(3):
        pg.draw.line(c,EDGE,(x,y+h*j//2),(x+w,y+h*j//2))
    pts=[(x+w*i/(len(values)-1),y+h*(1-(value-lo)/(hi-lo))) for i,value in enumerate(values)]
    pg.draw.lines(c,color,False,pts,px(2))
    pg.draw.aalines(c,color,False,pts)
    pixel_dot(c,*pts[-1],color,px(4))
