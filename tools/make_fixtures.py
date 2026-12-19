"""生成节拍跟踪模块（M5）的合成测试数据。

为什么需要它：真实挥手数据要等到 D4 采集，但 tempo 估计算法在 D5 就要先跑起来。
这里用可控的合成轨迹把「准不准、稳不稳」先钉住，之后再换真实数据回归。

产物（data/synthetic/）：
  beats_60bpm.npz / beats_80bpm.npz / beats_100bpm.npz
      t        (T,)   秒
      y        (N,T)  手腕归一化纵坐标（0=画面顶部）
      bpm_true float
      fps      int
      seed     int
  beat_edge_cases.npz
      t, y, fps, cases (N,), bpm_expected (N,)，bpm_expected = -1 表示"应当拒绝估计"

用法：
    .venv\\Scripts\\python.exe tools\\make_fixtures.py
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

FPS = 30
DURATION_S = 4.0
SEGMENTS_PER_BPM = 20
BPMS = (60, 80, 100)


def _time_axis(duration: float = DURATION_S, fps: int = FPS) -> np.ndarray:
    return np.arange(0.0, duration, 1.0 / fps, dtype=np.float64)


def _beat_wave(t: np.ndarray, bpm: float, rng: np.random.Generator, amplitude: float = 0.22) -> np.ndarray:
    """带轻微速度抖动与幅度调制的"指挥摆动"。"""
    f = bpm / 60.0
    # 速度抖动：把相位积分成一个缓慢漂移的瞬时频率
    drift = 1.0 + 0.01 * np.sin(2 * np.pi * 0.35 * t + rng.uniform(0, 2 * np.pi))
    phase = 2 * np.pi * f * np.cumsum(drift) / FPS + rng.uniform(0, 2 * np.pi)
    amp = amplitude * (0.90 + 0.18 * np.sin(2 * np.pi * 0.23 * t + rng.uniform(0, 2 * np.pi)))
    y = 0.5 + amp * np.cos(phase)
    y += rng.normal(0.0, 0.006, size=t.shape[0])      # 检测噪声
    return np.clip(y, 0.0, 1.0)


def make_bpm_set(bpm: float, n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    t = _time_axis()
    rows = [_beat_wave(t, bpm * rng.uniform(0.97, 1.03), rng) for _ in range(n)]
    return t, np.stack(rows).astype(np.float32)


def make_edge_cases(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回 (cases, y(N,T), bpm_expected(N,))；-1 表示应拒绝。"""
    t = _time_axis()
    rows: list[np.ndarray] = []
    cases: list[str] = []
    expected: list[float] = []

    # 1) 完全静止：估计算法应当返回 None
    rows.append(np.full_like(t, 0.5) + rng.normal(0, 0.002, t.shape[0]))
    cases.append("static")
    expected.append(-1.0)

    # 2) 80 BPM + 一次巨大尖刺：中位数应当扛住
    y = _beat_wave(t, 80.0, rng)
    y[len(y) // 2] = 0.02
    rows.append(y)
    cases.append("single_outlier")
    expected.append(80.0)

    # 3) 80 BPM 但每 3 拍缺一拍：峰值变稀，仍应接近 80
    y = _beat_wave(t, 80.0, rng)
    beat_times = np.arange(0.0, DURATION_S, 60.0 / 80.0)
    for i, bt in enumerate(beat_times):
        if i % 3 == 0:
            idx = int(round(bt * FPS))
            y[max(0, idx - 1) : idx + 2] = 0.5
    rows.append(y)
    cases.append("missing_beats")
    expected.append(80.0)

    # 4) 速度从 60 漂移到 90：估计值应落在区间内
    f0, f1 = 60.0, 90.0
    f = np.linspace(f0, f1, t.shape[0]) / 60.0
    phase = 2 * np.pi * np.cumsum(f) / FPS
    y = 0.5 + 0.22 * np.cos(phase) + rng.normal(0, 0.006, t.shape[0])
    rows.append(np.clip(y, 0, 1))
    cases.append("tempo_drift")
    expected.append(75.0)

    return np.array(cases), np.stack(rows).astype(np.float32), np.array(expected, dtype=np.float32)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parents[1] / "data" / "synthetic"))
    ap.add_argument("--seed", type=int, default=20261212)
    args = ap.parse_args()

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(args.seed)

    for bpm in BPMS:
        t, y = make_bpm_set(float(bpm), SEGMENTS_PER_BPM, rng)
        path = out / f"beats_{bpm}bpm.npz"
        np.savez_compressed(path, t=t, y=y, bpm_true=np.float32(bpm), fps=np.int32(FPS), seed=np.int32(args.seed))
        print(f"{path.name}: t{ t.shape } y{ y.shape } bpm={bpm}")

    cases, y, expected = make_edge_cases(rng)
    path = out / "beat_edge_cases.npz"
    np.savez_compressed(path, t=_time_axis(), y=y, fps=np.int32(FPS), cases=cases, bpm_expected=expected)
    print(f"{path.name}: " + ", ".join(f"{c}({e:g})" for c, e in zip(cases, expected)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
