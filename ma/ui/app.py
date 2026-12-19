"""Main-thread display and interaction. Capture/recognition/audio never run here."""
import logging
import os
import platform
from pathlib import Path
from time import perf_counter as monotonic
os.environ.setdefault('PYGAME_HIDE_SUPPORT_PROMPT','1')
from ma.config import APP
from ma.control.calibrate import Profile
from ma.engine import Engine
from ma.tools.record import Recorder
from ma.tools.replay import read
from ma.vision.pipeline import Vision
from .draw import *
from .screens import idle,calibrate,report,guide

PAGES={'idle':idle,'conduct':idle,'cal':calibrate,'report':report}
RT=TIME['runtime']


def window_size(desktop):
    # Allow room for borders and the taskbar when not presenting.
    unit=max(1,min(CANVAS[0]//16,(desktop[0]-48)//16,(desktop[1]-100)//9))
    return unit*16,unit*9


class App:
    def __init__(self,args):
        # SDL must request physical pixels before creating the first window.
        os.environ.setdefault('SDL_WINDOWS_DPI_AWARENESS','permonitorv2')
        pg.display.init()
        pg.font.init()
        pg.display.set_caption('空手指挥家   /   AIR MAESTRO')
        self.canvas=pg.Surface(CANVAS)
        self.full=getattr(args,'fullscreen',False) or TIME['ui']['fullscreen']
        self.resize()
        pg.display.set_icon(mark())
        self.clock=pg.time.Clock()
        self.args=args
        self.engine=Engine(args.backend)
        self.profile=Profile(args.profile)
        self.cam_panel=CameraPanel()
        self.vision=self.view=None
        self.targets=[]
        self.now=self.last_log=monotonic()
        self.message=''
        self.until=0
        self.record=Recorder()
        self.page='idle'
        self.debug=args.debug
        self.guide=False
        self.state=self.engine.snapshot
        self.alive=True
        self.hand_cursor=False
        self.supports_cursor=pg.display.get_driver()!='dummy'
        self.was_lost=False
        self.replaying=False
        self.status='键盘模式'
        self.source='KEYBOARD'
        self.low_frames=0
        self.previous_frame=None
        self.target_fps=TIME['ui']['fps']
        logging.info('Python %s pygame %s OpenCV %s',platform.python_version(),pg.version.ver,cv2.__version__)

    def resize(self):
        displays=pg.display.get_desktop_sizes()
        index=0
        if hasattr(self,'screen') and len(displays)>1:
            # Follow the window if it has been moved to the projector.
            from pygame._sdl2.video import Window
            index=Window.from_display_module().display_index
            if not 0<=index<len(displays):
                index=0
        size=displays[index] if self.full else window_size(displays[index])
        self.screen=pg.display.set_mode(size,pg.FULLSCREEN if self.full else pg.RESIZABLE,display=index)
        self.fit()

    def fit(self):
        self.viewport=self.canvas.get_rect().fit(self.screen.get_rect())
        self.scaled=None

    def launch(self):
        self.engine.start()
        if self.engine.audio.name!=APP['audio']['backend_priority'][0]:
            self.notice('当前使用备用音频  ·  '+self.engine.audio.name.upper())
        if self.args.replay:
            try:
                rows=read(self.args.replay)
            except (ValueError,OSError,KeyError,TypeError):
                self.notice('无法读取演奏记录，请检查文件')
                logging.exception('Invalid replay')
                return
            self.replaying=True
            self.engine.send('replay',rows)
        elif not self.args.no_camera:
            self.connect(self.args.video)

    def connect(self,path):
        if self.vision:
            self.vision.close()
        self.view=None
        self.cam_panel.last=None
        self.vision=Vision(self.engine.send,self.profile,self.args.lock_hand,path)
        self.vision.duet=self.args.duet
        self.vision.start()
        self.was_lost=False
        self.status=''
        self.previous_frame=None

    def preview(self,box,zones=False):
        self.cam_panel.draw(self.canvas,self.view,box,self.status,zones or self.args.duet,
                            self.state.section_mask)

    def notice(self,msg):
        self.message,self.until=msg,self.now+RT['event_s']

    def mouse(self,pos):
        x,y=pos
        r=self.viewport
        if not r.w or not r.h:
            return -1,-1
        return ((x-r.x)*LAYOUT[0]/r.w,(y-r.y)*LAYOUT[1]/r.h)

    def target(self,box,action):
        rect=pg.Rect(box)
        self.targets.append((rect,action))
        return not self.guide and rect.collidepoint(self.mouse(pg.mouse.get_pos()))

    def button(self,action,label,box,primary=False,shortcut='',symbol_name=''):
        rect=pg.Rect(box)
        hover=self.target(rect,action)
        bg=NIGHT if primary else BG
        ink=PAPER if primary else INK
        card(self.canvas,rect,blend(bg,INK if not primary else PAPER,.09) if hover else bg,
             6,None if primary else EDGE)
        cx,cy=rect.center
        if shortcut:
            icon(self.canvas,symbol_name,rect.left+26,cy,ACCENT if primary else INK,20)
            text(self.canvas,label,rect.left+47,cy,17,ink,'bold')
            w=max(22,measure(shortcut,14,'mono')+13)
            key(self.canvas,shortcut,rect.right-w-17,cy,primary)
        else:
            text(self.canvas,label,cx,cy,16,ink,'bold','center')

    def footer(self,shortcuts):
        c=self.canvas
        rule(c,36,648,1208)
        x=36
        for shortcut,label in shortcuts:
            x+=key(c,shortcut,x,684)+9
            text(c,label,x,684,15,DIM)
            x+=measure(label,15,'normal')+27

    def header(self):
        c=self.canvas
        c.blit(mark(),point(34,20))
        text(c,'Air Maestro',84,37,24,INK,'brand')
        rule(c,36,76,1208)
        if self.page in ('idle','conduct'):
            stroke(c,EDGE,(246,27),(246,49))
            text(c,'暮色睡莲',269,38,17,INK)
            if self.page=='idle':
                for index,label in enumerate(('单人','双人')):
                    x=720+index*69
                    active=index==int(self.args.duet)
                    hover=not active and self.target((x,12,68,52),'m')
                    text(c,label,x+34,38,16,INK if active or hover else DIM,
                         'bold' if active else 'normal','center')
                    if active:
                        fill_rect(c,INK,(x+15,74,38,3))
            else:
                text(c,'录制回放' if self.replaying else ('双人演奏' if self.args.duet else '单人演奏'),
                     1003,38,16,INK,align='right')
        else:
            hover=self.target((250,13,100,50),'esc')
            icon(c,'back',273,38,INK if hover else DIM,19)
            text(c,'返回',294,38,16,INK if hover else DIM)
        if self.page=='idle':
            stroke(c,EDGE,(878,28),(878,48))
            hover=self.target((895,12,134,52),'cal')
            col=RED if hover else INK
            icon(c,'cal',918,38,col)
            text(c,'个人校准',938,38,16,col)
        hover=self.target((1032,12,138,52),'h')
        col=RED if hover else INK
        icon(c,'guide',1048,38,col)
        text(c,'手势指南',1068,38,16,col)
        key(c,'H',1142,38)
        stroke(c,EDGE,(1189,28),(1189,48))
        hover=self.target((1200,12,52,52),'f')
        icon(c,'shrink' if self.full else 'full',1229,38,RED if hover else INK,22)

    def action(self,action):
        if action=='h' or (action=='esc' and self.guide):
            self.guide=not self.guide
            self.until=0
            return
        if self.guide:
            return
        if action=='esc':
            if self.page=='idle':
                self.alive=False
            else:
                self.engine.send('reset')
                self.page='idle'
                self.replaying=False
        elif action=='f':
            self.full=not self.full
            self.resize()
        elif action=='m' and self.page=='idle' and not self.vision:
            self.notice('使用摄像头或视频时可切换单双人')
        elif action=='m' and self.page=='idle' and self.vision:
            self.args.duet=not self.args.duet
            self.vision.duet=self.args.duet
            self.notice('左边控制 1、3、5，右边控制 2、4、6' if self.args.duet else '单人模式')
        elif action=='d':
            self.debug=not self.debug
        elif action in ('start','space','restart') and self.page!='cal':
            if self.replaying:
                self.engine.send('reset')
                self.replaying=False
                self.page='idle'
            else:
                self.engine.send('toggle')
        elif action in ('cal','c') and self.page=='idle':
            if self.vision and not self.status:
                self.profile.begin()
                self.page='cal'
            else:
                self.notice('请先连接摄像头')
        elif action in ('1','2','3','4','5','6') and self.page in ('idle','conduct'):
            if self.replaying:
                return
            if self.page=='idle' and self.state.section_mask==(1<<(int(action)-1)):
                self.notice('起拍时至少保留一个声部')
            else:
                self.engine.send('cue',int(action)-1)
        elif action=='r':
            self.engine.send('reset')
            self.replaying=False
            self.page='idle'
        elif action=='tab' and self.page=='idle':
            if self.record.rows:
                self.page='report'
            else:
                self.notice('演奏结束后可查看回顾')
        elif action in ('save','s') and self.page=='report':
            path=self.record.saved or self.record.save()
            self.notice('记录已保存到 outputs/recordings')

    def events(self):
        for ev in pg.event.get():
            if ev.type==pg.QUIT:
                self.alive=False
            elif ev.type==pg.WINDOWRESIZED:
                self.fit()
            elif ev.type==pg.KEYDOWN:
                self.action('esc' if ev.key==pg.K_ESCAPE else pg.key.name(ev.key))
            elif ev.type==pg.MOUSEBUTTONDOWN and ev.button==1:
                for rect,action in self.targets:
                    if rect.collidepoint(self.mouse(ev.pos)):
                        self.action(action)
                        break
            elif ev.type==pg.DROPFILE:
                self.engine.send('reset')
                self.page='idle'
                self.replaying=False
                self.guide=False
                self.connect(Path(ev.file))

    def update(self):
        self.now=monotonic()
        if self.engine.audio.error:
            raise self.engine.audio.error
        old=self.state
        self.state=self.engine.snapshot
        s=self.state
        if old.section_mask!=s.section_mask and s.running and not self.replaying:
            changed=old.section_mask ^ s.section_mask
            if not s.section_mask:
                self.notice('当前静音，打开任意声部恢复')
            elif changed.bit_count()==1:
                name=MAP['parts'][PARTS[changed.bit_length()-1]]['name']
                self.notice(name+(' 已加入' if s.section_mask&changed else ' 已退出'))
            elif s.section_mask==(1<<len(PARTS))-1:
                self.notice('六个声部已全部加入')
        if self.vision:
            v=self.vision
            self.view=v.view
            lost=v.camera.lost or bool(v.error)
            self.status=('视觉不可用  ·  请用键盘' if v.error else
                         '信号中断  ·  正在重连' if lost else '')
            self.source='VIDEO' if v.camera.path else f'CAM  {v.camera.fps:.0f} FPS'
            if v.rules:
                self.source+='  /  规则'
            if lost and not self.was_lost and s.running:
                self.engine.send('cutoff')
            self.was_lost=lost
            v.logic.running=s.running
            if v.logic.duet:
                self.source+='  /  双人'
            v.enabled=self.page in ('idle','conduct') and not lost and not self.guide
            if lost:
                self.view=None
            if self.page=='cal' and not self.guide and not lost and self.view and self.view is not self.previous_frame:
                dt = 0 if not self.previous_frame else self.view.frame.t-self.previous_frame.frame.t
                if self.profile.add(min(dt,RT['retry_s']),self.view.motion,self.view.wrist_y):
                    self.notice('校准完成，已保存个人档案')
                    self.page='idle'
            self.previous_frame=self.view
        if s.running and self.page!='conduct':
            self.page='conduct'
            self.record=Recorder()
        if self.page=='conduct':
            self.record.capture(self.now,s)
            if not s.running:
                self.page='idle'
                self.replaying=False
                self.notice('演奏已结束')
        if self.now-self.last_log>=RT['log_s']:
            self.last_log=self.now
            # Under sustained load keep the audio callback responsive.
            fps=self.clock.get_fps()
            if 0<fps<TIME['ui']['fps']*.75:
                self.low_frames+=1
                if self.low_frames>=TIME['smooth']['gesture_vote']:
                    self.target_fps=TIME['camera']['fps']
            else:
                self.low_frames=0
            logging.info('bpm=%.1f dyn=%.2f mask=%s vision_ms=%s onset_ms=%s underrun=%s fps=%.1f',
                s.bpm,s.dynamics,bin(s.section_mask),round(self.view.elapsed_ms,1) if self.view else '-',
                self.engine.latency,self.engine.audio.underruns,self.clock.get_fps())

    def draw(self):
        c=self.canvas
        c.fill(BG)
        self.targets=[]
        self.header()
        PAGES[self.page].draw(self)
        if self.debug:
            card(c,(48,96,452,202),NIGHT,6,ACCENT)
            text(c,f"{self.engine.audio.name.upper()}   {TIME['audio']['samplerate']//1000} kHz   {self.source.split('/')[0].strip()}",
                 64,272,15,FOG,'mono')
            text(c,f'TARGET {self.state.bpm_target:.1f}   MASK {self.state.section_mask:06b}   XRUN {self.engine.audio.underruns}',64,121,16,ACCENT,'mono')
            if self.view:
                text(c,f'{self.view.label} {self.view.confidence:.2f}   INFER {self.view.fps:.1f} Hz',64,150,16,PAPER,'mono')
                plot(c,[dict(y=1-v) for v in self.view.graph],'y',(67,183,408,58),LIVE)
        if self.guide:
            guide.draw(self)
        elif self.now<self.until:
            text(c,self.message,533,38,15,RED,align='center')
        pointer=self.mouse(pg.mouse.get_pos())
        hovering=any(r.collidepoint(pointer) for r,_ in self.targets)
        if hovering!=self.hand_cursor and self.supports_cursor:
            try:
                pg.mouse.set_cursor(pg.SYSTEM_CURSOR_HAND if hovering else pg.SYSTEM_CURSOR_ARROW)
                self.hand_cursor=hovering
            except pg.error:
                self.supports_cursor=False
        area=self.viewport
        if not area.w or not area.h:
            return
        if area.size!=self.screen.get_size():
            self.screen.fill(NIGHT)
        if area.size==CANVAS:
            self.screen.blit(c,area)
        else:
            if self.scaled is None or self.scaled.get_size()!=area.size:
                self.scaled=pg.Surface(area.size,0,c)
            pg.transform.smoothscale(c,area.size,self.scaled)
            self.screen.blit(self.scaled,area)
        pg.display.flip()

    def close(self):
        if self.vision:
            self.vision.enabled=False
            self.vision.camera.stop.set()
        self.engine.close()
        pg.quit()
        if self.vision:
            self.vision.close()
        font.cache_clear()
        glyph.cache_clear()


def run(args):
    ui=App(args)
    try:
        ui.draw()
        ui.launch()
        while ui.alive:
            ui.events()
            ui.update()
            ui.draw()
            ui.clock.tick(ui.target_fps)
    finally:
        ui.close()
