from ma.config import MAP, TIME, PARTS


def zone(x):
    for band in MAP['cue_zones']:
        if max(0,x) < band['x_max']:
            return PARTS.index(band['part'])
    return PARTS.index(MAP['cue_zones'][-1]['part'])


class IntentFilter:
    """Require stable recognition and release before a second trigger."""
    def __init__(self):
        self.candidate = self.latched = None
        self.count = 0

    def update(self,label,t,part=None):
        intent = MAP['intent_map'].get(label,'none')
        key = (intent,part if intent in ('cue','section_off') else None)
        cfg = TIME['smooth']
        if key != self.candidate:
            self.candidate, self.start, self.count = key,t,0
        self.count += 1
        if self.count < cfg['gesture_vote']:
            return
        if intent == 'none':
            self.latched = None
            return
        hold = MAP['gestures'][intent].get('hold_s',cfg['gesture_min_hold'])
        if key != self.latched and t-self.start >= hold:
            self.latched = key
            return intent
