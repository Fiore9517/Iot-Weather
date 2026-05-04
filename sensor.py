"""
iot-weather-node / sensor.py
Simulates a network of weather IoT nodes.
Each node generates temperature, humidity and pressure readings.
Publishes JSON payloads via MQTT or yields them directly (demo mode).
"""
import json
import random
import math
from datetime import datetime, timezone


# ── Node profiles: each location has its own base climate ─────────────────
NODE_PROFILES = {
    "node-bari":    {"temp_base": 18.0, "humidity_base": 65, "pressure_base": 1013},
    "node-roof":    {"temp_base": 21.0, "humidity_base": 55, "pressure_base": 1011},
    "node-cellar":  {"temp_base": 14.0, "humidity_base": 78, "pressure_base": 1014},
    "node-outdoor": {"temp_base": 17.0, "humidity_base": 70, "pressure_base": 1012},
}

_tick = 0  # global tick for sinusoidal variation


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def generate_reading(node_id: str) -> dict:
    """Generate one sensor reading for a node."""
    global _tick
    _tick += 1

    profile = NODE_PROFILES.get(node_id, NODE_PROFILES["node-bari"])

    # Sinusoidal daily cycle + random noise
    cycle = math.sin(_tick * 0.1)
    temp     = round(profile["temp_base"] + cycle * 3.5 + random.uniform(-0.3, 0.3), 1)
    humidity = round(profile["humidity_base"] - cycle * 5  + random.uniform(-1, 1), 1)
    pressure = round(profile["pressure_base"] + cycle * 2  + random.uniform(-0.2, 0.2), 1)

    # Clamp to realistic ranges
    humidity = max(20.0, min(100.0, humidity))
    pressure = max(980.0, min(1040.0, pressure))

    # Occasional sensor spike (simulates noise / fault)
    if random.random() < 0.03:
        temp += random.choice([-8, 8])

    return {
        "node_id":     node_id,
        "timestamp":   _now_iso(),
        "temperature": temp,
        "humidity":    humidity,
        "pressure":    pressure,
        "heat_index":  round(temp + 0.33 * (humidity / 100 * 6.105) - 4.0, 1),
    }


def stream_all_nodes(interval_s: float = 1.0):
    """Generator: yields readings from all nodes in round-robin."""
    import time
    nodes = list(NODE_PROFILES.keys())
    i = 0
    while True:
        node = nodes[i % len(nodes)]
        yield generate_reading(node)
        i += 1
        time.sleep(interval_s / len(nodes))


if __name__ == "__main__":
    print("Weather node simulator — 8 demo readings\n")
    for node in list(NODE_PROFILES.keys()):
        r = generate_reading(node)
        print(f"  [{r['node_id']}] {r['temperature']}°C  "
              f"RH {r['humidity']}%  {r['pressure']} hPa")
