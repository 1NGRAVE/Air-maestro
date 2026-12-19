"""Exercise the real camera, stage, shortcuts and audio device without writing frames."""
import sys
from pathlib import Path
from argparse import Namespace
import os
from time import perf_counter as monotonic
start=monotonic()
os.environ['SDL_VIDEODRIVER']='dummy'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.ui.app import App, pg, pg
from ma.config import ROOT, TIME
import json
import numpy as np


def main():
    ui=App(Namespace(duet=False,backend=None,profile='default',debug=False,no_camera=False,video=None,lock_hand='auto'))
    try:
        ui.screen=pg.display.set_mode((1920,1080),pg.RESIZABLE)
        ui.fit()
        ui.draw()
        startup=monotonic()-start
        ui.connect(None)
        ui.engine.start(silent=True)
        seen=set()
        stage=[]
        frame_times=[]
        first=None
        steps=[(0,'space'),(1,'6'),(1.2,'2'),(1.5,'3'),(2,'4'),(2.5,'d'),(3.5,'d'),(4,'space')]
        while monotonic()-start<25:
            ui.events()
            ui.update()
            ui.draw()
            ui.clock.tick(ui.target_fps)
            if ui.vision.error:
                raise RuntimeError(ui.vision.error)
            if not ui.view:
                continue
            if first is None:
                first=monotonic()
            elapsed=monotonic()-first
            if steps and elapsed>=steps[0][0]:
                ui.action(steps.pop(0)[1])
            if elapsed>=1:
                stage.append(monotonic())
                if ui.view.frame.t not in seen:
                    seen.add(ui.view.frame.t)
                    frame_times.append(ui.view.elapsed_ms)
            if elapsed>=7:
                break
        if not stage:
            raise RuntimeError('No camera frames within timeout')
        ui.action('tab')
        ui.update()
        duration=stage[-1]-stage[0]
        result=dict(canvas=ui.canvas.get_size(),capture=ui.vision.camera.info,first_screen_s=round(startup,3),first_frame_s=round(first-start,3),
                    render_fps=round((len(stage)-1)/duration,1),
                    camera_fps=round(ui.vision.camera.fps,1),inferred_fps=round((len(seen)-1)/duration,1),
                    camera_to_prediction_p95_ms=round(float(np.percentile(frame_times,95)),2),
                    underruns=ui.engine.audio.underruns,backend=ui.engine.audio.name,
                    peak=ui.engine.audio.peak,report=ui.page=='report',note_count=ui.engine.scheduler.onsets)
        print(result,flush=True)
        (ROOT/'outputs/live_check.json').write_text(json.dumps(result,indent=2))
        assert result['report'] and result['note_count']>0 and result['peak']>0
    finally:
        ui.close()


if __name__=='__main__':
    main()
