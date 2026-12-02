"""Animated ideal (cold-air-standard) Diesel cycle: piston, P-v diagram and T-s diagram in sync.
Run:  python diesel_cycle_animation.py   ->  writes diesel_cycle.gif next to where you run it.
Needs numpy, matplotlib and pillow."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Rectangle

# ---------------- cycle inputs (edit these) ----------------
intake_pressure = 95.0               # kPa, state 1
intake_temperature = 300.0           # K, state 1
peak_pressure = 7200.0               # kPa, state 3 (end of heat addition)
peak_temperature = 2150.0            # K, state 3
gas_constant = 0.287                 # kJ/kg.K
cv = 0.718                           # kJ/kg.K, evaluated at 300 K
cp = 1.005                           # kJ/kg.K, evaluated at 300 K
specific_heat_ratio = cp / cv
frames_per_process = 30
frames_per_second = 15
output_path = "diesel_cycle.gif"

# ---------------- the four corner states ----------------
volume_bdc = gas_constant * intake_temperature / intake_pressure      # v1 = v4, m^3/kg
temperature_2 = intake_temperature * (peak_pressure / intake_pressure) ** ((specific_heat_ratio - 1) / specific_heat_ratio)   # isentropic, P2 = P3
volume_tdc = gas_constant * temperature_2 / peak_pressure             # v2
compression_ratio = volume_bdc / volume_tdc
temperature_3 = peak_temperature
volume_3 = gas_constant * temperature_3 / peak_pressure
cutoff_ratio = volume_3 / volume_tdc
heat_added = cp * (temperature_3 - temperature_2)                     # q_in, kJ/kg
temperature_4 = temperature_3 * (volume_3 / volume_bdc) ** (specific_heat_ratio - 1)
heat_rejected = cv * (temperature_4 - intake_temperature)
thermal_efficiency = 1 - heat_rejected / heat_added
mean_effective_pressure = (heat_added - heat_rejected) / (volume_bdc - volume_tdc)   # kPa

# ---------------- path through the cycle ----------------
points_per_frame = 10
points_per_process = frames_per_process * points_per_frame
linear_progress = np.linspace(0, 1, points_per_process, endpoint=False)
eased_progress = 0.5 * (1 - np.cos(np.pi * linear_progress))          # piston slows at the dead centers

compression_volume = volume_bdc + (volume_tdc - volume_bdc) * eased_progress
heat_addition_volume = volume_tdc + (volume_3 - volume_tdc) * linear_progress
expansion_volume = volume_3 + (volume_bdc - volume_3) * eased_progress
process_volumes = [
    compression_volume,
    heat_addition_volume,
    expansion_volume,
    np.full(points_per_process, volume_bdc),
]
process_temperatures = [
    intake_temperature * (volume_bdc / compression_volume) ** (specific_heat_ratio - 1),
    temperature_2 * heat_addition_volume / volume_tdc,
    temperature_3 * (volume_3 / expansion_volume) ** (specific_heat_ratio - 1),
    temperature_4 + (intake_temperature - temperature_4) * linear_progress,
]
volume = np.concatenate(process_volumes + [[volume_bdc]])              # close the loop at state 1
temperature = np.concatenate(process_temperatures + [[intake_temperature]])
pressure = gas_constant * temperature / volume
entropy = cv * np.log(temperature / intake_temperature) + gas_constant * np.log(volume / volume_bdc)

process_names = [
    "1 → 2   Isentropic compression (work in)",
    "2 → 3   Constant-pressure heat addition (q in)",
    "3 → 4   Isentropic expansion (work out)",
    "4 → 1   Constant-volume heat rejection (q out)",
]
process_colors = ["#2b6cb0", "#dd6b20", "#7b3fa0", "#1a8f8f"]

# ---------------- figure ----------------
plt.rcParams.update({
    "font.size": 20, "axes.labelsize": 24, "axes.titlesize": 24,
    "xtick.labelsize": 18, "ytick.labelsize": 18,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.direction": "out", "ytick.direction": "out",
})
fig = plt.figure(figsize=(13.33, 7.5), dpi=100)
grid = fig.add_gridspec(1, 3, width_ratios=[0.8, 1, 1], left=0.03, right=0.975,
                        top=0.79, bottom=0.2, wspace=0.42)
piston_axes = fig.add_subplot(grid[0])
pv_axes = fig.add_subplot(grid[1])
ts_axes = fig.add_subplot(grid[2])

process_title = fig.text(0.5, 0.945, "", ha="center", va="center", fontsize=26, fontweight="bold")
fig.text(0.5, 0.035,
         f"Ideal Diesel cycle, constant specific heats:  r = {compression_ratio:.1f},  cutoff ratio = {cutoff_ratio:.2f},  "
         f"q in = {heat_added:.0f} kJ/kg,  efficiency = {100 * thermal_efficiency:.1f} %",
         ha="center", va="center", fontsize=18, color="#444444")

# piston and cylinder
cylinder_left, cylinder_right, cylinder_top = 0.2, 0.8, 1.2
piston_thickness = 0.09
piston_axes.set_xlim(0, 1.5)
piston_axes.set_ylim(-0.42, 1.3)
piston_axes.axis("off")
piston_axes.plot([cylinder_left, cylinder_left, cylinder_right, cylinder_right],
                 [0.0, cylinder_top, cylinder_top, 0.0], color="#222222", linewidth=5,
                 solid_joinstyle="miter", zorder=5)
gas_patch = Rectangle((cylinder_left, 0), cylinder_right - cylinder_left, 0, zorder=1)
piston_patch = Rectangle((cylinder_left, 0), cylinder_right - cylinder_left, piston_thickness,
                         facecolor="#8a8f98", edgecolor="#222222", linewidth=2, zorder=3)
rod_patch = Rectangle((0.46, -0.05), 0.08, 0, facecolor="#8a8f98", edgecolor="#222222",
                      linewidth=2, zorder=2)
for patch in (gas_patch, piston_patch, rod_patch):
    piston_axes.add_patch(patch)
# fuel injector at the top of the cylinder: a nozzle, plus a spray and a label shown only during injection (no spark in a Diesel engine)
fuel_color = "#5a3e1b"
injector_body = Rectangle((0.47, cylinder_top), 0.06, 0.07, facecolor="#444444", edgecolor="#222222", linewidth=2, zorder=6)
piston_axes.add_patch(injector_body)
spray_spread_at_piston = [-0.22, -0.11, 0.0, 0.11, 0.22]
spray_lines = [piston_axes.plot([], [], color="#1a1a1a", linewidth=3.5, linestyle=(0, (1, 1)), zorder=4)[0]
               for _ in spray_spread_at_piston]
fuel_label = piston_axes.text(0.5, cylinder_top + 0.10, "fuel injection", ha="center", va="bottom",
                              color=fuel_color, fontsize=18, visible=False)
state_readout = piston_axes.text(0.5, -0.1, "", ha="center", va="top", fontsize=20,
                                 linespacing=1.4)

# energy transfer shown beside the cylinder during each process: (arrow tail, arrow head, label position, label, alignment)
heat_arrow_height = cylinder_top - 0.07
energy_markers = [
    ((1.02, 0.02), (1.02, 0.32), (1.09, 0.17), "w in", ("left", "center")),                                  # compression: the piston is pushed up
    ((1.34, heat_arrow_height), (0.87, heat_arrow_height), (1.10, heat_arrow_height - 0.07), "q in", ("center", "top")),
    ((1.02, 0.32), (1.02, 0.02), (1.09, 0.17), "w out", ("left", "center")),                                 # expansion: the gas pushes the piston down
    ((0.87, heat_arrow_height), (1.34, heat_arrow_height), (1.10, heat_arrow_height - 0.07), "q out", ("center", "top")),
]
energy_artists = []
for (arrow_tail, arrow_head, label_position, energy_label, (horizontal, vertical)), color in zip(energy_markers, process_colors):
    energy_artists.append([
        piston_axes.annotate("", xy=arrow_head, xytext=arrow_tail, annotation_clip=False,
                             arrowprops=dict(arrowstyle="-|>", linewidth=5, color=color, mutation_scale=30)),
        piston_axes.text(*label_position, energy_label, ha=horizontal, va=vertical, color=color, fontsize=20, fontweight="bold"),
    ])
gas_colormap = plt.cm.YlOrRd
gas_color_scale = plt.Normalize(intake_temperature - 250, temperature_3)

# diagrams: faint full cycle, coloured trace per process, moving dot
def prepare_diagram(axes, x_values, y_values, x_label, y_label, label_offsets):
    axes.plot(x_values, y_values, color="#c9c9c9", linewidth=2, zorder=1)
    trace_lines = [axes.plot([], [], color=color, linewidth=4.5, zorder=2,
                             solid_capstyle="round")[0] for color in process_colors]
    moving_dot, = axes.plot([], [], marker="o", markersize=16, color="#1565d8", markeredgecolor="white",
                            markeredgewidth=2.5, linestyle="none", zorder=5)
    for state_number, offset in enumerate(label_offsets):
        corner_index = state_number * points_per_process
        axes.plot(x_values[corner_index], y_values[corner_index], marker="o", markersize=8,
                  color="#555555", zorder=3)
        axes.annotate(str(state_number + 1), (x_values[corner_index], y_values[corner_index]),
                      xytext=offset, textcoords="offset points", fontsize=22, fontweight="bold",
                      ha="center", va="center")
    axes.set_xlabel(x_label)
    axes.set_ylabel(y_label)
    return trace_lines, moving_dot

pv_traces, pv_dot = prepare_diagram(
    pv_axes, volume, pressure, "Specific volume v (m³/kg)", "Pressure P (kPa)",
    [(24, 6), (-4, 24), (24, 2), (0, 26)])
pv_axes.set_xlim(-0.08 * volume_bdc, volume_bdc * 1.22)
pv_axes.set_xticks([0, 0.2, 0.4, 0.6, 0.8])
pv_axes.set_ylim(0, pressure.max() * 1.2)
pv_axes.set_title("P-v diagram", loc="left", pad=14)

# zoom on the short constant-pressure leg 2 -> 3, which is hard to see at full scale
zoom_axes = pv_axes.inset_axes([0.42, 0.40, 0.55, 0.46])
zoom_traces, zoom_dot = prepare_diagram(zoom_axes, volume, pressure, "", "", [(0, 0), (0, -22), (0, -22), (0, 0)])
zoom_axes.set_xlim(0, volume_3 * 1.5)
zoom_axes.set_ylim(peak_pressure * 0.55, peak_pressure * 1.12)
zoom_axes.set_xticks([])
zoom_axes.set_yticks([])
for spine in zoom_axes.spines.values():
    spine.set_visible(True)
    spine.set_color("#555555")
zoom_axes.set_title("zoom on 2 → 3", fontsize=18, loc="center", pad=6, color="#555555")
pv_axes.indicate_inset_zoom(zoom_axes, edgecolor="#555555", alpha=0.8)

ts_traces, ts_dot = prepare_diagram(
    ts_axes, entropy, temperature, "Entropy s − s₁ (kJ/kg·K)", "Temperature T (K)",
    [(-24, 0), (-24, 0), (24, 0), (24, 0)])
entropy_span = entropy.max() - entropy.min()
ts_axes.set_xlim(entropy.min() - 0.2 * entropy_span, entropy.max() + 0.2 * entropy_span)
ts_axes.set_ylim(0, temperature.max() * 1.1)
ts_axes.set_title("T-s diagram", loc="left", pad=14)

def draw_frame(frame_number):
    point_index = frame_number * points_per_frame
    process_index = min(point_index // points_per_process, 3)
    process_title.set_text(process_names[process_index])
    process_title.set_color(process_colors[process_index])
    for marker_index, artists_for_process in enumerate(energy_artists):
        for energy_artist in artists_for_process:
            energy_artist.set_visible(marker_index == process_index)

    gas_height = volume[point_index] / volume_bdc
    piston_top = cylinder_top - gas_height
    gas_patch.set_xy((cylinder_left, piston_top))
    gas_patch.set_height(gas_height)
    gas_patch.set_facecolor(gas_colormap(gas_color_scale(temperature[point_index])))
    piston_patch.set_y(piston_top - piston_thickness)
    rod_patch.set_height(piston_top - piston_thickness + 0.05)
    progress_in_process = (point_index % points_per_process) / points_per_process
    is_injecting = process_index == 1
    fuel_label.set_visible(is_injecting)
    for spread, spray_line in zip(spray_spread_at_piston, spray_lines):
        spray_line.set_data([0.5, 0.5 + spread], [cylinder_top, piston_top] if is_injecting else [np.nan, np.nan])
    state_readout.set_text(f"T = {temperature[point_index]:.0f} K\nP = {pressure[point_index]:.0f} kPa")

    for trace_lines, moving_dot, x_values, y_values in (
            (pv_traces, pv_dot, volume, pressure), (zoom_traces, zoom_dot, volume, pressure),
            (ts_traces, ts_dot, entropy, temperature)):
        for trace_process, trace_line in enumerate(trace_lines):
            start_index = trace_process * points_per_process
            end_index = min(point_index, start_index + points_per_process)
            if end_index > start_index:
                trace_line.set_data(x_values[start_index:end_index + 1], y_values[start_index:end_index + 1])
            else:
                trace_line.set_data([], [])
        moving_dot.set_data([x_values[point_index]], [y_values[point_index]])

# Methods: diesel_cycle.gif
# 1. Ideal air-standard Diesel cycle for 1 kg of air as an ideal gas with constant cv and k (cold-air-standard).
# 2. Corner states from T1, P1 and the peak pressure and temperature (state 3); the compression and cutoff ratios follow from them. Isentropic relations for 1-2 and 3-4, constant pressure for 2-3 (q_in = cp*dT), constant volume for 4-1 (q_out = cv*dT).
# 3. Entropy is plotted relative to state 1: s - s1 = cv ln(T/T1) + R ln(v/v1).
# 4. The piston position is the specific volume at that instant; strokes are eased in time, heat addition is linear in volume and heat rejection linear in temperature.
# 5. Gas colour follows temperature (pale yellow cold, dark red hot); the blue dots on both diagrams and the piston show the same instant, and an arrow beside the cylinder names the energy transfer of the current process.
total_frames = 4 * frames_per_process
animation = FuncAnimation(fig, draw_frame, frames=total_frames, interval=1000 / frames_per_second)
animation.save(output_path, writer=PillowWriter(fps=frames_per_second))
print(f"T2={temperature_2:.1f} K  T3={temperature_3:.1f} K  T4={temperature_4:.1f} K  P2=P3={peak_pressure:.0f} kPa  P4={gas_constant * temperature_4 / volume_bdc:.0f} kPa")
print(f"v1={volume_bdc:.4f}  v2={volume_tdc:.4f}  v3={volume_3:.4f} m3/kg  compression ratio={compression_ratio:.2f}  cutoff ratio={cutoff_ratio:.3f}")
print(f"q_in={heat_added:.1f}  q_out={heat_rejected:.1f} kJ/kg  efficiency={100 * thermal_efficiency:.2f} %  mep={mean_effective_pressure:.1f} kPa")
