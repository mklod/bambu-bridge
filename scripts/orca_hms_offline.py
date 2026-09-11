# Last modified: 2026-09-11--1514
r"""Install Bambu HMS error tables for OrcaSlicer running in Stealth Mode.

Why: Orca's HMSQuery::should_disable_hms() returns true when Stealth Mode is on,
so Orca never downloads hms_<lang>_<SNprefix>.json from e.bambulab.com. Orca only
ships offline tables for H2-series serial prefixes (093/094/22E/239); a P1S
(serial prefix 01P) has none, so every print_error shows as "Unknown error."
with just the hex code (e.g. [0300 8004] = filament ran out).

Orca still calls load_from_local() BEFORE the stealth check, so dropping the two
files into %APPDATA%\OrcaSlicer\hms\ is enough. This script fetches them exactly
the way Orca does (same host, same query) and installs them. Re-run occasionally
to pick up newer tables (the "ver" field is a timestamp).

Usage: python scripts/orca_hms_offline.py [SERIAL_PREFIX] [LANG]
       defaults: 01P (P1S), en
"""
import json
import os
import sys
import urllib.request
from pathlib import Path

HOST = "e.bambulab.com"  # AppConfig::get_hms_host() in OrcaSlicer 2.4.x


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "orca_hms_offline/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def main():
    prefix = sys.argv[1] if len(sys.argv) > 1 else "01P"
    lang = sys.argv[2] if len(sys.argv) > 2 else "en"
    dest = Path(os.environ["APPDATA"]) / "OrcaSlicer" / "hms"
    dest.mkdir(parents=True, exist_ok=True)
    jobs = {
        f"hms_{lang}_{prefix}.json": f"https://{HOST}/query.php?lang={lang}&v=0&d={prefix}",
        f"hms_action_{prefix}.json": f"https://{HOST}/hms/GetActionImage.php?v=0&d={prefix}",
    }
    for name, url in jobs.items():
        raw = fetch(url)
        j = json.loads(raw)
        if j.get("result") != 0 or "data" not in j or "ver" not in j:
            sys.exit(f"{name}: unexpected response {str(j)[:200]}")
        out = dest / name
        out.write_bytes(raw)
        n = ""
        de = j["data"].get("device_error", {}) if isinstance(j["data"], dict) else {}
        if isinstance(de, dict) and lang in de:
            n = f", {len(de[lang])} device_error entries"
        print(f"{out}  ver={j['ver']}{n}")


if __name__ == "__main__":
    main()
