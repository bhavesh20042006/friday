"""
FRIDAY Hardware Interface Module.

Allows FRIDAY to interact with the physical world by discovering
and communicating with microcontrollers (e.g., Arduino, ESP32) and
sensors connected via USB/Serial ports.
"""

from __future__ import annotations
import time
from smolagents import tool

@tool
def scan_serial_ports() -> str:
    """
    Scans the local machine for connected serial devices (COM ports).
    Use this to discover connected hardware like Arduinos, ESP32s, or sensors.

    Returns:
        A formatted list of available serial ports and their descriptions.
    """
    try:
        import serial.tools.list_ports
        
        ports = serial.tools.list_ports.comports()
        if not ports:
            return "No serial devices found connected to the system."
            
        report = ["Hardware Discovery: Available Serial Ports", "═" * 40]
        for port, desc, hwid in sorted(ports):
            report.append(f"Port: {port}")
            report.append(f"  Description: {desc}")
            report.append(f"  HWID: {hwid}")
            report.append("-" * 40)
            
        return "\n".join(report)
    except ImportError:
        return "Error: pyserial package not installed."
    except Exception as e:
        return f"Hardware scan error: {e}"

@tool
def send_serial_command(port: str, command: str, baudrate: int = 9600) -> str:
    """
    Send a string command to a hardware device connected via a serial port.
    Use this to trigger actions on microcontrollers (e.g., 'TURN_ON_LED', 'MOVE_SERVO').

    Args:
        port: The COM port the device is connected to (e.g., 'COM3' or '/dev/ttyUSB0').
        command: The string command to send. A newline character will be automatically appended.
        baudrate: The communication speed (default is 9600).

    Returns:
        Confirmation message of what was sent, or an error if the connection failed.
    """
    try:
        import serial
        
        # Open serial port, send data, and close automatically using context manager
        with serial.Serial(port, baudrate, timeout=2) as ser:
            # Allow time for Arduino to reset upon connection
            time.sleep(2)
            
            # Ensure the command ends with a newline for standard parsing
            full_command = command if command.endswith('\n') else f"{command}\n"
            
            # Send the command encoded to bytes
            bytes_written = ser.write(full_command.encode('utf-8'))
            
            return f"Successfully sent command '{command}' ({bytes_written} bytes) to device on {port} at {baudrate} baud."
            
    except ImportError:
        return "Error: pyserial package not installed."
    except serial.SerialException as se:
        return f"Serial connection error: Could not connect to {port}. Make sure it is not open in another program. Details: {se}"
    except Exception as e:
        return f"Hardware communication error: {e}"

@tool
def read_serial_data(port: str, baudrate: int = 9600, duration_seconds: int = 3) -> str:
    """
    Read incoming telemetry or data from a hardware device connected via a serial port.
    Use this to read sensor values (e.g., Temperature, Distance) from microcontrollers.

    Args:
        port: The COM port the device is connected to (e.g., 'COM3').
        baudrate: The communication speed (default is 9600).
        duration_seconds: How many seconds to listen for incoming data before returning (default 3).

    Returns:
        The raw text data received from the hardware device.
    """
    try:
        import serial
        
        captured_data = []
        
        with serial.Serial(port, baudrate, timeout=1) as ser:
            # Allow time for Arduino to reset
            time.sleep(2)
            
            end_time = time.time() + duration_seconds
            
            while time.time() < end_time:
                if ser.in_waiting > 0:
                    try:
                        line = ser.readline().decode('utf-8').strip()
                        if line:
                            captured_data.append(line)
                    except UnicodeDecodeError:
                        # Ignore garbled bytes
                        pass
                        
        if not captured_data:
            return f"No data received from {port} over {duration_seconds} seconds."
            
        return f"Data received from {port}:\n" + "\n".join(captured_data)
        
    except ImportError:
        return "Error: pyserial package not installed."
    except serial.SerialException as se:
        return f"Serial connection error: Could not connect to {port}. Details: {se}"
    except Exception as e:
        return f"Hardware read error: {e}"
