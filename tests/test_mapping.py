from ma.vision.intent import IntentFilter, zone
from ma.control.conductor import Conductor
from ma.config import MAP


def test_zones():
    assert [zone(x) for x in [0,.25,.5,.75,1]]==[0,1,2,3,3]


def test_intent():
    for label, expected in zip(MAP['pretrained_classes'],
        ['none','cutoff','prep','cue','section_off','downbeat','tutti','none']):
        filt = IntentFilter()
        events = [filt.update(label, i/30) for i in range(60)]
        assert list(filter(None,events)) == ([] if expected=='none' else [expected])


def test_stop():
    c = Conductor(80)
    c.event('downbeat')
    c.event('cue',2)
    assert c.state.section_mask == 21
    c.event('cutoff')
    c.advance(1.51)
    assert c.state.dynamics == 0 and not c.state.running


def test_quick_start_requires_three_consecutive_frames():
    gate=IntentFilter()
    labels=['Thumb_Up']*2+['None']+['Thumb_Up']*12
    hits=[i for i,label in enumerate(labels) if gate.update(label,i/30)=='downbeat']
    assert hits==[5]
    gate=IntentFilter()
    assert not any(gate.update('Closed_Fist',i/30) for i in range(8))
