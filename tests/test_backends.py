import numpy as np
import pytest
from ma.audio.backends import BACKENDS,select
from ma.audio.backends.base import SR
from ma.engine import Engine
from ma.config import TIME


@pytest.mark.parametrize('backend',list(BACKENDS))
def test_audio(backend):
    e = Engine(backend)
    try:
        e.send('downbeat')
        for _ in range(80):
            e.tick()
            block = e.audio.render(SR//200)
            assert block.shape==(SR//200,2) and np.isfinite(block).all()
        assert e.audio.peak > .001
        assert abs(e.audio.clock()-.4)<1e-6
        e.scheduler.panic()
        assert not e.scheduler.active_notes
        assert np.max(np.abs(e.audio.render(2048))) < .001
    finally:
        e.close()


def test_fallback(monkeypatch):
    monkeypatch.setitem(TIME['audio'],'sf2_path','missing.sf2')
    b=select()
    assert b.name=='prebaked'
    b.close()
