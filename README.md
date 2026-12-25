# Contra: Operation Red Falcon (HD 2D) — Build 2.1

I wanted to see how far I could push a classic Contra-style run-and-gun game using pure Python and Pygame—no downloaded sprites, no external audio files, and no heavy game engine.

After starting as a single-file prototype, Build 2.1 reflects the refactored modular architecture under `E:\Projects\contra_2d` (with `main.py`, `settings.py`, `entities/`, `systems/`, and `levels/`), keeping all procedural textures, real-time lighting, and synthesized sound effects generated directly in code.

## What's Inside
- **Real-Time 2D Dynamic Lighting:** A quarter-res lightmap (`BLEND_RGB_MULT`) gives the jungle and alien lair real darkness, while muzzle flashes, bullets, grenades, explosions, and boss cores dynamically light up the world around them.
- **Procedural Textures & Atmosphere:** Pre-baked metallic/stone grain, moss, swaying jungle vines, veined alien plating, rolling mist, rain splashes, lightning flashes, and wet ground reflections.
- **2 Full Stages (JSON-Driven):** Fight through the Galuga Jungle Outpost and breach the biomechanical Alien Lair (`levels/stage1.json` and `levels/stage2.json`), complete with auto-turrets, flying bio-drones, telegraphed attacks, and two boss fights.
- **Classic Contra Arsenal + Grenades:** Pick up **Machine Gun (M)**, **Spread Gun (S)**, and **Piercing Laser (L)** pods along the way, and throw bouncing plasma grenades on cooldown.
- **Tighter Game Feel & Physics:** Delta-time (`dt`) movement, `Vector2` sub-pixel positioning, coyote time, jump buffering, hitstop impact freeze, 360° mouse aiming, tactical dash with invincibility frames, floating damage numbers, and scaled fullscreen support.
- **Local Save Persistence:** Tracks best score, highest stage, total kills, and runs locally in `saves/highscores.json`.
- **Synthesized Retro Audio:** Gunfire, explosions, and chimes generated on the fly with Python's `array` module and `pygame.mixer`.

## Project Structure
```text
contra_2d/
├── main.py
├── settings.py
├── entities/
│   ├── player.py
│   ├── enemies.py
│   ├── projectiles.py
│   └── weapons.py
├── systems/
│   ├── audio.py
│   ├── lighting.py
│   ├── effects.py
│   ├── level_loader.py
│   └── save_system.py
└── levels/
    ├── stage1.json
    └── stage2.json


Controls
A / D — Move left / right

W / Space — Jump

Left Shift — Tactical Dash

E / Right Click — Throw Grenade

Mouse — 360° Aim

Left Click (Hold) — Shoot

P — Pause / Resume

F11 — Toggle Fullscreen / Windowed

M — Mute / Unmute audio

Enter — Deploy / Next Stage / Retry

Esc — Quit

How to Run
Clone the repo:

Bash
git clone [https://github.com/adityarana1712/contra-red-falcon-2d.git](https://github.com/adityarana1712/contra-red-falcon-2d.git)
cd contra-red-falcon-2d
Install Pygame CE:

Bash
python -m pip install pygame-ce
Run the game from the project root:

Bash
python main.py