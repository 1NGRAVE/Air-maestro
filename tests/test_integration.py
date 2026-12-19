from dataclasses import replace
import numpy as np
from ma.engine import Engine
from ma.audio.backends import select
from ma.config import APP,TIME
from ma.audio.scheduler import Scheduler
from ma.contracts import MusicScore,Note
from ma.audio.backends.sine import SineBackend


def test_no_early_onset():
    score=MusicScore('test',60,4,1,[Note('strings',60,.5,.25,70)],True)
    backend=SineBackend()
    scheduler=Scheduler(score,backend)
    from ma.control.conductor import Conductor
    control=Conductor(60)
    control.event('downbeat')
    scheduler.tick(control.state)
    backend.render(22000)
    scheduler.tick(control.state)
    assert not scheduler.active_notes
    backend.render(2000)
    scheduler.tick(control.state)
    assert scheduler.active_notes=={('strings',60)}
    backend.render(12000)
    scheduler.tick(control.state)
    assert not scheduler.active_notes


def test_fallback_last(monkeypatch):
    monkeypatch.setitem(TIME['audio'],'sf2_path','absent')
    monkeypatch.setitem(APP['audio'],'prebaked_dir','absent')
    b=select()
    assert b.name=='sine'
    b.close()


def test_prebaked_switches_at_bar():
    engine=Engine('prebaked')
    try:
        engine.send('downbeat')
        engine.tick()
        engine.send('motion',120,.8,None)
        for _ in range(450):
            engine.audio.render(240)
            engine.tick()
        assert engine.audio.current[0]==80
        for _ in range(200):
            engine.audio.render(240)
            engine.tick()
        assert engine.audio.current[0] == engine.audio.nearest(engine.snapshot.bpm_target)
        assert engine.audio.current[0]>80
    finally:
        engine.close()


def test_two_beat_fade_and_restart():
    e=Engine('sine')
    try:
        e.send('downbeat')
        e.send('tutti')
        e.tick()
        assert e.snapshot.section_mask==63
        e.send('cutoff')
        e.tick()
        last=e.snapshot.dynamics
        for _ in range(302):
            e.audio.render(240)
            e.tick()
            assert e.snapshot.dynamics<=last
            last=e.snapshot.dynamics
        assert not e.snapshot.running and not e.scheduler.active_notes
        e.send('downbeat')
        e.tick()
        assert e.snapshot.running and e.snapshot.beat_index==0
    finally:
        e.close()
