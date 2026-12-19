"""Render the built-in demo through the real UI and mixer. FFmpeg is export-only."""
from argparse import Namespace
from pathlib import Path
import os
import sys
import subprocess
import tempfile
import wave
import numpy as np

os.environ['SDL_VIDEODRIVER']='dummy'
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.config import ROOT,TIME
from ma.ui.app import App,pg
from ma.ui.draw import CANVAS
from ma.tools.replay import read
from ma.audio.backends.base import SR


def export():
    demo=ROOT/'assets/demo/demo.jsonl'
    frames=read(demo)
    fps=TIME['camera']['fps']
    dest=ROOT/'outputs'
    dest.mkdir(exist_ok=True)
    ui=App(Namespace(duet=False,backend='fluidsynth',profile='demo',debug=False,
                     video=None,replay=demo,no_camera=True,lock_hand='auto'))
    step=round(SR*TIME['scheduler']['tick_ms']/1000)
    try:
        ui.screen=pg.display.set_mode(CANVAS)
        ui.fit()
        ui.replaying=True
        ui.engine.send('replay',frames)
        ui.page='conduct'
        with tempfile.TemporaryDirectory(dir=dest) as folder:
            path=Path(folder)
            audio=path/'demo.wav'
            video=path/'preview.mp4'
            command=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24',
                     '-video_size',f'{CANVAS[0]}x{CANVAS[1]}','-framerate',str(fps),
                     '-i','pipe:0','-an','-c:v','libx264','-preset','veryfast',
                     '-crf','15','-pix_fmt','yuv420p',str(video)]
            e=ui.engine
            with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder, wave.open(str(audio),'wb') as wav:
                wav.setparams((2,2,SR,0,'NONE',''))
                frame=0
                while e.audio.clock()<=frames[-1][0]:
                    e.tick()
                    if e.audio.frames>=round(frame*SR/fps):
                        ui.state=e.snapshot
                        ui.now=e.audio.clock()
                        ui.record.capture(ui.now,ui.state)
                        ui.draw()
                        if frame==fps*round(frames[-1][0]/2):
                            pg.image.save(ui.canvas,str(ROOT/'docs/demo.png'))
                        encoder.stdin.write(pg.image.tobytes(ui.canvas,'RGB'))
                        frame+=1
                    buf=e.audio.render(step)
                    wav.writeframesraw((np.clip(buf,-1,1)*32767).astype('<i2').tobytes())
                encoder.stdin.close()
                if encoder.wait()!=0:
                    raise RuntimeError('Video encoding failed')
            assert 0<e.audio.peak<1
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(video),'-i',str(audio),
                            '-c:v','copy','-c:a','aac','-b:a','224k','-movflags','+faststart',
                            str(dest/'Air-Maestro-1080p.mp4')],check=True)
            print('Exported',frame,'frames',CANVAS,'peak',e.audio.peak)
    finally:
        ui.close()


if __name__=='__main__':
    export()

