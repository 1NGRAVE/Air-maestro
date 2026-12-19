"""Bar-aligned, pitch-preserving playback with short crossfades."""
import wave
import numpy as np
from ma.config import ROOT,APP,TIME,PARTS
from .base import PCM,SR,FADE


def rates():
    return range(TIME['tempo']['min'],TIME['tempo']['max']+1,TIME['runtime']['bake_step_bpm'])


def file_for(rate,part):
    return ROOT/APP['audio']['prebaked_dir']/f'{rate}_{part}.wav'


class PrebakedBackend(PCM):
    name = 'prebaked'

    def __init__(self):
        super().__init__()
        self.bank = {}
        for bpm in rates():
            for p in PARTS:
                path = file_for(bpm,p)
                with wave.open(str(path),'rb') as f:
                    if (f.getnchannels(), f.getframerate(), f.getsampwidth()) != (1,SR,2):
                        raise ValueError(str(path))
                    frames = f.getnframes()
                self.bank[bpm,p] = np.memmap(path,mode='r',dtype='<i2',
                    offset=path.stat().st_size-frames*2,shape=(frames,))
        self.all_notes_off()

    def nearest(self,bpm):
        return min(rates(),key=lambda x:abs(x-bpm))

    def bar(self,bpm,beat):
        if self.current and self.current[0]==bpm and beat:
            return
        self.old, self.left = self.current, FADE
        if beat==0 and self.old:
            self.old = None
        self.current = [bpm,round(beat*60*SR/bpm)]

    def note_on(self,part,pitch,vel):
        # Note timing is baked into each stem. Bar transport owns playback.
        if not self.current:
            self.bar(self.nearest(TIME['tempo']['min']),0)

    def note_off(self,part,pitch):
        pass  # release tails already rendered in the WAV

    def all_notes_off(self):
        self.current = self.old = None
        self.left = 0

    def mix(self,head,n):
        line = np.zeros(n,dtype=np.float32)
        if head:
            rate,start = head
            for p in PARTS:
                track = self.bank[rate,p]
                chunk = track[start:start+n]
                line[:len(chunk)] += chunk*(self.gains[p]/32768)
            head[1] += n
        return line

    def samples(self,n):
        line = self.mix(self.current,n)
        if self.old:
            alpha = np.clip((self.left-np.arange(n))/FADE,0,1)
            line += (self.mix(self.old,n)-line)*alpha
            self.left -= n
            if self.left<=0:
                self.old = None
        return np.repeat(line[:,None],2,axis=1)
