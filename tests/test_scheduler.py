from ma.audio.scheduler import Scheduler
from ma.audio.score import load_score
from ma.control.conductor import Conductor


class Fake:
    t = 0
    def clock(self): return self.t
    def __getattr__(self,n): return lambda *args: None


def test_timing():
    b = Fake()
    seq = Scheduler(load_score(),b)
    c = Conductor(80)
    c.event('downbeat')
    seq.tick(c.state)
    first = seq.active_notes.copy()
    assert first
    c.state.bpm_target = 100
    b.t = .01
    seq.tick(c.state)
    assert first == seq.active_notes
    beats = [0]
    for i in range(3,800):
        b.t=i*.005
        seq.tick(c.state)
        if c.state.beat_index>=len(beats): beats.append(b.t)
    gaps=[round(y-x,3) for x,y in zip(beats,beats[1:])]
    assert len(gaps)>3 and min(gaps)>0 and gaps==sorted(gaps,reverse=True)
    seq.panic()
    assert not seq.active_notes
