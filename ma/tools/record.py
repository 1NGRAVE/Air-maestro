import json
from dataclasses import asdict
from datetime import datetime
from ma.config import APP, ROOT, TIME


class Recorder:
    def __init__(self):
        self.rows = []
        self.saved = None

    def capture(self,t,state):
        if not self.rows:
            self.start = t
        at = t-self.start
        if state.running and self.rows and at-self.rows[-1]['t'] < 1/TIME['runtime']['record_hz']:
            return
        self.rows.append(dict(t=round(at,5),**asdict(state)))

    def save(self):
        if not self.rows:
            return
        dest = ROOT/APP['paths']['recordings']
        dest.mkdir(parents=True,exist_ok=True)
        self.saved = dest/datetime.now().strftime('%Y%m%d_%H%M%S_%f.jsonl')
        with self.saved.open('w',encoding='utf8') as f:
            for row in self.rows:
                f.write(json.dumps(row,ensure_ascii=False)+'\n')
        return self.saved
