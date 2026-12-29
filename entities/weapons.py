from dataclasses import dataclass
from typing import Tuple
from settings import CYAN, YELLOW, ORANGE, MAGENTA


@dataclass(frozen=True)
class Weapon:
    name: str
    slot: int
    fire_rate: float           # Seconds between shots
    damage: int
    speed: float               # Pixels per second
    color: Tuple[int, int, int]
    spread_angles: Tuple[float, ...]
    sound_key: str
    heat_per_shot: float = 0.0
    piercing: bool = False
    is_laser: bool = False
    jitter: float = 0.0
    ejects_shell: bool = True


WEAPONS = {
    "RIFLE": Weapon("RIFLE", 1, 0.15, 1, 1080.0, CYAN, (0.0,), "rifle", heat_per_shot=0.0),
    "MACHINE GUN": Weapon("MACHINE GUN", 2, 0.08, 1, 1200.0, YELLOW, (0.0,), "mg", heat_per_shot=0.035, jitter=0.04),
    "SPREAD": Weapon("SPREAD", 3, 0.26, 1, 900.0, ORANGE, (-0.22, -0.11, 0.0, 0.11, 0.22), "spread", heat_per_shot=0.05),
    "LASER": Weapon("LASER", 4, 0.23, 3, 1380.0, MAGENTA, (0.0,), "laser", heat_per_shot=0.14, piercing=True, is_laser=True, ejects_shell=False),
}

SLOT_TO_WEAPON = {w.slot: name for name, w in WEAPONS.items()}