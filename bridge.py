# bambu-bridge: OctoPrint-API shim that lets any OctoPrint-capable slicer
# (SuperSlicer, PrusaSlicer, Cura w/ plugin, ...) print to a Bambu Lab printer
# over pure LAN (FTPS upload + MQTT print start). Requires LAN Only Mode +
# Developer Mode on the printer. No Bambu software, no cloud.
#
# Slicer physical printer config: host type "OctoPrint", host 127.0.0.1:5151,
# any API key. "Upload" = file lands on printer SD. "Upload and Print" = starts too.
#
# Plain .gcode is wrapped into a .gcode.3mf by swapping Metadata/plate_1.gcode
# inside template.gcode.3mf (a real sliced project); the printer executes the
# gcode, the template's preview/estimate metadata is cosmetic only.
#
# Configuration lives in config.json next to this file (see config.example.json).

import hashlib
import io
import json
import re
import ssl
import time
import zipfile
import ftplib
from email.parser import BytesParser
from email.policy import default as email_default
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import paho.mqtt.client as mqtt

BASE_DIR = Path(__file__).parent
CONFIG = json.loads((BASE_DIR / "config.json").read_text())
PRINTER_HOST = CONFIG["printer_host"]
PRINTER_SERIAL = CONFIG["printer_serial"]
ACCESS_CODE = CONFIG["access_code"]
LISTEN_PORT = int(CONFIG.get("listen_port", 5151))
TEMPLATE = BASE_DIR / "template.gcode.3mf"
LOG_FILE = BASE_DIR / "bridge.log"


def log(msg):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        if LOG_FILE.exists() and LOG_FILE.stat().st_size > 1_000_000:
            LOG_FILE.write_text("".join(LOG_FILE.read_text().splitlines(True)[-200:]))
        with open(LOG_FILE, "a") as f:
            f.write(f"{ts}  {msg}\n")
    except OSError:
        pass


class ImplicitFTP_TLS(ftplib.FTP_TLS):
    """FTP_TLS for implicit TLS (port 990) as Bambu printers use."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._sock = None

    @property
    def sock(self):
        return self._sock

    @sock.setter
    def sock(self, value):
        if value is not None and not isinstance(value, ssl.SSLSocket):
            value = self.context.wrap_socket(value)
        self._sock = value


def wrap_gcode_in_3mf(gcode_bytes):
    """Return .gcode.3mf bytes: template with plate_1.gcode + md5 swapped."""
    out = io.BytesIO()
    with zipfile.ZipFile(TEMPLATE) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "Metadata/plate_1.gcode":
                zout.writestr(item.filename, gcode_bytes)
            elif item.filename == "Metadata/plate_1.gcode.md5":
                zout.writestr(item.filename, hashlib.md5(gcode_bytes).hexdigest().upper())
            else:
                zout.writestr(item, zin.read(item.filename))
    return out.getvalue()


def ftps_upload(data, remote_name):
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    ftp = ImplicitFTP_TLS(context=ctx)
    ftp.connect(PRINTER_HOST, 990, timeout=15)
    ftp.login("bblp", ACCESS_CODE)
    ftp.prot_p()
    # storbinary minus conn.unwrap(): the printer never sends TLS close_notify
    # on the data socket, so ftplib's unwrap() would hang until timeout.
    src = io.BytesIO(data)
    ftp.voidcmd("TYPE I")
    with ftp.transfercmd(f"STOR {remote_name}") as conn:
        while True:
            buf = src.read(8192)
            if not buf:
                break
            conn.sendall(buf)
    ftp.voidresp()
    size = ftp.size(remote_name)
    ftp.quit()
    if size != len(data):
        raise RuntimeError(f"upload size mismatch: sent {len(data)}, remote {size}")


def mqtt_start_print(remote_name):
    payload = {
        "print": {
            "sequence_id": "0",
            "command": "project_file",
            "param": "Metadata/plate_1.gcode",
            "url": f"ftp://{remote_name}",
            "subtask_name": remote_name,
            "use_ams": False,
            "timelapse": False,
            "bed_leveling": True,
            "flow_cali": False,
            "vibration_cali": False,
            "layer_inspect": False,
            "profile_id": "0",
            "project_id": "0",
            "subtask_id": "0",
            "task_id": "0",
        }
    }
    result = {}

    def on_connect(client, userdata, flags, reason, properties=None):
        # NOTE: exact topic only -- wildcard subscriptions (device/+/report)
        # get the client disconnected by dev-mode firmware.
        client.subscribe(f"device/{PRINTER_SERIAL}/report")
        client.publish(f"device/{PRINTER_SERIAL}/request", json.dumps(payload))

    def on_message(client, userdata, msg):
        try:
            p = json.loads(msg.payload).get("print", {})
        except ValueError:
            return
        if p.get("command") == "project_file":
            result["ack"] = p.get("result")

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="bambu-bridge")
    c.username_pw_set("bblp", ACCESS_CODE)
    c.tls_set(cert_reqs=ssl.CERT_NONE)
    c.tls_insecure_set(True)
    c.on_connect = on_connect
    c.on_message = on_message
    c.connect(PRINTER_HOST, 8883, 10)
    c.loop_start()
    for _ in range(40):
        if "ack" in result:
            break
        time.sleep(0.25)
    c.loop_stop()
    c.disconnect()
    return result.get("ack")


def sanitize(name):
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    if name.endswith(".gcode"):
        name += ".3mf"
    elif not name.endswith(".gcode.3mf"):
        name += ".gcode.3mf"
    return name


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # our own log() instead

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/api/version"):
            self._json(200, {"api": "0.1", "server": "1.5.0",
                             "text": "OctoPrint 1.5.0 (bambu-bridge)"})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        if not self.path.startswith("/api/files/local"):
            self._json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers["Content-Length"])
            ctype = self.headers["Content-Type"]
            raw = self.rfile.read(length)
            msg = BytesParser(policy=email_default).parsebytes(
                b"Content-Type: " + ctype.encode() + b"\r\n\r\n" + raw)
            fields = {}
            filename = None
            gcode = None
            for part in msg.iter_parts():
                name = part.get_param("name", header="content-disposition")
                if name == "file":
                    filename = part.get_filename() or "upload.gcode"
                    gcode = part.get_payload(decode=True)
                else:
                    fields[name] = part.get_content().strip()
            if gcode is None:
                self._json(400, {"error": "no file part"})
                return
            want_print = fields.get("print", "false").lower() == "true"
            remote = sanitize(filename)
            log(f"upload: {filename} ({len(gcode)}b) print={want_print}")

            if filename.endswith(".3mf"):
                data = gcode  # already a project file
            else:
                data = wrap_gcode_in_3mf(gcode)
            ftps_upload(data, remote)
            log(f"ftps ok: {remote} ({len(data)}b)")

            if want_print:
                ack = mqtt_start_print(remote)
                log(f"print start ack: {ack}")
                if ack != "success":
                    self._json(502, {"error": f"printer refused start: {ack}"})
                    return
            self._json(201, {"done": True, "files": {"local": {
                "name": remote, "origin": "local"}}})
        except Exception as e:
            log(f"ERROR: {e!r}")
            self._json(500, {"error": str(e)})


if __name__ == "__main__":
    log(f"bridge starting on 127.0.0.1:{LISTEN_PORT} -> {PRINTER_HOST} (SN {PRINTER_SERIAL})")
    ThreadingHTTPServer(("127.0.0.1", LISTEN_PORT), Handler).serve_forever()
