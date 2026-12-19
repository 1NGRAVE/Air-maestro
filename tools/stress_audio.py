"""Silent real-time device soak: mute only AFTER synthesis and metering."""
import argparse
import ctypes
import json
from pathlib import Path
import sys
import time
import math
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.config import ROOT,TIME
from ma.engine import Engine


def rss():
    data = (ctypes.c_size_t*12)()
    proc = ctypes.c_void_p(-1)
    if not ctypes.windll.psapi.GetProcessMemoryInfo(proc,ctypes.byref(data),ctypes.sizeof(data)):
        raise ctypes.WinError()
    return data[2]/1024**2


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--seconds',type=float,default=TIME['runtime']['stress_s'])
    ap.add_argument('--backend')
    args=ap.parse_args()
    e=Engine(args.backend)
    e.send('downbeat')
    e.send('tutti')
    try:
        e.start(silent=True)
        baseline=rss()
        start=time.monotonic()
        print('started',time.ctime(),e.audio.name,e.audio.stream.latency,flush=True)
        while e.audio.clock()<args.seconds:
            t=e.audio.clock()
            if e.audio.error or not e.audio.stream.active or time.monotonic()-start>args.seconds*1.1+5:
                raise RuntimeError(e.audio.error or 'output stopped')
            e.send('motion',80+20*math.sin(t/8),.7+.2*math.cos(t/7),None)
            time.sleep(1/TIME['runtime']['record_hz'])
        stats=dict(backend=e.audio.name,audio_s=e.audio.clock(),wall_s=time.monotonic()-start,
                   peak=e.audio.peak,underruns=e.audio.underruns,rss_delta_mb=rss()-baseline,
                   notes=e.scheduler.onsets)
        e.send('reset')
        time.sleep(TIME['runtime']['probe_s'])
        stats['panic_ok']=not e.scheduler.active_notes and not e.snapshot.running
        print(stats,flush=True)
        dest=ROOT/'outputs'/f"stress_{e.audio.name}_{int(args.seconds)}.json"
        dest.write_text(json.dumps(stats,indent=2))
        assert stats['panic_ok'] and stats['underruns']==0 and 0<stats['peak']<1 and stats['rss_delta_mb']<200
    finally:
        e.close()


if __name__=='__main__':
    main()
