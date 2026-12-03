"""Optional MQTT in/out.

MQTT is a generic trigger/action key: subscribe to a broker and any smart device
that publishes (Shelly, Tasmota, ESPHome, Zigbee2MQTT, Home Assistant) can
trigger the show; publish out to control those same devices. Requires paho-mqtt,
which the installer offers to add. If it's missing, MQTT simply stays disabled
and the rest of Recipes works normally.
"""
import threading


class MqttBridge:
    def __init__(self, settings_mqtt, on_message, log=print):
        self.cfg = settings_mqtt or {}
        self.on_message = on_message          # callable(topic, payload_str)
        self.log = log
        self.client = None
        self._base = (self.cfg.get("baseTopic") or "recipes").strip("/")

    def available(self):
        try:
            import paho.mqtt.client  # noqa: F401
            return True
        except Exception:
            return False

    def start(self):
        if not self.cfg.get("enabled"):
            return
        if not self.available():
            self.log("[mqtt] paho-mqtt not installed; MQTT disabled")
            return
        import paho.mqtt.client as mqtt

        host = self.cfg.get("host", "").strip()
        if not host:
            self.log("[mqtt] no broker host configured; MQTT disabled")
            return

        c = mqtt.Client()
        user, pw = self.cfg.get("username", ""), self.cfg.get("password", "")
        if user:
            c.username_pw_set(user, pw)
        c.on_connect = self._on_connect
        c.on_message = self._on_message
        try:
            c.connect(host, int(self.cfg.get("port", 1883)), keepalive=30)
        except Exception as e:
            self.log(f"[mqtt] connect to {host} failed: {e}")
            return
        self.client = c
        threading.Thread(target=c.loop_forever, daemon=True).start()
        self.log(f"[mqtt] connected to {host}")

    def _on_connect(self, client, userdata, flags, rc):
        # Subscribe broadly; the per-recipe topic filter happens in the engine.
        client.subscribe("#")

    def _on_message(self, client, userdata, msg):
        try:
            payload = msg.payload.decode("utf-8", "replace")
        except Exception:
            payload = ""
        try:
            self.on_message(msg.topic, payload)
        except Exception as e:
            self.log(f"[mqtt] on_message error: {e}")

    def publish(self, topic, payload, retain=False):
        if not self.client:
            self.log("[mqtt] publish skipped (not connected)")
            return
        t = topic if "/" in topic else f"{self._base}/{topic}"
        self.client.publish(t, payload, retain=retain)
