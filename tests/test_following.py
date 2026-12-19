import numpy as np
import pytest
from ma.control.follow import Follow
from ma.vision.selection import Pick, cell
from ma.config import MAP


@pytest.mark.parametrize('bpm',[50,60,80,100,120,130])
@pytest.mark.parametrize('axis',[0,1])
def test_one_cycle_one_beat(bpm,axis):
    follower=Follow()
    hits=[]
    for t in np.arange(0,7,1/30):
        p=[.47,.61]
        p[axis]+=.052*np.sin(2*np.pi*t*bpm/60)
        rate,_,stamp=follower.update(t,*p)
        if stamp is not None and rate:
            hits.append(rate)
    assert len(hits)>=int(bpm*7/60)-2
    assert abs(np.median(hits)-bpm)<4


def test_still_and_jump():
    f=Follow()
    rng=np.random.default_rng(42)
    for i in range(180):
        assert not f.update(i/30,.5,.61+rng.normal(0,.006)+(.24 if i==91 else 0))[0]


def test_change_and_pause():
    f=Follow()
    rates=[]
    for t in np.arange(0,10,1/30):
        freq=1 if t<3 else 2 if t<6 else 0
        bpm,dyn,ts=f.update(t,.5,.58+.07*np.sin(2*np.pi*freq*t))
        if bpm:
            rates.append((t,bpm))
    assert any(t<3 and abs(b-60)<5 for t,b in rates)
    assert any(3<t<4.5 and abs(b-120)<6 for t,b in rates)
    assert rates[-1][0]<6.5


def test_center_selection_and_release():
    coords=[(x,y) for y in MAP['selector']['rows'] for x in MAP['selector']['columns']]
    assert [cell(x,y) for x,y in coords]==list(range(6))
    p=Pick()
    def feed(i,k):
        return p.update('Pointing_Up',i/30,*coords[k])
    calls=[feed(i,0 if i<21 else 5) for i in range(45)]
    assert [v for v in calls if v]==[('cue',0)]
    for i in range(45,52):
        p.update('Open_Palm',i/30,.5,.5)
    calls=[feed(i,5) for i in range(52,80)]
    assert [v for v in calls if v]==[('cue',5)]


def test_selection_hysteresis():
    assert cell(.51,.5,2)==2
    assert cell(.49,.5,3)==3
    p=Pick()
    calls=[p.update('Thumb_Down',i/30,.6,.52) for i in range(40)]
    assert [v for v in calls if v]==[('section_off',3)]
def test_relaxed_height_moves_band(tmp_path,monkeypatch):
    from ma.control.calibrate import Profile
    from ma.config import APP,TIME
    monkeypatch.setitem(APP['paths'],'profile',str(tmp_path))
    p=Profile('comfortable')
    for i in range(sum(TIME['runtime']['calibration_s'])):
        done=p.add(1,(80,.7),.72)
    assert done
    loud,quiet=Profile('comfortable').band
    assert .50<loud<.72<quiet<=.83
    assert .2<quiet-loud<.31
    assert p.apply(127,0)[0]==127


def test_no_meter_pumping_and_held_volume():
    f=Follow()
    gains=[]
    for i in range(180):
        _,gain,_=f.update(i/30,.52,.6+.1*np.sin(2*np.pi*i/30))
        if i>100:
            gains.append(gain)
    assert np.ptp(gains)<.04


def test_small_announced_changes():
    f=Follow()
    rates=[]
    for i in range(600):
        t=i/30
        bpm=65 if t<5 else 110 if t<11 else 75
        b,d,stamp=f.update(t,.5,.6+.065*np.sin(2*np.pi*t*bpm/60))
        if b:
            rates.append((t,b))
    for lower,upper,target in [(3,5,65),(7,11,110),(14,20,75)]:
        region=[b for t,b in rates if lower<t<upper]
        assert len(region)>1 and abs(np.mean(region)-target)<3
