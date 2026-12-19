"""Replay labelled offline clips through both start detectors, measuring hits and false alarms.

Pass a CSV with columns video,onset_s,method. Paths are relative to the CSV.
Use method=thumb or stroke for positive clips, negative for idle/noise clips.
onset_s is seconds from the first frame, as marked by the reviewer.
"""
import csv
import argparse
import json
import sys
from pathlib import Path
import cv2
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.config import ROOT,TIME
from ma.vision.hands import Detector
from ma.vision.pipeline import Interpreter
from ma.control.calibrate import Profile


def clip(path):
    cap=cv2.VideoCapture(str(path))
    model=Detector()
    events={'thumb':[],'stroke':[]}
    try:
        if not cap.isOpened():
            raise ValueError(path)
        fps=cap.get(cv2.CAP_PROP_FPS) or TIME['camera']['fps']
        logic=Interpreter(lambda *e:None,Profile('default'))
        i=0
        while True:
            ok,img=cap.read()
            if not ok:
                break
            if TIME['camera']['mirror']:
                img=cv2.flip(img,1)
            frame,preds=model.detect(i/fps,img)
            def on_command(name,*args):
                if name=='downbeat':
                    label=preds.get(logic.lead,('None',))[0]
                    events['thumb' if label=='Thumb_Up' else 'stroke'].append(frame.t)
            logic.send=on_command
            logic.process(frame,preds)
            i+=1
        if not i:
            raise ValueError('Empty video')
        return events
    finally:
        cap.release()
        model.close()


def compare(csv_path):
    result={}
    rows=list(csv.DictReader(csv_path.open(encoding='utf-8-sig')))
    for row in rows:
        row['detections']=clip(csv_path.parent/row['video'])
    for method in ['thumb','stroke']:
        positive=[r for r in rows if r['method']==method]
        negative=[r for r in rows if r['method']=='negative']
        if not positive or not negative:
            raise ValueError('Supply thumb, stroke and negative clips')
        delays=[]
        for r in positive:
            onset=float(r['onset_s'])
            after=[v for v in r['detections'][method] if v>=onset]
            if after:
                delays.append((after[0]-onset)*1000)
        result[method]=dict(hits=len(delays),trials=len(positive),
            negative_clips=len(negative),false_positive_rate=sum(bool(r['detections'][method]) for r in negative)/len(negative),
            median_video_delay_ms=float(np.median(delays)) if delays else None)
    print(json.dumps(result,indent=2))
    (ROOT/'outputs/trigger_comparison.json').write_text(json.dumps(result,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv',type=Path)
    compare(parser.parse_args().csv)
