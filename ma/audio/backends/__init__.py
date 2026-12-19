import logging
from ma.config import APP
from .fluidsynth_backend import FluidSynthBackend
from .prebaked import PrebakedBackend
from .sine import SineBackend

BACKENDS = {cls.name:cls for cls in (FluidSynthBackend,PrebakedBackend,SineBackend)}


def select(force=None):
    for name in ([force] if force else APP['audio']['backend_priority']):
        try:
            return BACKENDS[name]()
        except Exception:
            logging.exception('Cannot load backend %s', name)
    raise RuntimeError('没有可用的音频后端，请检查音频设备和资源')
