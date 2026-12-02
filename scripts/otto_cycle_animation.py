"""Animated air-standard Otto cycle (specific heats vary with temperature): piston, P-v diagram and T-s diagram in sync.
Run:  python otto_cycle_animation.py   ->  writes otto_cycle.gif next to where you run it.
Needs numpy, matplotlib, pillow and CoolProp (pip install coolprop) for the air properties."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Rectangle

# ---------------- cycle inputs (edit these) ----------------
compression_ratio = 10.0
intake_temperature = 290.0           # K, state 1
intake_pressure = 80.0               # kPa, state 1
heat_added = 1100.0                  # kJ/kg, q_in during 2 -> 3
gas_constant = 0.287                 # kJ/kg.K
# engine geometry: used only for the per-cylinder work, mean effective pressure and power printed at the end
bore_cm = 7.6
stroke_cm = 9.8
cylinder_count = 4
engine_speed_rpm = 2400.0
frames_per_process = 30
frames_per_second = 15
output_path = "otto_cycle.gif"

# ---------------- air as an ideal gas whose specific heats vary with temperature ----------------
# u(T) and s°(T) are tabulated from CoolProp at a very low pressure, where air behaves as an ideal gas.
# This plays the role of the ideal-gas air table in a textbook (u and s° against T).
from CoolProp.CoolProp import PropsSI
table_temperature = np.linspace(200.0, 1995.0, 3591)                                             # K
table_internal_energy = PropsSI("U", "T", table_temperature, "P", 1000.0, "Air") / 1000          # kJ/kg
table_standard_entropy = PropsSI("S", "T", table_temperature, "P", 1000.0, "Air") / 1000         # kJ/kg.K, up to a constant
# along an isentropic path of an ideal gas, s°(T) - R ln(T) + R ln(v) stays constant
table_isentropic_function = table_standard_entropy - gas_constant * np.log(table_temperature)

def internal_energy_at(temperature):
    return np.interp(temperature, table_temperature, table_internal_energy)

def standard_entropy_at(temperature):
    return np.interp(temperature, table_temperature, table_standard_entropy)

def temperature_at_internal_energy(internal_energy):
    if np.max(internal_energy) > table_internal_energy[-1]:
        raise SystemExit("The cycle gets hotter than the air property table (about 2000 K). Lower heat_added or compression_ratio.")
    return np.interp(internal_energy, table_internal_energy, table_temperature)

def temperature_after_isentropic(temperature_start, volume_start, volume_end):
    isentropic_value = (np.interp(temperature_start, table_temperature, table_isentropic_function)
                        + gas_constant * np.log(volume_start / volume_end))
    return np.interp(isentropic_value, table_isentropic_function, table_temperature)

# ---------------- the four corner states ----------------
volume_bdc = gas_constant * intake_temperature / intake_pressure      # v1 = v4, m^3/kg
volume_tdc = volume_bdc / compression_ratio                           # v2 = v3
temperature_2 = float(temperature_after_isentropic(intake_temperature, volume_bdc, volume_tdc))
internal_energy_1 = float(internal_energy_at(intake_temperature))
internal_energy_2 = float(internal_energy_at(temperature_2))
internal_energy_3 = internal_energy_2 + heat_added                    # constant volume: q_in = u3 - u2
temperature_3 = float(temperature_at_internal_energy(internal_energy_3))
temperature_4 = float(temperature_after_isentropic(temperature_3, volume_tdc, volume_bdc))
internal_energy_4 = float(internal_energy_at(temperature_4))
heat_rejected = internal_energy_4 - internal_energy_1
net_work = heat_added - heat_rejected                                 # kJ/kg
thermal_efficiency = net_work / heat_added
mean_effective_pressure = net_work / (volume_bdc - volume_tdc)        # kPa
displacement_volume = np.pi / 4 * bore_cm ** 2 * stroke_cm * 1e-6     # m^3 per cylinder
air_mass_per_cylinder = intake_pressure * displacement_volume * compression_ratio / (compression_ratio - 1) / (gas_constant * intake_temperature)
net_work_per_cylinder = air_mass_per_cylinder * net_work              # kJ per cycle
engine_power_kw = net_work_per_cylinder * cylinder_count * engine_speed_rpm / 2 / 60   # four-stroke: 2 revolutions per cycle

# ---------------- path through the cycle ----------------
points_per_frame = 10
points_per_process = frames_per_process * points_per_frame
linear_progress = np.linspace(0, 1, points_per_process, endpoint=False)
eased_progress = 0.5 * (1 - np.cos(np.pi * linear_progress))          # piston slows at the dead centers

compression_volume = volume_bdc + (volume_tdc - volume_bdc) * eased_progress
expansion_volume = volume_tdc + (volume_bdc - volume_tdc) * eased_progress
process_volumes = [
    compression_volume,
    np.full(points_per_process, volume_tdc),
    expansion_volume,
    np.full(points_per_process, volume_bdc),
]
process_temperatures = [
    temperature_after_isentropic(intake_temperature, volume_bdc, compression_volume),
    temperature_at_internal_energy(internal_energy_2 + heat_added * linear_progress),
    temperature_after_isentropic(temperature_3, volume_tdc, expansion_volume),
    temperature_at_internal_energy(internal_energy_4 - heat_rejected * linear_progress),
]
volume = np.concatenate(process_volumes + [[volume_bdc]])              # close the loop at state 1
temperature = np.concatenate(process_temperatures + [[intake_temperature]])
pressure = gas_constant * temperature / volume
entropy = (standard_entropy_at(temperature) - standard_entropy_at(intake_temperature)
           - gas_constant * np.log(pressure / intake_pressure))

process_names = [
    "1 → 2   Isentropic compression (work in)",
    "2 → 3   Constant-volume heat addition (q in)",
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
         f"Air-standard Otto cycle, variable specific heats:  r = {compression_ratio:g},  "
         f"q in = {heat_added:g} kJ/kg,  thermal efficiency = {100 * thermal_efficiency:.1f} %",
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
# spark plug at the top of the cylinder: a plug body, plus a spark and a label shown only at ignition
spark_plug_body = Rectangle((0.47, cylinder_top), 0.06, 0.07, facecolor="#444444", edgecolor="#222222", linewidth=2, zorder=6)
piston_axes.add_patch(spark_plug_body)
spark_marker, = piston_axes.plot([0.5], [cylinder_top - 0.045], marker="*", markersize=30,
                                 color="#ffe45c", markeredgecolor="#dd6b20", markeredgewidth=1.5,
                                 linestyle="none", zorder=7, visible=False)
spark_label = piston_axes.text(0.5, cylinder_top + 0.10, "spark ignition", ha="center", va="bottom",
                               color="#dd6b20", fontsize=18, visible=False)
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
    [(24, 6), (-20, 0), (24, 0), (0, 26)])
pv_axes.set_xlim(-0.08 * volume_bdc, volume_bdc * 1.22)
pv_axes.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
pv_axes.set_ylim(0, pressure.max() * 1.1)
pv_axes.set_title("P-v diagram", loc="left", pad=14)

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
    is_sparking = process_index == 1 and progress_in_process < 0.5
    spark_marker.set_visible(is_sparking)
    spark_label.set_visible(is_sparking)
    state_readout.set_text(f"T = {temperature[point_index]:.0f} K\nP = {pressure[point_index]:.0f} kPa")

    for trace_lines, moving_dot, x_values, y_values in (
            (pv_traces, pv_dot, volume, pressure), (ts_traces, ts_dot, entropy, temperature)):
        for trace_process, trace_line in enumerate(trace_lines):
            start_index = trace_process * points_per_process
            end_index = min(point_index, start_index + points_per_process)
            if end_index > start_index:
                trace_line.set_data(x_values[start_index:end_index + 1], y_values[start_index:end_index + 1])
            else:
                trace_line.set_data([], [])
        moving_dot.set_data([x_values[point_index]], [y_values[point_index]])

# Methods: otto_cycle.gif
# 1. Air-standard Otto cycle for 1 kg of air as an ideal gas whose specific heats vary with temperature (u and s° tabulated against T).
# 2. Corner states from T1, P1, the compression ratio and q_in: constant entropy for 1-2 and 3-4, q = change in u at constant volume for 2-3 and 4-1.
# 3. Entropy is plotted relative to state 1: s - s1 = s°(T) - s°(T1) - R ln(P/P1).
# 4. The piston position is the specific volume at that instant; strokes are eased in time, heat transfer is linear in internal energy.
# 5. Gas colour follows temperature (pale yellow cold, dark red hot); the blue dots on both diagrams and the piston show the same instant, and an arrow beside the cylinder names the energy transfer of the current process.
total_frames = 4 * frames_per_process
animation = FuncAnimation(fig, draw_frame, frames=total_frames, interval=1000 / frames_per_second)
animation.save(output_path, writer=PillowWriter(fps=frames_per_second))
print(f"T2={temperature_2:.1f} K  T3={temperature_3:.1f} K  T4={temperature_4:.1f} K  "
      f"P2={gas_constant * temperature_2 / volume_tdc:.0f} kPa  P3={pressure.max():.0f} kPa  P4={gas_constant * temperature_4 / volume_bdc:.0f} kPa")
print(f"u1={internal_energy_1:.1f}  u2={internal_energy_2:.1f}  u3={internal_energy_3:.1f}  u4={internal_energy_4:.1f} kJ/kg (reference differs from textbook tables; differences are what matter)")
print(f"v1={volume_bdc:.4f}  v2={volume_tdc:.4f} m3/kg  net work={net_work:.1f} kJ/kg  efficiency={100 * thermal_efficiency:.2f} %  mep={mean_effective_pressure:.1f} kPa")
print(f"per cylinder: net work={net_work_per_cylinder:.4f} kJ per cycle;  engine power={engine_power_kw:.2f} kW = {engine_power_kw * 1.341:.2f} hp")
