"""Commit beat times ahead, dispatch notes only when the audio clock reaches them."""
from collections import defaultdict
from heapq import heappush, heappop
from ma.config import TIME, PARTS


class Scheduler:
    def __init__(self,score,backend):
        self.score, self.audio = score, backend
        self.length = score.bars*score.beats_per_bar
        self.by_beat = defaultdict(list)
        for note in score.notes:
            self.by_beat[int(note.beat)].append(note)
        self.previous = backend.clock()
        self.events, self.active_notes, self.until = [],set(),{}
        self.playing = False
        self.pulse = self.last_pulse = None
        self.onsets = 0

    def panic(self):
        self.audio.all_notes_off()
        self.events.clear()
        self.active_notes.clear()
        self.until.clear()
        self.playing = False
        self.pulse = self.last_pulse = None

    def plan(self,s):
        k = self.cursor % self.length
        at = self.next_time
        tempo = TIME['tempo']
        if abs(s.bpm_target-s.bpm)>tempo['snap_err_bpm']:
            s.bpm = s.bpm_target
        period = 60/s.bpm
        # Pull the following beat towards the nearest observed beat, once per stroke.
        if self.pulse is not None and self.pulse != self.last_pulse:
            delta = (self.pulse-at+period/2)%period-period/2
            period += delta*TIME['runtime']['phase_pull']
            self.last_pulse = self.pulse
        if self.audio.name=='prebaked':
            if k%self.score.beats_per_bar==0:
                self.rate = self.audio.nearest(s.bpm)
            period = 60/self.rate
        heappush(self.events,(at,0,self.cursor,period))
        for note in self.by_beat[k]:
            start = at+(note.beat-k)*period
            end = start+note.dur*period
            key = note.part,note.pitch
            heappush(self.events,(start,2,key,(note.vel,end)))
            heappush(self.events,(end,1,key,0))
        self.cursor += 1
        self.next_time += period

    def tick(self,s):
        now = self.audio.clock()
        dt,self.previous = now-self.previous,now
        for i,p in enumerate(PARTS):
            self.audio.set_part_gain(p,float(bool(s.section_mask & (1<<i))))
        self.audio.set_master_gain(s.dynamics**2 if s.running else 0.)
        if not s.running:
            if self.playing:
                self.panic()
            return
        if not self.playing:
            self.cursor,self.next_time,self.playing = 0,now,True
            self.beat_at,self.period = now,60/s.bpm
        step = TIME['tempo']['rate_limit_bpm_per_s']*dt
        s.bpm += min(step,max(-step,s.bpm_target-s.bpm))
        if self.next_time<=now+TIME['scheduler']['lookahead_ms']/1000:
            if self.cursor < self.length or self.score.loop:
                self.plan(s)
            elif now>=self.next_time:
                self.panic()
                s.running = False
                return
        while self.events and self.events[0][0] <= now+1e-9:
            at,kind,key,data = heappop(self.events)
            if kind==0:
                self.beat_at, self.period, s.beat_index = at,data,key
                if self.audio.name=='prebaked' and key%self.score.beats_per_bar==0:
                    self.audio.bar(self.rate,key%self.length)
            elif kind==1:
                if self.until.get(key)==at:
                    self.audio.note_off(*key)
                    self.active_notes.discard(key)
                    self.until.pop(key)
            else:
                vel,end = data
                if key in self.active_notes:
                    self.audio.note_off(*key)
                limits = TIME['dynamics']
                vel = round(vel*(.82+.18*s.dynamics))
                self.audio.note_on(*key,min(limits['vel_max'],max(limits['vel_min'],vel)))
                self.until[key] = end
                self.active_notes.add(key)
                self.onsets += 1
        s.beat_phase = max(0.,min(1.,(now-self.beat_at)/self.period))
