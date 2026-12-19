"""Integration checks from per-hand predictions through the real control queue."""
import numpy as np
import pytest
from ma.config import PARTS, TIME, MAP
from ma.contracts import Hand, HandFrame
from ma.control.calibrate import Profile
from ma.engine import Engine
from ma.vision.pipeline import Interpreter


def hand(x,y,side='Right'):
    points=np.tile([x,y,0.],(21,1))
    points[0,1]=y+.09
    points[9,1]=y-.04
    return Hand(side,1.,points,(640*x,480*(y+.09)),(x,y))


@pytest.mark.parametrize('part',range(len(PARTS)))
def test_center_grid_control_with_jitter(part):
    engine=Engine('sine')
    logic=Interpreter(engine.send,Profile('test'))
    logic.running=True
    engine.send('downbeat')
    engine.send('tutti')
    engine.tick()
    rng=np.random.default_rng(part+1)
    cfg=MAP['selector']
    row,col=divmod(part,2)
    x,y=cfg['columns'][col],cfg['rows'][row]
    t=0
    def frames(label,count):
        nonlocal t
        for _ in range(count):
            t+=1/30
            tracked=hand(x+rng.normal(0,.007),y+rng.normal(0,.006))
            logic.process(HandFrame(t,640,480,[tracked]),{'Right':(label,.98)})
            engine.tick()
    try:
        start=engine.snapshot.dynamics
        frames('Pointing_Up',40)
        assert engine.snapshot.section_mask==63^(1<<part)
        assert engine.snapshot.dynamics==start
        frames('None',6)
        frames('Pointing_Up',23)
        assert engine.snapshot.section_mask==63
        frames('Open_Palm',7)
        frames('Thumb_Down',22)
        assert engine.snapshot.section_mask==63^(1<<part)
        assert engine.snapshot.running
    finally:
        engine.close()


def test_second_hand_does_not_stop_or_detune():
    calls=[]
    logic=Interpreter(lambda *a:calls.append(a),Profile('test'))
    logic.running=True
    for i in range(150):
        t=i/30
        right=hand(.53,.5+.08*np.sin(2*np.pi*t*100/60))
        left=hand(.39 if i>10 else .09,.5,'Left')
        preds={'Right':('Open_Palm',1.),'Left':('Pointing_Up',1.)}
        logic.process(HandFrame(t,640,480,[right,left]),preds)
    assert not any(c[0]=='cutoff' for c in calls)
    assert sum(c[0]=='cue' for c in calls)==1
    assert abs(logic.follow.display_rate-100)<4


def test_all_six_parts_usable_without_camera():
    e=Engine('sine')
    try:
        e.send('downbeat')
        e.send('tutti')
        for i in range(6):
            e.send('cue',i)
            e.tick()
            assert not e.snapshot.section_mask & (1<<i)
        assert e.snapshot.section_mask==0
        for i in range(6):
            e.send('cue',i)
            e.tick()
            assert e.snapshot.section_mask & (1<<i)
        assert e.snapshot.section_mask==63
    finally:
        e.close()
