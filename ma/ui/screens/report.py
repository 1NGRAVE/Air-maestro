"""Review the recorded performance on a shared time scale."""
from ..draw import *


def draw(ui):
    c,rows=ui.canvas,ui.record.rows
    avg=sum(x['bpm'] for x in rows)/len(rows)
    live=[row for row in rows if row['running'] and row['gesture']!='cutoff'] or rows
    low,high=min(x['dynamics'] for x in live),max(x['dynamics'] for x in live)
    count=sum(b['gesture_age']<a['gesture_age'] for a,b in zip(rows,rows[1:]))+1
    elapsed=rows[-1]['t']
    text(c,'演奏回顾',36,134,30,INK,'bold')
    ui.button('save','已保存' if ui.record.saved else '保存记录',(941,111,135,46))
    ui.button('restart','再来一次',(1090,111,154,46),True)
    rule(c,36,187,1208)
    metrics=[('演奏时长',f'{elapsed:.1f} s'),('平均速度',f'{avg:.1f} BPM'),
             ('演奏力度',f'{low:.0%} – {high:.0%}'),('指令次数',str(count))]
    for i,(name,value) in enumerate(metrics):
        x=36+312*i
        text(c,name,x,224,16,DIM)
        text(c,value,x,269,32,INK,'number')
    rule(c,36,316,1208)
    for i,(field,name) in enumerate([('bpm','速度'),('dynamics','力度（含收束）')]):
        x,y=36,354+i*150
        text(c,name,x,y,17,INK,'bold')
        values=[r[field] for r in rows]
        span=f'{min(values):.0f} – {max(values):.0f} BPM' if not i else f'{min(values):.0%} – {max(values):.0%}'
        text(c,span,598,y,15,DIM,'mono','right')
        plot(c,rows,field,(x,y+34,558,72),ACCENT if i==0 else INK)
    text(c,'声部时间线',660,354,17,INK,'bold')
    text(c,f'0 — {elapsed:.1f} s',1244,354,15,DIM,'mono','right')
    scale=504/max(.001,elapsed)
    for j,part in enumerate(PARTS):
        y=403+40*j
        text(c,MAP['parts'][part]['name'],660,y,16,INK)
        fill_rect(c,FAINT,(740,y-6,504,12))
        begin=None
        for i,r in enumerate(rows):
            active=r['section_mask']&(1<<j)
            if active and begin is None:
                begin=i
            if begin is not None and (not active or i==len(rows)-1):
                left=740+round(scale*rows[begin]['t'])
                right=740+round(scale*r['t'])
                fill_rect(c,INK,(left,y-6,max(1,right-left),12))
                begin=None
    ui.footer([('Space','重奏'),('S','保存'),('Esc','返回')])

