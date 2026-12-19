import numpy as np
import pytest
from ma.config import ROOT
from ma.control.tempo import estimate

DATA = ROOT / 'data/synthetic'


@pytest.mark.parametrize('bpm',[60,80,100])
def test_waves(bpm):
    data = np.load(DATA/f'beats_{bpm}bpm.npz')
    err = [abs(estimate(y,data['t'])-bpm) for y in data['y']]
    assert max(err)<=8 and np.mean(err)<=5


def test_sine():
    t = np.arange(60)/30
    assert abs(estimate(np.sin(2*np.pi*t),t)-60)<2
    assert estimate(np.zeros_like(t), t) is None


def test_edges():
    data = np.load(DATA/'beat_edge_cases.npz')
    static, spike, missing, drift = [estimate(y,data['t']) for y in data['y']]
    assert static is None
    assert abs(spike-80)<=5 and abs(missing-80)<=8
    assert 65<=drift<=85
