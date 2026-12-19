"""A timestamped immutable hand-off keeps gesture, overlay and frame aligned."""
import logging
import queue
from dataclasses import dataclass, replace
from threading import Thread
from time import perf_counter as monotonic

import numpy as np
from ma.config import TIME,MAP
from ma.contracts import HandFrame
from ma.control.follow import Follow
from ma.io.camera import Camera
from .features import Motion
from .hands import Detector
from .intent import IntentFilter
from .selection import Pick, SELECT

RT = TIME['runtime']
LOST = TIME['gesture']['lost_tolerance_frames']


@dataclass(frozen=True)
class View:
    image: np.ndarray
    frame: HandFrame
    predictions: dict
    trails: dict
    motion: tuple | None
    low_light: bool
    elapsed_ms: float
    fps: float
    confidence: float
    label: str
    graph: tuple
    selection: tuple = ()
    pulse: float | None = None
    hand_bpm: float | None = None
    axis: int = 1
    wrist_y: float | None = None


class Interpreter:
    def __init__(self,send,profile,lock='auto'):
        self.send,self.profile,self.lock = send,profile,lock
        self.paths = {}
        self.pickers = {}
        self.follow = Follow()
        self.follow_side = None
        self.preview = ()
        self.filters = {}
        self.last = {}
        self.missed = {}
        self.running = False
        self.joined = self.armed = False
        self.lead = None
        self.duet = self.paused = False

    def event(self,intent,index,confidence,t):
        if not self.paused:
            self.send(intent,index,confidence,t)

    def process(self,frame,predictions):
        t = frame.t
        hands = {h.handedness:h for h in frame.hands}
        for side in list(self.last):
            if side not in hands:
                self.missed[side] += 1
                if self.missed[side]>=LOST:
                    del self.last[side],self.paths[side],self.filters[side],self.pickers[side]
                    if side==self.lead:
                        self.lead = None
                        self.armed = False
        if self.lock!='auto':
            self.lead = self.lock.title()
        elif 'Right' in hands:
            self.lead = 'Right'
        elif self.lead is None and hands:
            self.lead = max(hands,key=lambda s:hands[s].score)
        for side,hand in hands.items():
            if side not in self.paths:
                self.paths[side],self.filters[side],self.pickers[side] = Motion(),IntentFilter(),Pick()
            self.paths[side].update(t,hand)
            self.last[side],self.missed[side] = hand,0
            label,conf = predictions[side]
            selector=self.pickers[side]
            choice=selector.update(label,t,*hand.palm_center)
            if choice:
                self.event(*choice,conf,t)
            part=0
            if label in SELECT:
                label='None'
            if self.duet and label=='Victory':
                # A duet keeps section ownership local; all-play stays a solo gesture.
                label = 'None'
            event = self.filters[side].update(label,t,part)
            if event=='downbeat' and self.running:
                event = None
            if event and (self.duet or side==self.lead or event in ('cue','section_off','cutoff','tutti')):
                self.event(event,part,conf,t)
        self.preview = tuple((side,p.index,p.progress,p.locked,p.label)
                             for side,p in self.pickers.items() if p.index is not None and side in hands)
        if len(hands)==2 and not self.duet and not self.preview:
            dist = abs(hands['Left'].palm_center[0]-hands['Right'].palm_center[0])
            if dist > 2*RT['convergence']:
                self.joined = True
            elif self.joined and dist<RT['convergence']:
                self.event('cutoff',0,1.,t)
                self.joined = False
        else:
            self.joined = False
        raw = None
        choosing = any(side==self.lead for side,*_ in self.preview)
        if self.lead != self.follow_side or choosing or (self.lead not in self.last and self.follow.path):
            self.follow = Follow()
            self.follow_side = self.lead
            self.armed=False
        if self.lead in hands and not choosing:
            path = self.paths[self.lead]
            times,_,y = np.asarray(path.path).T
            bpm,dyn,peak = self.follow.update(t,*hands[self.lead].landmarks[0,:2],self.profile.band)
            raw = self.follow.display_rate,dyn
            if not self.paused:
                self.send('motion',*self.profile.apply(bpm,dyn),peak)
            # A quick downstroke must begin above neutral and finish with a stop.
            recent = y[times>=t-RT['downstroke_s']]
            if y[-1]<.5 and path.v[1]<=0:
                self.armed = True
            if not self.running and self.armed and len(recent)>2 and y[-1]-min(recent)>RT['downstroke_distance'] and path.v[1]<=0:
                if predictions[self.lead][0] in ('Open_Palm','None'):
                    self.event('downbeat',0,1.,t)
                self.armed = False
        overlay,trails = [],{}
        for side,hand in self.last.items():
            path = self.paths[side]
            trails[side] = tuple((x,y) for ts,x,y in path.path if t-ts<=RT['trail_s'])
            if self.missed[side]:
                offset = path.v*(t-path.path[-1][0])
                pts = hand.landmarks.copy()
                pts[:,:2] = np.clip(pts[:,:2]+offset,0,1)
                hand = replace(hand,landmarks=pts)
            overlay.append(hand)
        graph = tuple(p[2] for p in self.paths[self.lead].path) if self.lead in self.paths else ()
        return replace(frame,hands=overlay),trails,raw,graph


class Vision(Thread):
    def __init__(self,send,profile,lock,path=None):
        super().__init__(name='vision',daemon=True)
        self.camera = Camera(path)
        self.logic = Interpreter(send,profile,lock)
        self.view = self.error = None
        self.enabled = self.duet = False
        self.rules = False

    def run(self):
        model = None
        try:
            self.camera.start()
            model = Detector()
            self.rules = model.rules
            first,count,fps = monotonic(),0,0.
            while not self.camera.stop.is_set():
                try:
                    t,img = self.camera.frames.get(timeout=1/TIME['camera']['fps'])
                except queue.Empty:
                    continue
                if self.duet != self.logic.duet:
                    current = self.logic
                    self.logic = Interpreter(current.send,current.profile,current.lock)
                    self.logic.duet = self.duet
                frame,preds = model.detect(t,img,self.logic.duet)
                if self.camera.stop.is_set():
                    break
                self.logic.paused = not self.enabled or self.camera.lost
                frame,trails,raw,graph = self.logic.process(frame,preds)
                label,conf = preds.get(self.logic.lead,('None',0.))
                count += 1
                now = monotonic()
                if now-first>=RT['log_s']:
                    fps,first,count = count/(now-first),now,0
                self.view = View(img,frame,preds,trails,raw,
                    img[::16,::16].mean()<RT['low_light'],(now-t)*1000,fps,conf,label,graph,self.logic.preview,
                    self.logic.follow.last_hit,self.logic.follow.display_rate,self.logic.follow.axis,
                    graph[-1] if raw is not None and graph else None)
        except Exception as exc:
            self.error = str(exc)
            logging.exception('Vision failed; keyboard stays available')
        finally:
            self.camera.stop.set()
            if model:
                model.close()

    def close(self):
        self.camera.stop.set()
        # Wait for MediaPipe's native dispatcher before Python tears down.
        self.join()
        if self.camera.is_alive():
            self.camera.join(timeout=RT['retry_s'])
