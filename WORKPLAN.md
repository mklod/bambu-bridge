# WORKPLAN

## Next up

- [ ] **First real SuperSlicer print through the bridge** — import `ss_p1s_bundle.ini`, slice something real, "Send and Print". (Transport already print-verified; this exercises the SS GUI + physical printer plumbing.)
- [ ] Verify physical printer survives the bundle import in SS 2.5.59.13; if not, document the manual add in README (one screenshot).
- [ ] Tune the starter 0.20mm/PLA profiles against a known benchmark print; port the user's preferred SS settings from the Voron era.

## Nice to have

- [ ] **Thumbnail/metadata honesty:** regenerate `Metadata/plate_1.json` + `slice_info.config` (print time, filament use, model name) from the uploaded gcode header so the printer screen shows real numbers instead of the template's.
- [ ] Status endpoint passthrough: implement OctoPrint's `GET /api/job` backed by MQTT `pushall`, so SS shows live progress in its upload queue window.
- [ ] Textured-plate toggle without editing gcode (second printer preset in the bundle).
- [ ] AMS support (`use_ams: true` + filament mapping) — only if an AMS ever arrives.
- [ ] Linux service unit + generic installer (bridge.py is already portable).
- [ ] Camera: document RTSPS URL (`rtsps://bblp:<code>@<ip>:322/streaming/live/1`) for OBS/HA use.

## Explicit non-goals

- Forking SuperSlicer's C++ (maintenance treadmill; the shim achieves the same UX).
- Supporting cloud mode or Bambu Connect — the whole point is LAN-only.
- Multi-printer routing (single P1S; add per-printer ports if that ever changes).

## Recovery notes (if something breaks)

- Access code regenerated on printer -> update `config.json` (repo + `C:\Tools\ss-bambu-bridge`), restart task.
- Firmware update -> re-check LAN Only + Developer Mode, test with `python scripts/bambu_lan.py status`.
- Full machine rebuild -> clone repo, `copy config.example.json config.json`, fill, run `scripts\install.ps1`, import SS bundle. Router rule per docs/lan-only-setup.md.
