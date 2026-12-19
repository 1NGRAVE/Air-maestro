"""Per-backend smoke check. Do not fall back while checking a named backend."""
from time import sleep
from ma.config import TIME
from ma.engine import Engine
from . import BACKENDS


def main():
    failed=[]
    for name in BACKENDS:
        try:
            e=Engine(name)
            try:
                e.send('downbeat')
                e.send('tutti')
                e.start(silent=True)
                sleep(TIME['runtime']['probe_s']+e.audio.stream.latency)
                if e.audio.error or not e.audio.peak:
                    raise RuntimeError(e.audio.error or 'silent signal')
                print(name, 'OK', round(e.audio.peak,4), 'underruns',e.audio.underruns)
            finally:
                e.close()
        except Exception as exc:
            print(name,'FAIL',exc)
            failed.append(name)
    return int(bool(failed))


if __name__=='__main__':
    raise SystemExit(main())
