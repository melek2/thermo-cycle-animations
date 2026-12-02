"""Animated simple ideal Rankine cycle: square plant schematic with a moving dot and energy arrows,
T-s and P-v diagrams with the saturation dome, and a state table.
State numbering: 1 turbine inlet, 2 turbine exit, 3 condenser exit, 4 pump exit.
Run:  python rankine_cycle_animation.py   ->  writes rankine_cycle.gif where you run it.
Needs numpy, matplotlib, pillow and iapws (pip install iapws) for IAPWS-IF97 steam properties."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Rectangle, Polygon, Circle
from matplotlib.ticker import FuncFormatter
from iapws import IAPWS97

# ---------------- cycle inputs (edit these) ----------------
boiler_pressure = 10.0                # MPa
condenser_pressure = 0.006            # MPa
turbine_inlet_temperature = 480.0     # deg C
pump_rise_shown_on_ts = 45.0          # K, how far state 4 is drawn above state 3 on the T-s diagram (true rise is a fraction of a kelvin)
frames_by_process = [30, 30, 24, 42]  # turbine, condenser, pump, boiler
frames_per_second = 15
points_per_frame = 4
output_path = "rankine_cycle.gif"

# ---------------- the four corner states ----------------
state_1 = IAPWS97(P=boiler_pressure, T=turbine_inlet_temperature + 273.15) # superheated steam entering the turbine
state_2 = IAPWS97(P=condenser_pressure, s=state_1.s)                       # isentropic turbine
state_3 = IAPWS97(P=condenser_pressure, x=0)                               # saturated liquid leaving the condenser
state_4 = IAPWS97(P=boiler_pressure, s=state_3.s)                          # isentropic pump
corner_states = [state_1, state_2, state_3, state_4]
turbine_work = state_1.h - state_2.h
heat_rejected = state_2.h - state_3.h
pump_work = state_4.h - state_3.h
heat_added = state_1.h - state_4.h
net_work = turbine_work - pump_work
thermal_efficiency = net_work / heat_added

def describe_phase(state, quality_decimals=2):
    saturated_liquid = IAPWS97(P=state.P, x=0)
    saturated_vapor = IAPWS97(P=state.P, x=1)
    quality = (state.h - saturated_liquid.h) / (saturated_vapor.h - saturated_liquid.h)
    if quality < -1e-4:
        return "compressed liquid"
    if quality > 1 + 1e-4:
        return "superheated vapor"
    if quality < 5e-4:
        return "saturated liquid"
    if quality > 1 - 5e-4:
        return "saturated vapor"
    return f"wet, x = {quality:.{quality_decimals}f}"

# ---------------- path through the cycle ----------------
points_by_process = [frame_count * points_per_frame for frame_count in frames_by_process]
process_offsets = np.concatenate([[0], np.cumsum(points_by_process)])

def interior_fractions(point_count):
    return np.linspace(0, 1, point_count, endpoint=False)[1:]

path_states = [state_1]
path_states += [IAPWS97(P=pressure, s=state_1.s) for pressure in
                boiler_pressure * (condenser_pressure / boiler_pressure) ** interior_fractions(points_by_process[0])]
path_states += [state_2]
path_states += [IAPWS97(P=condenser_pressure, h=state_2.h - fraction * heat_rejected)
                for fraction in interior_fractions(points_by_process[1])]
path_states += [state_3]
path_states += [IAPWS97(P=pressure, s=state_3.s) for pressure in
                condenser_pressure * (boiler_pressure / condenser_pressure) ** interior_fractions(points_by_process[2])]
path_states += [state_4]
path_states += [IAPWS97(P=boiler_pressure, h=state_4.h + fraction * heat_added)
                for fraction in interior_fractions(points_by_process[3])]
path_states += [state_1]                                                    # close the loop

pressure_kpa = np.array([state.P for state in path_states]) * 1000
temperature_c = np.array([state.T for state in path_states]) - 273.15
specific_volume = np.array([state.v for state in path_states])
enthalpy = np.array([state.h for state in path_states])
entropy = np.array([state.s for state in path_states])
phase_names = [describe_phase(state) for state in path_states]

# T-s diagram is a sketch in one respect: the pump rise 3 -> 4 is stretched so it can be seen,
# and the liquid heating curve blends back onto the true path where boiling starts.
boiler_saturation_temperature_c = IAPWS97(P=boiler_pressure, x=0).T - 273.15
temperature_shown_on_ts = temperature_c.copy()
pump_points = slice(process_offsets[2], process_offsets[3] + 1)
temperature_shown_on_ts[pump_points] = temperature_c[process_offsets[2]] + pump_rise_shown_on_ts * np.linspace(0, 1, points_by_process[2] + 1)
for point_index in range(process_offsets[3], process_offsets[4]):
    if phase_names[point_index] == "compressed liquid":
        heating_fraction = (temperature_c[point_index] - temperature_c[process_offsets[3]]) / (
            boiler_saturation_temperature_c - temperature_c[process_offsets[3]])
        temperature_shown_on_ts[point_index] = temperature_c[point_index] + pump_rise_shown_on_ts * (1 - heating_fraction)

# saturation dome (true values)
dome_temperatures_c = np.concatenate([np.linspace(20, 360, 70), np.linspace(361, 373.9, 40)])
dome_liquid = [IAPWS97(T=temperature + 273.15, x=0) for temperature in dome_temperatures_c]
dome_vapor = [IAPWS97(T=temperature + 273.15, x=1) for temperature in dome_temperatures_c]
dome_entropy = np.array([state.s for state in dome_liquid] + [state.s for state in dome_vapor[::-1]])
dome_volume = np.array([state.v for state in dome_liquid] + [state.v for state in dome_vapor[::-1]])
dome_temperature = np.concatenate([dome_temperatures_c, dome_temperatures_c[::-1]])
dome_pressure_kpa = np.array([state.P for state in dome_liquid] + [state.P for state in dome_vapor[::-1]]) * 1000

process_names = [
    "1 → 2   Turbine: isentropic expansion (w out)",
    "2 → 3   Condenser: constant-pressure heat rejection (q out)",
    "3 → 4   Pump: isentropic compression (w in)",
    "4 → 1   Boiler: constant-pressure heat addition (q in)",
]
process_colors = ["#7b3fa0", "#1a8f8f", "#2b6cb0", "#dd6b20"]    # expansion, heat rejection, compression, heat addition
dot_style = dict(marker="o", markersize=17, color="#1565d8", markeredgecolor="white", markeredgewidth=2.5,
                 linestyle="none", zorder=6)

# ---------------- figure ----------------
plt.rcParams.update({
    "font.size": 18, "axes.labelsize": 20, "axes.titlesize": 22,
    "xtick.labelsize": 18, "ytick.labelsize": 18,
    "axes.spines.top": False, "axes.spines.right": False,
    "xtick.direction": "out", "ytick.direction": "out",
})
fig = plt.figure(figsize=(13.33, 7.5), dpi=100)
schematic_axes = fig.add_axes([0.005, 0.345, 0.40, 0.535])
ts_axes = fig.add_axes([0.485, 0.47, 0.20, 0.35])
pv_axes = fig.add_axes([0.78, 0.47, 0.20, 0.35])
process_title = fig.text(0.5, 0.945, "", ha="center", va="center", fontsize=24, fontweight="bold")

# plant schematic: square loop, one component per side, states at the corners, flow clockwise
loop_left, loop_right, loop_top, loop_bottom = 0.36, 0.93, 0.80, 0.20
component_center_x = (loop_left + loop_right) / 2
component_center_y = (loop_top + loop_bottom) / 2
schematic_axes.set_xlim(0, 1.33)
schematic_axes.set_ylim(0, 1)
schematic_axes.set_aspect("equal")
schematic_axes.axis("off")
schematic_axes.plot([loop_left, loop_left, loop_right, loop_right, loop_left],
                    [loop_bottom, loop_top, loop_top, loop_bottom, loop_bottom],
                    color="#555555", linewidth=4, zorder=1)
idle_component_color = "#e4e4e4"
component_patches = [
    Polygon([(loop_right - 0.04, 0.62), (loop_right + 0.04, 0.62), (loop_right + 0.08, 0.40), (loop_right - 0.08, 0.40)], closed=True),  # turbine
    Rectangle((component_center_x - 0.125, loop_bottom - 0.06), 0.25, 0.12),                                                          # condenser
    Circle((loop_left, component_center_y), 0.055),                                                                                   # pump
    Rectangle((component_center_x - 0.125, loop_top - 0.06), 0.25, 0.12),                                                             # boiler
]
for component_patch in component_patches:
    component_patch.set(facecolor=idle_component_color, edgecolor="#222222", linewidth=2.5, zorder=3)
    schematic_axes.add_patch(component_patch)
schematic_axes.text(loop_right - 0.10, component_center_y - 0.05, "Turbine", ha="right", va="center")
schematic_axes.text(component_center_x, loop_bottom + 0.115, "Condenser", ha="center", va="center")
schematic_axes.text(loop_left + 0.08, component_center_y + 0.05, "Pump", ha="left", va="center")
schematic_axes.text(component_center_x, loop_top - 0.115, "Boiler", ha="center", va="center")
state_positions = [(loop_right, loop_top), (loop_right, loop_bottom), (loop_left, loop_bottom), (loop_left, loop_top)]
state_label_positions = [(loop_right + 0.05, loop_top + 0.06), (loop_right + 0.05, loop_bottom - 0.06),
                         (loop_left - 0.05, loop_bottom - 0.06), (loop_left - 0.05, loop_top + 0.06)]
for state_number, (state_position, label_position) in enumerate(zip(state_positions, state_label_positions), start=1):
    schematic_axes.plot(*state_position, marker="o", markersize=9, color="#222222", zorder=4)
    schematic_axes.text(*label_position, str(state_number), ha="center", va="center", fontsize=22, fontweight="bold")

# energy transfer shown beside each component while the dot is in it: (arrow tail, arrow head, text position, text, alignment)
energy_markers = [
    ((loop_right + 0.10, component_center_y), (loop_right + 0.22, component_center_y), (loop_right + 0.235, component_center_y + 0.10),
     f"w out\n{turbine_work:.0f} kJ/kg", "center"),
    ((component_center_x, loop_bottom - 0.08), (component_center_x, loop_bottom - 0.185), (component_center_x + 0.04, loop_bottom - 0.15),
     f"q out = {heat_rejected:.0f} kJ/kg", "left"),
    ((loop_left - 0.19, component_center_y), (loop_left - 0.07, component_center_y), (loop_left - 0.20, component_center_y + 0.10),
     f"w in\n{pump_work:.1f} kJ/kg", "center"),
    ((component_center_x, loop_top + 0.185), (component_center_x, loop_top + 0.08), (component_center_x + 0.04, loop_top + 0.15),
     f"q in = {heat_added:.0f} kJ/kg", "left"),
]
energy_artists = []
for (arrow_tail, arrow_head, text_position, energy_text, alignment), color in zip(energy_markers, process_colors):
    energy_arrow = schematic_axes.annotate("", xy=arrow_head, xytext=arrow_tail,
                                           arrowprops=dict(arrowstyle="-|>", linewidth=5, color=color, mutation_scale=30))
    energy_label = schematic_axes.text(*text_position, energy_text, ha=alignment, va="center", color=color,
                                       fontweight="bold", linespacing=1.3)
    energy_artists.append((energy_arrow, energy_label))

# dot route for each process, and which stretch of it lies inside the component (indices into the route)
dot_routes = [
    ([(loop_right, loop_top), (loop_right, 0.62), (loop_right, 0.40), (loop_right, loop_bottom)], (1, 2)),
    ([(loop_right, loop_bottom), (component_center_x + 0.125, loop_bottom), (component_center_x - 0.125, loop_bottom), (loop_left, loop_bottom)], (1, 2)),
    ([(loop_left, loop_bottom), (loop_left, component_center_y - 0.055), (loop_left, component_center_y + 0.055), (loop_left, loop_top)], (1, 2)),
    ([(loop_left, loop_top), (component_center_x - 0.125, loop_top), (component_center_x + 0.125, loop_top), (loop_right, loop_top)], (1, 2)),
]
schematic_dot, = schematic_axes.plot([], [], **dot_style)

def position_on_route(route_points, component_span, progress):
    """Dot position at this progress along the route, and how far through the component it is (0 to 1)."""
    route = np.array(route_points)
    distance_along_route = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(route, axis=0).T))])
    distance_now = progress * distance_along_route[-1]
    component_entry, component_exit = distance_along_route[list(component_span)]
    progress_through_component = np.clip((distance_now - component_entry) / (component_exit - component_entry), 0, 1)
    return (np.interp(distance_now, distance_along_route, route[:, 0]),
            np.interp(distance_now, distance_along_route, route[:, 1]), progress_through_component)

# property diagrams: dome, faint full cycle, coloured trace per process, moving dot
def prepare_diagram(axes, x_values, y_values, dome_x, dome_y, x_label, y_label, label_offsets):
    axes.plot(dome_x, dome_y, color="#555555", linewidth=1.8, zorder=1)
    axes.plot(x_values, y_values, color="#c9c9c9", linewidth=2, zorder=2)
    trace_lines = [axes.plot([], [], color=color, linewidth=4.5, zorder=3, solid_capstyle="round")[0]
                   for color in process_colors]
    moving_dot, = axes.plot([], [], **dot_style)
    for state_number, offset in enumerate(label_offsets):
        corner_index = process_offsets[state_number]
        axes.plot(x_values[corner_index], y_values[corner_index], marker="o", markersize=8, color="#222222", zorder=4)
        axes.annotate(str(state_number + 1), (x_values[corner_index], y_values[corner_index]), xytext=offset,
                      textcoords="offset points", fontsize=22, fontweight="bold", ha="center", va="center")
    axes.set_xlabel(x_label)
    axes.set_ylabel(y_label)
    return trace_lines, moving_dot

ts_traces, ts_dot = prepare_diagram(ts_axes, entropy, temperature_shown_on_ts, dome_entropy, dome_temperature,
                                    "Entropy s (kJ/kg·K)", "Temperature T (°C)",
                                    [(18, 14), (16, -20), (-20, -8), (-20, 8)])
ts_axes.set_xlim(-1.1, 9.4)
ts_axes.set_ylim(-130, 600)
ts_axes.set_xticks([0, 2, 4, 6, 8])
ts_axes.set_yticks([0, 100, 200, 300, 400, 500])
ts_axes.set_title("T-s diagram", loc="left", pad=12)
ts_axes.text(-0.8, 595, "3 → 4 not\nto scale", ha="left", va="top", color="#555555", linespacing=1.2)

pv_traces, pv_dot = prepare_diagram(pv_axes, specific_volume, pressure_kpa, dome_volume, dome_pressure_kpa,
                                    "Volume v (m³/kg)", "Pressure P (kPa)",
                                    [(10, 24), (10, -24), (14, -22), (-16, 14)])
pv_axes.set_xscale("log")
pv_axes.set_yscale("log")
pv_axes.set_xlim(1.2e-4, 90)
pv_axes.set_ylim(0.4, 300000)
pv_axes.set_xticks([1e-3, 1e-1, 10])
pv_axes.set_yticks([10, 100, 1000, 10000])
pv_axes.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}"))
pv_axes.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value / 1000:g}k" if value >= 1000 else f"{value:g}"))
pv_axes.minorticks_off()
pv_axes.set_title("P-v diagram", loc="left", pad=12)

# state table (true property values), live readout at the dot, cycle summary
table_columns = [("State", 0.045), ("P (kPa)", 0.12), ("T (°C)", 0.20), ("v (m³/kg)", 0.295),
                 ("h (kJ/kg)", 0.395), ("s (kJ/kg·K)", 0.50)]
table_row_heights = [0.287, 0.237, 0.187, 0.137, 0.087]
for column_title, column_center in table_columns:
    fig.text(column_center, table_row_heights[0], column_title, ha="center", va="center", color="#555555")
fig.text(0.575, table_row_heights[0], "Phase", ha="left", va="center", color="#555555")
for state_number, (state, row_height) in enumerate(zip(corner_states, table_row_heights[1:]), start=1):
    row_values = [f"{state.P * 1000:.0f}", f"{state.T - 273.15:.1f}", f"{state.v:.4g}", f"{state.h:.1f}", f"{state.s:.4f}"]
    fig.text(table_columns[0][1], row_height, str(state_number), ha="center", va="center", fontweight="bold")
    for row_value, (_, column_center) in zip(row_values, table_columns[1:]):
        fig.text(column_center, row_height, row_value, ha="center", va="center")
    fig.text(0.575, row_height, describe_phase(state, quality_decimals=3), ha="left", va="center")
fig.text(0.79, table_row_heights[0], "At the dot", ha="left", va="center", color="#1565d8", fontweight="bold")
live_readout_lines = [fig.text(0.79, row_height, "", ha="left", va="center") for row_height in table_row_heights[1:]]
fig.text(0.045, 0.03,
         f"w net = {net_work:.0f} kJ/kg          q in = {heat_added:.0f} kJ/kg          thermal efficiency = w net / q in = {100 * thermal_efficiency:.1f} %",
         ha="left", va="center")

frame_offsets = np.concatenate([[0], np.cumsum(frames_by_process)])
total_frames = int(frame_offsets[-1])

def draw_frame(frame_number):
    process_index = int(np.searchsorted(frame_offsets, frame_number, side="right") - 1)
    progress = (frame_number - frame_offsets[process_index]) / frames_by_process[process_index]
    route_points, component_span = dot_routes[process_index]
    dot_x, dot_y, progress_through_component = position_on_route(route_points, component_span, progress)
    point_index = int(process_offsets[process_index] + round(progress_through_component * points_by_process[process_index]))

    process_title.set_text(process_names[process_index])
    process_title.set_color(process_colors[process_index])
    schematic_dot.set_data([dot_x], [dot_y])
    for component_index, component_patch in enumerate(component_patches):
        is_active = component_index == process_index
        component_patch.set_facecolor(process_colors[component_index] if is_active else idle_component_color)
        component_patch.set_alpha(0.55 if is_active else 1.0)
        for energy_artist in energy_artists[component_index]:
            energy_artist.set_visible(is_active)
    for readout_line, readout_text in zip(live_readout_lines, [
            f"P = {pressure_kpa[point_index]:.0f} kPa", f"T = {temperature_c[point_index]:.1f} °C",
            f"h = {enthalpy[point_index]:.0f} kJ/kg", phase_names[point_index]]):
        readout_line.set_text(readout_text)

    for trace_lines, moving_dot, x_values, y_values in (
            (ts_traces, ts_dot, entropy, temperature_shown_on_ts), (pv_traces, pv_dot, specific_volume, pressure_kpa)):
        for trace_process, trace_line in enumerate(trace_lines):
            start_index = process_offsets[trace_process]
            end_index = min(point_index, process_offsets[trace_process + 1])
            if end_index > start_index:
                trace_line.set_data(x_values[start_index:end_index + 1], y_values[start_index:end_index + 1])
            else:
                trace_line.set_data([], [])
        moving_dot.set_data([x_values[point_index]], [y_values[point_index]])

# Methods: rankine_cycle.gif
# 1. Simple ideal Rankine cycle for water with IAPWS-IF97 properties, states numbered 1 turbine inlet, 2 turbine exit, 3 condenser exit (saturated liquid), 4 pump exit.
# 2. Turbine and pump are isentropic; boiler and condenser are constant pressure. Inputs are boiler pressure, condenser pressure and turbine inlet temperature.
# 3. The state table, energy arrows, live readout and summary line show true property values; the dome and cycle are plotted at true values, with log axes on the P-v diagram.
# 4. One deliberate distortion: on the T-s diagram the pump rise 3-4 is drawn far larger than it is, and the liquid heating curve blends back to the true path where boiling starts.
# 5. The blue dot marks the same instant on the schematic and both diagrams; the state changes only while the dot is inside a component and holds in the pipes.
animation = FuncAnimation(fig, draw_frame, frames=total_frames, interval=1000 / frames_per_second)
animation.save(output_path, writer=PillowWriter(fps=frames_per_second))
for state_number, state in enumerate(corner_states, start=1):
    print(f"state {state_number}: P={state.P*1000:.0f} kPa  T={state.T-273.15:.2f} C  v={state.v:.6f}  h={state.h:.2f}  s={state.s:.4f}  {describe_phase(state, 4)}")
print(f"w_turbine={turbine_work:.1f}  q_out={heat_rejected:.1f}  w_pump={pump_work:.2f}  q_in={heat_added:.1f}  w_net={net_work:.1f}  efficiency={100*thermal_efficiency:.2f} %")
