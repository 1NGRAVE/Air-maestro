"""Exercise real-time wrist control against an offline clock; render a listening sample."""
from pathlib import Path
from time import perf_counter
import json
import sys
import wave
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ma.audio.backends.base import SR
from ma.config import ROOT, TIME, PARTS
from ma.control.follow import Follow
from ma.engine import Engine
from ma.tools.record import Recorder

BLOCK=round(SR*TIME['scheduler']['tick_ms']/1000)
OUT=ROOT/'outputs'


def fixtures():
    results={}
    for path in sorted((ROOT/'data/synthetic').glob('beats_*.npz')):
        with np.load(path) as d:
            errors=[]
            target=int(d['bpm_true'])
            for trajectory in d['y']:
                f=Follow()
                row=[rate for t,y in zip(d['t'],trajectory)
                     if (rate:=f.update(t,.5,y)[0]) is not None]
                assert row
                errors.extend(abs(target-b) for b in row)
            results[str(target)]=dict(clips=len(d['y']),estimates=len(errors),
                mean_abs_error=round(float(np.mean(errors)),3),max_abs_error=round(max(errors),3))
            assert max(errors)<=8
    return results


def listen():
    # Three full-motion patterns. All timing is from generated samples.
    stages=[(0,60,.66),(7,110,.57),(15,80,.55)]
    engine=Engine('fluidsynth')
    engine.send('downbeat')
    follow=Follow()
    prev=-1
    phase=0
    recording=Recorder()
    hits=[]
    changes=[]
    frame=0
    index=0
    stopped=False
    try:
        with wave.open(str(OUT/'evening-pond.wav'),'wb') as file:
            file.setparams((2,2,SR,0,'NONE',''))
            while engine.audio.clock()<26:
                t=engine.audio.clock()
                if index+1<len(stages) and t>=stages[index+1][0]:
                    index+=1
                    if index==1:
                        engine.send('cue',5)
                        engine.send('cue',3)
                    else:
                        engine.send('tutti')
                if t>=23 and not stopped:
                    engine.send('cutoff')
                    stopped=True
                if not stopped and t>=frame/TIME['camera']['fps']:
                    _,target,height=stages[index]
                    ftime=frame/TIME['camera']['fps']
                    phase+=target/60/TIME['camera']['fps']
                    bpm,dyn,stamp=follow.update(ftime,.5,height+.07*np.sin(2*np.pi*phase))
                    ref=None if stamp is None else perf_counter()-(t-stamp)
                    engine.send('motion',bpm,dyn,ref)
                    frame+=1
                engine.tick()
                recording.capture(t,engine.snapshot)
                if not engine.snapshot.running:
                    break
                if engine.snapshot.beat_index!=prev:
                    hits.append(t)
                    prev=engine.snapshot.beat_index
                pcm=engine.audio.render(BLOCK)
                file.writeframesraw((pcm*32767).astype('<i2').tobytes())
            assert not engine.snapshot.running and engine.snapshot.section_mask==63
        with (OUT/'demo.jsonl').open('w',encoding='utf8') as demo:
            for row in recording.rows:
                demo.write(json.dumps(row)+'\n')
        for (start,target,_),end in zip(stages,[7,15,23]):
            times=[t for t in hits if start+3<=t<end]
            actual=round(float(60/np.mean(np.diff(times))),2)
            changes.append(dict(start_s=start,hand_bpm=target,played_bpm=actual))
            assert abs(actual-target)<8
        return dict(stages=changes,peak=engine.audio.peak)
    finally:
        engine.close()


def rms(height,mask):
    e=Engine('fluidsynth')
    try:
        e.send('downbeat')
        e.control.state.section_mask=mask
        e.control.state.dynamics=Follow().update(0,.5,height)[1]
        total=0.
        while e.audio.clock()<3.:
            e.tick()
            total+=float(np.sum(e.audio.render(BLOCK)**2))
        return (total/(e.audio.frames*2))**.5
    finally:
        e.close()


if __name__=='__main__':
    OUT.mkdir(exist_ok=True)
    loudness={}
    for i,name in enumerate(PARTS):
        low,high=rms(.92,1<<i),rms(.14,1<<i)
        assert high>low>.0001, (name,low,high)
        loudness[name]=dict(min_rms=round(low,6),max_rms=round(high,6),
                            relative_min_db=round(float(20*np.log10(low/high)),2))
    report=dict(trajectories=fixtures(),audio=listen(),parts=loudness)
    payload=json.dumps(report,indent=2)
    (OUT/'measurements.json').write_text(payload,encoding='utf8')
    print(payload)
