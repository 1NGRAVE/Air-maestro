"""Compact, dismissible reference shared by all pages."""
from ..draw import *


@lru_cache(None)
def scrim():
    layer=pg.Surface(CANVAS,pg.SRCALPHA)
    layer.fill((18,19,17,148))
    return layer


def draw(ui):
    c=ui.canvas
    c.blit(scrim(),(0,0))
    ui.targets=[]
    panel=pg.Rect(272,64,736,592)
    card(c,panel,BG,10,None)
    for outside in [(0,0,1280,64),(0,656,1280,64),(0,64,272,592),(1008,64,272,592)]:
        ui.targets.append((pg.Rect(outside),'h'))
    text(c,'手势指南',310,115,26,INK,'bold')
    close=pg.Rect(931,92,46,46)
    if close.collidepoint(ui.mouse(pg.mouse.get_pos())):
        card(c,close,FAINT,6,None)
    ui.targets.append((close,'h'))
    icon(c,'close',954,115,INK,22)
    actions=[
        ('开始与收束','竖起拇指开始。握拳后，音乐在两拍内渐弱停止。','Space'),
        ('节拍','左右或上下往返一次算一拍。连续挥两拍开始跟随。',''),
        ('音量','抬高手腕增强，放低减弱。橙色小三角标出最低音量。',''),
        ('切换声部','竖起食指，移动掌心选中声部。停留片刻，松开再选。','1-6'),
        ('关闭声部','拇指向下，用掌心选中要关闭的声部。',''),
        ('全部加入','单人演奏时，比剪刀手让六个声部一起加入。','')]
    for i,(name,desc,shortcut) in enumerate(actions):
        y=188+58*i
        rule(c,310,y-29,660)
        text(c,name,310,y,16,INK,'bold')
        text(c,desc,429,y,16,INK)
        if shortcut:
            key(c,shortcut,912,y)
    rule(c,310,507,660)
    text(c,'双人演奏时，左边控制 1、3、5，右边控制 2、4、6。',310,540,15,DIM)
    shortcuts=[('M','单双人'),('C','校准'),('Tab','回顾'),('F','全屏'),('R','重置'),('D','调试')]
    x=310
    for shortcut,label in shortcuts:
        x+=key(c,shortcut,x,604)+8
        text(c,label,x,604,14,DIM)
        x+=measure(label,14,'normal')+31

