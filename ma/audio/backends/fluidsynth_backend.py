import ctypes.util
import os
import numpy as np
from ma.config import MAP,ROOT,TIME
from .base import PCM, AUDIO, SR


def library():
    directory = ROOT/AUDIO['dll_dir']
    lookup = ctypes.util.find_library

    def locate(name):
        for suffix in ('','-3','-2'):
            file = directory/f'{name}{suffix}.dll'
            if file.exists():
                return str(file)
        return lookup(name)

    with os.add_dll_directory(str(directory)):
        try:
            ctypes.util.find_library = locate
            import fluidsynth
            return fluidsynth
        finally:
            ctypes.util.find_library = lookup


class FluidSynthBackend(PCM):
    name = 'fluidsynth'

    def __init__(self):
        super().__init__()
        path = ROOT/AUDIO['sf2_path']
        if not path.is_file():
            raise FileNotFoundError(path)
        self.channels = {}
        self.cc = {}
        self.synth = library().Synth(samplerate=float(SR), gain=TIME['runtime']['offline_gain'])
        try:
            self.sfid = sfid = self.synth.sfload(str(path))
            if sfid<0:
                raise RuntimeError('Invalid SoundFont')
            for part,info in MAP['parts'].items():
                ch = info['channel']
                self.channels[part] = ch
                if self.synth.program_select(ch,sfid,0,info['program']) == -1:
                    raise ValueError(part)
        except Exception:
            self.synth.delete()
            raise

    def note_on(self,part,pitch,vel):
        self.muted = False
        self.synth.noteon(self.channels[part],pitch,vel)

    def note_off(self,part,pitch):
        self.synth.noteoff(self.channels[part],pitch)

    def all_notes_off(self):
        self.muted = True
        for ch in self.channels.values():
            self.synth.all_notes_off(ch)
            self.synth.all_sounds_off(ch)

    def samples(self,n):
        for part,ch in self.channels.items():
            value = round(127*self.gains[part]**.5)
            if value != self.cc.get(ch):
                self.synth.cc(ch,11,value)
                self.cc[ch] = value
        raw = self.synth.get_samples(n)
        if getattr(self,'muted',False):
            return np.zeros((n,2),dtype=np.float32)
        return np.frombuffer(raw,dtype=np.int16).reshape(-1,2).astype(np.float32)/32768

    def close(self):
        if self.synth is not None:
            super().close()
            self.synth.delete()
            self.synth = None
