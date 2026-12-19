"""Offline UI smoke check. Only the bundled sample can be captured to docs."""
import os
import sys
from pathlib import Path
from argparse import Namespace
from time import perf_counter as monotonic
from dataclasses import replace
os.environ['SDL_VIDEODRIVER']='dummy'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.config import ROOT, TIME
from ma.ui.app import App, pg, cv2
from ma.vision.hands import Detector
from ma.vision.pipeline import View
from ma.tools.replay import read
from ma.audio.backends.base import SR
from tempfile import TemporaryDirectory
import numpy as np


def main():
    app=App(Namespace(duet=False,backend=None,profile='test',debug=False,no_camera=True,video=None,lock_hand='auto'))
    assert app.canvas.get_size()==(1920,1080)
    def key(k):
        pg.event.post(pg.event.Event(pg.KEYDOWN,key=k))
        app.events()

    def advance(seconds):
        n=round(SR*TIME['scheduler']['tick_ms']/1000)
        for _ in range(round(SR*seconds/n)):
            app.engine.tick()
            app.engine.audio.render(n)

    def capture(name):
        app.draw()
        pg.image.save(app.canvas,str(ROOT/'docs'/f'{name}.png'))

    def click(action):
        box=next(r for r,a in app.targets if a==action)
        area=app.viewport
        pos=round(area.x+box.centerx*area.w/1280),round(area.y+box.centery*area.h/720)
        pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=pos))
        app.events()

    def check_controls():
        # Exercise the same hit targets with both vertical and horizontal letterboxing.
        original=app.screen.get_size()
        try:
            for size in ((1920,1080),(1024,768),(1440,650)):
                app.screen=pg.display.set_mode(size,pg.RESIZABLE)
                app.events()
                app.fit()
                app.draw()
                assert app.viewport.colliderect(app.screen.get_rect())
                if size==(1920,1080):
                    assert app.viewport.size==size and app.scaled is None
                    assert pg.image.tobytes(app.screen,'RGB')==pg.image.tobytes(app.canvas,'RGB')
                click('h')
                app.draw()
                assert app.guide and all(a=='h' for _,a in app.targets)
                pg.event.post(pg.event.Event(pg.MOUSEBUTTONDOWN,button=1,pos=app.viewport.center))
                app.events()
                assert app.guide
                click('h')
                assert not app.guide
                app.draw()
                initial=app.state.section_mask
                for i in [1,3,5,4,2,0]:
                    before=app.state.section_mask
                    click(str(i+1))
                    advance(.02)
                    app.update()
                    assert app.state.section_mask==before^(1<<i)
                    app.draw()
                assert app.state.section_mask==initial^63
                key(pg.K_r)
                advance(.02)
                app.update()
                assert app.state.section_mask==initial
        finally:
            app.screen=pg.display.set_mode(original,pg.RESIZABLE)
            app.events()
            app.fit()

    try:
        check_controls()
        model=Detector()
        img=cv2.imread(str(ROOT/'assets/demo/sample_victory.jpg'))
        h,w=img.shape[:2]
        if w/h>4/3:
            dx=(w-int(h*4/3))//2
            img=img[:,dx:w-dx]
        else:
            dy=(h-int(w*3/4))//2
            img=img[dy:h-dy]
        start=monotonic()
        f,g=model.detect(start,img)
        elapsed=(monotonic()-start)*1000
        model.close()
        assert f.hands and next(iter(g.values()))[0]=='Victory',g
        label,conf=next(iter(g.values()))
        print('sample',img.shape,label,conf,flush=True)
        app.view=View(img,f,g,{},None,False,elapsed,0,conf,label,())
        app.status=''
        app.source='SAMPLE   /   离线样例'
        capture('idle')
        key(pg.K_h)
        capture('guide')
        key(pg.K_ESCAPE)
        assert not app.guide and app.page=='idle'
        app.page='cal'
        capture('calibrate')
        key(pg.K_ESCAPE)
        app.draw()
        click('space')
        advance(.1)
        app.update()
        assert app.page=='conduct'
        for i in range(95):
            if i==15:
                key(pg.K_2)
            if i==35:
                app.engine.send('tutti')
            if i==62:
                key(pg.K_3)
            app.engine.send('motion',80+15*np.sin(i/18),.6+.25*np.sin(i/10),None)
            advance(.2)
            app.now+=.2
            app.state=app.engine.snapshot
            app.record.capture(app.now,app.state)
            if i==49:
                assert app.state.section_mask==63
                capture('conduct')
                live=app.view
                app.view=replace(live,selection=(('Right',4,.74,False,'Pointing_Up'),),
                                 pulse=app.now-.08,hand_bpm=92)
                capture('selector')
                app.view=live
                key(pg.K_5)
                key(pg.K_6)
                advance(.05)
                assert app.engine.snapshot.section_mask==15
        key(pg.K_SPACE)
        advance(2)
        app.state=app.engine.snapshot
        assert not app.state.running and app.state.dynamics==0
        app.record.capture(app.now+2,app.state)
        app.page='idle'
        app.draw()
        click('tab')
        assert app.page=='report'
        capture('report')
        from ma.config import APP
        with TemporaryDirectory() as tmp:
            original=APP['paths']['recordings']
            APP['paths']['recordings']=tmp
            try:
                rows=read(app.record.save())
                assert len(rows)==len(app.record.rows)
                app.engine.send('replay',rows)
                advance(.4)
                assert app.engine.snapshot.running
            finally:
                APP['paths']['recordings']=original
        key(pg.K_r)
        advance(.1)
        assert not app.engine.snapshot.running
        print('OK: four screens, keyboard, scaled mouse targets, audio, replay')
    finally:
        app.close()


if __name__=='__main__':
    main()
