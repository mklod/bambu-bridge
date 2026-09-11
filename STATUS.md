# STATUS

**Project state: WORKING / deployed** (2026-07-15)

| Component | State |
|---|---|
| Transport (FTPS upload + MQTT start) | **Print-verified** — 10mm cube printed end-to-end on the P1S, no Bambu software |
| bridge.py service | Running on RYZEN, `127.0.0.1:5151`, logon task `SSBambuBridge` (pythonw, windowless) |
| Upload path via OctoPrint API | Verified: 201 + byte-exact SD size, tested while another print was running |
| "Upload and Print" from SuperSlicer GUI | **Not yet exercised** — same code path as the verified manual start; first real SS print pending |
| SuperSlicer 2.5.59.13 | Installed (`C:\Program Files\SuperSlicer`), bundle import pending user's first run |
| SS profile placeholders | CLI-validated (`superslicer_console --load ss_p1s_flat_validate.ini -g`): all render, incl. adaptive `G29 A` |
| Printer lockdown | LAN Only + Developer Mode ON; R6700v3 Block Services rule (all ports, printer IP); DHCP reservation 192.168.1.22 |
| OrcaSlicer 2.4.2 | Kept as device dashboard; Stealth Mode ON; bound to printer via access code |

## Environment facts

- Printer: P1S, 0.4 nozzle, no AMS, smooth PEI / High Temp plate.
- Deployed copy: `C:\Tools\ss-bambu-bridge` (repo is canonical; redeploy with `scripts\install.ps1`).
- Real credentials live in gitignored `config.json` (repo root + deploy dir).

## Known limitations

- No AMS support (stripped from ported gcode; `use_ams: false` in the start command).
- Template metadata (preview image, time estimate on printer screen) reflects the template cube, not the actual job.
- Windows-only installer; bridge.py itself is portable.
- Only P1S tested.

## 2026-09-11 — Orca "Unknown error." dialogs (not a bridge bug)

- Orca (Stealth Mode ON) showed "Unknown error." + `[0300 8004]` on filament runout because it can't download the P1S (`01P`) HMS table and ships none offline. Installed `hms_en_01P.json` / `hms_action_01P.json` into `%APPDATA%\OrcaSlicer\hms\` via `scripts/orca_hms_offline.py`. Stealth Mode kept. Confirmation pending next runout/pause.
- Bridge itself: healthy, listening on 5151, zero ERROR lines; no uploads since 2026-07-17 (Orca prints go direct).
