from ma.config import APP, ROOT
from ma.contracts import MusicScore, Note
import json


def load_score():
    raw = json.loads((ROOT/APP['score']['json']).read_text(encoding='utf8'))
    return MusicScore(raw['name'],raw['bpm_ref'],raw['beats_per_bar'],raw['bars'],
                      sorted((Note(**n) for n in raw['notes']),key=lambda n:n.beat),
                      APP['score'].get('loop',raw['loop']))
