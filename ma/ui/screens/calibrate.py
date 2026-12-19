"""Keep the preview stationary while sampling the wrist range."""
from ..draw import *


def draw(ui):
    c,p=ui.canvas,ui.profile
    ui.preview(PREVIEW)
    x=786
    text(c,'个人校准',x,127,30,INK,'bold')
    text(c,'让手腕自然停在身前，肩膀放松。',x,180,17,DIM)
    labels=(('放松手腕','保持手掌打开，暂时不动'),
            ('匀速挥拍','左右或上下小幅度往返'),
            ('调节音量','慢慢抬高手腕，再放低'))
    for i,(name,desc) in enumerate(labels):
        y=223+i*110
        active=i==p.stage
        done=i<p.stage
        rule(c,x,y,458)
        if done:
            icon(c,'check',x+15,y+43,INK)
        else:
            text(c,f'{i+1:02}',x,y+43,20,RED if active else MUTED,'mono')
        text(c,name,x+58,y+40,20,INK if active else DIM,'bold')
        text(c,desc,x+58,y+75,16,DIM)
        duration=TIME['runtime']['calibration_s'][i]
        remaining=max(0,min(duration,p.steps[i]-p.elapsed))
        if active:
            bar(c,x,y,458,1-remaining/duration,ACCENT,3)
        text(c,'已完成' if done else f'{remaining:.1f} s',1244,y+43,17,RED if active else DIM,
             'normal' if done else 'mono','right')
    rule(c,x,553,458)
    msg=p.message or ('等待摄像头连接' if ui.status else '完成三步后自动保存')
    text(c,msg,x,598,16,RED if p.message or ui.status else DIM)
    ui.footer([('Esc','取消校准')])

