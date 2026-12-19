import cv2
import numpy as np
from ma.vision.hands import Detector
from ma.config import ROOT,TIME


def test_real_sample_and_empty():
    model=Detector()
    try:
        img=cv2.imread(str(ROOT/'assets/demo/sample_victory.jpg'))
        frame,predictions=model.detect(1,img)
        assert len(frame.hands[0].landmarks)==21
        assert any(c=='Victory' for c,_ in predictions.values())
        for i in range(8):
            frame,_=model.detect(2+i/30,np.zeros_like(img))
        assert not frame.hands
    finally:
        model.close()


def test_backup_landmarks(monkeypatch):
    monkeypatch.setitem(TIME['gesture'],'model_path','missing.task')
    model=Detector()
    try:
        assert model.rules
        frame,predictions=model.detect(1,cv2.imread(str(ROOT/'assets/demo/sample_victory.jpg')))
        assert predictions and len(frame.hands[0].landmarks)==21
    finally:
        model.close()
