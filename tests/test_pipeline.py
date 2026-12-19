"""Deterministic motion tests. No synthetic sample is used to train a model."""
import numpy as np
from ma.control.calibrate import Profile
from ma.contracts import Hand,HandFrame
from ma.vision.pipeline import Interpreter,LOST
from ma.config import TIME, APP
from ma.vision.intent import IntentFilter


def frame(t,x=.4,y=.5,side='Right'):
    p=np.zeros((21,3))
    p[:,:2]=(x,y)
    p[9,1]-=.1
    h=Hand(side,1.,p,(640*x,480*y),(x,y))
    return HandFrame(t,640,480,[h])


def test_downstroke_and_sustained_motion():
    events=[]
    logic=Interpreter(lambda *cmd: events.append(cmd),Profile('test'))
    for i,y in enumerate([.25,.23,.24,.36,.49,.63,.65,.65]):
        logic.process(frame(i/30,y=y),{'Right':('Open_Palm',1.)})
    assert len([e for e in events if e[0]=='downbeat'])==1
    logic.running=True
    events.clear()
    for i in range(120):
        y=.45+.22*np.sin(i*2*np.pi/30)
        logic.process(frame(1+i/30,y=y),{'Right':('None',0.)})
    bpms=[e[1] for e in events if e[0]=='motion' and e[1] is not None]
    assert bpms and abs(np.median(bpms)-60)<2
    assert not any(e[0]=='downbeat' for e in events)


def test_dropout():
    logic=Interpreter(lambda *a:None,Profile('test'))
    logic.process(frame(0),{'Right':('Open_Palm',.8)})
    for i in range(1,LOST+1):
        overlay,*_=logic.process(HandFrame(i/30,640,480,[]),{})
        assert len(overlay.hands)==int(i<LOST)


def test_duet():
    events=[]
    logic=Interpreter(lambda *cmd: events.append(cmd),Profile('test'))
    logic.duet=True
    preds={'Right':('Pointing_Up',1.),'Left':('Thumb_Down',1.)}
    for i in range(30):
        hands=frame(i/30,.6).hands+frame(i/30,.3,side='Left').hands
        logic.process(HandFrame(i/30,640,480,hands),preds)
    assert [e[:2] for e in events if e[0]!='motion']==[('cue',3),('section_off',2)]


def test_jitter_and_rearm():
    filt=IntentFilter()
    labels=['Victory','Thumb_Up']*10+['Thumb_Up']*30+['None']*5+['Thumb_Up']*30
    events=[filt.update(label,i/30) for i,label in enumerate(labels)]
    assert list(filter(None,events))==['downbeat','downbeat']


def test_profile(tmp_path,monkeypatch):
    monkeypatch.setitem(APP['paths'],'profile',str(tmp_path))
    p=Profile('test')
    assert not p.add(1,None) and p.elapsed==0
    for i in range(sum(TIME['runtime']['calibration_s'])):
        done=p.add(1,(85,.3 if i<4 else .9))
    assert done and p.file.exists()
    assert Profile('test').ranges==p.ranges
