"""Emulated Philips Hue bridge -> Alexa & Google Home voice control. (BETA)

Published recipes (exposeVoice.enabled) appear to Alexa/Google as Hue "lights"
discovered locally over SSDP - no cloud account, no skill. Saying "Alexa, turn
on <name>" flips the light ON, which the engine turns into a voice-trigger fire;
"turn off" runs the recipe's optional off-actions.

BETA / known caveat: classic Hue (v1) emulation is typically discovered on
TCP port 80, which FPP already uses on an FPP box. This module advertises the
engine's own port in SSDP + description.xml, which some newer Echo/Google
firmware accept and some do not. Real-device discovery is the open test item -
see docs/BUILD_STATUS.md. Disabled by default.

This module provides SSDP discovery + the HTTP handlers; routing is done by
webserver.py, and the light registry is supplied by the engine.
"""
import hashlib
import socket
import struct
import threading
import json


def bridge_id_from(mac_seed):
    h = hashlib.md5(mac_seed.encode("utf-8")).hexdigest()[:12].upper()
    return h


def _local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class SsdpResponder(threading.Thread):
    """Answers Alexa/Google M-SEARCH discovery with our bridge LOCATION."""

    daemon = True

    def __init__(self, http_port, bridge_id, log=print):
        super().__init__(name="recipes-ssdp")
        self.http_port = http_port
        self.bridge_id = bridge_id
        self.ip = _local_ip()
        self.log = log
        self._stop = threading.Event()

    def location(self):
        return f"http://{self.ip}:{self.http_port}/description.xml"

    def run(self):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("", 1900))
            mreq = struct.pack("4sl", socket.inet_aton("239.255.255.250"), socket.INADDR_ANY)
            sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
            sock.settimeout(1.0)
        except Exception as e:
            self.log(f"[hue] SSDP bind failed (need multicast/port 1900): {e}")
            return

        self.log(f"[hue] SSDP responder up; LOCATION {self.location()}")
        while not self._stop.is_set():
            try:
                data, addr = sock.recvfrom(2048)
            except socket.timeout:
                continue
            except Exception:
                continue
            text = data.decode("utf-8", "replace")
            if "M-SEARCH" in text and ("ssdp:discover" in text):
                self._reply(sock, addr)

    def _reply(self, sock, addr):
        resp = (
            "HTTP/1.1 200 OK\r\n"
            "CACHE-CONTROL: max-age=100\r\n"
            "EXT:\r\n"
            f"LOCATION: {self.location()}\r\n"
            f"SERVER: FreeRTOS/6.0.5, UPnP/1.0, IpBridge/1.17.0\r\n"
            "hue-bridgeid: " + self.bridge_id + "\r\n"
            "ST: urn:schemas-upnp-org:device:basic:1\r\n"
            f"USN: uuid:2f402f80-da50-11e1-9b23-{self.bridge_id.lower()}::upnp:rootdevice\r\n"
            "\r\n"
        )
        try:
            sock.sendto(resp.encode("utf-8"), addr)
        except Exception:
            pass

    def stop(self):
        self._stop.set()


class HueApi:
    """Handles the Hue HTTP endpoints. The engine passes a registry provider and
    on/off callbacks so this module stays free of recipe knowledge."""

    def __init__(self, bridge_id, ip, port, list_lights, set_light, bridge_name="FPP Recipes"):
        self.bridge_id = bridge_id
        self.ip = ip
        self.port = port
        self.list_lights = list_lights   # () -> dict{id: {"name":..,"on":bool}}
        self.set_light = set_light       # (light_id, on_bool) -> None
        self.bridge_name = bridge_name

    def description_xml(self):
        return (
            '<?xml version="1.0" encoding="UTF-8" ?>'
            '<root xmlns="urn:schemas-upnp-org:device-1-0">'
            "<specVersion><major>1</major><minor>0</minor></specVersion>"
            f"<URLBase>http://{self.ip}:{self.port}/</URLBase>"
            "<device>"
            "<deviceType>urn:schemas-upnp-org:device:Basic:1</deviceType>"
            f"<friendlyName>{self.bridge_name} ({self.ip})</friendlyName>"
            "<manufacturer>Royal Philips Electronics</manufacturer>"
            "<modelName>Philips hue bridge 2015</modelName>"
            "<modelNumber>BSB002</modelNumber>"
            f"<serialNumber>{self.bridge_id}</serialNumber>"
            f"<UDN>uuid:2f402f80-da50-11e1-9b23-{self.bridge_id.lower()}</UDN>"
            "</device></root>"
        )

    def _light_obj(self, name, on):
        return {
            "state": {"on": bool(on), "bri": 254, "alert": "none",
                      "mode": "homeautomation", "reachable": True},
            "type": "On/Off plug-in unit", "name": name,
            "modelid": "LOM001", "manufacturername": "Signify Netherlands B.V.",
            "productname": "Recipe", "uniqueid": f"00:17:88:01:00:{name[:2]}",
            "swversion": "1.0.0",
        }

    def lights_dict(self):
        out = {}
        for lid, info in self.list_lights().items():
            out[str(lid)] = self._light_obj(info.get("name", f"Recipe {lid}"), info.get("on"))
        return out

    def handle(self, method, path, body):
        """Return (status, content_type, body_str) for a Hue API request, or None
        if this path isn't ours."""
        if path == "/description.xml":
            return (200, "application/xml", self.description_xml())

        if not path.startswith("/api"):
            return None

        # Pairing: POST /api  -> return a fake username (we accept anything later).
        if method == "POST" and path == "/api":
            return (200, "application/json",
                    json.dumps([{"success": {"username": "recipesuser"}}]))

        parts = [p for p in path.split("/") if p]   # e.g. ['api','<user>','lights','3','state']

        # GET /api/<user>  -> full state (config + lights)
        if method == "GET" and len(parts) == 2:
            return (200, "application/json", json.dumps({
                "lights": self.lights_dict(),
                "config": {"name": self.bridge_name, "bridgeid": self.bridge_id,
                           "mac": "00:17:88:00:00:00", "modelid": "BSB002",
                           "swversion": "1948086000", "apiversion": "1.17.0"},
                "groups": {}, "schedules": {}, "scenes": {}, "rules": {},
            }))

        # GET /api/<user>/lights
        if method == "GET" and len(parts) == 3 and parts[2] == "lights":
            return (200, "application/json", json.dumps(self.lights_dict()))

        # GET /api/<user>/lights/<id>
        if method == "GET" and len(parts) == 4 and parts[2] == "lights":
            lid = parts[3]
            info = self.list_lights().get(lid) or self.list_lights().get(int(lid) if lid.isdigit() else lid)
            name = info.get("name", f"Recipe {lid}") if info else f"Recipe {lid}"
            on = info.get("on", False) if info else False
            return (200, "application/json", json.dumps(self._light_obj(name, on)))

        # PUT /api/<user>/lights/<id>/state  -> {"on": true/false}
        if method == "PUT" and len(parts) == 5 and parts[2] == "lights" and parts[4] == "state":
            lid = parts[3]
            try:
                req = json.loads(body or "{}")
            except Exception:
                req = {}
            resp = []
            if "on" in req:
                self.set_light(lid, bool(req["on"]))
                resp.append({"success": {f"/lights/{lid}/state/on": bool(req["on"])}})
            for k in ("bri", "hue", "sat", "ct", "xy"):
                if k in req:
                    resp.append({"success": {f"/lights/{lid}/state/{k}": req[k]}})
            return (200, "application/json", json.dumps(resp or [{"success": {}}]))

        return (200, "application/json", json.dumps([{"success": {}}]))
