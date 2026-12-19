from time import sleep, perf_counter
import cv2
import numpy as np
from ma.io.camera import Camera
from ma.config import TIME


def test_video_loop_and_latest(tmp_path):
    path=tmp_path/'test.avi'
    out=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),30,(320,240))
    assert out.isOpened()
    for v in [10,80,150]:
        out.write(np.full((240,320,3),v,np.uint8))
    out.release()
    worker=Camera(path)
    worker.start()
    try:
        t,frame=worker.frames.get(timeout=2)
        assert frame.shape==(240,320,3)
        sleep(.2)
        assert worker.frames.qsize()==1
        t2,_=worker.frames.get(timeout=2)
        assert t2>t and not worker.lost
    finally:
        worker.stop.set()
        worker.join(2)
    assert not worker.is_alive()


def test_reconnect(monkeypatch):
    class Device:
        available=False
        def __init__(self,*args):
            self.open=self.available
        def set(self,*args): pass
        def get(self,*args): return 30
        def isOpened(self): return self.open
        def read(self):
            sleep(.01)
            return True,np.zeros((2,3,3),np.uint8)
        def release(self): pass
    monkeypatch.setattr(cv2,'VideoCapture',Device)
    monkeypatch.setitem(TIME['runtime'],'retry_s',.02)
    worker=Camera()
    worker.start()
    try:
        end=perf_counter()+1
        while not worker.lost and perf_counter()<end:
            sleep(.01)
        assert worker.lost
        Device.available=True
        _,frame=worker.frames.get(timeout=1)
        assert not worker.lost and frame.shape==(2,3,3)
    finally:
        worker.stop.set()
        worker.join(1)


def test_camera_crop_before_detection():
    from ma.io.camera import stage_frame
    h,w=720,1280
    img=np.zeros((h,w,3),np.uint8)
    img[:,160:1120]=123
    cropped=stage_frame(img)
    assert cropped.shape==(720,960,3) and cropped.min()==123
    assert stage_frame(cropped) is cropped
    assert stage_frame(np.zeros((800,640,3),np.uint8)).shape==(480,640,3)


def test_dshow_fallback(monkeypatch):
    attempts=[]
    class Device:
        def __init__(self,index,backend):
            attempts.append(backend)
            self.backend=backend
        def isOpened(self): return self.backend==cv2.CAP_DSHOW
        def set(self,*args): pass
        def get(self,*args): return 30
        def read(self):
            sleep(.01)
            return True,np.zeros((480,640,3),np.uint8)
        def release(self): pass
    monkeypatch.setattr(cv2,'VideoCapture',Device)
    worker=Camera()
    worker.start()
    try:
        _,frame=worker.frames.get(timeout=2)
        assert attempts[:2]==[cv2.CAP_MSMF,cv2.CAP_DSHOW]
        assert frame.shape==(480,640,3) and not worker.lost
    finally:
        worker.stop.set()
        worker.join(2)


def test_choose_detail_or_rate(monkeypatch):
    from ma.io import camera
    from threading import Event
    class Cap:
        def set(self,prop,value):
            if prop==3: self.width=value
    for rates,expected in [([30],1280),([15,30],640),([15,15],1280)]:
        cap=Cap()
        monkeypatch.setattr(camera,'sample_rate',lambda *_:rates.pop(0))
        camera.select_mode(cap,TIME['camera'],Event())
        assert cap.width==expected


def test_repeated_camera_frames(monkeypatch):
    from ma.io import camera
    from threading import Event
    ticks=iter(i/30 for i in range(17))
    monkeypatch.setattr(camera,'monotonic',lambda:next(ticks))
    frames=iter(np.full((10,10,3),i//2,np.uint8) for i in range(17))
    class Cap:
        def read(self): return True,next(frames)
    assert camera.sample_rate(Cap(),Event(),16)==15
