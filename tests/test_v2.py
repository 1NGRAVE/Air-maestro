from ma.config import PARTS, TIME, MAP
from ma.control.tempo import dynamics
from ma.control.calibrate import Profile
from ma.engine import Engine
from ma.audio.score import load_score
from ma.tools.replay import read
import json
import pytest
import numpy as np


def test_compact_range_and_old_calibration():
    low, high = dynamics(.78,0), dynamics(.45,0)
    assert .48 <= low < .65 and high > .95
    assert dynamics(.1,0)==high and dynamics(.95,0)==low
    p = Profile('test')
    p.ranges = {'bpm_range':[50,98.57],'dyn_range':[.12,.75]}
    assert p.apply(120,low)==(120,low)
    assert high > dynamics(.60,0) > low


def test_six_parts():
    s=load_score()
    assert len(PARTS)==6
    for p in PARTS:
        assert {int(n.beat//4) for n in s.notes if n.part==p}==set(range(s.bars))
    piano={n.beat for n in s.notes if n.part=='piano'}
    assert all(i in piano for i in range(32))


@pytest.mark.parametrize('backend',['fluidsynth','prebaked','sine'])
def test_output_floor_and_cutoff(backend):
    e=Engine(backend)
    try:
        e.send('downbeat')
        e.send('tutti')
        for i in range(400):
            if i%6==0:
                e.send('motion',None,0,None)
            e.tick()
            e.audio.render(240)
        assert e.snapshot.section_mask==63
        assert e.audio.master>=.24
        e.send('cutoff')
        for _ in range(340):
            e.tick()
            e.audio.render(240)
        assert not e.snapshot.running and e.audio.master==0
    finally:
        e.close()


def test_six_bit_replay(tmp_path):
    from dataclasses import asdict
    from ma.control.conductor import Conductor
    p=tmp_path/'test.jsonl'
    record=asdict(Conductor(80).state)
    for mask in [15,63]:
        p.write_text(json.dumps(dict(record,t=0,section_mask=mask)))
        assert read(p)[0][1]['section_mask']==mask
