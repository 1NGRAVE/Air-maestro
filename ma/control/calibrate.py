"""Personal calibration stores only ranges; no images or biometric templates."""
import json
import re
import numpy as np
from ma.config import APP,ROOT,TIME


class Profile:
    def __init__(self,name):
        safe = re.sub(r'[^\w-]', '_', name)[:48] or 'default'
        self.file = ROOT/APP['paths']['profile']/f'{safe}.json'
        self.ranges = {}
        if self.file.is_file():
            self.ranges = json.loads(self.file.read_text(encoding='utf8'))
        self.begin()

    @property
    def band(self):
        cfg=TIME['dynamics']
        return self.ranges.get('wrist_band',(cfg['loud_y'],cfg['quiet_y']))

    def begin(self):
        self.neutral = []
        self.samples = []
        self.elapsed = 0.
        self.steps = np.cumsum(TIME['runtime']['calibration_s'])
        self.stage = 0
        self.message = ''

    def add(self,dt,motion,wrist_y=None):
        if motion is None:
            self.message = '请将手放入画面'
            return False
        self.message = ''
        if self.stage==0 and wrist_y is not None:
            self.neutral.append(float(wrist_y))
        bpm,dyn = motion
        self.elapsed += dt
        self.samples.append((self.stage,bpm,dyn))
        if self.elapsed>=self.steps[self.stage]:
            if self.stage==1 and not any(s==1 and b for s,b,_ in self.samples):
                self.elapsed = self.steps[0]
                self.message = '未检测到稳定节拍，请再试一次'
                return False
            self.stage += 1
        if self.stage<len(self.steps):
            return False
        bpms = [b for s,b,d in self.samples if s and b]
        dyns = [d for s,b,d in self.samples]
        middle = float(np.median(bpms))
        lo,hi = np.percentile(dyns,[5,95])
        self.ranges = dict(version=2,bpm_range=[max(TIME['tempo']['min'],middle*.65),
                                      min(TIME['tempo']['max'],middle*1.55)],
                           dyn_range=[max(TIME['dynamics']['floor'],min(lo,.64)),min(1.,max(hi,.84))])
        if self.neutral:
            cfg = TIME['dynamics']
            span = cfg['calibrated_span']
            lo,hi = cfg['calibration_margin']
            top = float(np.clip(np.median(self.neutral)-span/2,lo,hi-span))
            self.ranges['wrist_band'] = [top,top+span]
            self.ranges['dyn_range'] = [cfg['floor'],1.]
        self.file.parent.mkdir(parents=True,exist_ok=True)
        self.file.write_text(json.dumps(self.ranges,indent=2),encoding='utf8')
        return True

    def apply(self,bpm,dyn):
        # A slow calibration sets no upper bound on deliberate fast beats.
        # Old profiles use a different loudness scale; keep them on disk.
        floor = TIME['dynamics']['floor']
        if self.ranges.get('version') == 2:
            dyn = float(np.interp(dyn,self.ranges['dyn_range'],[floor,1.]))
        return bpm,max(floor,min(dyn,1.))
