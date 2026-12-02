"""Animated ideal vapor-compression refrigeration cycle (R-134a): square schematic with a moving dot and
energy arrows, T-s and P-h diagrams with the saturation dome, and a state table.
State numbering: 1 compressor inlet, 2 compressor exit, 3 condenser exit, 4 evaporator inlet.
Run:  python refrigeration_cycle_animation.py   ->  writes refrigeration_cycle.gif where you run it.
Needs numpy, matplotlib, pillow and CoolProp (pip install coolprop)."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.patches import Rectangle, Polygon
from matplotlib.ticker import FuncFormatter
from CoolProp.CoolProp import PropsSI, set_reference_state

# ---------------- cycle inputs (edit these) ----------------
refrigerant = "R134a"
evaporator_pressure_kpa = 120.0
condenser_pressure_kpa = 700.0
compressor_isentropic_efficiency = 0.85   # 1.0 gives the ideal cycle
cooling_load_kw = 100.0                   # used only for the mass flow rate and compressor power printed at the end
frames_by_process = [30, 36, 24, 36]  # compressor, condenser, expansion valve, evaporator
frames_per_second = 15
points_per_frame = 4
output_path = "refrigeration_cycle.gif"
set_reference_state(refrigerant, "ASHRAE")   # h = 0 and s = 0 for saturated liquid at -40 C, as in most textbook tables

class RefrigerantState:
    """Refrigerant state from pressure (kPa) and one of quality, entropy (kJ/kg.K) or enthalpy (kJ/kg)."""
    def __init__(self, pressure_kpa, quality=None, entropy=None, enthalpy=None):
        if quality is not None:
            second_input = ("Q", quality)
        elif entropy is not None:
            second_input = ("S", entropy * 1000)
        else:
            second_input = ("H", enthalpy * 1000)
        def look_up(property_name):
            return PropsSI(property_name, "P", pressure_kpa * 1000, second_input[0], second_input[1], refrigerant)
        self.pressure_kpa = pressure_kpa
        self.temperature_c = look_up("T") - 273.15
        self.specific_volume = 1 / look_up("D")
        self.enthalpy = look_up("H") / 1000
        self.entropy = look_up("S") / 1000
        saturated_liquid_enthalpy = PropsSI("H", "P", pressure_kpa * 1000, "Q", 0, refrigerant) / 1000
        saturated_vapor_enthalpy = PropsSI("H", "P", pressure_kpa * 1000, "Q", 1, refrigerant) / 1000
        self.quality = (self.enthalpy - saturated_liquid_enthalpy) / (saturated_vapor_enthalpy - saturated_liquid_enthalpy)

    def describe_phase(self, quality_decimals=2):
        if self.quality < -1e-4:
            return "compressed liquid"
        if self.quality > 1 + 1e-4:
            return "superheated vapor"
        if self.quality < 5e-4:
            return "saturated liquid"
        if self.quality > 1 - 5e-4:
            return "saturated vapor"
        return f"wet, x = {self.quality:.{quality_decimals}f}"

# ---------------- the four corner states ----------------
state_1 = RefrigerantState(evaporator_pressure_kpa, quality=1)                  # saturated vapor entering the compressor
def compressor_state(pressure_kpa):
    """State part-way through the adiabatic compressor: the isentropic enthalpy rise divided by the efficiency."""
    isentropic_state = RefrigerantState(pressure_kpa, entropy=state_1.entropy)
    return RefrigerantState(pressure_kpa, enthalpy=state_1.enthalpy
                            + (isentropic_state.enthalpy - state_1.enthalpy) / compressor_isentropic_efficiency)
state_2s = RefrigerantState(condenser_pressure_kpa, entropy=state_1.entropy)   # isentropic compressor exit
state_2 = compressor_state(condenser_pressure_kpa)                             # actual compressor exit
state_3 = RefrigerantState(condenser_pressure_kpa, quality=0)                  # saturated liquid leaving the condenser
state_4 = RefrigerantState(evaporator_pressure_kpa, enthalpy=state_3.enthalpy) # throttling: enthalpy unchanged
corner_states = [state_1, state_2, state_3, state_4]
compressor_work = state_2.enthalpy - state_1.enthalpy
heat_rejected = state_2.enthalpy - state_3.enthalpy
heat_absorbed = state_1.enthalpy - state_4.enthalpy
coefficient_of_performance = heat_absorbed / compressor_work

# ---------------- path through the cycle ----------------
points_by_process = [frame_count * points_per_frame for frame_count in frames_by_process]
process_offsets = np.concatenate([[0], np.cumsum(points_by_process)])

def interior_fractions(point_count):
    return np.linspace(0, 1, point_count, endpoint=False)[1:]

pressure_ratio = condenser_pressure_kpa / evaporator_pressure_kpa
path_states = [state_1]
path_states += [compressor_state(evaporator_pressure_kpa * pressure_ratio ** fraction)
                for fraction in interior_fractions(points_by_process[0])]
path_states += [state_2]
path_states += [RefrigerantState(condenser_pressure_kpa, enthalpy=state_2.enthalpy - fraction * heat_rejected)
                for fraction in interior_fractions(points_by_process[1])]
path_states += [state_3]
path_states += [RefrigerantState(condenser_pressure_kpa / pressure_ratio ** fraction, enthalpy=state_3.enthalpy)
                for fraction in interior_fractions(points_by_process[2])]
path_states += [state_4]
path_states += [RefrigerantState(evaporator_pressure_kpa, enthalpy=state_4.enthalpy + fraction * heat_absorbed)
                for fraction in interior_fractions(points_by_process[3])]
path_states += [state_1]                                                        # close the loop

pressure_kpa = np.array([state.pressure_kpa for state in path_states])
temperature_c = np.array([state.temperature_c for state in path_states])
enthalpy = np.array([state.enthalpy for state in path_states])
entropy = np.array([state.entropy for state in path_states])
phase_names = [state.describe_phase() for state in path_states]

# saturation dome (true values)
critical_temperature_c = PropsSI("Tcrit", refrigerant) - 273.15
dome_temperatures_c = np.concatenate([np.linspace(-50, 90, 60), np.linspace(91, critical_temperature_c - 0.1, 40)])
def saturation_property(property_name, quality):
    return np.array([PropsSI(property_name, "T", temperature + 273.15, "Q", quality, refrigerant) for temperature in dome_temperatures_c])
dome_entropy = np.concatenate([saturation_property("S", 0), saturation_property("S", 1)[::-1]]) / 1000
dome_enthalpy = np.concatenate([saturation_property("H", 0), saturation_property("H", 1)[::-1]]) / 1000
dome_pressure_kpa = np.concatenate([saturation_property("P", 0), saturation_property("P", 1)[::-1]]) / 1000
dome_temperature = np.concatenate([dome_temperatures_c, dome_temperatures_c[::-1]])

process_names = [
    ("1 → 2   Compressor: isentropic compression (w in)" if compressor_isentropic_efficiency >= 1 else
     f"1 → 2   Compressor: adiabatic, {100 * compressor_isentropic_efficiency:.0f} % isentropic efficiency (w in)"),
    "2 → 3   Condenser: constant-pressure heat rejection (q out)",
    "3 → 4   Expansion valve: throttling, h constant",
    "4 → 1   Evaporator: constant-pressure heat absorption (q in)",
]
process_colors = ["#2b6cb0", "#1a8f8f", "#b83280", "#dd6b20"]    # compression, heat rejection, throttling, heat absorption
throttling_process = 2                                            # drawn dashed: irreversible, intermediate states are not equilibrium states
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
ph_axes = fig.add_axes([0.78, 0.47, 0.20, 0.35])
process_title = fig.text(0.5, 0.945, "", ha="center", va="center", fontsize=24, fontweight="bold")

# schematic: square loop, one component per side, states at the corners, flow counterclockwise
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
    Polygon([(loop_right - 0.08, 0.40), (loop_right + 0.08, 0.40), (loop_right + 0.04, 0.62), (loop_right - 0.04, 0.62)], closed=True),   # compressor
    Rectangle((component_center_x - 0.125, loop_top - 0.06), 0.25, 0.12),                                                              # condenser
    Polygon([(loop_left - 0.05, component_center_y + 0.06), (loop_left + 0.05, component_center_y + 0.06),
             (loop_left - 0.05, component_center_y - 0.06), (loop_left + 0.05, component_center_y - 0.06)], closed=True),              # expansion valve
    Rectangle((component_center_x - 0.125, loop_bottom - 0.06), 0.25, 0.12),                                                           # evaporator
]
for component_patch in component_patches:
    component_patch.set(facecolor=idle_component_color, edgecolor="#222222", linewidth=2.5, zorder=3)
    schematic_axes.add_patch(component_patch)
schematic_axes.text(loop_right - 0.10, component_center_y - 0.05, "Compressor", ha="right", va="center")
schematic_axes.text(component_center_x, loop_top - 0.115, "Condenser", ha="center", va="center")
schematic_axes.text(loop_left + 0.08, component_center_y + 0.05, "Valve", ha="left", va="center")
schematic_axes.text(component_center_x, loop_bottom + 0.115, "Evaporator", ha="center", va="center")
state_positions = [(loop_right, loop_bottom), (loop_right, loop_top), (loop_left, loop_top), (loop_left, loop_bottom)]
state_label_positions = [(loop_right + 0.05, loop_bottom - 0.06), (loop_right + 0.05, loop_top + 0.06),
                         (loop_left - 0.05, loop_top + 0.06), (loop_left - 0.05, loop_bottom - 0.06)]
for state_number, (state_position, label_position) in enumerate(zip(state_positions, state_label_positions), start=1):
    schematic_axes.plot(*state_position, marker="o", markersize=9, color="#222222", zorder=4)
    schematic_axes.text(*label_position, str(state_number), ha="center", va="center", fontsize=22, fontweight="bold")

# energy transfer shown beside each component while the dot is in it: (arrow tail, arrow head, text position, text, alignment)
energy_markers = [
    ((loop_right + 0.22, component_center_y), (loop_right + 0.10, component_center_y), (loop_right + 0.235, component_center_y + 0.10),
     f"w in\n{compressor_work:.1f} kJ/kg", "center"),
    ((component_center_x, loop_top + 0.08), (component_center_x, loop_top + 0.185), (component_center_x + 0.04, loop_top + 0.15),
     f"q out = {heat_rejected:.1f} kJ/kg", "left"),
    (None, None, (loop_left - 0.20, component_center_y), "no heat,\nno work", "center"),
    ((component_center_x, loop_bottom - 0.185), (component_center_x, loop_bottom - 0.08), (component_center_x + 0.04, loop_bottom - 0.15),
     f"q in = {heat_absorbed:.1f} kJ/kg", "left"),
]
energy_artists = []
for (arrow_tail, arrow_head, text_position, energy_text, alignment), color in zip(energy_markers, process_colors):
    artists_for_component = [schematic_axes.text(*text_position, energy_text, ha=alignment, va="center", color=color,
                                                 fontweight="bold", linespacing=1.3)]
    if arrow_tail is not None:
        artists_for_component.append(schematic_axes.annotate(
            "", xy=arrow_head, xytext=arrow_tail,
            arrowprops=dict(arrowstyle="-|>", linewidth=5, color=color, mutation_scale=30)))
    energy_artists.append(artists_for_component)

# dot route for each process, and which stretch of it lies inside the component (indices into the route)
dot_routes = [
    ([(loop_right, loop_bottom), (loop_right, 0.40), (loop_right, 0.62), (loop_right, loop_top)], (1, 2)),
    ([(loop_right, loop_top), (component_center_x + 0.125, loop_top), (component_center_x - 0.125, loop_top), (loop_left, loop_top)], (1, 2)),
    ([(loop_left, loop_top), (loop_left, component_center_y + 0.06), (loop_left, component_center_y - 0.06), (loop_left, loop_bottom)], (1, 2)),
    ([(loop_left, loop_bottom), (component_center_x - 0.125, loop_bottom), (component_center_x + 0.125, loop_bottom), (loop_right, loop_bottom)], (1, 2)),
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
    trace_lines = [axes.plot([], [], color=color, linewidth=4.5, zorder=3,
                             linestyle=(0, (2, 1)) if process_number == throttling_process else "-")[0]
                   for process_number, color in enumerate(process_colors)]
    moving_dot, = axes.plot([], [], **dot_style)
    for state_number, offset in enumerate(label_offsets):
        corner_index = process_offsets[state_number]
        axes.plot(x_values[corner_index], y_values[corner_index], marker="o", markersize=8, color="#222222", zorder=4)
        axes.annotate(str(state_number + 1), (x_values[corner_index], y_values[corner_index]), xytext=offset,
                      textcoords="offset points", fontsize=22, fontweight="bold", ha="center", va="center")
    axes.set_xlabel(x_label)
    axes.set_ylabel(y_label)
    return trace_lines, moving_dot

ts_traces, ts_dot = prepare_diagram(ts_axes, entropy, temperature_c, dome_entropy, dome_temperature,
                                    "Entropy s (kJ/kg·K)", "Temperature T (°C)",
                                    [(18, -12), (16, 14), (-18, 12), (6, -22)])
ts_axes.set_xlim(-0.2, 1.2)
ts_axes.set_ylim(-70, 125)
ts_axes.set_xticks([0, 0.4, 0.8, 1.2])
ts_axes.set_yticks([-50, 0, 50, 100])
ts_axes.set_title("T-s diagram", loc="left", pad=12)

ph_traces, ph_dot = prepare_diagram(ph_axes, enthalpy, pressure_kpa, dome_enthalpy, dome_pressure_kpa,
                                    "Enthalpy h (kJ/kg)", "Pressure P (kPa)",
                                    [(14, -20), (16, 14), (-16, 14), (-14, -20)])
ph_axes.set_yscale("log")
ph_axes.set_xlim(-40, 340)
ph_axes.set_ylim(22, 7000)
ph_axes.set_xticks([0, 100, 200, 300])
ph_axes.set_yticks([50, 200, 1000, 4000])
ph_axes.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value / 1000:g}k" if value >= 1000 else f"{value:g}"))
ph_axes.minorticks_off()
ph_axes.set_title("P-h diagram", loc="left", pad=12)

# when the compressor is not ideal, show the isentropic path to state 2s as a thin dashed line
if compressor_isentropic_efficiency < 1:
    isentropic_path = [RefrigerantState(pressure, entropy=state_1.entropy)
                       for pressure in evaporator_pressure_kpa * pressure_ratio ** np.linspace(0, 1, 30)]
    for axes, x_values, y_values, label_offset in (
            (ts_axes, [state.entropy for state in isentropic_path], [state.temperature_c for state in isentropic_path], (-22, 12)),
            (ph_axes, [state.enthalpy for state in isentropic_path], [state.pressure_kpa for state in isentropic_path], (-20, 14))):
        axes.plot(x_values, y_values, color="#555555", linewidth=1.5, linestyle=(0, (4, 3)), zorder=2)
        axes.plot(x_values[-1], y_values[-1], marker="o", markersize=7, markerfacecolor="white", markeredgecolor="#222222", zorder=4)
        axes.annotate("2s", (x_values[-1], y_values[-1]), xytext=label_offset, textcoords="offset points",
                      fontsize=18, ha="center", va="center")

# state table (true property values), live readout at the dot, cycle summary
table_columns = [("State", 0.045), ("P (kPa)", 0.12), ("T (°C)", 0.20), ("v (m³/kg)", 0.295),
                 ("h (kJ/kg)", 0.395), ("s (kJ/kg·K)", 0.50)]
table_row_heights = [0.287, 0.237, 0.187, 0.137, 0.087]
for column_title, column_center in table_columns:
    fig.text(column_center, table_row_heights[0], column_title, ha="center", va="center", color="#555555")
fig.text(0.575, table_row_heights[0], "Phase", ha="left", va="center", color="#555555")
for state_number, (state, row_height) in enumerate(zip(corner_states, table_row_heights[1:]), start=1):
    row_values = [f"{state.pressure_kpa:.0f}", f"{state.temperature_c:.1f}", f"{state.specific_volume:.4g}",
                  f"{state.enthalpy:.1f}", f"{state.entropy:.4f}"]
    fig.text(table_columns[0][1], row_height, str(state_number), ha="center", va="center", fontweight="bold")
    for row_value, (_, column_center) in zip(row_values, table_columns[1:]):
        fig.text(column_center, row_height, row_value, ha="center", va="center")
    fig.text(0.575, row_height, state.describe_phase(quality_decimals=3), ha="left", va="center")
fig.text(0.79, table_row_heights[0], "At the dot", ha="left", va="center", color="#1565d8", fontweight="bold")
live_readout_lines = [fig.text(0.79, row_height, "", ha="left", va="center") for row_height in table_row_heights[1:]]
fig.text(0.045, 0.03,
         f"{refrigerant[0]}-{refrigerant[1:]}       compressor efficiency = {100 * compressor_isentropic_efficiency:.0f} %       "
         f"w in = {compressor_work:.1f} kJ/kg       q in = {heat_absorbed:.1f} kJ/kg       "
         f"COP = {coefficient_of_performance:.2f}",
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
            f"h = {enthalpy[point_index]:.1f} kJ/kg", phase_names[point_index]]):
        readout_line.set_text(readout_text)

    for trace_lines, moving_dot, x_values, y_values in (
            (ts_traces, ts_dot, entropy, temperature_c), (ph_traces, ph_dot, enthalpy, pressure_kpa)):
        for trace_process, trace_line in enumerate(trace_lines):
            start_index = process_offsets[trace_process]
            end_index = min(point_index, process_offsets[trace_process + 1])
            if end_index > start_index:
                trace_line.set_data(x_values[start_index:end_index + 1], y_values[start_index:end_index + 1])
            else:
                trace_line.set_data([], [])
        moving_dot.set_data([x_values[point_index]], [y_values[point_index]])

# Methods: refrigeration_cycle.gif
# 1. Ideal vapor-compression refrigeration cycle for R-134a with CoolProp properties on the ASHRAE reference state; states numbered 1 compressor inlet, 2 compressor exit, 3 condenser exit, 4 evaporator inlet.
# 2. Saturated vapor enters an adiabatic compressor with the given isentropic efficiency (the thin dashed line to 2s is the isentropic path), the condenser and evaporator are constant pressure, saturated liquid leaves the condenser, and the expansion valve keeps enthalpy constant.
# 3. Inputs are the evaporator and condenser pressures; the state table, energy arrows, live readout and COP line show the computed property values.
# 4. The saturation dome and the cycle are plotted at their computed values on both diagrams, with a log pressure axis on the P-h diagram; nothing is stretched.
# 5. The throttling leg is dashed because it is irreversible; the points along it are constant-enthalpy states at intermediate pressures, drawn only to connect 3 and 4.
# 6. The blue dot marks the same instant on the schematic and both diagrams; the state changes only while the dot is inside a component and holds in the pipes.
animation = FuncAnimation(fig, draw_frame, frames=total_frames, interval=1000 / frames_per_second)
animation.save(output_path, writer=PillowWriter(fps=frames_per_second))
for state_number, state in enumerate(corner_states, start=1):
    print(f"state {state_number}: P={state.pressure_kpa:.0f} kPa  T={state.temperature_c:.2f} C  v={state.specific_volume:.6f}  "
          f"h={state.enthalpy:.2f}  s={state.entropy:.5f}  {state.describe_phase(4)}")
refrigerant_mass_flow = cooling_load_kw / heat_absorbed
print(f"state 2s: T={state_2s.temperature_c:.2f} C  h={state_2s.enthalpy:.2f}  s={state_2s.entropy:.5f}")
print(f"w_in={compressor_work:.2f}  q_out={heat_rejected:.2f}  q_in={heat_absorbed:.2f}  COP={coefficient_of_performance:.3f}")
print(f"for {cooling_load_kw:g} kW of cooling: refrigerant flow={refrigerant_mass_flow:.3f} kg/s  compressor power={refrigerant_mass_flow * compressor_work:.1f} kW  "
      f"heat rejected={refrigerant_mass_flow * heat_rejected:.1f} kW")
