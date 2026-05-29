"""
FRIDAY IoT Tools -- Smart home device control tools for SmolAgents.

These tools let FRIDAY control physical devices:
  - Lights (on/off/brightness/color)
  - Fans (on/off/speed)
  - AC/Thermostat (temperature/mode)
  - Speakers/TV (volume/play/pause)
  - Switches & plugs (on/off)
"""

from __future__ import annotations

from smolagents import tool


@tool
def list_smart_devices() -> str:
    """
    List all available smart home devices that FRIDAY can control.

    Returns:
        A formatted list of all discovered smart devices with their current state.
    """
    from friday.iot.smart_home import get_smart_home

    controller = get_smart_home()
    devices = controller.get_all_devices()

    if not devices:
        backends = controller.available_backends
        if not backends:
            return ("No smart home backends configured. To enable IoT control:\n"
                    "1. Home Assistant: Set FRIDAY_HA_URL and FRIDAY_HA_TOKEN in .env\n"
                    "2. MQTT: Set FRIDAY_MQTT_BROKER in .env\n"
                    "3. Tuya: Add devices to data/tuya_devices.json")
        return f"Backends available ({', '.join(backends)}) but no devices found. Try discover_devices first."

    lines = [f"Smart Home Devices ({len(devices)} total):"]
    for d in devices:
        lines.append(f"  [{d.device_type.value}] {d.name} ({d.entity_id}) - State: {d.state} - Room: {d.room}")

    return "\n".join(lines)


@tool
def control_light(device_name: str, action: str, brightness: int = -1) -> str:
    """
    Control a smart light.

    Args:
        device_name: Name or entity_id of the light (e.g., "living room light" or "light.living_room").
        action: One of "on", "off", "toggle".
        brightness: Optional brightness level 0-100. Set to -1 to skip.

    Returns:
        Confirmation of the action taken.
    """
    from friday.iot.smart_home import get_smart_home

    controller = get_smart_home()
    device = controller.find_device(device_name)

    if not device:
        return f"Device not found: '{device_name}'. Use list_smart_devices() to see available devices."

    params = {}
    if brightness >= 0:
        params["brightness"] = int(brightness * 2.55)  # Convert 0-100 to 0-255

    if action in ("on", "toggle"):
        return controller.execute_command("turn_on", device.entity_id, **params)
    elif action == "off":
        return controller.execute_command("turn_off", device.entity_id)
    else:
        return f"Unknown action: {action}. Use 'on', 'off', or 'toggle'."


@tool
def control_fan(device_name: str, action: str, speed: int = -1) -> str:
    """
    Control a smart fan.

    Args:
        device_name: Name or entity_id of the fan.
        action: One of "on", "off", "set_speed".
        speed: Fan speed as percentage 0-100. Only used with "set_speed".

    Returns:
        Confirmation of the action taken.
    """
    from friday.iot.smart_home import get_smart_home

    controller = get_smart_home()
    device = controller.find_device(device_name)

    if not device:
        return f"Device not found: '{device_name}'. Use list_smart_devices()."

    if action == "on":
        return controller.execute_command("turn_on", device.entity_id)
    elif action == "off":
        return controller.execute_command("turn_off", device.entity_id)
    elif action == "set_speed" and speed >= 0:
        return controller.execute_command("set_fan_speed", device.entity_id, percentage=speed)
    elif action in ("increase", "up"):
        # Get current and increase by 20%
        return controller.execute_command("set_fan_speed", device.entity_id, percentage=min(100, speed + 20 if speed > 0 else 60))
    elif action in ("decrease", "down"):
        return controller.execute_command("set_fan_speed", device.entity_id, percentage=max(0, speed - 20 if speed > 0 else 40))
    else:
        return f"Unknown action: {action}. Use 'on', 'off', 'set_speed', 'increase', 'decrease'."


@tool
def control_ac(device_name: str, action: str, temperature: float = -1, mode: str = "cool") -> str:
    """
    Control an air conditioner or thermostat.

    Args:
        device_name: Name or entity_id of the AC unit.
        action: One of "on", "off", "set_temperature".
        temperature: Desired temperature in Celsius. Only used with "set_temperature".
        mode: HVAC mode: "cool", "heat", "auto", "fan_only", "dry".

    Returns:
        Confirmation of the action taken.
    """
    from friday.iot.smart_home import get_smart_home

    controller = get_smart_home()
    device = controller.find_device(device_name)

    if not device:
        return f"Device not found: '{device_name}'. Use list_smart_devices()."

    if action == "on":
        return controller.execute_command("turn_on", device.entity_id)
    elif action == "off":
        return controller.execute_command("turn_off", device.entity_id)
    elif action == "set_temperature" and temperature > 0:
        return controller.execute_command("set_temperature", device.entity_id,
                                         temperature=temperature, hvac_mode=mode)
    else:
        return f"Unknown action: {action}. Use 'on', 'off', 'set_temperature'."


@tool
def control_speaker(device_name: str, action: str, volume: float = -1) -> str:
    """
    Control a smart speaker or media player.

    Args:
        device_name: Name or entity_id of the speaker/TV.
        action: One of "volume_up", "volume_down", "set_volume", "play", "pause", "mute".
        volume: Volume level 0-100. Only used with "set_volume".

    Returns:
        Confirmation of the action taken.
    """
    from friday.iot.smart_home import get_smart_home

    controller = get_smart_home()
    device = controller.find_device(device_name)

    if not device:
        return f"Device not found: '{device_name}'. Use list_smart_devices()."

    if action == "set_volume" and volume >= 0:
        return controller.execute_command("set_volume", device.entity_id,
                                         volume_level=volume / 100.0)
    elif action == "volume_up":
        return controller.execute_command("set_volume", device.entity_id, volume_level=0.7)
    elif action == "volume_down":
        return controller.execute_command("set_volume", device.entity_id, volume_level=0.3)
    elif action in ("play", "pause", "play_pause"):
        return controller.execute_command("play_pause", device.entity_id)
    elif action == "mute":
        return controller.execute_command("set_volume", device.entity_id, volume_level=0.0)
    else:
        return f"Unknown action: {action}. Use 'set_volume', 'volume_up', 'volume_down', 'play', 'pause', 'mute'."


@tool
def control_switch(device_name: str, action: str) -> str:
    """
    Control a smart switch or plug.

    Args:
        device_name: Name or entity_id of the switch.
        action: "on" or "off".

    Returns:
        Confirmation of the action taken.
    """
    from friday.iot.smart_home import get_smart_home

    controller = get_smart_home()
    device = controller.find_device(device_name)

    if not device:
        return f"Device not found: '{device_name}'. Use list_smart_devices()."

    if action == "on":
        return controller.execute_command("turn_on", device.entity_id)
    elif action == "off":
        return controller.execute_command("turn_off", device.entity_id)
    else:
        return f"Unknown action: {action}. Use 'on' or 'off'."
