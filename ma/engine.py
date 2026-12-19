"""All music state is owned by the audio callback. Other threads publish commands."""
from collections import deque
from dataclasses import replace
from queue import SimpleQueue, Empty
from time import perf_counter as monotonic
from ma.audio.backends import select
from ma.audio.score import load_score
from ma.audio.scheduler import Scheduler
from ma.control.conductor import Conductor
from ma.config import TIME


class Engine:
    def __init__(self,backend=None):
        self.audio = select(backend)
        self.score = load_score()
        self.scheduler = Scheduler(self.score,self.audio)
        self.commands = SimpleQueue()
        self.control = Conductor(self.score.bpm_ref)
        self.snapshot = replace(self.control.state)
        self.history = deque(maxlen=8)
        self.previous = 0
        self.pending = self.latency = self.replay = None
        self.replay_pos = 0

    def send(self,action,*args):
        self.commands.put((action,args))

    def start(self,silent=False):
        self.audio.start(self.tick,silent)

    def reset(self):
        self.scheduler.panic()
        self.control = Conductor(self.score.bpm_ref)
        self.history.clear()
        self.replay = self.pending = self.latency = None

    def handle(self,action,args,now):
        if action=='reset':
            self.reset()
        elif action=='replay':
            self.reset()
            self.replay,self.replay_pos,self.replay_start = args[0],0,now
        elif action=='motion':
            bpm,dyn,age = args
            self.control.motion(bpm,dyn)
            if age is not None:
                self.scheduler.pulse = now-(monotonic()-age)
        else:
            if action=='toggle':
                action = 'cutoff' if self.control.state.running else 'downbeat'
            if len(args)>2 and action=='downbeat' and not self.control.state.running:
                self.pending = args[2]
            self.control.event(action,*args[:2])
            self.history.append((action,args[0] if args else 0))

    def tick(self):
        now = self.audio.clock()
        self.control.advance(now-self.previous)
        self.previous = now
        while True:
            try:
                action,args = self.commands.get_nowait()
            except Empty:
                break
            self.handle(action,args,now)
        state = self.control.state
        if self.replay:
            while self.replay_pos<len(self.replay) and self.replay[self.replay_pos][0]<=now-self.replay_start:
                _,frame = self.replay[self.replay_pos]
                for key in ('running','bpm','dynamics','section_mask','gesture','gesture_conf','gesture_age'):
                    setattr(state,key,frame[key])
                state.bpm_target = state.bpm
                self.replay_pos += 1
            if self.replay_pos == len(self.replay):
                self.replay = None
                state.running = False
        before = self.scheduler.onsets
        self.scheduler.tick(state)
        if self.pending and self.scheduler.onsets>before:
            self.latency = (monotonic()-self.pending)*1000
            self.pending = None
        self.snapshot = replace(state)

    def close(self):
        self.audio.close()
        self.scheduler.active_notes.clear()
