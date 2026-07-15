# CLI test tool for the Bambu LAN transport. Reads ..\config.json.
#   python bambu_lan.py upload <local_file> <remote_name>   FTPS upload to SD
#   python bambu_lan.py print <remote_name>                 MQTT print start
#   python bambu_lan.py status                              one-shot state poll
import json
import ssl
import sys
import time
from pathlib import Path

import paho.mqtt.client as mqtt

sys.path.insert(0, str(Path(__file__).parent.parent))
from bridge import ftps_upload, mqtt_start_print, PRINTER_HOST, PRINTER_SERIAL, ACCESS_CODE


def status():
    seen = {}

    def on_connect(c, u, f, r, p=None):
        c.subscribe(f"device/{PRINTER_SERIAL}/report")
        c.publish(f"device/{PRINTER_SERIAL}/request",
                  json.dumps({"pushing": {"sequence_id": "1", "command": "pushall"}}))

    def on_message(c, u, m):
        d = json.loads(m.payload).get("print", {})
        for k in ("gcode_state", "mc_percent", "layer_num", "mc_remaining_time",
                  "nozzle_temper", "bed_temper", "subtask_name"):
            if k in d:
                seen[k] = d[k]

    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="bambu-lan-status")
    c.username_pw_set("bblp", ACCESS_CODE)
    c.tls_set(cert_reqs=ssl.CERT_NONE)
    c.tls_insecure_set(True)
    c.on_connect = on_connect
    c.on_message = on_message
    c.connect(PRINTER_HOST, 8883, 10)
    c.loop_start()
    time.sleep(6)
    c.loop_stop()
    return seen


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "upload":
        data = Path(sys.argv[2]).read_bytes()
        ftps_upload(data, sys.argv[3])
        print(f"uploaded {len(data)} bytes as {sys.argv[3]}")
    elif cmd == "print":
        print("ack:", mqtt_start_print(sys.argv[2]))
    elif cmd == "status":
        print(status())
    else:
        print(__doc__)
