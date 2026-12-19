"""One stationary workspace before, during and after a performance."""
from ..draw import *
from . import conduct


def monitor(ui):
    c,v=ui.canvas,ui.view
    x,y,w,h=PREVIEW
    if ui.replaying:
        card(c,PREVIEW,NIGHT,9,None)
        rows=ui.record.rows
        elapsed=rows[-1]['t'] if rows else 0.
        demo=getattr(ui.args,'replay',None)
        example=demo and demo.name=='demo.jsonl'
        icon(c,'history',x+50,y+48,PAPER,24)
        text(c,'演奏示例' if example else '演奏回放',x+76,y+48,21,PAPER,'bold')
        text(c,f'{int(elapsed)//60:02d}:{int(elapsed)%60:02d}',x+w-36,y+49,22,FOG,'mono','right')
        rule(c,x+36,y+90,w-72,DIM)
        for i,(key,label,val,lo,hi) in enumerate([
            ('bpm','速度',f'{ui.state.bpm:.0f} BPM',TIME['tempo']['min'],TIME['tempo']['max']),
            ('dynamics','力度',f'{ui.state.dynamics:.0%}',0.,1.)]):
            y0=y+130+i*176
            text(c,label,x+36,y0,16,FOG)
            text(c,val,x+w-36,y0,19,PAPER,'mono','right')
            for dy in (34,84,134):
                rule(c,x+36,y0+dy,w-72,(58,60,59))
            # History is drawn at a fixed time scale; markers move with the recording.
            span=TIME['ui']['history_s']
            sample=rows[-round(span*TIME['runtime']['record_hz']):]
            pts=[point(x+36+(w-72)*(1-(elapsed-r['t'])/span),
                       y0+134-100*max(0,min(1,(r[key]-lo)/(hi-lo)))) for r in sample]
            color=ACCENT if not i else PAPER
            if len(pts)>1:
                pg.draw.lines(c,color,False,pts,px(2))
                pg.draw.aalines(c,color,False,pts)
                pixel_dot(c,*pts[-1],color,px(4))
        text(c,'模拟挥拍数据，未使用摄像头' if example else '此记录不含摄像头画面',x+36,y+h-37,15,FOG)
        return
    ui.preview(PREVIEW)
    if ui.status or not v:
        return
    sample=ui.source.startswith('SAMPLE')
    label='离线样例' if sample else '视频输入' if ui.source.startswith('VIDEO') else '摄像头'
    if '规则' in ui.source:
        label+='  ·  规则'
    if v.low_light or not v.frame.hands:
        label='光线不足' if v.low_light else '未检测到手'
    size=measure(label,15,'normal')+47
    card(c,(x+16,y+16,size,32),NIGHT,5,None)
    dot(c,x+33,y+32,LIVE if v.frame.hands and not v.low_light else ACCENT)
    text(c,label,x+46,y+32,15,PAPER)
    if v.selection or not v.frame.hands:
        return
    if ui.page=='conduct':
        top,bottom=ui.profile.band
        y1,y2=y+int(h*top),y+int(h*bottom)
        card(c,(x+17,y1-11,18,y2-y1+22),NIGHT,9,None)
        stroke(c,MUTED,(x+26,y1),(x+26,y2),3)
        wrist=v.wrist_y if v.wrist_y is not None else v.frame.hands[0].landmarks[0][1]
        dot(c,x+26,max(y1,min(y+int(wrist*h),y2)),ACCENT,6)
    name=MAP['gestures'][MAP['intent_map'].get(v.label,'none')].get('ui_hint','自由挥拍')
    width=measure(name,16,'normal')+(86 if v.confidence else 30)
    card(c,(x+16,y+h-55,width,39),NIGHT,5,None)
    text(c,name,x+31,y+h-36,16,PAPER)
    if v.confidence:
        text(c,f'{v.confidence:.0%}',x+width+2,y+h-35,16,FOG,'mono','right')


def draw(ui):
    c=ui.canvas
    playing=ui.page=='conduct'
    monitor(ui)
    conduct.draw(ui)
    rule(c,36,648,1208)
    ui.button('space','结束回放' if ui.replaying else '结束演奏' if playing else '开始演奏',
              (36,659,204,46),True,'Space','stop' if playing else 'play')
    rate=ui.clock.get_fps()
    if not ui.status and not ui.replaying:
        text(c,'握拳后渐弱停止' if playing else '竖起拇指也可开始',261,682,15,DIM)
    if not playing and ui.record.rows:
        hover=ui.target((448,659,158,46),'tab')
        icon(c,'history',470,682,RED if hover else INK,19)
        text(c,'演奏回顾',489,682,15,RED if hover else INK)
        key(c,'Tab',564,682)
    if rate:
        text(c,f'{rate:.0f} FPS',740,682,15,DIM,'mono','right')

