"""生成 8 小节六声部主题（原创旋律，I–V–vi–IV），输出 MIDI 与 JSON。

设计意图：
  * 8 小节 = 两个 4 小节乐句，方便循环与"逐层加声部"的演示；
  * 弦乐从第 1 小节就有，木管前四小节轻答，第 5 小节展开——这样"声部提示"手势有东西可演示；
  * 铜管走长音和声，打击只打强拍，保证低速度下也不糊。

用法：
    .venv\\Scripts\\python.exe tools\\make_score.py
    .venv\\Scripts\\python.exe tools\\make_score.py --out-dir assets/score --bpm 80
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import mido

# ---------------------------------------------------------------- 曲谱数据
BPM_REF = 80.0
BEATS_PER_BAR = 4
BARS = 8
TICKS_PER_BEAT = 480

# 每小节的和弦（用于和声与铜管长音）
CHORDS = [
    ("C", [48, 55, 64]),
    ("G", [43, 50, 59]),
    ("Am", [45, 52, 60]),
    ("F", [41, 48, 57]),
    ("C", [48, 55, 64]),
    ("G", [43, 50, 59]),
    ("F", [41, 48, 57]),
    ("C", [48, 55, 64]),
]

# 弦乐：主旋律 (beat_in_bar, pitch, dur)
MELODY = [
    [(0.0, 64, 1.0), (1.0, 67, 1.0), (2.0, 72, 1.5), (3.5, 71, 0.5)],
    [(0.0, 74, 1.0), (1.0, 71, 1.0), (2.0, 67, 1.0), (3.0, 69, 1.0)],
    [(0.0, 72, 1.0), (1.0, 76, 1.0), (2.0, 69, 2.0)],
    [(0.0, 77, 1.0), (1.0, 76, 1.0), (2.0, 74, 1.0), (3.0, 72, 1.0)],
    [(0.0, 64, 1.0), (1.0, 67, 1.0), (2.0, 72, 1.5), (3.5, 71, 0.5)],
    [(0.0, 74, 1.0), (1.0, 71, 1.0), (2.0, 67, 1.0), (3.0, 69, 1.0)],
    [(0.0, 69, 1.0), (1.0, 72, 1.0), (2.0, 77, 2.0)],
    [(0.0, 76, 2.0), (2.0, 72, 2.0)],
]

# 木管：每小节都有短句，第五小节展开为八分音符琶音
WOODWIND_ARPEGGIOS = {
    4: [72, 76, 79, 84, 79, 76, 79, 84],
    5: [71, 74, 79, 83, 79, 74, 79, 83],
    6: [69, 72, 77, 81, 77, 72, 77, 81],
}

# 打击：定音鼓（GM program 47 是旋律音色，用音高 36=C2 / 43=G2）
PERCUSSION = [
    [(0.0, 36, 1.0)],
    [(0.0, 36, 1.0)],
    [(0.0, 36, 1.0)],
    [(0.0, 36, 1.0)],
    [(0.0, 36, 0.5), (2.0, 36, 0.5), (3.0, 43, 0.5)],
    [(0.0, 36, 0.5), (2.0, 36, 0.5), (3.0, 43, 0.5)],
    [(0.0, 36, 0.5), (2.0, 36, 0.5), (3.0, 43, 0.5)],
    [(0.0, 36, 2.0)],
]

PARTS = {
    "strings": {"name": "弦乐", "channel": 0, "program": 48},
    "woodwind": {"name": "木管", "channel": 1, "program": 73},
    "brass": {"name": "铜管", "channel": 2, "program": 56},
    "percussion": {"name": "打击", "channel": 3, "program": 47},
    "piano": {"name": "钢琴", "channel": 4, "program": 0},
    "bass": {"name": "贝斯", "channel": 5, "program": 32},
}


def build_notes() -> list[dict]:
    notes: list[dict] = []
    for bar in range(BARS):
        base = bar * BEATS_PER_BAR

        for beat, pitch, dur in MELODY[bar]:
            notes.append(dict(part="strings", pitch=pitch, beat=base + beat, dur=dur, vel=92))

        if bar in WOODWIND_ARPEGGIOS:
            for i, pitch in enumerate(WOODWIND_ARPEGGIOS[bar]):
                notes.append(dict(part="woodwind", pitch=pitch, beat=base + i * 0.5, dur=0.45, vel=72))

        else:
            top = CHORDS[bar][1][2]+12
            for beat, pitch in [(0, top), (2,CHORDS[bar][1][1]+24)]:
                notes.append(dict(part="woodwind",pitch=pitch,beat=base+beat,dur=1.3,vel=63))

        # Clear quarter-note attacks make each change in conducting speed audible.
        root,fifth,third = CHORDS[bar][1]
        for beat,(pitch,vel) in enumerate(zip((root+12,third,fifth+12,third),(99,76,87,72))):
            notes.append(dict(part="piano",pitch=pitch,beat=base+beat,dur=.65,vel=vel))
            if beat in (1,3) and bar!=7:
                notes.append(dict(part="piano",pitch=root+12,beat=base+beat+.5,dur=.32,vel=52))
        for beat,pitch,vel in [(0,root-12,85),(2,fifth-12,76),(3.5,root-12,62)]:
            notes.append(dict(part="bass",pitch=pitch,beat=base+beat,dur=.42 if beat>3 else 1.42,vel=vel))

        vel = 56 if bar >= 4 else 48
        for pitch in CHORDS[bar][1]:
            notes.append(dict(part="brass", pitch=pitch, beat=float(base), dur=float(BEATS_PER_BAR), vel=vel))

        pvel = 90 if bar >= 4 else 78
        for beat, pitch, dur in PERCUSSION[bar]:
            notes.append(dict(part="percussion", pitch=pitch, beat=base + beat, dur=dur, vel=pvel))

    notes.sort(key=lambda n: (n["beat"], PARTS[n["part"]]["channel"], n["pitch"]))
    return notes


def validate(notes: list[dict]) -> None:
    total = BARS * BEATS_PER_BAR
    for n in notes:
        assert 0 <= n["beat"] < total, f"beat 越界: {n}"
        assert n["beat"] + n["dur"] <= total + 1e-6, f"note 越界: {n}"
        assert 0 <= n["pitch"] <= 127 and 1 <= n["vel"] <= 127, f"音高/力度非法: {n}"
        assert n["part"] in PARTS, f"未知声部: {n}"


def write_json(notes: list[dict], path: Path, bpm: float = BPM_REF) -> None:
    payload = {
        "name": "theme_8bars",
        "bpm_ref": bpm,
        "beats_per_bar": BEATS_PER_BAR,
        "bars": BARS,
        "total_beats": BARS * BEATS_PER_BAR,
        "loop": True,
        "parts": PARTS,
        "notes": [
            {
                "part": n["part"],
                "pitch": n["pitch"],
                "beat": round(n["beat"], 4),
                "dur": round(n["dur"], 4),
                "vel": n["vel"],
            }
            for n in notes
        ],
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def write_midi(notes: list[dict], path: Path, bpm: float = BPM_REF) -> None:
    mid = mido.MidiFile(type=1, ticks_per_beat=TICKS_PER_BEAT)
    meta = mido.MidiTrack()
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(bpm), time=0))
    meta.append(mido.MetaMessage("time_signature", numerator=BEATS_PER_BAR, denominator=4, time=0))
    meta.append(mido.MetaMessage("track_name", name="Air Maestro theme", time=0))
    mid.tracks.append(meta)

    for part, info in PARTS.items():
        track = mido.MidiTrack()
        track.append(mido.MetaMessage("track_name", name=part, time=0))
        track.append(
            mido.Message("program_change", channel=info["channel"], program=info["program"], time=0)
        )

        events: list[tuple[int, int, mido.Message]] = []
        for n in notes:
            if n["part"] != part:
                continue
            start = int(round(n["beat"] * TICKS_PER_BEAT))
            end = int(round((n["beat"] + n["dur"]) * TICKS_PER_BEAT))
            events.append((start, 1, mido.Message("note_on", channel=info["channel"], note=n["pitch"], velocity=n["vel"])))
            events.append((end, 0, mido.Message("note_off", channel=info["channel"], note=n["pitch"], velocity=0)))

        events.sort(key=lambda e: (e[0], e[1]))  # 同一 tick 先 off 后 on，避免粘音
        now = 0
        for tick, _, msg in events:
            msg.time = tick - now
            track.append(msg)
            now = tick

        track.append(mido.MetaMessage("end_of_track", time=0))
        mid.tracks.append(track)

    mid.save(str(path))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=str(Path(__file__).resolve().parents[1] / "assets" / "score"))
    ap.add_argument("--bpm", type=float, default=BPM_REF, help="仅写入 MIDI 的基准速度")
    args = ap.parse_args()

    bpm = args.bpm
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    notes = build_notes()
    validate(notes)

    write_json(notes, out / "theme.json", bpm)
    write_midi(notes, out / "theme.mid", bpm)

    print(f"输出目录: {out}")
    print(f"小节数 {BARS} / 每小节 {BEATS_PER_BAR} 拍 / 基准速度 {bpm} BPM")
    for part in PARTS:
        sub = [n for n in notes if n["part"] == part]
        if not sub:
            continue
        pitches = [n["pitch"] for n in sub]
        print(
            f"  {PARTS[part]['name']:<4} 音符 {len(sub):>3} 个，音域 {min(pitches)}–{max(pitches)}，"
            f"首次出现第 {int(min(n['beat'] for n in sub) // BEATS_PER_BAR) + 1} 小节"
        )
    print(f"合计 {len(notes)} 个音符 -> theme.mid / theme.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
