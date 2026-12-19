"""Render sample-aligned stems from the same note table as live playback."""
import sys
from pathlib import Path
import wave
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.audio.backends.fluidsynth_backend import FluidSynthBackend
from ma.audio.backends.prebaked import rates, file_for, SR
from ma.audio.score import load_score
from ma.config import PARTS


def bake():
    score = load_score()
    backend = FluidSynthBackend()
    try:
        for bpm in rates():
            unit = 60*SR/bpm
            total = round(score.bars*score.beats_per_bar*unit)
            for p in PARTS:
                dest = file_for(bpm,p)
                dest.parent.mkdir(parents=True,exist_ok=True)
                events = []
                for note in score.notes:
                    if note.part == p:
                        events += [(round(note.beat*unit),note.vel,note.pitch),
                                   (round((note.beat+note.dur)*unit),0,note.pitch)]
                backend.all_notes_off()
                backend.synth.system_reset()
                backend.muted = False
                for part,channel in backend.channels.items():
                    from ma.config import MAP
                    backend.synth.program_select(channel,backend.sfid,0,MAP['parts'][part]['program'])
                backend.cc.clear()
                backend.gains[p] = 1.
                with wave.open(str(dest),'wb') as f:
                    f.setparams((1,2,SR,total,'NONE',''))
                    cursor = 0
                    for pos,vel,pitch in sorted(events+[(total,0,-1)]):
                        if pos>cursor:
                            buf = backend.samples(pos-cursor).mean(axis=1)
                            f.writeframesraw((buf*32767).astype('<i2').tobytes())
                        cursor = pos
                        if pitch<0:
                            break
                        if vel:
                            backend.note_on(p,pitch,vel)
                        else:
                            backend.note_off(p,pitch)
            print('rendered',bpm,flush=True)
    finally:
        backend.close()


if __name__=='__main__':
    bake()
