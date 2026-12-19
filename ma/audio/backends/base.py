"""The DAC sample counter is the only musical clock, also in offline tests."""
import logging
import numpy as np
from ma.config import TIME, PARTS

AUDIO = TIME['audio']
SR = AUDIO['samplerate']
FADE = round(SR*TIME['scheduler']['section_fade_ms']/1000)


class PCM:
    stream = None
    error = None
    underruns = 0
    frames = 0
    peak = 0.
    master = 0.
    target = 0.

    def __init__(self):
        self.gains = dict.fromkeys(PARTS,0.)
        self.targets = self.gains.copy()
        self.remaining = dict.fromkeys(PARTS,0)
        self.master_left = 0

    def clock(self):
        return self.frames/SR

    def set_part_gain(self,part,gain):
        if self.targets[part] != gain:
            self.targets[part], self.remaining[part] = gain, FADE

    def set_master_gain(self,gain):
        if self.target != gain:
            self.target, self.master_left = gain, FADE

    def render(self,n):
        for p,g in self.gains.items():
            left = self.remaining[p]
            if left:
                self.gains[p] += (self.targets[p]-g)*min(n,left)/left
                self.remaining[p] = max(0,left-n)
        buf = self.samples(n)
        if self.master_left:
            end = self.master+(self.target-self.master)*min(n,self.master_left)/self.master_left
            buf *= np.linspace(self.master,end,n,dtype=np.float32)[:,None]
            self.master_left = max(0,self.master_left-n)
            self.master = end
        else:
            buf *= self.master
        buf *= AUDIO['master_gain']
        self.frames += n
        self.peak = max(self.peak,float(np.abs(buf).max()))
        return np.clip(buf,-1,1,out=buf)

    def start(self,tick,silent=False):
        import sounddevice as sd

        def callback(out,n,stamp,status):
            if status.output_underflow:
                self.underruns += 1
            try:
                tick()
                out[:] = self.render(n)
                if silent:
                    out.fill(0)
            except Exception as e:
                self.error = e
                out.fill(0)
                raise sd.CallbackAbort from e

        self.stream = sd.OutputStream(samplerate=SR,channels=AUDIO['channels'],
            blocksize=min(AUDIO['blocksize'],round(SR*TIME['scheduler']['tick_ms']/1000)),
            dtype='float32',latency=AUDIO['latency'],callback=callback)
        self.stream.start()
        logging.info('audio=%s latency=%.3fs sf2=%s', self.name,self.stream.latency,AUDIO['sf2_path'])

    def close(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None
        self.all_notes_off()
