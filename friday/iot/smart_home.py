"""
FRIDAY IoT Smart Home Hub -- Control lights, fans, AC, speakers, and more.

Supports multiple backends:
  1. Home Assistant (REST API) -- Most powerful, supports 2000+ integrations
  2. TinyTuya (Local LAN) -- Direct control of Tuya/Smart Life devices
  3. MQTT (Generic IoT) -- Universal IoT protocol for any smart device

FRIDAY can understand natural language commands like:
  "Turn on the living room lights"
  "Set the bedroom AC to 22 degrees"
  "Decrease the fan speed"
  "Turn the volume up on the speaker"
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any

from friday.utils.logger import get_logger

log = get_logger("exec")


# ══════════════════════════════════════════════════════════════════════
# DATA MODELS
# ══════════════════════════════════════════════════════════════════════

class DeviceType(str, Enum):
    LIGHT = "light"
    FAN = "fan"
    AC = "climate"
    SPEAKER = "media_player"
    SWITCH = "switch"
    TV = "media_player"
    PLUG = "switch"
    CURTAIN = "cover"
    LOCK = "lock"
    CAMERA = "camera"
    SENSOR = "sensor"
    THERMOSTAT = "climate"


@dataclass
class SmartDevice:
    """Represents a smart home device."""
    entity_id: str           # e.g., "light.living_room"
    name: str                # e.g., "Living Room Light"
    device_type: DeviceType
    room: str                # e.g., "living_room"
    state: str = "unknown"   # on/off/unknown
    attributes: dict = field(default_factory=dict)
    backend: str = "homeassistant"  # homeassistant, tuya, mqtt


@dataclass
class DeviceCommand:
    """A command to send to a device."""
    entity_id: str
    service: str             # e.g., "turn_on", "set_temperature"
    data: dict = field(default_factory=dict)


# ══════════════════════════════════════════════════════════════════════
# HOME ASSISTANT BACKEND
# ══════════════════════════════════════════════════════════════════════

class HomeAssistantHub:
    """
    Controls smart home devices via Home Assistant REST API.

    Requires:
      - Home Assistant running on your network
      - A Long-Lived Access Token
      - FRIDAY_HA_URL and FRIDAY_HA_TOKEN in .env
    """

    def __init__(self, url: str | None = None, token: str | None = None):
        self.url = (url or os.environ.get("FRIDAY_HA_URL", "")).rstrip("/")
        self.token = token or os.environ.get("FRIDAY_HA_TOKEN", "")
        self._devices: dict[str, SmartDevice] = {}
        self._available = bool(self.url and self.token)

    @property
    def available(self) -> bool:
        return self._available

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def discover_devices(self) -> list[SmartDevice]:
        """Discover all devices from Home Assistant."""
        if not self._available:
            log.warning("Home Assistant not configured")
            return []

        import requests

        try:
            resp = requests.get(f"{self.url}/api/states", headers=self._headers(), timeout=10)
            resp.raise_for_status()
            states = resp.json()

            self._devices.clear()
            for entity in states:
                eid = entity["entity_id"]
                domain = eid.split(".")[0]

                # Map HA domains to our device types
                type_map = {
                    "light": DeviceType.LIGHT,
                    "fan": DeviceType.FAN,
                    "climate": DeviceType.AC,
                    "media_player": DeviceType.SPEAKER,
                    "switch": DeviceType.SWITCH,
                    "cover": DeviceType.CURTAIN,
                    "lock": DeviceType.LOCK,
                    "camera": DeviceType.CAMERA,
                    "sensor": DeviceType.SENSOR,
                }

                if domain not in type_map:
                    continue

                device = SmartDevice(
                    entity_id=eid,
                    name=entity.get("attributes", {}).get("friendly_name", eid),
                    device_type=type_map[domain],
                    room=self._guess_room(eid),
                    state=entity.get("state", "unknown"),
                    attributes=entity.get("attributes", {}),
                    backend="homeassistant",
                )
                self._devices[eid] = device

            log.info(f"Home Assistant: discovered {len(self._devices)} devices")
            return list(self._devices.values())

        except Exception as e:
            log.error(f"Home Assistant discovery failed: {e}")
            return []

    def call_service(self, domain: str, service: str, entity_id: str, **data) -> bool:
        """Call a Home Assistant service."""
        if not self._available:
            return False

        import requests

        payload = {"entity_id": entity_id, **data}

        try:
            resp = requests.post(
                f"{self.url}/api/services/{domain}/{service}",
                headers=self._headers(),
                json=payload,
                timeout=10,
            )
            resp.raise_for_status()
            log.info(f"HA: {domain}.{service} -> {entity_id} ({data})")
            return True
        except Exception as e:
            log.error(f"HA service call failed: {e}")
            return False

    def turn_on(self, entity_id: str, **kwargs) -> bool:
        domain = entity_id.split(".")[0]
        return self.call_service(domain, "turn_on", entity_id, **kwargs)

    def turn_off(self, entity_id: str) -> bool:
        domain = entity_id.split(".")[0]
        return self.call_service(domain, "turn_off", entity_id)

    def set_temperature(self, entity_id: str, temperature: float, hvac_mode: str = "cool") -> bool:
        return self.call_service("climate", "set_temperature", entity_id,
                                temperature=temperature, hvac_mode=hvac_mode)

    def set_fan_speed(self, entity_id: str, percentage: int) -> bool:
        return self.call_service("fan", "set_percentage", entity_id, percentage=percentage)

    def set_brightness(self, entity_id: str, brightness: int) -> bool:
        """Set light brightness (0-255)."""
        return self.call_service("light", "turn_on", entity_id, brightness=brightness)

    def set_volume(self, entity_id: str, volume_level: float) -> bool:
        """Set media player volume (0.0 - 1.0)."""
        return self.call_service("media_player", "volume_set", entity_id,
                                volume_level=volume_level)

    def media_play_pause(self, entity_id: str) -> bool:
        return self.call_service("media_player", "media_play_pause", entity_id)

    def get_state(self, entity_id: str) -> dict | None:
        """Get current state of a device."""
        if not self._available:
            return None
        import requests
        try:
            resp = requests.get(f"{self.url}/api/states/{entity_id}",
                               headers=self._headers(), timeout=10)
            resp.raise_for_status()
            return resp.json()
        except Exception:
            return None

    @staticmethod
    def _guess_room(entity_id: str) -> str:
        """Guess room name from entity_id."""
        parts = entity_id.split(".", 1)[-1]
        room_keywords = ["living_room", "bedroom", "kitchen", "bathroom",
                         "office", "garage", "hall", "dining", "balcony"]
        for room in room_keywords:
            if room in parts:
                return room
        return "unknown"


# ══════════════════════════════════════════════════════════════════════
# TUYA LOCAL BACKEND
# ══════════════════════════════════════════════════════════════════════

class TuyaHub:
    """
    Controls Tuya/Smart Life devices directly over the local network.

    Requires tinytuya and device credentials (Device ID, Local Key, IP).
    """

    def __init__(self):
        self._devices_config: list[dict] = []
        self._available = False
        self._load_config()

    def _load_config(self):
        """Load Tuya device config from data/tuya_devices.json."""
        from friday.config import DATA_DIR
        config_path = DATA_DIR / "tuya_devices.json"

        if config_path.exists():
            try:
                self._devices_config = json.loads(config_path.read_text())
                self._available = len(self._devices_config) > 0
                log.info(f"Tuya: loaded {len(self._devices_config)} device configs")
            except Exception as e:
                log.error(f"Tuya config error: {e}")

    @property
    def available(self) -> bool:
        return self._available

    def control_device(self, device_id: str, dps: dict) -> bool:
        """Send a command to a Tuya device."""
        if not self._available:
            return False

        try:
            import tinytuya

            device_config = None
            for d in self._devices_config:
                if d["id"] == device_id:
                    device_config = d
                    break

            if not device_config:
                log.error(f"Tuya device not found: {device_id}")
                return False

            device = tinytuya.OutletDevice(
                dev_id=device_config["id"],
                address=device_config["ip"],
                local_key=device_config["key"],
                version=device_config.get("version", "3.3"),
            )

            device.set_status(True)  # Connect
            for dp, value in dps.items():
                device.set_value(dp, value)

            log.info(f"Tuya: set {device_id} DPs: {dps}")
            return True

        except ImportError:
            log.error("tinytuya not installed. Run: pip install tinytuya")
            return False
        except Exception as e:
            log.error(f"Tuya control error: {e}")
            return False


# ══════════════════════════════════════════════════════════════════════
# MQTT BACKEND
# ══════════════════════════════════════════════════════════════════════

class MQTTHub:
    """
    Controls IoT devices via MQTT protocol.

    Supports any device that speaks MQTT (ESP32, Arduino, Zigbee bridges, etc.)
    """

    def __init__(self):
        self._broker = os.environ.get("FRIDAY_MQTT_BROKER", "localhost")
        self._port = int(os.environ.get("FRIDAY_MQTT_PORT", "1883"))
        self._client = None
        self._available = bool(os.environ.get("FRIDAY_MQTT_BROKER"))

    @property
    def available(self) -> bool:
        return self._available

    def _ensure_connected(self):
        if self._client is not None:
            return

        try:
            import paho.mqtt.client as mqtt
            self._client = mqtt.Client(client_id="friday-ai")
            self._client.connect(self._broker, self._port, keepalive=60)
            self._client.loop_start()
            log.info(f"MQTT: connected to {self._broker}:{self._port}")
        except ImportError:
            log.error("paho-mqtt not installed. Run: pip install paho-mqtt")
            self._available = False
        except Exception as e:
            log.error(f"MQTT connection failed: {e}")
            self._available = False

    def publish(self, topic: str, payload: str | dict) -> bool:
        """Publish a message to an MQTT topic."""
        if not self._available:
            return False

        self._ensure_connected()

        if isinstance(payload, dict):
            payload = json.dumps(payload)

        try:
            result = self._client.publish(topic, payload, qos=1)
            result.wait_for_publish(timeout=5)
            log.info(f"MQTT: published to {topic}")
            return True
        except Exception as e:
            log.error(f"MQTT publish failed: {e}")
            return False


# ══════════════════════════════════════════════════════════════════════
# UNIFIED SMART HOME CONTROLLER
# ══════════════════════════════════════════════════════════════════════

class SmartHomeController:
    """
    Unified smart home controller that abstracts across all backends.

    FRIDAY uses this to control devices regardless of which system
    they're connected to (Home Assistant, Tuya, MQTT).
    """

    def __init__(self):
        self.ha = HomeAssistantHub()
        self.tuya = TuyaHub()
        self.mqtt = MQTTHub()
        self._devices: dict[str, SmartDevice] = {}

    @property
    def available_backends(self) -> list[str]:
        backends = []
        if self.ha.available:
            backends.append("homeassistant")
        if self.tuya.available:
            backends.append("tuya")
        if self.mqtt.available:
            backends.append("mqtt")
        return backends

    def discover_all_devices(self) -> list[SmartDevice]:
        """Discover devices from all available backends."""
        devices = []
        if self.ha.available:
            devices.extend(self.ha.discover_devices())
        log.info(f"Smart Home: {len(devices)} total devices across {len(self.available_backends)} backends")
        self._devices = {d.entity_id: d for d in devices}
        return devices

    def get_all_devices(self) -> list[SmartDevice]:
        if not self._devices:
            self.discover_all_devices()
        return list(self._devices.values())

    def find_device(self, query: str) -> SmartDevice | None:
        """Find a device by name, room, or entity_id (fuzzy matching)."""
        if not self._devices:
            self.discover_all_devices()

        query_lower = query.lower()

        # Exact match
        if query in self._devices:
            return self._devices[query]

        # Fuzzy match
        for device in self._devices.values():
            if (query_lower in device.name.lower() or
                query_lower in device.entity_id.lower() or
                query_lower in device.room.lower()):
                return device

        return None

    def execute_command(self, command: str, entity_id: str, **params) -> str:
        """
        Execute a smart home command.

        Commands: turn_on, turn_off, set_temperature, set_brightness,
                 set_fan_speed, set_volume, play_pause
        """
        device = self._devices.get(entity_id)
        backend = device.backend if device else "homeassistant"

        if backend == "homeassistant" and self.ha.available:
            success = False
            if command == "turn_on":
                success = self.ha.turn_on(entity_id, **params)
            elif command == "turn_off":
                success = self.ha.turn_off(entity_id)
            elif command == "set_temperature":
                success = self.ha.set_temperature(entity_id, **params)
            elif command == "set_brightness":
                success = self.ha.set_brightness(entity_id, **params)
            elif command == "set_fan_speed":
                success = self.ha.set_fan_speed(entity_id, **params)
            elif command == "set_volume":
                success = self.ha.set_volume(entity_id, **params)
            elif command == "play_pause":
                success = self.ha.media_play_pause(entity_id)
            else:
                return f"Unknown command: {command}"

            return f"{'Done' if success else 'Failed'}: {command} on {entity_id}"

        elif backend == "mqtt" and self.mqtt.available:
            topic = f"friday/devices/{entity_id}/{command}"
            self.mqtt.publish(topic, params)
            return f"MQTT command sent: {command} on {entity_id}"

        return f"No backend available for {entity_id}"


# ── Singleton ──────────────────────────────────────────────────────
_controller: SmartHomeController | None = None

def get_smart_home() -> SmartHomeController:
    global _controller
    if _controller is None:
        _controller = SmartHomeController()
    return _controller
