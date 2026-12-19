import numpy as np
from ma.config import TIME
from .base import PCM, SR


class SineBackend(PCM):
    name = 'sine'

    def __init__(self):
        super().__init__()
        self.voices = {}
        self.release = round(SR*TIME['runtime']['note_release_s'])

    def note_on(self,part,pitch,vel):
        self.voices[part,pitch] = [0,vel/127,None]

    def note_off(self,part,pitch):
        voice = self.voices.get((part,pitch))
        if voice and voice[2] is None:
            voice[2] = self.release

    def all_notes_off(self):
        self.voices.clear()

    def samples(self,n):
        line = np.zeros(n,dtype=np.float32)
        axis = np.arange(n)
        for (part,pitch),voice in list(self.voices.items()):
            t,v,left = voice
            freq = 440 * 2**((pitch-69)/12)
            wave = np.sin(2*np.pi*freq*(axis+t)/SR)*min(1.,v)*self.gains[part]
            wave *= np.minimum(1,(axis+t)/self.release)
            if left is not None:
                wave *= np.maximum(0,(left-axis)/self.release)
                voice[2] -= n
                if voice[2]<=0:
                    del self.voices[part,pitch]
            voice[0] += n
            line += wave/8
        return np.repeat(line[:,None],2,axis=1)
