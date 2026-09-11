# bambu-bridge

Print to a Bambu Lab printer from **SuperSlicer / PrusaSlicer / any OctoPrint-capable slicer**, over pure LAN. No Bambu Studio, no Bambu cloud, no network plugin — a ~250-line Python shim speaks the printer's native protocol directly.

```
Slicer --(OctoPrint upload API)--> bridge.py @ 127.0.0.1:5151
                                     |  wrap .gcode -> .gcode.3mf
                                     +--> FTPS :990  upload to printer SD
                                     +--> MQTT :8883 "project_file" print start
```

Built and print-verified on a **P1S** (July 2026). Should work on P1P/X1C/A1 with Developer Mode; only the P1S is tested.

## Why

- Bambu's protocol is proprietary; only Bambu Studio and OrcaSlicer (via Bambu's closed plugin) can print to these machines. Both inherit the same heavy, laggy UI.
- SuperSlicer's engine and UI are excellent, but it can never speak Bambu.
- Since the "Developer Mode" firmware option exists, the printer exposes plain MQTT + FTPS on the LAN — enough to build this bridge and print from anything.

## Requirements

- Printer: **LAN Only Mode ON + Developer Mode ON** (see [docs/lan-only-setup.md](docs/lan-only-setup.md) — includes fully de-clouding the printer).
- Windows PC on the same LAN (the bridge is trivially portable to Linux/macOS; the installer script is Windows).
- Python 3.10+ with `paho-mqtt`.

## Install (Windows)

1. Clone this repo.
2. `copy config.example.json config.json` and fill in:
   - `printer_host` — printer IP (give it a DHCP reservation; see lan-only-setup doc)
   - `printer_serial` — SN from printer screen (Settings > Device) or the sticker
   - `access_code` — printer screen > Settings > Network > Access Code
3. Run `powershell -ExecutionPolicy Bypass -File scripts\install.ps1`
   - installs `paho-mqtt`, deploys to `C:\Tools\ss-bambu-bridge`, registers the `SSBambuBridge` logon task (windowless via `pythonw`), starts it, and health-checks `/api/version`.

Or just run it in place: `pythonw bridge.py` (config.json must sit next to it).

## Slicer setup

**SuperSlicer:** import `ss_p1s_bundle.ini` (File > Import > Import Config Bundle). You get:

- Printer **"Bambu P1S 0.4 (bridge)"** — correct bed/limits/retraction, and Bambu's full start/end gcode ported to SuperSlicer's placeholder dialect. Adaptive bed leveling (`G29 A` scoped to the part's first-layer bounding box) survives the port.
- Starter **0.20mm** print profile and **PLA** filament profile.
- Physical printer **P1S-LAN** -> OctoPrint at `http://127.0.0.1:5151` (any API key). If the physical printer doesn't survive the bundle import, add it manually: printer icon next to the printer preset dropdown > Add physical printer.

Slice > **Send and Print**. Progress shows on the printer screen (or OrcaSlicer's Device tab if you keep it around as a dashboard).

**Any other slicer:** anything that can upload to OctoPrint works. Point it at `http://127.0.0.1:5151`, API key arbitrary.

### Notes

- Start gcode assumes the smooth PEI / High Temp plate. For textured PEI, uncomment the `G29.1 Z-0.04` line in the printer profile's start gcode.
- SuperSlicer's preview logs `invalid toolchange (T1000)` — harmless; those are Bambu firmware pseudo-tools in the custom gcode.
- No AMS support (single external spool). AMS choreography was deliberately stripped from the ported gcode.
- `make_ss_profile.py` regenerates the bundle inis if you edit the gcode/profiles in it.
- Validate profile edits without the GUI: `superslicer_console.exe --load ss_p1s_flat_validate.ini -g -o out.gcode model.stl`.

## Repo layout

| File | Purpose |
|---|---|
| `bridge.py` | the shim service (OctoPrint API -> FTPS + MQTT) |
| `config.example.json` | copy to `config.json` (gitignored) with your printer's details |
| `template.gcode.3mf` | wrapper template; plate_1.gcode gets swapped with your upload |
| `ss_p1s_bundle.ini` | SuperSlicer config bundle (printer + profiles + physical printer) |
| `ss_p1s_flat_validate.ini` | flat config for CLI placeholder validation |
| `make_ss_profile.py` | regenerates both inis |
| `scripts/install.ps1` | Windows deploy + scheduled task |
| `scripts/bambu_lan.py` | CLI test tool: upload / print / status |
| `docs/lan-only-setup.md` | **kill Bambu cloud + internet, LAN-only printer setup** |
| `docs/protocol.md` | the Bambu LAN protocol, incl. every gotcha we hit |
| `STATUS.md` / `CHANGELOG.md` / `WORKPLAN.md` | project state |

## Troubleshooting

| Symptom | Fix |
|---|---|
| Slicer's "Test" button fails | bridge not running: `schtasks /run /tn SSBambuBridge`; check `bridge.log` |
| Upload 500 | printer off / IP changed / access code regenerated -> `config.json` |
| 502 "printer refused start" | printer busy or unfinished-job dialog on its screen |
| Prints stopped working after firmware update | re-check LAN Only + Developer Mode are still ON |
| Printer reachable by ping but nothing else | see lan-only-setup doc — you used a MAC blacklist instead of a WAN-only block |
| Orca shows "Unknown error." + a hex code (e.g. `[0300 8004]`) on pause/filament runout | Orca Stealth Mode blocks HMS table download and no offline table ships for P1S serials (`01P`). Run `python scripts\orca_hms_offline.py` once (keeps Stealth Mode), or turn Stealth Mode off. Not a bridge issue: Orca talks to the printer directly. |

## Security notes

- The access code is a LAN credential — treat `config.json` like a password file (it's gitignored for a reason).
- The bridge binds to `127.0.0.1` only. Change to `0.0.0.0` at your own risk if other LAN machines should print through it.
- FTPS/MQTT certificate verification is off: the printer uses a self-signed cert. On a home LAN this is the accepted tradeoff (Bambu's own software pins instead; the printer offers no CA you can install).
