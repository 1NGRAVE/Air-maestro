"""Capture -> decision -> note dispatch. Does not claim acoustic loopback.

Default runs a labelled, synthetic Thumb_Up sequence at camera cadence while
timing real MediaPipe inference on the bundled test image (Victory). --live
uses the camera's actual predictions and emits short starts for human testing.
"""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter as timer, sleep
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cv2
import numpy as np
from ma.config import TIME, ROOT
from ma.vision.hands import Detector
from ma.vision.intent import IntentFilter
from ma.engine import Engine


def summary(values):
    return dict(zip(('p50','p95'),np.percentile(values,[50,95]).round(2).tolist()))


def bench(n,live):
    camera = TIME['camera']
    tick = TIME['scheduler']['tick_ms']/1000
    model=Detector()
    engine=Engine()
    cap=None
    rows=[]
    try:
        if live:
            cap=cv2.VideoCapture(camera['index'],cv2.CAP_DSHOW)
            if not cap.isOpened():
                raise RuntimeError('无法打开摄像头')
        else:
            sample=cv2.imread(str(ROOT/'assets/demo/sample_victory.jpg'))
        engine.start(silent=not live)
        for index in range(n):
            engine.send('reset')
            filt=IntentFilter()
            first=None
            released=not live
            due=timer()
            if live:
                print(f'{index+1}/{n} 请先松开拇指，再做竖拇指手势',flush=True)
            deadline=due+sum(TIME['runtime']['calibration_s'])
            while timer()<deadline:
                if live:
                    ok,image=cap.read()
                    if not ok:
                        raise RuntimeError('摄像头读取失败')
                    if camera['mirror']:
                        image=cv2.flip(image,1)
                else:
                    sleep(max(0,due-timer()))
                    image=sample
                    due+=1/camera['fps']
                captured=timer()
                _,preds=model.detect(captured,image)
                actual=next((p[0] for p in preds.values() if p[0]=='Thumb_Up'),'None')
                if not released:
                    released=actual!='Thumb_Up'
                    continue
                category=actual if live else 'Thumb_Up'
                if category!='Thumb_Up':
                    first=None
                elif first is None:
                    first=captured
                if filt.update(category,captured)!='downbeat':
                    continue
                decision=timer()
                engine.send('downbeat',0,1.,captured)
                while engine.latency is None and timer()<deadline:
                    sleep(tick/4)
                if engine.latency is None:
                    raise RuntimeError('No audio callback')
                predict=(decision-captured)*1000
                hold=(captured-first)*1000
                rows.append(dict(hold=hold,final_frame_inference=predict,
                    decision_to_dispatch=max(0,engine.latency-predict),
                    first_frame_to_dispatch=hold+engine.latency,
                    final_frame_to_dispatch=engine.latency))
                if live:
                    sleep(TIME['runtime']['probe_s'])
                break
        if not rows:
            raise RuntimeError('无有效触发')
        result=dict(mode='live' if live else 'synthetic_label_with_sample_inference',
                    requested=n,completed=len(rows),device_latency_ms=engine.audio.stream.latency*1000,
                    timings_ms={k:summary([r[k] for r in rows]) for k in rows[0]},
                    acoustic_loopback=False)
        print(json.dumps(result,indent=2))
        dest=ROOT/'outputs'/('latency_live.json' if live else 'latency_fixture.json')
        dest.write_text(json.dumps(result,indent=2))
    finally:
        engine.close()
        model.close()
        if cap is not None:
            cap.release()


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--n',type=int,default=30)
    ap.add_argument('--live',action='store_true',help='真人测试，启用摄像头和扬声器')
    args=ap.parse_args()
    bench(args.n,args.live)
