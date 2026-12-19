"""T0 音频后端能力探测：三条播放路径各有一项可用性验证。

为什么单独做一个脚本：
  - T0 的验收要求"三个后端至少一个能出声"，但"能出声"要分开验证：
    FluidSynth 实时合成、预渲染分轨（Prebaked 路径）、sounddevice 直接播放（Sine 路径）。
  - 这个脚本只验证**环境能力**，不实现业务后端；
    Codex 在 T6/T7 实现的 `ma.audio.backends.*` 必须覆盖这里验证过的能力。

用法：
    .venv\\Scripts\\python.exe tools\\audio_probe.py
    .venv\\Scripts\\python.exe tools\\audio_probe.py --play    # 实际播放 0.25s 测试音
输出：
    outputs/audio_probe.json（过程结论），退出码 0 = 三项全部可用。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from env_check import _patch_find_library, suppress_native_stderr  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DLL_DIR = ROOT / "assets" / "dll" / "bin"
SF2 = ROOT / "assets" / "sf" / "FluidR3_GM.sf2"
SCORE_MID = ROOT / "assets" / "score" / "theme.mid"
OUT_JSON = ROOT / "outputs" / "audio_probe.json"


def check_fluidsynth() -> tuple[bool, str]:
    _patch_find_library()
    import fluidsynth

    synth = fluidsynth.Synth(samplerate=48000.0, gain=0.5)
    try:
        sfid = synth.sfload(str(SF2))
        synth.program_select(0, sfid, 0, 48)  # strings
        synth.noteon(0, 60, 100)
        time.sleep(0.15)
        buf = synth.get_samples(4096)
        peak = int(np.abs(np.frombuffer(buf, dtype=np.int16)).max())
        synth.noteoff(0, 60)
        if peak == 0:
            return False, "合成器无输出 (peak=0)"
        return True, f"实时合成正常，DSP 峰值 {peak}"
    finally:
        synth.delete()


def check_prebaked() -> tuple[bool, str]:
    """验证"预渲染分轨"路径：fluidsynth CLI 离线渲染 MIDI → WAV。"""
    exe = DLL_DIR / "fluidsynth.exe"
    if not exe.exists():
        return False, f"缺少 {exe}"
    if not SCORE_MID.exists():
        return False, f"缺少曲谱 {SCORE_MID}"
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "prebaked.wav"
        cmd = [
            str(exe), "-ni", "-g", "0.8",
            "-F", str(out), "-T", "wav", "-r", "48000",
            str(SF2), str(SCORE_MID),
        ]
        cp = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        if cp.returncode != 0:
            return False, f"渲染失败 exit={cp.returncode}: {cp.stderr.strip()[:200]}"
        if not out.exists() or out.stat().st_size == 0:
            return False, "渲染未生成 WAV"
        with wave.open(str(out), "rb") as w:
            frames = w.getnframes()
            sr = w.getframerate()
            data = np.frombuffer(w.readframes(frames), dtype=np.int16)
        peak = int(np.abs(data).max())
        if peak == 0:
            return False, "渲染出的 WAV 是静音"
        return True, f"离线渲染 {frames/sr:.2f}s @ {sr}Hz，峰值 {peak}"


def check_sine(play: bool) -> tuple[bool, str]:
    """验证"最后兜底"路径：numpy 生成波形 + sounddevice 直接播放。"""
    import sounddevice as sd

    sr = 48000
    t = np.arange(int(0.25 * sr)) / sr
    wave_data = 0.15 * np.sin(2 * np.pi * 440 * t).astype(np.float32)
    info = sd.query_devices(kind="output")
    sd.check_output_settings(device=None, samplerate=sr, channels=2, dtype="float32")
    if play:
        stereo = np.stack([wave_data, wave_data], axis=1)
        sd.play(stereo, sr)
        sd.wait()
        return True, f"440Hz 测试音已播放（{info['name']}）"
    return True, f"输出设备可用（{info['name']}；加 --play 可实际试听）"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--play", action="store_true", help="实际播放测试音")
    args = ap.parse_args()

    results: dict[str, dict] = {}
    for name, fn in (
        ("fluidsynth", check_fluidsynth),
        ("prebaked", check_prebaked),
        ("sine", lambda: check_sine(args.play)),
    ):
        try:
            ok, detail = fn()
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results[name] = {"ok": ok, "detail": detail}
        print((" OK " if ok else "FAIL") + f"  {name:<10} {detail}")

    all_ok = all(v["ok"] for v in results.values())
    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    OUT_JSON.write_text(
        json.dumps(
            {
                "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                "python": sys.version.split()[0],
                "results": results,
                "all_ok": all_ok,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"\n结果已写入 {OUT_JSON}")
    print("全部可用" if all_ok else "存在不可用项，请按上方 FAIL 排查")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
