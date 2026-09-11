# CHANGELOG

## 2026-09-11 — Orca "Unknown error." on pause / filament runout

- **Diagnosed:** printer pushed `gcode_state PAUSE`, `print_error 50364420` (`0300 8004` = "Filament ran out. Please load new filament."). Orca 2.4.2 showed "Unknown error." because `HMSQuery::should_disable_hms()` is true in Stealth Mode, so the `hms_en_01P.json` table is never downloaded, and Orca only bundles offline tables for H2-series serial prefixes (093/094/22E/239). Bridge not involved (Orca prints go direct; no bridge uploads since 2026-07-17).
- **Fix:** `scripts/orca_hms_offline.py` fetches `hms_en_01P.json` + `hms_action_01P.json` from `e.bambulab.com` the way Orca does and installs them in `%APPDATA%\OrcaSlicer\hms\`; Orca's `load_from_local()` runs before the stealth check, so the tables are used with Stealth Mode still on. Installed on RYZEN (ver 202609072040). Verify at the next runout: dialog should read "Filament ran out..." with Resume/Load buttons.

## 2026-07-15 — v0.1.0: working end-to-end

- **Protocol proven:** FTPS upload (implicit TLS :990) + MQTT `project_file` start (:8883) printed a test cube on the P1S with zero Bambu software. ACK `result: success`, state `RUNNING`, print completed.
- **bridge.py:** OctoPrint-API shim (`/api/version`, `POST /api/files/local`) on 127.0.0.1:5151; wraps plain gcode into `.gcode.3mf` via template swap (plate_1.gcode + md5); honors the `print=true` flag; logs to bridge.log (self-truncating).
- Worked around ftplib hang: printer sends no TLS close_notify on FTPS data sockets — manual `transfercmd` loop instead of `storbinary`, verify via `SIZE`.
- Discovered dev-mode MQTT kicks clients that use wildcard subscriptions; exact-topic only.
- **SuperSlicer 2.5.59.13** installed (portable zip; project dormant since 2024-07, no winget package).
- **SS profile bundle:** Bambu P1S start/end gcode hand-ported from OrcaSlicer's machine profile to SS placeholder dialect (temps from filament profile, adaptive `G29 A` leveling from `first_layer_print_min/max`, AMS branches stripped, purge/flush expressions frozen to rendered values F8400/F2100/`M620.1 E F523.843 T240`). CLI-validated with `superslicer_console`.
- **Printer de-clouded:** LAN Only + Developer Mode; DHCP reservation; R6700v3 Block Services rule TCP/UDP 1-65535 for the printer IP. Learned: Netgear "Access Control" is an L2 MAC blacklist that kills LAN printing too — Block Services is the correct WAN-only filter.
- Repo-ified: config.json extracted (gitignored), install.ps1 (deploy + `SSBambuBridge` logon task + health check), CLI test tool `scripts/bambu_lan.py`, docs (protocol, lan-only-setup).

### Session archaeology (same day, context)

- OrcaSlicer 2.4.2 installed via winget; Bambu Studio P1S setup replicated (presets incl. custom Fiberon PA612-CF15 + 0.20mm Fiberon); Stealth Mode ON; printer bound by access code (Manual Setup — SSDP discovery needed a Windows Firewall allow rule).
- Orca UI lag mitigated: GPU High-Performance pin + BambuDragWatcher extended to orca-slicer.
