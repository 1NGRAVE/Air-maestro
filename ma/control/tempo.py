"""Track physical downstrokes: camera y increases towards the floor."""
import numpy as np
from ma.config import TIME

CFG = TIME['tempo']


def track(y,t):
    y,t = np.asarray(y,dtype=float), np.asarray(t,dtype=float)
    if len(t)<5 or not np.isfinite(y).all():
        return None,None
    clean = np.median(np.lib.stride_tricks.sliding_window_view(np.pad(y,1,mode='edge'),3),axis=1)
    f = np.convolve(np.pad(clean,2,mode='edge'),[1,2,3,2,1],mode='valid')/9
    peaks = []
    prominence = CFG['peak_prominence']
    low = high = f[0]
    idx = 0
    rising = False
    for i,value in enumerate(f):
        if not rising:
            low = min(low,value)
            if value-low >= prominence:
                high,idx,rising = value,i,True
        elif value>high:
            idx, high = i,value
        elif high-value>=prominence:
            if not peaks or t[idx]-peaks[-1] >= CFG['min_beat_interval_s']:
                peaks.append(t[idx])
            low,rising = value,False
    if len(peaks)<CFG['min_peaks']:
        return None,None
    period = np.median(np.diff(peaks))
    return float(np.clip(60/period,CFG['min'],CFG['max'])),float(peaks[-1])


def estimate(y,t):
    return track(y,t)[0]


def dynamics(y,amplitude,band=None):
    cfg = TIME['dynamics']
    top,bottom = band or (cfg['loud_y'],cfg['quiet_y'])
    height = np.clip((bottom-y)/(bottom-top),0.,1.)
    # Saturate before either screen edge and soften the two end stops.
    gain = height*height*(3-2*height)
    gain += cfg['amplitude_weight']*min(1.,amplitude)*gain*(1-gain)
    return float(cfg['floor']+(1-cfg['floor'])*gain)
