import logging
import cv2
import numpy as np
from ma.config import ROOT, TIME
from ma.contracts import Hand, HandFrame
from .features import semantic_side


class Detector:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks.python import vision as v
        self.mp, self.last_ms = mp, -1
        cfg = TIME['gesture']
        common = dict(num_hands=cfg['max_num_hands'],running_mode=v.RunningMode.VIDEO,
                      **{k:value for k,value in cfg.items() if k.startswith('min_')})
        try:
            options = v.GestureRecognizerOptions(base_options=mp.tasks.BaseOptions(
                model_asset_buffer=(ROOT/cfg['model_path']).read_bytes()), **common)
            self.model = v.GestureRecognizer.create_from_options(options)
            self.rules = False
        except (ValueError, OSError, RuntimeError):
            logging.exception('GestureRecognizer unavailable, using landmark rules')
            opts = v.HandLandmarkerOptions(base_options=mp.tasks.BaseOptions(
                model_asset_buffer=(ROOT/'assets/models/hand_landmarker.task').read_bytes()), **common)
            self.model = v.HandLandmarker.create_from_options(opts)
            self.rules = True
        logging.info('MediaPipe %s config=%s rules=%s',mp.__version__,cfg,self.rules)

    def detect(self,t,bgr,duet=False):
        h,w = bgr.shape[:2]
        # Landmarks are normalized. Preserve the high-resolution frame for display.
        limit=TIME['camera']['inference_width']
        if w>limit:
            bgr=cv2.resize(bgr,(limit,round(h*limit/w)),interpolation=cv2.INTER_LINEAR)
        im = self.mp.Image(image_format=self.mp.ImageFormat.SRGB,
                           data=cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
        self.last_ms = max(self.last_ms+1,int(t*1000))
        func = self.model.detect_for_video if self.rules else self.model.recognize_for_video
        result = func(im,self.last_ms)
        found = {}
        for i,points in enumerate(result.hand_landmarks):
            cat = result.handedness[i][0]
            side = semantic_side(cat.category_name,TIME['camera']['mirror'])
            p = np.array([(pt.x,pt.y,pt.z) for pt in points])
            center = tuple(p[[0,5,9,13,17],:2].mean(axis=0))
            if duet:
                # Stage slots, not anatomical labels, allow two right-handed users.
                side = 'Left' if center[0]<.5 else 'Right'
            hand = Hand(side,cat.score,p,tuple(p[0,:2]*[w,h]),center)
            rank = cat.score*np.prod(np.ptp(p[:,:2],axis=0))
            if side in found and rank <= found[side][0]:
                continue
            if self.rules:
                d = np.linalg.norm(p[:,:2]-p[0,:2],axis=1)
                extended = d[[8,12,16,20]] > d[[6,10,14,18]]
                label = ('Closed_Fist' if not extended.any() else
                         'Pointing_Up' if extended.tolist()==[True,False,False,False] else
                         'Open_Palm' if extended.all() else 'None')
                gesture = (label, cat.score)
            else:
                preds = result.gestures[i]
                gesture = (preds[0].category_name,preds[0].score) if preds else ('None',0.)
            found[side] = rank,hand,gesture
        return (HandFrame(t,w,h,[v[1] for v in found.values()]),
                {k:v[2] for k,v in found.items()})

    def close(self):
        self.model.close()
