import json
import math
from ma.config import PARTS


def read(path):
    frames = []
    with path.open(encoding='utf8') as f:
        for line in f:
            row = json.loads(line)
            t = row.pop('t')
            if not (isinstance(row['running'],bool) and isinstance(row['gesture'],str)
                    and 0<=row['gesture_conf']<=1 and math.isfinite(row['gesture_age'])
                    and math.isfinite(t) and t>=0 and (not frames or t>=frames[-1][0]) and
                    0<row['bpm']<1000 and 0<=row['dynamics']<=1 and
                    isinstance(row['section_mask'],int) and 0<=row['section_mask']<(1<<len(PARTS))):
                raise ValueError('Invalid recording')
            frames.append((t,row))
    if not frames:
        raise ValueError('Empty recording')
    return frames
