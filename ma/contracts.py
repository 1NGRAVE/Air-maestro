"""Frozen interfaces from project plan §4. Gesture predictions travel separately."""
from dataclasses import dataclass
from typing import Protocol
import numpy as np


@dataclass(frozen=True)
class Hand:
    handedness: str
    score: float
    landmarks: np.ndarray
    wrist_px: tuple[float, float]
    palm_center: tuple[float, float]


@dataclass(frozen=True)
class HandFrame:
    t: float
    width: int
    height: int
    hands: list[Hand]


@dataclass
class ControlState:
    running: bool
    bpm: float
    bpm_target: float
    dynamics: float
    section_mask: int
    gesture: str
    gesture_conf: float
    gesture_age: float
    beat_phase: float
    beat_index: int


@dataclass(frozen=True)
class Note:
    part: str
    pitch: int
    beat: float
    dur: float
    vel: int


@dataclass(frozen=True)
class MusicScore:
    name: str
    bpm_ref: float
    beats_per_bar: int
    bars: int
    notes: list[Note]
    loop: bool


class AudioBackend(Protocol):
    name: str
    def note_on(self, part: str, pitch: int, vel: int) -> None: ...
    def note_off(self, part: str, pitch: int) -> None: ...
    def set_part_gain(self, part: str, gain: float) -> None: ...
    def set_master_gain(self, gain: float) -> None: ...
    def all_notes_off(self) -> None: ...
    def clock(self) -> float: ...
    def close(self) -> None: ...
