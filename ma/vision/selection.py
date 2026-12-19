"""Palm-controlled, two-column picker. Release once to re-arm the switch."""
from ma.config import MAP,TIME

CFG=MAP['selector']
SELECT=('Pointing_Up','Thumb_Down')


def cell(x,y,previous=None):
    def closest(value,positions,old):
        i=min(range(len(positions)), key=lambda k:abs(positions[k]-value))
        if old is not None and abs(positions[old]-value)<=abs(positions[i]-value)+2*CFG['hysteresis']:
            return old
        return i
    row,col = divmod(previous,2) if previous is not None else (None,None)
    return 2*closest(y,CFG['rows'],row)+closest(x,CFG['columns'],col)


class Pick:
    def __init__(self):
        self.index=self.label=self.at=None
        self.count=self.released=0
        self.progress=0.
        self.locked=False

    def update(self,label,t,x,y):
        if label not in SELECT:
            self.released+=1
            if self.released>=CFG['release_frames']:
                self.__init__()
            return
        self.released=0
        if self.locked:
            return
        index=cell(x,y,self.index)
        if index!=self.index or label!=self.label:
            self.index,self.label,self.at,self.count=index,label,t,0
        self.count+=1
        intent=MAP['intent_map'][label]
        hold=MAP['gestures'][intent]['hold_s']
        self.progress=min(1.,(t-self.at)/hold)
        if self.progress>=1 and self.count>=TIME['smooth']['gesture_vote']:
            self.locked=True
            return intent,index
