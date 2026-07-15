# De-clouding a Bambu printer: LAN-only setup with zero internet access

Goal: the printer prints over LAN forever, and **cannot reach the internet at all** — no Bambu cloud, no telemetry, no forced firmware updates. This is a prerequisite/companion setup for bambu-bridge and was done on a P1S; P1P/X1/A1 menus differ slightly but the concepts are identical.

There are three independent layers. Do all three; each one alone is "probably fine", together they are airtight.

## Layer 1: printer firmware — LAN Only Mode + Developer Mode

On the printer screen (P1S: Settings > Network):

1. **LAN Only Mode: ON.** The firmware stops using Bambu cloud; jobs and control happen on the local network. Note the **Access Code** shown on this screen — it is the LAN password for everything (MQTT, FTPS, camera). The refresh icon regenerates it; if you ever tap that, update every client.
2. **Developer Mode: ON** (P1S: Settings, near the MAC address). This exposes the raw LAN interfaces — MQTT on TCP 8883 and FTPS on TCP 990, both TLS, user `bblp`, password = access code — which is what lets third-party tools (this bridge, Home Assistant, etc.) talk to the printer. Without it, newer "Authorization Control" firmware only accepts Bambu's own signed clients.

Caveats you accept with a fully offline printer:

- No NTP: the clock drifts. Cosmetic only.
- No OTA firmware updates: when you *want* one, download the .zip from Bambu's site on a PC and update via SD card, or temporarily lift the router block (Layer 3) for one session.
- No cloud liveview / Bambu Handy remote access. Handy still works when your phone is on the same LAN.

## Layer 2: pin the printer's IP

Give the printer a **DHCP reservation** on your router (bind its MAC to a fixed IP, e.g. `192.168.1.22`). Every client (bridge config, slicer, HA) refers to that IP; a reservation survives printer reboots and — unlike a static IP typed into a device — can't have a fat-fingered gateway/mask.

The printer's MAC is on the same screen as Developer Mode.

After creating the reservation, power-cycle the printer (or toggle its Wi-Fi) so it picks up the new lease.

## Layer 3: router — block WAN, allow LAN

This is where people break things, so the key concept first:

> **Traffic between two devices on the same subnet never crosses the router's firewall.** A layer-3 "block internet for this device" rule therefore cannot hurt LAN printing. A layer-2 **MAC blacklist ("Access Control" on most consumer routers) blocks EVERYTHING** — including PC-to-printer traffic that flows through the router's access point — and is the wrong tool.

We learned this live: with a MAC blacklist active, the printer still answered ARP but dropped every IP packet from every LAN host. It looks exactly like a half-dead printer. Ping fails, MQTT fails, ARP resolves. If you ever see that signature, check for a MAC blacklist first.

### Worked example: Netgear R6700v3

1. `http://192.168.1.1` (routerlogin.net) > **ADVANCED > Security > Block Services**
2. Block Services Scheduling: **Always** > Apply
3. **Add**:
   - Service Type: **User Defined**
   - Protocol: **TCP/UDP**
   - Starting Port: **1**, Ending Port: **65535**
   - Filter Services For: **Only This IP Address** > the printer's reserved IP
4. Apply. Leave "Access Control" OFF/empty.

Every outbound TCP/UDP port from the printer to the WAN is now dropped at the router. LAN traffic is untouched.

### Other routers

Look for per-device **"Block internet access"** (parental controls on TP-Link/Asus, "Offline" in Fritz!Box, a LAN->WAN reject firewall rule in OpenWrt/pfSense/UniFi). Same principle: filter *forwarding to WAN*, never the device's L2 access. If your router offers nothing suitable, the poor-man's version is giving the printer a static config with a dead gateway — but that requires the printer to support manual IP config (the P1S does not; it's DHCP-only, hence the router-side rule).

## Verifying (the "100% sure" test)

1. **LAN works:** your slicer/bridge connects, uploads, prints. (Or `python scripts/bambu_lan.py status` returns printer state.)
2. **Internet is dead:** on the printer, toggle LAN Only Mode **OFF** for a minute — it will try to reach Bambu cloud and fail to connect. Toggle it back **ON**. During the whole test your LAN connection stays up, proving the two paths are independent.
3. Optional: your router's traffic page shows zero WAN bytes for the printer's IP from now on.

## Client-side de-clouding (bonus)

If you keep OrcaSlicer around as a device dashboard: Preferences > **Stealth Mode ON** stops the slicer itself talking to Bambu's servers. LAN printing/monitoring is unaffected. Bind the printer via Device tab > Bind with Access Code (use Manual Setup with IP + serial + access code if discovery fails — Windows Firewall must allow the slicer for SSDP discovery to work).
