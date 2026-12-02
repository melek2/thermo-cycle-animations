# Thermodynamic Cycle Animations

Animated teaching aids for four thermodynamic cycles. Each animation shows the hardware and the property diagrams moving together, so students can connect what the machine is doing to where the state is on the diagram.

| Cycle | Hardware view | Diagrams | Working fluid model |
|---|---|---|---|
| Otto | piston and cylinder with spark plug | P-v, T-s | ideal-gas air, specific heats vary with temperature |
| Diesel | piston and cylinder with fuel injector | P-v, T-s | ideal gas, constant specific heats (cold air-standard) |
| Rankine | pump, boiler, turbine, condenser loop | T-s, P-v (log axes) | water, IAPWS-IF97 |
| Vapor-compression refrigeration | compressor, condenser, valve, evaporator loop | T-s, P-h | R-134a, CoolProp |

The default inputs are the problems of MAE 11 Homework 8: H8.1 (Rankine), H8.4 (Otto), H8.5 (Diesel) and H8.6 (refrigeration, with an 85 % efficient compressor).

## Use it in class

Open `index.html` in a browser (double-click it). No server and no internet connection are needed.

- Pick a cycle with the tabs or keys `1` to `4`.
- The caption under the animation says in plain words what is happening right now. Click a process to jump to it, or use the up and down arrow keys.
- Tick "Pause after each process" (key `P`) to have the animation stop at the end of every process, so you can talk before pressing `Space` to continue.
- Pause with `Space`, step one frame at a time with the left and right arrow keys, and slow down to 0.5× or 0.25×.
- "Where the energy goes" shows the energy balance of the cycle as two bars.
- Press `F` for full screen when projecting.
- Each cycle comes with its assumptions, key relations, the numbers used, and discussion questions.
- "Download GIF" gives the looping GIF for slides.

## Repository layout

```
index.html                 the teaching page
animations/                the GIFs, plus MP4 and WebM copies that the page plays
scripts/                   one Python script per cycle, and generate_all.py
requirements.txt           Python packages needed to regenerate
```

## Change the numbers

Each script has its inputs as plain variables at the top (compression ratio, pressures, temperatures, refrigerant, frame counts). Edit them, then rebuild.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python scripts/generate_all.py            # all four cycles
python scripts/generate_all.py rankine    # just one
```

`generate_all.py` writes the GIFs into `animations/`. If `ffmpeg` is installed (`brew install ffmpeg`), it also rebuilds the MP4 and WebM files; without it the page falls back to the GIFs.

The numbers shown in the text panels of `index.html` (inputs, state table, results) are stored in the `CYCLES` list near the top of its script block. If you change a cycle's inputs, update those entries to match; each script prints its states and results when it runs. If you change `frames_by_process` in a script, update the matching `frames` entry so that clicking a process still jumps to the right place. The `balance` and `takeaway` entries hold the numbers for the energy bars.

## Modeling notes

- Otto uses air-standard analysis with variable specific heats: u(T) and s°(T) for air are tabulated from CoolProp at low pressure, which plays the role of the ideal-gas air table. The table stops near 2000 K, so very large heat inputs are rejected with a message. The script also prints mean effective pressure, work per cylinder and engine power from the bore, stroke, cylinder count and speed.
- Diesel is cold-air-standard and is fixed by state 1 and the peak state 3; the compression and cutoff ratios are computed from them.
- Piston strokes are eased in time for a natural look; the state path itself is exact. The Diesel P-v diagram has a zoom inset because the constant-pressure leg is short at a compression ratio of 22.
- Rankine: the pump temperature rise on the T-s diagram is deliberately stretched so that it is visible (the true rise is a fraction of a kelvin). The plot is labeled "3 → 4 not to scale". All printed property values are true values.
- Refrigeration: enthalpy and entropy use the ASHRAE reference state (zero for saturated liquid at −40 °C). The throttling leg is dashed because it is irreversible. With a compressor efficiency below 1, the isentropic exit 2s is shown with a thin dashed line.
- Property values come from IAPWS-IF97 and CoolProp, so they can differ slightly from hand solutions that read printed tables (most visibly the R-134a enthalpies).
- In the two plant animations the state changes only while the dot is inside a component and holds in the connecting pipes.
