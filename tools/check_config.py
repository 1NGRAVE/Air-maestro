"""配置一致性检查：三份 YAML + 曲谱 JSON 是否自洽。

降级方案（v2）：不自训模型、不采集训练数据，手势来自 MediaPipe 预训练
GestureRecognizer；本脚本校验预训练类别与意图映射是否自洽。

为什么需要：这些配置是 Codex 的输入契约，改错一个字段（比如 intent_map 漏了一个类别）
会训练出/接出"模型对了但语义全错"的灾难，而且很难查。运行成本 0.1 秒，放 CI 里。

用法：
    .venv\\Scripts\\python.exe tools\\check_config.py
退出码 0 = 全部通过。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config"

PRETRAINED_CLASSES = [
    "None",
    "Closed_Fist",
    "Open_Palm",
    "Pointing_Up",
    "Thumb_Down",
    "Thumb_Up",
    "Victory",
    "ILoveYou",
]
REQUIRED_INTENTS = {"none", "prep", "downbeat", "cutoff", "cue", "tutti", "section_off"}
REQUIRED_ACTIONS = {"hold", "start", "stop", "section_on", "section_off", "sections_all", "none"}
KNOWN_BACKENDS = {"fluidsynth", "prebaked", "sine"}

errors: list[str] = []
checks = 0


def ok(cond: bool, msg: str) -> None:
    global checks
    checks += 1
    if not cond:
        errors.append(msg)


def main() -> int:
    timing = yaml.safe_load((CONFIG / "timing.yaml").read_text(encoding="utf-8"))
    mapping = yaml.safe_load((CONFIG / "mapping.yaml").read_text(encoding="utf-8"))
    app = yaml.safe_load((CONFIG / "app.yaml").read_text(encoding="utf-8"))

    # ---- timing
    ok(timing["tempo"]["min"] < timing["tempo"]["max"], "tempo.min 必须小于 tempo.max")
    ok(timing["tempo"]["rate_limit_bpm_per_s"] > 0, "rate_limit 必须为正")
    ok(timing["scheduler"]["tick_ms"] < timing["scheduler"]["lookahead_ms"],
       "tick 必须小于 lookahead，否则每拍永远来不及排")
    ok(timing["audio"]["blocksize"] > 0, "blocksize 非法")
    ok(timing["gesture"]["model_path"].endswith(".task"), "gesture.model_path 必须指向 .task 模型")
    ok(timing["gesture"]["max_num_hands"] in (1, 2), "max_num_hands 只能是 1 或 2")
    ok(timing["smooth"]["gesture_vote"] >= 1, "gesture_vote 至少为 1")

    # ---- mapping
    ok(mapping.get("version") == 2, "mapping.version 必须为 2（降级/预训练方案）")
    ok(mapping["source"]["type"] == "mediapipe_gesture_recognizer",
       "source.type 必须为 mediapipe_gesture_recognizer")
    ok(mapping["pretrained_classes"] == PRETRAINED_CLASSES,
       f"pretrained_classes 必须严格等于 {PRETRAINED_CLASSES}")
    intent_map = mapping["intent_map"]
    ok(set(intent_map) == set(PRETRAINED_CLASSES),
       f"intent_map 的键必须覆盖全部预训练类别，缺 {set(PRETRAINED_CLASSES) - set(intent_map)}")
    ok(set(intent_map.values()) <= REQUIRED_INTENTS,
       f"intent_map 含未知意图: {set(intent_map.values()) - REQUIRED_INTENTS}")
    ok(set(intent_map.values()) == {g for g in REQUIRED_INTENTS if g in mapping["gestures"]},
       "intent_map 映射到的意图必须都在 gestures 里定义")

    for name, spec in mapping["gestures"].items():
        ok("action" in spec, f"gesture {name} 缺少 action")
        ok(spec["action"] in REQUIRED_ACTIONS, f"gesture {name} 的 action 非法: {spec['action']}")
    for need in ("downbeat", "cutoff", "cue", "tutti", "section_off"):
        ok(need in mapping["gestures"], f"gestures 缺少意图 {need}")

    parts = mapping["parts"]
    channels = [p["channel"] for p in parts.values()]
    ok(len(set(channels)) == len(channels), "parts 的 MIDI 通道必须互不相同")
    for name, spec in parts.items():
        ok(0 <= spec["program"] <= 127, f"{name} 的 program 越界")
        ok(0 <= spec["channel"] <= 15, f"{name} 的 channel 越界")

    selector = mapping['selector']
    ok(len(selector['columns']) == 2 and len(selector['rows']) == 3 and len(parts) == 6,
       '中央选择器应为两列三排，曲谱应有六个声部')
    for key in ('rows','columns'):
        anchors=selector[key]
        ok(all(0 < anchor < 1 for anchor in anchors), '声部中心必须在画面内')
        ok(all(b-a > 2*selector['hysteresis'] for a,b in zip(anchors, anchors[1:])),
           '相邻中心间距必须大于两倍防抖距离')
    level = timing['dynamics']
    ok(0 < level['floor'] < 1, '最低音量须大于零')
    ok(0 < level['loud_y'] < level['quiet_y'] < 1, '手腕音量区间不合法')
    ok(timing['tempo']['rearm_s'] < 60/timing['tempo']['max'], '最快拍不可被防抖过滤')
    ok(timing['tempo']['reset_s'] > 60/timing['tempo']['min'], '最慢拍不可被超时过滤')

    zones = mapping["cue_zones"]
    ok(zones[0]["x_min"] == 0.0, "cue_zones 必须从 0.0 开始")
    ok(zones[-1]["x_max"] == 1.0, "cue_zones 必须到 1.0 结束")
    for a, b in zip(zones, zones[1:]):
        ok(abs(a["x_max"] - b["x_min"]) < 1e-9, f"cue_zones 在 {a['x_max']} 处不连续")
    for z in zones:
        ok(z["part"] in parts, f"cue_zone 指向不存在的声部 {z['part']}")

    for name in mapping["initial_sections"]:
        ok(name in parts, f"initial_sections 含未知声部 {name}")

    # ---- 模型文件存在
    ok((ROOT / mapping["source"]["model_path"]).exists(),
       f"手势模型不存在: {mapping['source']['model_path']}")

    # ---- app
    prio = app["audio"]["backend_priority"]
    ok(set(prio) <= KNOWN_BACKENDS, f"backend_priority 含未知后端: {set(prio) - KNOWN_BACKENDS}")
    ok(len(prio) == len(set(prio)), "backend_priority 有重复项")
    ok(app["score"]["json"].endswith(".json"), "score.json 路径异常")

    ok((timing['ui']['width'],timing['ui']['height'])==(1920,1080),'投影分辨率应为 1920×1080')
    ok(0<timing['camera']['min_fps']<=timing['camera']['fps'],'相机帧率配置无效')
    ok(0<mapping['gestures']['downbeat']['hold_s']<timing['smooth']['gesture_min_hold'],'起拍独立阈值无效')

    # ---- 曲谱
    score_path = ROOT / app["score"]["json"]
    ok(score_path.exists(), f"曲谱不存在: {score_path}")
    if score_path.exists():
        score = json.loads(score_path.read_text(encoding="utf-8"))
        ok(score["bars"] * score["beats_per_bar"] == score["total_beats"], "曲谱总拍数不一致")
        used = {n["part"] for n in score["notes"]}
        ok(used <= set(parts), f"曲谱用了未定义的声部: {used - set(parts)}")
        for n in score["notes"]:
            ok(0 <= n["beat"] < score["total_beats"], f"音符越界: {n}")
        ok(all(1 <= n["vel"] <= 127 for n in score["notes"]), "力度越界")
        for name in parts:
            ok(name in used, f"曲谱中声部 {name} 没有音符")

    print(f"检查 {checks} 项，失败 {len(errors)} 项")
    for e in errors:
        print("  ✗", e)
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
