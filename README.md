# 🌦️ IoT Weather Node

A Python IoT simulation that models a network of **weather sensor nodes**, stores readings in SQLite and visualises live data on a Flask dashboard with Chart.js.

Inspired by real-world IoT architectures used in smart agriculture, building automation and environmental monitoring.

---

## ✨ Features

- 🌡️ **4 simulated nodes** — each with its own climate profile (Bari, Roof, Cellar, Outdoor)
- 📡 **Realistic data** — sinusoidal daily cycle + random noise + occasional sensor spikes
- 💾 **SQLite persistence** — full reading history + alert log
- ⚠️ **Threshold alerts** — automatic detection of high temp, low temp, high humidity, low pressure
- 📊 **Live dashboard** — real-time charts and node cards, auto-refreshing every 2.5s
- 🔌 **REST API** — clean JSON endpoints for readings, per-node stats and alerts

---

## 🚀 Quick Start

```bash
git clone https://github.com/fiorenzoCH/iot-weather-node.git
cd iot-weather-node

python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

python app.py
```

Open **http://127.0.0.1:5001** — the dashboard starts streaming data immediately.

---

## 🏗️ Architecture

```
[sensor.py]  ─── generates readings every 2s (background thread)
     │
     ▼
[db.py]      ─── SQLite: readings table + alerts table
     │
     ▼
[app.py]     ─── Flask REST API + live dashboard (Chart.js)
```

---

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/readings?n=40` | Latest N readings (all nodes) |
| `GET` | `/api/node/<node_id>` | Latest reading + 24h stats for one node |
| `GET` | `/api/alerts` | Most recent threshold alerts |
| `GET` | `/api/nodes` | List of active node IDs |

---

## ⚙️ Alert Thresholds

| Parameter | Alert condition |
|-----------|----------------|
| Temperature | > 35°C or < 0°C |
| Humidity | > 90% |
| Pressure | < 990 hPa |

Thresholds are defined in `app.py` and can be customised.

---

## 📁 Project Structure

```
iot-weather-node/
├── app.py          ← Flask app + dashboard + background sensor thread
├── sensor.py       ← IoT node simulator (4 profiles, sinusoidal model)
├── db.py           ← SQLite: readings + alerts
├── requirements.txt
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Simulation | Python (math, threading) |
| Storage | SQLite (stdlib) |
| Backend | Flask 3.x |
| Frontend | Vanilla JS, Chart.js 4 |
| Protocol | REST/HTTP (MQTT-ready via paho-mqtt) |

---

## 👤 Author

**Fiorenzo Chieti** — Computer Engineering graduate, IoT & Python developer
[LinkedIn](https://linkedin.com/in/fiorenzo-chieti) · [GitHub](https://github.com/fiorenzoCH)

---

## 📄 License

MIT
