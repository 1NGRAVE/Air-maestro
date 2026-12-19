import argparse
from pathlib import Path
from .config import APP, setup_log


def main():
    parser = argparse.ArgumentParser(description='空手指挥家 · Air Maestro')
    source = parser.add_mutually_exclusive_group()
    source.add_argument('--video', type=Path, help='使用本地视频')
    source.add_argument('--replay', type=Path, help='回放 JSONL 演奏记录')
    source.add_argument('--no-camera', action='store_true', help='纯键盘模式')
    parser.add_argument('--fullscreen',action='store_true',help='以全屏投影模式启动')
    parser.add_argument('--duet', action='store_true', help='左右分区合作指挥')
    parser.add_argument('--backend', choices=APP['audio']['backend_priority'])
    parser.add_argument('--lock-hand', choices=['left','right','auto'], default=APP['demo']['lock_hand'])
    parser.add_argument('--debug', action='store_true', default=APP['app']['debug_default'])
    parser.add_argument('--profile', default='default', help='校准档案名')
    args = parser.parse_args()
    setup_log()
    # Call before importing OpenCV/SDL, which may claim system DPI awareness.
    import sys
    if sys.platform=='win32':
        import ctypes
        try:
            ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
        except AttributeError:
            ctypes.windll.user32.SetProcessDPIAware()
    from .ui.app import run
    run(args)


if __name__ == '__main__':
    main()
