import math
import random
from array import array
import pygame
from settings import SAMPLE_RATE


class SoundFX:
    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(SAMPLE_RATE, -16, 1, 512)
            self.enabled = True
            self._build_all()
        except Exception:
            self.enabled = False

    def _make_sound(self, samples):
        buf = array("h", (max(-32767, min(32767, int(s * 32767))) for s in samples))
        return pygame.mixer.Sound(buffer=buf)

    def _sweep(self, duration, f_start, f_end, vol=0.25, wave="square"):
        n = int(SAMPLE_RATE * duration)
        phase, out = 0.0, []
        for i in range(n):
            t = i / n
            freq = f_start + (f_end - f_start) * t
            phase += 2 * math.pi * freq / SAMPLE_RATE
            if wave == "square":
                val = 1.0 if math.sin(phase) >= 0 else -1.0
            elif wave == "saw":
                val = 2.0 * ((phase / (2 * math.pi)) % 1.0) - 1.0
            else:
                val = math.sin(phase)
            out.append(val * ((1.0 - t) ** 1.4) * vol)
        return self._make_sound(out)

    def _noise(self, duration, vol=0.3, decay=1.8, rumble=False):
        n = int(SAMPLE_RATE * duration)
        out, last = [], 0.0
        for i in range(n):
            t = i / n
            raw = random.uniform(-1.0, 1.0)
            if rumble:
                last = last * 0.82 + raw * 0.18
                val = last * 2.2
            else:
                val = raw
            out.append(val * ((1.0 - t) ** decay) * vol)
        return self._make_sound(out)

    def _arpeggio(self, notes, note_dur=0.065, vol=0.22):
        out = []
        for freq in notes:
            n = int(SAMPLE_RATE * note_dur)
            for i in range(n):
                t = i / n
                val = 1.0 if math.sin(2 * math.pi * freq * i / SAMPLE_RATE) >= 0 else -1.0
                out.append(val * (1.0 - t * 0.4) * vol)
        return self._make_sound(out)

    def _build_all(self):
        self.sounds["rifle"] = self._sweep(0.09, 760, 180, 0.18, "square")
        self.sounds["mg"] = self._sweep(0.06, 980, 260, 0.14, "square")
        self.sounds["spread"] = self._sweep(0.13, 440, 95, 0.22, "saw")
        self.sounds["laser"] = self._sweep(0.18, 1500, 320, 0.20, "saw")
        self.sounds["hit"] = self._noise(0.07, 0.20, 2.5, rumble=False)
        self.sounds["explosion"] = self._noise(0.32, 0.35, 1.6, rumble=True)
        self.sounds["boss_boom"] = self._noise(0.65, 0.42, 1.3, rumble=True)
        self.sounds["dash"] = self._noise(0.12, 0.16, 2.0, rumble=False)
        self.sounds["powerup"] = self._arpeggio([523, 659, 784, 1046], 0.06, 0.20)
        self.sounds["stage_clear"] = self._arpeggio([523, 659, 784, 659, 1046], 0.09, 0.22)
        self.sounds["hurt"] = self._sweep(0.20, 220, 65, 0.30, "saw")

    def play(self, name):
        if self.enabled and not self.muted and name in self.sounds:
            self.sounds[name].play()


sfx = SoundFX()