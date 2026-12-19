"""Low-amplitude real-time beat follower. A reversal, not every frame, is a pulse."""
from collections import deque
from statistics import median
from ma.config import TIME
from .tempo import dynamics

C = TIME['tempo']
D = TIME['dynamics']


class Axis:
    def __init__(self):
        self.samples = deque(maxlen=3)
        self.filtered = deque()
        self.low = self.high = None
        self.rising = False
        self.peak_at = None
        self.previous = None
        self.amplitude = 0.
        self.periods = deque(maxlen=3)
        self.interval = None

    def push(self,t,value):
        self.samples.append((t,value))
        if len(self.samples)<3:
            return None
        z=median(p[1] for p in self.samples)
        t=self.samples[1][0]
        self.filtered.append((t,z))
        while t-self.filtered[0][0]>C['rearm_s']:
            self.filtered.popleft()
        if self.low is None:
            self.low = self.high = z
        if not self.rising:
            self.low = min(self.low,z)
            if z-self.low >= C['swing']:
                self.rising = True
                self.high,self.peak_at = z,t
            return None
        if z>self.high:
            self.high,self.peak_at = z,t
        if self.high-z<C['turn']:
            return None

        self.rising = False
        self.amplitude = self.high-self.low
        self.low = z
        # Estimate the reversal halfway between the two threshold crossings.
        # This handles a flat peak and uneven camera timestamps.
        level=self.high-C['turn']
        stamp=self.peak_at
        left=right=None
        for (ta,za),(tb,zb) in zip(self.filtered,list(self.filtered)[1:]):
            if za<level<=zb and tb<=self.peak_at:
                left=ta+(level-za)*(tb-ta)/(zb-za)
            if za>level>=zb and ta>=self.peak_at:
                right=ta+(level-za)*(tb-ta)/(zb-za)
        if left is not None and right is not None:
            stamp=(left+right)/2
        if self.previous is not None:
            dt = stamp-self.previous
            if dt<C['rearm_s']:
                return None
            if dt<=C['reset_s']:
                if self.periods and abs(dt-median(self.periods))>C['change_ratio']*median(self.periods):
                    # Follow deliberate changes on the first new full cycle.
                    self.periods.clear()
                self.periods.append(dt)
                self.interval = sum(self.periods)/len(self.periods)
            else:
                self.periods.clear()
                self.interval = None
        self.previous = stamp
        return stamp


class Follow:
    def __init__(self):
        self.axes = (Axis(),Axis())
        self.path = deque()
        self.axis = 1
        self.last_hit = self.display_rate = None
        self.count = 0

    def update(self,t,x,y,band=None):
        if self.path and t-self.path[-1][0] > C['missing_s']:
            self.__init__()
        self.path.append((t,x,y))
        while t-self.path[0][0]>C['reset_s']:
            self.path.popleft()
        stamps=[axis.push(t,v) for axis,v in zip(self.axes,(x,y))]
        other=1-self.axis
        active=self.axes[self.axis]
        if stamps[other] is not None:
            if (active.previous is None or t-active.previous>C['follow_s'] or
                    self.axes[other].amplitude>1.45*active.amplitude):
                self.axis=other
        active=self.axes[self.axis]
        stamp=stamps[self.axis]
        if self.last_hit is not None and t-self.last_hit>C['follow_s']:
            self.last_hit=self.display_rate=None
            self.count=0
        rate=None
        if stamp is not None:
            if self.last_hit is not None and stamp-self.last_hit<C['rearm_s']:
                stamp=None
            else:
                self.last_hit=stamp
                self.count+=1
                if active.interval:
                    rate=max(C['min'],min(C['max'],60/active.interval))
                    self.display_rate=rate

        # Average a full swing so every beat does not also pump the volume.
        window=D['center_window_s']
        if self.display_rate and self.axis==1:
            window=60/self.display_rate
        levels=[v for ts,_,v in self.path if t-ts<=window]
        center=sum(levels)/len(levels)
        return rate,dynamics(center,max(levels)-min(levels),band),stamp
