"""Native 1080p output and input mapping at projector and laptop sizes."""
import os
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
import pygame as pg
from ma.ui import draw
from ma.ui.app import window_size, App
from types import SimpleNamespace


def test_projection_canvas():
    assert draw.CANVAS==(1920,1080)
    assert draw.px(1280)==1920 and draw.px(720)==1080
    assert draw.physical(draw.PREVIEW).size==(1056,792)
    assert draw.mark().get_size()==(60,54)
    assert draw.beat_ring(47).get_size()==(66,66)
    pg.font.init()
    assert draw.font(15,'normal').get_height()>=23
    assert draw.font(86,'number').get_height()>=129


def test_window_and_mouse():
    for desktop in [(1366,768),(1920,1080),(2560,1600),(3840,2160)]:
        w,h=window_size(desktop)
        assert w*9==h*16 and w<=desktop[0] and h<desktop[1]
        v=pg.Rect((0,0),draw.CANVAS).fit(pg.Rect((0,0),desktop))
        mouse=App.mouse(SimpleNamespace(viewport=v),v.center)
        assert abs(mouse[0]-640)<1 and abs(mouse[1]-360)<1
    assert window_size((2560,1600))==draw.CANVAS
    assert App.mouse(SimpleNamespace(viewport=pg.Rect(0,0,0,0)),(0,0))==(-1,-1)

