# Single Grasshopper — Vicsek Model (Three.js-ready)

This version keeps the user's procedural SimPy style: JSON configuration, function-based behavior, `yield env.timeout`, and a separate optional Matplotlib `show_live_simulation` function.

##  How to Install and run

```bash
pip install -r requirements.txt
python grasshopper_simulation.py
```

To also display the original Python animation, run:

```bash
python grasshopper_simulation.py --visualize
```

## Three.js data interface

`output/grasshopper_states.json` has `parameters` (field size, speed, time step, noise, etc.) and an ordered `states` array. Each state contains `step`, `time`, `x`, `y`, `velocity_x`, `velocity_y`, `speed`, `direction_degrees`, and `angular_noise_degrees`.

Python uses a horizontal 2D XY crop plane. For a standard Three.js ground plane, map Python `x` to Three.js `x`, Python `y` to Three.js `z`, and use Three.js `y=0` as height. These are *data exports*, not a Three.js renderer or server. In a future Three.js app, load the JSON via a served URL and update mesh positions at the desired animation rate. Do not use `fetch` on an arbitrary local file URL; run a local server or bundle the data.