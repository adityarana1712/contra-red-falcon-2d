# Contra: Operation Red Falcon (HD 2D)

I wanted to see how far I could push a classic Contra-style run-and-gun game using pure Python and Pygame—no downloaded sprites, no external audio files, and no heavy game engine.

Everything you see and hear in this game—from the real-time 2D lighting and procedural textures to the retro sound effects—is generated directly in code inside a single Python file.

## What's Inside
* **Real-Time 2D Dynamic Lighting:** A quarter-res lightmap (`BLEND_RGB_MULT`) gives the jungle and alien lair real darkness, while muzzle flashes, bullets, explosions, and boss cores dynamically light up the world around them.
* **Procedural Textures & Atmosphere:** Pre-baked metallic/stone grain, moss, swaying jungle vines, veined alien plating, rolling mist, rain splashes, lightning flashes, and wet ground reflections.
* **2 Full Stages:** Fight through the Galuga Jungle Outpost and breach the biomechanical Alien Lair, complete with auto-turrets, flying bio-drones, and two boss fights.
* **Classic Contra Arsenal:** Pick up **Machine Gun (M)**, **Spread Gun (S)**, and **Piercing Laser (L)** pods along the way.
* **Modernized Controls:** 360° mouse aiming, keyboard movement, tactical dash with invincibility frames, floating damage numbers, and scaled fullscreen support.
* **Synthesized Retro Audio:** Gunfire, explosions, and chimes generated on the fly with Python's `array` module and `pygame.mixer`.

## Controls
* **A / D** — Move left / right
* **W / Space** — Jump
* **Left Shift** — Tactical Dash
* **Mouse** — 360° Aim
* **Left Click (Hold)** — Shoot
* **F11** — Toggle Fullscreen / Windowed
* **M** — Mute / Unmute audio
* **Enter** — Deploy / Next Stage / Retry
* **Esc** — Quit

## How to Run
1. Clone the repo:
   ```bash
   git clone [https://github.com/adityarana1712/contra-red-falcon-2d.git](https://github.com/adityarana1712/contra-red-falcon-2d.git)
   cd contra-red-falcon-2d