"""Report actual estimates on every supplied fixture."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ma.config import ROOT
from ma.control.tempo import estimate


def main():
    stats={}
    for f in sorted((ROOT/'data/synthetic').glob('*.npz')):
        with np.load(f) as data:
            pred=[estimate(y,data['t']) for y in data['y']]
            if 'cases' in data:
                stats['edges']=dict(zip(data['cases'].tolist(),pred))
            else:
                bpm=int(data['bpm_true'])
                err=np.abs(np.array(pred)-bpm)
                stats[bpm]=dict(n=len(pred),mean_abs_error=round(float(err.mean()),3),
                                max_abs_error=round(float(err.max()),3))
    out=json.dumps(stats,indent=2)
    print(out)
    (ROOT/'outputs/tempo.json').write_text(out)


if __name__=='__main__':
    main()
