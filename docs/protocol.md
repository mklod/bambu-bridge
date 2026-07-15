# The Bambu LAN protocol (as used by bambu-bridge)

Everything below requires LAN Only Mode + Developer Mode on the printer. Credentials for every service: user **`bblp`**, password = the printer's **access code**. All connections are TLS with a self-signed device certificate (verify off or pin it yourself).

## Services

| Port | Protocol | Used for |
|---|---|---|
| 8883 | MQTT over TLS | control, status, print start |
| 990 | FTPS (implicit TLS) | file upload to the SD card |
| 322 | RTSPS | chamber camera (not used by the bridge) |

## MQTT

- **Request topic:** `device/<SERIAL>/request`
- **Report topic:** `device/<SERIAL>/report`

### Gotcha 1: no wildcard subscriptions

Subscribing to `device/+/report` gets the client **disconnected immediately and repeatedly** on dev-mode firmware. It looks like an auth failure loop (connect succeeds, then drops). Always subscribe to the exact serial.

### Start a print

The job file must already be on the SD card (see FTPS below), named `<name>.gcode.3mf`. Publish to the request topic:

```json
{"print": {"sequence_id": "0", "command": "project_file",
           "param": "Metadata/plate_1.gcode", "url": "ftp://<name>.gcode.3mf",
           "subtask_name": "<name>", "use_ams": false, "timelapse": false,
           "bed_leveling": true, "flow_cali": false, "vibration_cali": false,
           "layer_inspect": false,
           "profile_id": "0", "project_id": "0", "subtask_id": "0", "task_id": "0"}}
```

The printer answers on the report topic with the same `command` and `"result": "success"` (or a reason), then `gcode_state` transitions to `RUNNING`.

### Poll status

```json
{"pushing": {"sequence_id": "1", "command": "pushall"}}
```

triggers a full state dump on the report topic: `gcode_state` (IDLE/RUNNING/PAUSE/FINISH/FAILED), `mc_percent`, `mc_remaining_time` (minutes), `layer_num`, `nozzle_temper`, `bed_temper`, `subtask_name`, AMS state, etc. Incremental reports follow automatically while connected.

## FTPS

Implicit TLS on port 990 (the socket is TLS from byte zero — not `AUTH TLS`). Upload the `.gcode.3mf` to the SD root with `STOR`.

### Gotcha 2: no close_notify on the data socket

The printer never performs a proper TLS shutdown on data connections. Python's `ftplib.storbinary()` calls `conn.unwrap()` after the transfer and **hangs until timeout** even though the upload succeeded. Workaround (what bridge.py does): drive `transfercmd()` manually, close without unwrap, then verify with `SIZE`:

```python
ftp.voidcmd("TYPE I")
with ftp.transfercmd(f"STOR {name}") as conn:
    while (buf := f.read(8192)):
        conn.sendall(buf)
ftp.voidresp()
assert ftp.size(name) == len(data)
```

`ftplib.FTP_TLS` also needs a subclass to do implicit TLS at all (wrap the socket in the `sock` setter — see `ImplicitFTP_TLS` in bridge.py).

## The .gcode.3mf container

A Bambu "sliced project" is a plain zip:

```
[Content_Types].xml
_rels/.rels
3D/3dmodel.model                  (+ Objects/, _rels/)
Metadata/plate_1.gcode            <-- the only part the printer executes
Metadata/plate_1.gcode.md5        <-- uppercase hex MD5 of the gcode
Metadata/plate_1.json             preview/estimate metadata (cosmetic)
Metadata/project_settings.config  slicer settings echo (cosmetic)
Metadata/slice_info.config        filament/plate info (cosmetic-ish)
Metadata/model_settings.config
```

**Gotcha 3:** plain `.gcode` can't be started over MQTT on current firmware — it must be inside this container. The bridge therefore keeps one real sliced project as `template.gcode.3mf` and swaps in the uploaded gcode + fresh md5. The printer executes the new gcode; the stale preview metadata only affects what the thumbnail/estimate would show.

The gcode itself must open with Bambu's start choreography (homing, wipe, leveling, purge) — on a normal setup that comes from the slicer's machine start gcode (see the ported profile in `ss_p1s_bundle.ini`).

## Client count / stability notes

- Multiple concurrent MQTT clients are fine (slicer + bridge + HA coexist).
- Uploading files while a print runs is fine.
- If the access code is regenerated on the printer screen, every client dies at the next connect — nothing tells you why. Check that first.
