# Contra: Operation Red Falcon (2D)

I wanted to see how far I could push a classic Contra-style run-and-gun game using nothing but pure Python and Pygame—no downloaded sprites, no external audio files, and no game engine bloat. 

Everything you see and hear in this game (the glowing bullets, particle explosions, animated characters, parallax backgrounds, and retro sound effects) is generated directly in code inside a single Python file.

## What's Inside
* **2 Full Stages:** Start in the Galuga Jungle Outpost and fight your way into the biomechanical Alien Lair.
* **Classic Contra Arsenal:** Pick up **Machine Gun (M)**, **Spread Gun (S)**, and **Piercing Laser (L)** pods along the way.
* **Modernized Controls:** Full 360° mouse aiming paired with keyboard movement and a tactical dash (with brief invincibility frames).
* **Synthesized Retro Audio:** Gunfire, explosions, and power-up chimes generated on the fly with Python's `array` module and `pygame.mixer`.
* **Live HQ Comms:** Story transmissions inspired by the original 1987 Contra lore as you progress toward the Red Falcon bosses.

## Controls
* **A / D** — Move left / right
* **W / Space** — Jump
* **Left Shift** — Tactical Dash
* **Mouse** — 360° Aim
* **Left Click (Hold)** — Shoot
* **M** — Mute / Unmute audio
* **Enter** — Deploy / Next Stage / Retry
* **Esc** — Quit

## How to Run
1. Clone the repo:
   ```bash
   git clone [https://github.com/adityarana1712/contra-red-falcon-2d.git](https://github.com/adityarana1712/contra-red-falcon-2d.git)
   cd contra-red-falcon-2d

2. Install Pygame:

    ```bash
    python -m pip install pygame-ce

3. Run the game:

    ```bash
    python contra_2d.py