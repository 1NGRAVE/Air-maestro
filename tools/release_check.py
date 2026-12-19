"""Headless projection and replay smoke test, without a camera or audio device."""
from pathlib import Path
import sys
import os
from argparse import Namespace

os.environ['SDL_VIDEODRIVER']='dummy'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.config import TIME, ROOT, APP
from ma.ui.app import App,pg
from ma.tools.replay import read
from ma.audio.backends.base import SR


def main():
    demo=ROOT/'assets/demo/demo.jsonl'
    rows=read(demo)
    ui=App(Namespace(duet=False,backend=None,profile='demo',debug=False,fullscreen=True,
                     video=None,replay=demo,no_camera=True,lock_hand='auto'))
    try:
        assert ui.full and ui.canvas.get_size()==(1920,1080)
        ui.draw()
        ui.action('f')
        ui.events()
        ui.draw()
        assert not ui.full
        ui.action('f')
        ui.events()
        assert ui.full
        ui.replaying=True
        e=ui.engine
        e.send('replay',rows)
        block=round(SR*TIME['scheduler']['tick_ms']/1000)
        seen=set()
        while e.audio.clock()<=rows[-1][0]+TIME['runtime']['probe_s']:
            e.tick()
            if e.snapshot.running:
                ui.page='conduct'
                ui.state=e.snapshot
                ui.record.capture(e.audio.clock(),ui.state)
                if ui.state.section_mask not in seen:
                    ui.draw()
                    seen.add(ui.state.section_mask)
            e.audio.render(block)
        assert seen=={17,57,63},seen
        assert not e.snapshot.running and not e.scheduler.active_notes and 0<e.audio.peak<1
        print('Release',APP['app']['version'],'OK: fullscreen toggle, demo, six parts, clean stop')
    finally:
        ui.close()


if __name__=='__main__':
    main()

