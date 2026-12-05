from dataclasses import dataclass
from typing import Tuple
from settings import CYAN, YELLOW, ORANGE, MAGENTA


@dataclass(frozen=True)
class Weapon:
    name: str
    fire_rate: float           # Seconds between shots
    damage: int
    speed: float               # Pixels per second
    color: Tuple[int, int, int]
    spread_angles: Tuple[float, ...]
    sound_key: str
    piercing: bool = False
    is_laser: bool = False
    jitter: float = 0.0
    ejects_shell: bool = True


WEAPONS = {
    "RIFLE": Weapon("RIFLE", 0.15, 1, 1080.0, CYAN, (0.0,), "rifle"),
    "MACHINE GUN": Weapon("MACHINE GUN", 0.08, 1, 1200.0, YELLOW, (0.0,), "mg", jitter=0.04),
    "SPREAD": Weapon("SPREAD", 0.26, 1, 900.0, ORANGE, (-0.22, -0.11, 0.0, 0.11, 0.22), "spread"),
    "LASER": Weapon("LASER", 0.23, 3, 1380.0, MAGENTA, (0.0,), "laser", piercing=True, is_laser=True, ejects_shell=False),
}