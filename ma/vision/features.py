from collections import deque
import numpy as np
from ma.config import TIME


def semantic_side(side, mirror):
    return side if mirror else {'Left':'Right','Right':'Left'}[side]


def openness(pts):
    xy = pts[:,:2] - pts[0,:2]
    return float(np.linalg.norm(xy[[4,8,12,16,20]],axis=1).mean() /
                 max(np.linalg.norm(xy[9]), np.finfo(float).eps))


def slots(frame):
    coords, mask = np.zeros((2,21,3)), np.zeros(2,dtype=bool)
    for hand in frame.hands:
        i = int(hand.handedness=='Right')
        coords[i], mask[i] = hand.landmarks, True
    return coords, mask


class Motion:
    def __init__(self):
        self.path = deque()
        self.v = self.a = np.zeros(2)
        self.amplitude = self.open = 0

    def update(self,t,hand):
        pt = hand.landmarks[0,:2]
        if self.path:
            prev,x,y = self.path[-1]
            dt = t-prev
            if dt > TIME['gesture']['lost_tolerance_frames']/TIME['camera']['fps']:
                self.path.clear()
                self.v = self.a = np.zeros(2)
            elif dt > 0:
                v = (pt-[x,y])/dt
                self.v, self.a = v, (v-self.v)/dt
        self.path.append((t,*pt))
        while t-self.path[0][0] > TIME['tempo']['estimate_window_s']:
            self.path.popleft()
        self.amplitude = float(np.ptp([p[2] for p in self.path]))
        self.open = openness(hand.landmarks)
