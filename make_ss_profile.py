# Generates the SuperSlicer config bundle for the Bambu P1S (LAN bridge setup)
# and a flat config used to CLI-validate the custom gcode placeholders.
# Output: C:\Tools\ss-bambu-bridge\ss_p1s_bundle.ini (File > Import > Config Bundle in SS)

from pathlib import Path

OUT_DIR = Path(__file__).parent

START_GCODE = r"""
;===== SuperSlicer port of Bambu P1S-0.4 start gcode (Orca 2.4.2, machine date 20250822) =====
;===== adapted 2026-07-15: SS placeholder dialect, no AMS, smooth/high-temp plate =====
M104 S75 ;set extruder temp to turn on the HB fan and prevent filament oozing from nozzle
M710 A1 S255 ;turn on MC fan by default(P1S)
;===== reset machine status =================
M290 X40 Y40 Z2.6666666
G91
M17 Z0.4 ; lower the z-motor current
G380 S2 Z30 F300 ; lower the hotbed , to prevent the nozzle is below the hotbed
G380 S2 Z-25 F300 ;
G1 Z5 F300;
G90
M17 X1.2 Y1.2 Z0.75 ; reset motor current to default
M960 S5 P1 ; turn on logo lamp
G90
M220 S100 ;Reset Feedrate
M221 S100 ;Reset Flowrate
M73.2   R1.0 ;Reset left time magnitude
M1002 set_gcode_claim_speed_level : 5
M221 X0 Y0 Z0 ; turn off soft endstop to prevent protential logic problem
G29.1 Z{+0.0} ; clear z-trim value first
M204 S10000 ; init ACC set to 10m/s^2

;===== heatbed preheat ====================
M1002 gcode_claim_action : 2
M140 S{first_layer_bed_temperature[0]} ;set bed temp
M190 S{first_layer_bed_temperature[0]} ;wait for bed temp

;=============turn on fans to prevent PLA jamming=================
{if filament_type[0]=="PLA" and first_layer_bed_temperature[0] > 45}
M106 P3 S180 ;Prevent PLA from jamming
{endif}
M106 P2 S100 ; turn on big fan ,to cool down toolhead

;===== prepare print temperature and material ==========
M104 S{first_layer_temperature[0]} ;set extruder temp
G91
G0 Z10 F1200
G90
G28 X
M975 S1 ; turn on
G1 X60 F12000
G1 Y245
G1 Y265 F3000
M620 M
M620 S0A   ; switch material if AMS exist
    M109 S{first_layer_temperature[0]}
    G1 X120 F12000

    G1 X20 Y50 F12000
    G1 Y-3
    T0
    G1 X54 F12000
    G1 Y265
    M400
M621 S0A
M620.1 E F523.843 T240

M412 S1 ; ===turn on filament runout detection===

M109 S250 ;set nozzle to common flush temp
M106 P1 S0
G92 E0
G1 E50 F200
M400
M104 S{first_layer_temperature[0]}
G92 E0
G1 E50 F200
M400
M106 P1 S255
G92 E0
G1 E5 F300
M109 S{first_layer_temperature[0]-20} ; drop nozzle temp, make filament shink a bit
G92 E0
G1 E-0.5 F300

G1 X70 F9000
G1 X76 F15000
G1 X65 F15000
G1 X76 F15000
G1 X65 F15000; shake to put down garbage
G1 X80 F6000
G1 X95 F15000
G1 X80 F15000
G1 X165 F15000; wipe and shake
M400
M106 P1 S0
;===== prepare print temperature and material end =====

;===== wipe nozzle ===============================
M1002 gcode_claim_action : 14
M975 S1
M106 S255
G1 X65 Y230 F18000
G1 Y264 F6000
M109 S{first_layer_temperature[0]-20}
G1 X100 F18000 ; first wipe mouth

G0 X135 Y253 F20000  ; move to exposed steel surface edge
G28 Z P0 T300; home z with low precision,permit 300deg temperature
G29.2 S0 ; turn off ABL
G0 Z5 F20000

G1 X60 Y265
G92 E0
G1 E-0.5 F300 ; retrack more
G1 X100 F5000; second wipe mouth
G1 X70 F15000
G1 X100 F5000
G1 X70 F15000
G1 X100 F5000
G1 X70 F15000
G1 X100 F5000
G1 X70 F15000
G1 X90 F5000
G0 X128 Y261 Z-1.5 F20000  ; move to exposed steel surface and stop the nozzle
M104 S140 ; set temp down to heatbed acceptable
M106 S255 ; turn on fan (G28 has turn off fan)

M221 S; push soft endstop status
M221 Z0 ;turn off Z axis endstop
G0 Z0.5 F20000
G0 X125 Y259.5 Z-1.01
G0 X131 F211
G0 X124
G0 Z0.5 F20000
G0 X125 Y262.5
G0 Z-1.01
G0 X131 F211
G0 X124
G0 Z0.5 F20000
G0 X125 Y260.0
G0 Z-1.01
G0 X131 F211
G0 X124
G0 Z0.5 F20000
G0 X125 Y262.0
G0 Z-1.01
G0 X131 F211
G0 X124
G0 Z0.5 F20000
G0 X125 Y260.5
G0 Z-1.01
G0 X131 F211
G0 X124
G0 Z0.5 F20000
G0 X125 Y261.5
G0 Z-1.01
G0 X131 F211
G0 X124
G0 Z0.5 F20000
G0 X125 Y261.0
G0 Z-1.01
G0 X131 F211
G0 X124
G0 X128
G2 I0.5 J0 F300
G2 I0.5 J0 F300
G2 I0.5 J0 F300
G2 I0.5 J0 F300

M109 S140 ; wait nozzle temp down to heatbed acceptable
G2 I0.5 J0 F3000
G2 I0.5 J0 F3000
G2 I0.5 J0 F3000
G2 I0.5 J0 F3000

M221 R; pop softend status
G1 Z10 F1200
M400
G1 Z10
G1 F30000
G1 X230 Y15
G29.2 S1 ; turn on ABL
M106 S0 ; turn off fan , too noisy
;===== wipe nozzle end ================================

;===== bed leveling ==================================
M1002 judge_flag g29_before_print_flag
M622 J1

    M1002 gcode_claim_action : 1
    G29 A X{first_layer_print_min[0]} Y{first_layer_print_min[1]} I{first_layer_print_max[0]-first_layer_print_min[0]} J{first_layer_print_max[1]-first_layer_print_min[1]}
    M400
    M500 ; save cali data

M623
;===== bed leveling end ================================

;===== home after wipe mouth============================
M1002 judge_flag g29_before_print_flag
M622 J0

    M1002 gcode_claim_action : 13
    G28

M623
;===== home after wipe mouth end =======================

M975 S1 ; turn on vibration supression

;=============turn on fans to prevent PLA jamming=================
{if filament_type[0]=="PLA" and first_layer_bed_temperature[0] > 45}
M106 P3 S180 ;Prevent PLA from jamming
{endif}
M106 P2 S100 ; turn on big fan ,to cool down toolhead

M104 S{first_layer_temperature[0]} ; set extrude temp earlier, to reduce wait time

;===== mech mode fast check============================
G1 X128 Y128 Z10 F20000
M400 P200
M970.3 Q1 A7 B30 C80  H15 K0
M974 Q1 S2 P0

G1 X128 Y128 Z10 F20000
M400 P200
M970.3 Q0 A7 B30 C90 Q0 H15 K0
M974 Q0 S2 P0

M975 S1
G1 F30000
G1 X230 Y15
G28 X ; re-home XY
;===== mech mode fast check end ========================

;===== nozzle load line ===============================
M975 S1
G90
M83
T1000
G1 X18.0 Y1.0 Z0.8 F18000;Move to start position
M109 S{first_layer_temperature[0]}
G1 Z0.2
G0 E2 F300
G0 X240 E15 F8400
G0 Y11 E0.700 F2100
G0 X239.5
G0 E0.2
G0 Y1.5 E0.700
G0 X18 E15 F8400
M400

;===== Textured PEI Plate: uncomment the next line if you switch to the textured plate ==
;G29.1 Z-0.04 ; nozzle touches texture tops when homing on textured plate

;========turn off light and wait extrude temperature =============
M1002 gcode_claim_action : 0
M106 S0 ; turn off fan
M106 P2 S0 ; turn off big fan
M106 P3 S0 ; turn off chamber fan

M975 S1 ; turn on mech mode supression
""".strip()

END_GCODE = r"""
;===== SuperSlicer port of Bambu P1S end gcode (date 20230428) =====
M400 ; wait for buffer to clear
G92 E0 ; zero the extruder
G1 E-0.8 F1800 ; retract
G1 Z{max_layer_z + 0.5} F900 ; lower z a little
G1 X65 Y245 F12000 ; move to safe pos
G1 Y265 F3000

G1 X65 Y245 F12000
G1 Y265 F3000
M140 S0 ; turn off bed
M106 S0 ; turn off fan
M106 P2 S0 ; turn off remote part cooling fan
M106 P3 S0 ; turn off chamber cooling fan

G1 X100 F12000 ; wipe
; pull back filament to AMS
M620 S255
G1 X20 Y50 F12000
G1 Y-3
T255
G1 X65 F12000
G1 Y265
G1 X100 F12000 ; wipe
M621 S255
M104 S0 ; turn off hotend

M622.1 S1 ; for prev firmware, default turned on
M1002 judge_flag timelapse_record_flag
M622 J1
    M400 ; wait all motion done
    M991 S0 P-1 ;end smooth timelapse at safe pos
    M400 S3 ;wait for last picture to be taken
M623; end of "timelapse_record_flag"

M400 ; wait all motion done
M17 S
M17 Z0.4 ; lower z motor current to reduce impact if there is something in the bottom
{if (max_layer_z + 100.0) < 250}
    G1 Z{max_layer_z + 100.0} F600
    G1 Z{max_layer_z + 98.0}
{else}
    G1 Z250 F600
    G1 Z248
{endif}
M400 P100
M17 R ; restore z current

M220 S100  ; Reset feedrate magnitude
M201.2 K1.0 ; Reset acc magnitude
M73.2   R1.0 ;Reset left time magnitude
M1002 set_gcode_claim_speed_level : 0

M17 X0.8 Y0.8 Z0.5 ; lower motor current to 45% power
""".strip()

def ini_escape(g):
    return g.replace("\n", "\\n")

PRINTER = {
    "printer_technology": "FFF",
    "gcode_flavor": "marlin",
    "bed_shape": "0x0,256x0,256x256,0x256",
    "max_print_height": "250",
    "nozzle_diameter": "0.4",
    "extruder_colour": '""',
    "retract_length": "0.8",
    "retract_speed": "30",
    "deretract_speed": "30",
    "retract_lift": "0.4",
    "retract_lift_above": "0",
    "retract_lift_below": "249",
    "retract_before_travel": "1",
    "retract_layer_change": "1",
    "retract_before_wipe": "0%",
    "wipe": "1",
    "single_extruder_multi_material": "0",
    "machine_limits_usage": "emit_to_gcode",
    "machine_max_feedrate_x": "500,200",
    "machine_max_feedrate_y": "500,200",
    "machine_max_feedrate_z": "20,20",
    "machine_max_feedrate_e": "30,30",
    "machine_max_acceleration_x": "20000,20000",
    "machine_max_acceleration_y": "20000,20000",
    "machine_max_acceleration_z": "500,200",
    "machine_max_acceleration_e": "5000,5000",
    "machine_max_acceleration_extruding": "20000,20000",
    "machine_max_acceleration_retracting": "5000,5000",
    "machine_max_acceleration_travel": "9000,9000",
    "machine_max_jerk_x": "9,9",
    "machine_max_jerk_y": "9,9",
    "machine_max_jerk_z": "3,3",
    "machine_max_jerk_e": "2.5,2.5",
    "machine_min_extruding_rate": "0,0",
    "machine_min_travel_rate": "0,0",
    "silent_mode": "0",
    "use_relative_e_distances": "1",
    "use_firmware_retraction": "0",
    "start_gcode": ini_escape(START_GCODE),
    "end_gcode": ini_escape(END_GCODE),
    "printer_notes": "Bambu P1S via ss-bambu-bridge (127.0.0.1:5151). Smooth PEI / High Temp plate assumed; see start gcode comment for textured plate.",
}

# Derived from Bambu "0.20mm Standard @BBL X1C" (fdm_process_common merged in).
# Stock infill is "crosshatch" which SS doesn't have; grid was Bambu's default
# before crosshatch existed and is the closest match.
PRINT = {
    "layer_height": "0.2",
    "first_layer_height": "0.2",
    "perimeters": "2",
    "top_solid_layers": "3",
    "bottom_solid_layers": "3",
    "fill_density": "15%",
    "fill_pattern": "grid",
    "seam_position": "aligned",
    "extrusion_width": "0.42",
    "first_layer_extrusion_width": "0.5",
    "perimeter_extrusion_width": "0.42",
    "external_perimeter_extrusion_width": "0.42",
    "infill_extrusion_width": "0.45",
    "solid_infill_extrusion_width": "0.42",
    "top_infill_extrusion_width": "0.42",
    "perimeter_speed": "300",
    "external_perimeter_speed": "200",
    "infill_speed": "270",
    "solid_infill_speed": "250",
    "top_solid_infill_speed": "200",
    "gap_fill_speed": "250",
    "travel_speed": "500",
    "first_layer_speed": "50",
    "bridge_speed": "50",
    # Overhang slowdown. Orca/Bambu tiers by unsupported fraction of line
    # width (25-50% -> 50mm/s, 50-75% -> 30, >75% -> 10); SS has a single
    # threshold in % of NOZZLE diameter. Default 55% (=0.22mm) let a 45deg
    # face (0.2mm unsupported/layer) run at full 200mm/s -> drooping edges.
    # 25% (=0.1mm) matches where Orca's slowdown kicks in.
    "overhangs_speed": "50",
    "overhangs_width_speed": "25%",
    "default_acceleration": "10000",
    "first_layer_acceleration": "500",
    "perimeter_acceleration": "10000",
    "external_perimeter_acceleration": "5000",
    "infill_acceleration": "10000",
    "solid_infill_acceleration": "10000",
    "top_solid_infill_acceleration": "2000",
    "travel_acceleration": "10000",
    "skirts": "0",
    "brim_width": "0",
}

# Filaments derived from Bambu stock profiles (fdm_filament_* chains merged):
# "SUNLU PLA Matte @BBL X1C" and "Fiberon PA612-CF15 @BBL X1". Bed temps are
# the hot_plate values (smooth PEI / High Temp plate).
FILAMENTS = {
    "P1S Sunlu PLA": {
        "filament_type": "PLA",
        "filament_diameter": "1.75",
        "extrusion_multiplier": "0.98",
        "filament_density": "1.3",
        "temperature": "220",
        "first_layer_temperature": "220",
        "bed_temperature": "55",
        "first_layer_bed_temperature": "55",
        "filament_max_volumetric_speed": "21",
        "fan_always_on": "1",
        "min_fan_speed": "100",
        "max_fan_speed": "100",
        "bridge_fan_speed": "100",
        "disable_fan_first_layers": "1",
        "full_fan_speed_layer": "0",
        "slowdown_below_layer_time": "4",
        "min_print_speed": "20",
    },
    # Bambu stock values EXCEPT bed + cooling, which follow Polymaker's
    # Warp-Free requirements (fiberon.polymaker.com): bed 40-50C ONLY (>50C
    # disables the warp-free mechanism - do NOT use Bambu's 100C default),
    # part cooling fan fully OFF, no cooling slowdown.
    "P1S Fiberon PA612-CF15": {
        "filament_type": "PA-CF",
        "filament_diameter": "1.75",
        "extrusion_multiplier": "0.96",
        "filament_density": "1.03",
        "temperature": "290",
        "first_layer_temperature": "290",
        "bed_temperature": "45",
        "first_layer_bed_temperature": "45",
        "filament_max_volumetric_speed": "8",
        "fan_always_on": "0",
        "min_fan_speed": "0",
        "max_fan_speed": "0",
        "bridge_fan_speed": "0",
        "disable_fan_first_layers": "1000",
        "full_fan_speed_layer": "0",
        "slowdown_below_layer_time": "0",
        "min_print_speed": "10",
    },
}

PHYSICAL = {
    "host_type": "octoprint",
    "print_host": "http://127.0.0.1:5151",
    "printhost_apikey": "bridge",
}

PRESET_NAMES = {
    "print": "P1S 0.20mm",
    "filament": "P1S Sunlu PLA",   # default selection; all FILAMENTS get written
    "printer": "P1S 0.4",
    "physical_printer": "P1S LAN",
}

# preset files from earlier naming schemes, cleaned up by the seeder
OLD_PRESET_FILES = [
    ("print", "0.20mm P1S (bridge)"),
    ("filament", "PLA P1S (bridge)"),
    ("printer", "Bambu P1S 0.4 (bridge)"),
    ("physical_printer", "P1S-LAN"),
]


def section(name, kv):
    return f"[{name}]\n" + "".join(f"{k} = {v}\n" for k, v in kv.items())


def main():
    parts = [section(f"print:{PRESET_NAMES['print']}", PRINT)]
    for fname, fdict in FILAMENTS.items():
        parts.append(section(f"filament:{fname}", fdict))
    parts.append(section(f"printer:{PRESET_NAMES['printer']}", PRINTER))
    parts.append(section(f"physical_printer:{PRESET_NAMES['physical_printer']}", PHYSICAL))
    parts.append(f"[presets]\nprint = {PRESET_NAMES['print']}\nfilament = {PRESET_NAMES['filament']}\nprinter = {PRESET_NAMES['printer']}\n")
    (OUT_DIR / "ss_p1s_bundle.ini").write_text("\n".join(parts), encoding="utf-8")

    flat = {}
    for d in (PRINT, FILAMENTS[PRESET_NAMES["filament"]], PRINTER):
        flat.update(d)
    flat_text = "".join(f"{k} = {v}\n" for k, v in flat.items())
    (OUT_DIR / "ss_p1s_flat_validate.ini").write_text(flat_text, encoding="utf-8")
    print("wrote ss_p1s_bundle.ini and ss_p1s_flat_validate.ini")


if __name__ == "__main__":
    main()
