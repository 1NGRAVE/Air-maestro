"""One producer, one latest frame. Cameras and file decoders never block the UI."""
import logging
import queue
from threading import Event, Thread
from time import perf_counter as monotonic
import cv2
from ma.config import TIME


def stage_frame(frame):
    """The detector and the 4:3 monitor must see the same undistorted region."""
    h,w=frame.shape[:2]
    if w*3==h*4 or min(h,w)<4:
        return frame
    if w*3>h*4:
        width=h*4//3
        start=(w-width)//2
        return frame[:,start:start+width]
    height=w*3//4
    start=(h-height)//2
    return frame[start:start+height]


def signature(frame):
    # Compare small samples in memory. No camera data is written to disk.
    return frame[::16,::16].tobytes()


def sample_rate(cap,stop,frames):
    previous=None
    first=None
    count=0
    for _ in range(frames+1):
        if stop.is_set():
            return 0.
        ok,frame=cap.read()
        if not ok:
            return 0.
        t=monotonic()
        current=signature(frame)
        if first is None:
            first=t
        elif current!=previous:
            count+=1
        previous=current
    return count/max(t-first,1e-6)


def configure(cap,mode):
    for prop,key in [(3,'width'),(4,'height'),(5,'fps')]:
        cap.set(prop,mode[key])
    if mode['backend']=='msmf':
        cap.set(cv2.CAP_PROP_FOURCC,cv2.VideoWriter_fourcc(*'MJPG'))


def select_mode(cap,mode,stop):
    configure(cap,mode)
    if mode['backend']!='msmf' or mode['width']<=mode['inference_width']:
        return {}
    high=sample_rate(cap,stop,mode['probe_frames'])
    rates={'hd':round(high,1)}
    if stop.is_set() or high>=mode['min_fps']:
        return rates
    fallback=mode['fallback']
    configure(cap,{**mode,'width':fallback['width'],'height':fallback['height']})
    low=sample_rate(cap,stop,mode['probe_frames'])
    rates['sd']=round(low,1)
    # Prefer detail if both modes are limited by the same physical frame rate.
    if not stop.is_set() and low<max(mode['min_fps'],high):
        configure(cap,mode)
    return rates


class Camera(Thread):
    def __init__(self, path=None):
        super().__init__(daemon=True, name='camera')
        self.path = path
        self.frames = queue.Queue(1)
        self.stop = Event()
        self.lost = False
        self.fps = 0
        self.mirror = TIME['camera']['mirror']
        self.info = {}

    @staticmethod
    def enumerate_devices(indices):
        for i in indices:
            cap = cv2.VideoCapture(i, cv2.CAP_DSHOW)
            try:
                if cap.isOpened():
                    yield i
            finally:
                cap.release()

    def run(self):
        cfg, limits = TIME['camera'], TIME['runtime']
        backend = {'dshow': cv2.CAP_DSHOW, 'msmf': cv2.CAP_MSMF, 'any': cv2.CAP_ANY}
        modes=[cfg,{**cfg,**cfg['fallback']}]
        index=0
        while not self.stop.is_set():
            cap=None
            mode=modes[index]
            received=False
            try:
                cap = cv2.VideoCapture(str(self.path)) if self.path else cv2.VideoCapture(
                    cfg['index'], backend[mode['backend']])
                rates={}
                previous=None
                if not self.path and cap.isOpened():
                    rates=select_mode(cap,mode,self.stop)
                rate = cap.get(cv2.CAP_PROP_FPS) or cfg['fps']
                failures = count = 0
                start = due = monotonic()
                while cap.isOpened() and not self.stop.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        failures += 1
                        if failures >= limits['camera_errors']:
                            break
                        if self.path:
                            cap.set(cv2.CAP_PROP_POS_FRAMES,0)
                        self.stop.wait(1/cfg['fps'])
                        continue
                    if self.path:
                        self.stop.wait(max(0, due-monotonic()))
                        due += 1/rate
                    t = monotonic()
                    if not self.path and mode['backend']=='msmf':
                        current=signature(frame)
                        if current==previous and t-last_sent<1/cfg['min_fps']:
                            continue
                        previous,last_sent=current,t
                    original=frame.shape[:2]
                    frame=stage_frame(frame)
                    if not received:
                        self.info=dict(backend='video' if self.path else mode['backend'],
                                       source=original[::-1],preview=frame.shape[1::-1],probe_fps=rates)
                        logging.info('capture %s',self.info)
                        received=True
                    failures = 0
                    self.lost = False
                    count += 1
                    if t-start >= limits['log_s']:
                        self.fps = count/(t-start)
                        count, start = 0, t
                    if self.frames.full():
                        try:
                            self.frames.get_nowait()
                        except queue.Empty:
                            pass
                    self.frames.put_nowait((t,cv2.flip(frame,1) if self.mirror else frame))
            except cv2.error:
                logging.exception('capture failure')
            finally:
                if cap is not None:
                    cap.release()
            if not self.path:
                index=(index+1)%len(modes)
                if index and not received:
                    continue
            self.lost = True
            self.stop.wait(limits['retry_s'])
