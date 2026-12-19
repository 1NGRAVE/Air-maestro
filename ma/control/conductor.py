from ma.config import MAP, TIME, PARTS
from ma.contracts import ControlState


class Conductor:
    """Single writer on the music thread. Events from UI and vision use a queue."""
    def __init__(self,bpm):
        mask = sum(1<<PARTS.index(p) for p in MAP['initial_sections'])
        self.state = ControlState(False,bpm,bpm,TIME['runtime']['initial_dynamics'],
                                  mask,'none',0.,0.,0.,0)
        self.fade = None

    def event(self,intent,part=0,conf=1.):
        s = self.state
        s.gesture, s.gesture_conf,s.gesture_age = intent,conf,0.
        spec = MAP['gestures'][intent]
        action = spec['action']
        if action=='start' and not s.running:
            s.running,s.beat_index,s.beat_phase = True,0,0.
            s.dynamics = max(TIME['dynamics']['floor'],s.dynamics or TIME['runtime']['initial_dynamics'])
            if not s.section_mask or spec['enter_sections']=='all':
                s.section_mask = (1<<len(PARTS))-1
        elif action=='stop' and s.running and self.fade is None:
            self.fade = (s.dynamics,0.)
        elif action=='section_on':
            if spec.get('toggle'):
                s.section_mask ^= 1<<part
            else:
                s.section_mask |= 1<<part
        elif action=='section_off':
            s.section_mask &= ~(1<<part)
        elif action=='sections_all':
            s.section_mask = (1<<len(PARTS))-1

    def motion(self,bpm,dyn):
        s = self.state
        if bpm is not None:
            s.bpm_target += TIME['smooth']['bpm_ema']*(bpm-s.bpm_target)
        if self.fade is None:
            dyn = max(TIME['dynamics']['floor'],min(1.,dyn))
            s.dynamics += TIME['smooth']['dyn_ema']*(dyn-s.dynamics)

    def advance(self,dt):
        s = self.state
        s.gesture_age += dt
        if self.fade is not None:
            initial,elapsed = self.fade
            elapsed += dt*s.bpm/60
            s.dynamics = initial*max(0.,1-elapsed/MAP['gestures']['cutoff']['ramp_beats'])
            if s.dynamics<=0:
                self.fade, s.running = None,False
            else:
                self.fade = initial,elapsed
