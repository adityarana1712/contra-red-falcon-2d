# Contra: Operation Red Falcon (HD 2D) — Build 2.2

A modular run-and-gun shooter in Python and `pygame-ce` with zero external sprite sheets or audio files—procedural textures, real-time 2D lighting, synthesized retro audio, JSON stages, grenades, weapon heat, checkpoints, and local save persistence.

## Project Structure
```text
contra_2d/
├── main.py
├── README.md
├── requirements.txt
├── settings.py
├── entities/
│   ├── enemies.py
│   ├── player.py
│   ├── projectiles.py
│   └── weapons.py
├── systems/
│   ├── audio.py
│   ├── effects.py
│   ├── level_loader.py
│   ├── lighting.py
│   └── save_system.py
└── levels/
    ├── stage1.json
    ├── stage2.json
    └── stage3.json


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