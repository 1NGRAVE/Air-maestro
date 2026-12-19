"""T0 环境自检：一口气验证「摄像头 / 手部关键点 / 音频合成 / 扬声器 / 训练环境」。

用法：
    .venv\\Scripts\\python.exe tools\\env_check.py          # 静态检查，不出声
    .venv\\Scripts\\python.exe tools\\env_check.py --tone   # 额外播放 0.3s 测试音
    .venv\\Scripts\\python.exe tools\\env_check.py --no-camera

约定：退出码 0 = 全部通过（SKIP 不算失败），1 = 至少一项 FAIL。
"""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import ctypes.util
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DLL_DIR = ROOT / "assets" / "dll" / "bin"
SF2 = ROOT / "assets" / "sf" / "FluidR3_GM.sf2"
GESTURE_MODEL = ROOT / "assets" / "models" / "gesture_recognizer.task"

RESULTS: list[tuple[str, str, str]] = []


def record(name: str, status: str, detail: str = "") -> None:
    RESULTS.append((name, status, detail))
    tag = {"OK": "[ OK ]", "SKIP": "[SKIP]", "FAIL": "[FAIL]"}[status]
    print(f"{tag} {name}" + (f" — {detail}" if detail else ""))


def attempt(name: str, fn, optional: bool = False) -> None:
    try:
        detail = fn()
        record(name, "OK", detail or "")
    except Exception as exc:  # noqa: BLE001 - 自检脚本需要捕获一切
        record(name, "SKIP" if optional else "FAIL", f"{type(exc).__name__}: {exc}")


@contextlib.contextmanager
def suppress_native_stderr():
    """MediaPipe 的 LiteRT 直接写 fd 2，Python 层关不掉；这里临时把 fd 2 指向空设备。"""
    saved = os.dup(2)
    devnull = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull, 2)
        yield
    finally:
        os.dup2(saved, 2)
        os.close(devnull)
        os.close(saved)


def _patch_find_library() -> None:
    """pyfluidsynth 1.4.0 不会扫描 add_dll_directory，必须替它找 DLL。"""
    if not DLL_DIR.is_dir():
        return
    os.add_dll_directory(str(DLL_DIR))
    original = ctypes.util.find_library

    def patched(name: str):
        for candidate in (name, f"{name}-3", f"{name}-2"):
            path = DLL_DIR / f"{candidate}.dll"
            if path.exists():
                return str(path)
        return original(name)

    ctypes.util.find_library = patched  # type: ignore[assignment]


def check_python() -> str:
    return f"{sys.version.split()[0]} @ {sys.executable}"


def check_imports() -> str:
    import cv2
    import mido
    import numpy
    import yaml

    return (
        f"numpy {numpy.__version__} / cv2 {cv2.__version__} / "
        f"mido {getattr(mido, '__version__', '?')} / yaml {yaml.__version__}"
    )


def check_mediapipe_version() -> str:
    import mediapipe as mp

    has_solutions = hasattr(mp, "solutions")
    return f"{mp.__version__} (legacy solutions: {has_solutions})"


def check_gesture_model() -> str:
    if not GESTURE_MODEL.exists():
        raise FileNotFoundError(GESTURE_MODEL)
    import mediapipe as mp
    import numpy as np
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision

    options = vision.GestureRecognizerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=str(GESTURE_MODEL)),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_tracking_confidence=0.5,
        min_hand_presence_confidence=0.5,
    )
    with suppress_native_stderr():
        recognizer = vision.GestureRecognizer.create_from_options(options)
        blank = np.zeros((480, 640, 3), dtype=np.uint8)
        image = mp.Image(image_format=mp.ImageFormat.SRGB, data=blank)
        t0 = time.perf_counter()
        for i in range(5):
            recognizer.recognize_for_video(image, int(t0 * 1000) + i * 33)
        ms = (time.perf_counter() - t0) / 5 * 1000
        recognizer.close()
    return f"模型加载+5帧 {ms:.1f} ms/帧（空白图，无手属正常）"


def check_camera() -> str:
    import cv2

    for backend, label in ((cv2.CAP_DSHOW, "DSHOW"), (0, "DEFAULT")):
        cap = cv2.VideoCapture(0, backend)
        if cap.isOpened():
            ok, frame = cap.read()
            cap.release()
            if ok and frame is not None:
                return f"{label} 打开成功，帧 {frame.shape[1]}x{frame.shape[0]}"
        cap.release()
    raise RuntimeError("无法打开摄像头 (index=0)")


def check_pygame() -> str:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame

    pygame.init()
    pygame.display.set_mode((320, 180))
    font_path = "C:/Windows/Fonts/msyh.ttc"
    font = pygame.font.Font(font_path, 24)
    size = font.render("自检 ABC", True, (255, 255, 255)).get_size()
    pygame.quit()
    return f"pygame {pygame.version.ver}，中文渲染 {size}"


def check_soundfont() -> str:
    if not SF2.exists():
        raise FileNotFoundError(SF2)
    return f"{SF2.name} {SF2.stat().st_size / 1024 / 1024:.1f} MB"


def check_fluidsynth() -> str:
    _patch_find_library()
    import fluidsynth

    synth = fluidsynth.Synth(samplerate=48000.0, gain=0.5)
    try:
        sfid = synth.sfload(str(SF2))
        synth.program_select(0, sfid, 0, 48)  # strings
        synth.noteon(0, 60, 100)
        time.sleep(0.1)
        buf = synth.get_samples(2048)
        import numpy as np

        peak = int(np.abs(np.frombuffer(buf, dtype=np.int16)).max())
        synth.noteoff(0, 60)
        if peak == 0:
            raise RuntimeError("合成器无输出（peak=0）")
        return f"合成正常，DSP 峰值 {peak}"
    finally:
        synth.delete()


def check_audio_out(play_tone: bool) -> str:
    import numpy as np
    import sounddevice as sd

    info = sd.query_devices(kind="output")
    if play_tone:
        sr = 48000
        t = np.arange(int(0.3 * sr)) / sr
        sd.play(0.15 * np.sin(2 * np.pi * 440 * t), sr)
        sd.wait()
        return f"{info['name']}（已播放 440Hz 测试音）"
    return f"{info['name']}（默认输出可用）"


def check_torch() -> str:
    import torch

    if not torch.cuda.is_available():
        return f"torch {torch.__version__}，CUDA 不可用（仅能 CPU 训练）"
    cap = torch.cuda.get_device_capability(0)
    return f"torch {torch.__version__}，{torch.cuda.get_device_name(0)} sm_{cap[0]}{cap[1]}"


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--tone", action="store_true", help="播放测试音")
    parser.add_argument("--no-camera", action="store_true", help="跳过摄像头")
    args = parser.parse_args()

    print(f"项目根目录: {ROOT}\n")
    attempt("Python", check_python)
    attempt("核心库", check_imports)
    attempt("MediaPipe 版本", check_mediapipe_version)
    attempt("手势识别模型（预训练 GestureRecognizer）", check_gesture_model)
    if args.no_camera:
        record("摄像头", "SKIP", "--no-camera")
    else:
        attempt("摄像头", check_camera)
    attempt("Pygame / 中文字体", check_pygame)
    attempt("SoundFont", check_soundfont)
    attempt("FluidSynth 合成", check_fluidsynth)
    attempt("扬声器输出", lambda: check_audio_out(args.tone))
    attempt("PyTorch / CUDA（可选，非必需）", check_torch, optional=True)

    failed = [r for r in RESULTS if r[1] == "FAIL"]
    skipped = [r for r in RESULTS if r[1] == "SKIP"]
    print(f"\n合计 {len(RESULTS)} 项：通过 {len(RESULTS) - len(failed) - len(skipped)}，跳过 {len(skipped)}，失败 {len(failed)}")
    if failed:
        print("失败项：" + "；".join(name for name, _, _ in failed))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
