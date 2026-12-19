"""Score, tempo and part switches. Notes are taken from the live score."""
from ..draw import *


def tempo(ui):
    c,s,v=ui.canvas,ui.state,ui.view
    score=ui.engine.score
    n=score.beats_per_bar
    playing=ui.page=='conduct'
    beat=s.beat_index%n if playing else 0
    bar_index=s.beat_index//n%score.bars+1 if playing else 1
    text(c,str(round(s.bpm)),781,147,86,INK,'number')
    w=measure(str(round(s.bpm)),86,'number')
    text(c,'BPM',793+w,168,17,DIM,'mono')
    age=ui.now-v.pulse if v and v.pulse is not None else 1e5
    following=0<=age<TIME['tempo']['follow_s'] and not ui.status
    if ui.replaying:
        hint='按记录回放'
    elif ui.status:
        hint='键盘控制'
    elif following:
        hint=(('横向' if not v.axis else '纵向')+f'跟拍  {v.hand_bpm:.0f} BPM') if v.hand_bpm else '再挥一拍'
    else:
        hint='上下或左右往返算一拍'
    col=RED if following else DIM
    if following:
        dot(c,794,209,ACCENT,4+int(4*max(0,1-age/TIME['tempo']['pulse_s'])))
    text(c,hint,809 if following else 787,209,15,col)
    for i in range(n):
        x,y=1223-46*(n-1-i),145
        if i==beat and playing:
            c.blit(beat_ring(round(s.beat_phase*96)),point(x-22,y-22))
            dot(c,x,y,ACCENT,9+round(4*(1-s.beat_phase)**4))
        else:
            dot(c,x,y,INK if playing and i<beat else EDGE,9)
    icon(c,'loop',1079,209,DIM,18)
    text(c,f'{bar_index} / {score.bars} 小节' if playing else f'{score.bars} 小节',1098,209,15,DIM)
    text(c,f'{n}/4',1244,209,17,DIM,'mono','right')


@lru_cache(32)
def strip(notes,total,width,active):
    """Static piano roll cached per part, independent of the tempo."""
    surface=pg.Surface(point(width,30),pg.SRCALPHA)
    width=px(width)
    if not notes:
        return surface
    lo=min(note.pitch for note in notes)
    hi=max(note.pitch for note in notes)
    for note in notes:
        y=px(13-(note.pitch-(hi+lo)/2)*21/max(1,hi-lo))
        x=round(width*note.beat/total)
        end=round(width*(note.beat+note.dur)/total)
        pg.draw.rect(surface,INK if active else (169,171,166),
                     (x,y,max(px(3),end-x-px(2)),px(4)),border_radius=px(1))
    return surface


def sections(ui):
    c,s,score=ui.canvas,ui.state,ui.engine.score
    if getattr(ui,'roll_score',None) is not score:
        ui.roll_score=score
        ui.roll_notes=[tuple(n for n in score.notes if n.part==part) for part in PARTS]
    left,right=786,1244
    start,width=894,272
    top,step=288,56
    hot={item[1]:item for item in ui.view.selection} if ui.view else {}
    total=score.bars*score.beats_per_bar
    rule(c,left,241,right-left)
    text(c,'声部',left,266,15,DIM)
    text(c,f'{s.section_mask.bit_count()}/{len(PARTS)}',right,266,16,DIM,'mono','right')
    for i in range(score.bars):
        text(c,str(i+1),start+round(width*(i+.5)/score.bars),266,14,DIM,'mono','center')
    for i,part in enumerate(PARTS):
        y=top+i*step
        center=y+step//2
        active=bool(s.section_mask&(1<<i))
        hover=not ui.replaying and ui.target((left-8,y,right-left+16,step),str(i+1))
        if hover or i in hot:
            card(c,(left-9,y,right-left+18,step),FAINT,5,None)
        rule(c,left,y,right-left)
        text(c,i+1,left+1,center,15,MUTED,'mono')
        text(c,MAP['parts'][part]['name'],left+28,center,18,INK if active else DIM,
             'bold' if active else 'normal')
        for j in range(score.bars+1):
            x=start+round(width*j/score.bars)
            stroke(c,FAINT if not hover else EDGE,(x,y+5),(x,y+step-5))
        c.blit(strip(ui.roll_notes[i],total,width,active),point(start,center-15))
        card(c,(1201,center-12,43,24),INK if active else (202,204,199),12,None)
        dot(c,1232 if active else 1213,center,PAPER,9)
        if i in hot:
            bar(c,left,y+step-4,right-left,hot[i][2],ACCENT,3)
    if ui.page=='conduct':
        position=(s.beat_index+s.beat_phase)%total
        x=start+round(width*position/total)
        stroke(c,ACCENT,(x,top-3),(x,top+len(PARTS)*step-1),2)
        triangle(c,ACCENT,[(x-5,top-6),(x+6,top-6),(x,top+2)])


def volume(ui):
    c,s=ui.canvas,ui.state
    muted=not s.section_mask
    icon(c,'mute' if muted else 'volume',797,682,RED if muted else INK,22)
    text(c,'静音' if muted else '音量',821,682,16,RED if muted else INK)
    value=s.dynamics if not muted else 0.
    if ui.page=='idle' and not muted and not value:
        value=TIME['runtime']['initial_dynamics']
    x,w=881,296
    for i in range(49):
        filled=i<round(49*value)
        h=18 if i%6==0 else 12
        fill_rect(c,INK if filled else EDGE,(x+i*6,682-h//2,3,h))
    fx=x+round((w-8)*TIME['dynamics']['floor'])
    triangle(c,ACCENT,[(fx-3,668),(fx+5,668),(fx+1,673)])
    text(c,f'{value:.0%}',1244,682,19,INK,'mono','right')


def draw(ui):
    tempo(ui)
    sections(ui)
    volume(ui)


