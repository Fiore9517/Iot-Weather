"""
iot-weather-node / app.py
Flask app: serves the live dashboard + REST API.
A background thread continuously generates sensor readings and stores them.

Run:  python app.py
Open: http://127.0.0.1:5001
"""
import threading, time
from flask import Flask, jsonify, request

from db import init_db, save_reading, save_alert, get_latest, get_node_latest, get_stats, get_recent_alerts
from sensor import generate_reading, NODE_PROFILES

app = Flask(__name__)

# ── Alert thresholds ─────────────────────────────────────────────────────
THRESHOLDS = {
    "temperature": {"high": 35.0, "low": 0.0},
    "humidity":    {"high": 90.0, "low": 25.0},
    "pressure":    {"low": 990.0},
}


def check_alerts(r: dict):
    t = r["temperature"]
    h = r["humidity"]
    p = r["pressure"]
    node = r["node_id"]
    if t > THRESHOLDS["temperature"]["high"]:
        save_alert(node, "HIGH_TEMP", t, f"Temperature {t}°C exceeds {THRESHOLDS['temperature']['high']}°C")
    if t < THRESHOLDS["temperature"]["low"]:
        save_alert(node, "LOW_TEMP",  t, f"Temperature {t}°C below {THRESHOLDS['temperature']['low']}°C")
    if h > THRESHOLDS["humidity"]["high"]:
        save_alert(node, "HIGH_HUM",  h, f"Humidity {h}% exceeds {THRESHOLDS['humidity']['high']}%")
    if p < THRESHOLDS["pressure"]["low"]:
        save_alert(node, "LOW_PRES",  p, f"Pressure {p} hPa below {THRESHOLDS['pressure']['low']} hPa")


# ── Background sensor loop ────────────────────────────────────────────────
def sensor_loop():
    init_db()
    nodes = list(NODE_PROFILES.keys())
    i = 0
    while True:
        node = nodes[i % len(nodes)]
        r = generate_reading(node)
        save_reading(r)
        check_alerts(r)
        i += 1
        time.sleep(2)

_thread = threading.Thread(target=sensor_loop, daemon=True)
_thread.start()


# ── REST API ──────────────────────────────────────────────────────────────
@app.route("/api/readings")
def api_readings():
    n = int(request.args.get("n", 40))
    return jsonify(get_latest(n))

@app.route("/api/node/<node_id>")
def api_node(node_id):
    latest = get_node_latest(node_id)
    stats  = get_stats(node_id, hours=24)
    return jsonify({"latest": latest, "stats_24h": stats})

@app.route("/api/alerts")
def api_alerts():
    return jsonify(get_recent_alerts(20))

@app.route("/api/nodes")
def api_nodes():
    return jsonify(list(NODE_PROFILES.keys()))


# ── Dashboard HTML ────────────────────────────────────────────────────────
DASHBOARD = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>IoT Weather Node</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
:root{--bg:#0d1117;--s1:#161b22;--s2:#21262d;--border:#30363d;
      --text:#e6edf3;--muted:#8b949e;--blue:#58a6ff;--green:#3fb950;
      --yellow:#d29922;--red:#f85149;--teal:#39d353;--font:'Inter',system-ui,sans-serif;}
*{box-sizing:border-box;margin:0;padding:0;}
body{background:var(--bg);color:var(--text);font-family:var(--font);font-size:14px;min-height:100vh;}
header{background:var(--s1);border-bottom:1px solid var(--border);padding:0 24px;height:54px;
       display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:9;}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:15px;color:var(--teal);}
.logo svg{width:26px;height:26px;}
.pill{background:#0d4429;color:var(--teal);font-size:10px;font-weight:700;padding:2px 10px;
      border-radius:99px;border:1px solid #26a64180;}
main{max-width:1200px;margin:0 auto;padding:20px 16px;}
.nodes-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px;margin-bottom:20px;}
.node-card{background:var(--s1);border:1px solid var(--border);border-radius:10px;padding:16px;}
.node-name{font-size:11px;font-weight:600;color:var(--muted);text-transform:uppercase;
           letter-spacing:.6px;margin-bottom:10px;}
.metric{display:flex;justify-content:space-between;align-items:center;margin-bottom:4px;}
.metric-label{color:var(--muted);font-size:12px;}
.metric-value{font-weight:700;font-variant-numeric:tabular-nums;font-size:15px;}
.ok{color:var(--green)}.warn{color:var(--yellow)}.alert{color:var(--red)}
.chart-row{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-bottom:20px;}
@media(max-width:650px){.chart-row{grid-template-columns:1fr;}}
.chart-card{background:var(--s1);border:1px solid var(--border);border-radius:10px;padding:14px;}
.card-title{font-size:11px;font-weight:600;color:var(--muted);text-transform:uppercase;
            letter-spacing:.6px;margin-bottom:10px;}
.chart-wrap{height:170px;position:relative;}
.alerts-card{background:var(--s1);border:1px solid var(--border);border-radius:10px;overflow:hidden;}
table{width:100%;border-collapse:collapse;font-size:12px;}
th{background:var(--s2);color:var(--muted);padding:9px 14px;text-align:left;font-weight:600;
   text-transform:uppercase;letter-spacing:.5px;border-bottom:1px solid var(--border);}
td{padding:8px 14px;border-bottom:1px solid var(--border);}
tr:last-child td{border:none;}
.badge{display:inline-block;padding:1px 7px;border-radius:99px;font-size:10px;font-weight:700;}
.badge-heat{background:#2d1b00;color:var(--yellow);}
.badge-cold{background:#0a1a2e;color:var(--blue);}
.badge-hum{background:#0a2a1a;color:var(--green);}
.badge-pres{background:#2a0a0a;color:var(--red);}
.status-bar{font-size:11px;color:var(--muted);text-align:right;padding:4px 0 12px;}
</style>
</head>
<body>
<header>
  <div class="logo">
    <svg viewBox="0 0 26 26" fill="none" aria-label="IoT Weather Node">
      <rect width="26" height="26" rx="6" fill="#39d353" opacity=".1"/>
      <circle cx="13" cy="10" r="4" stroke="#39d353" stroke-width="1.8"/>
      <path d="M7 20c0-3.31 2.69-6 6-6s6 2.69 6 6" stroke="#39d353" stroke-width="1.8" stroke-linecap="round"/>
      <circle cx="13" cy="10" r="1.5" fill="#39d353"/>
    </svg>
    IoT Weather Node
  </div>
  <span class="pill">● LIVE</span>
</header>
<main>
  <div class="status-bar" id="status-bar">Connecting…</div>
  <div class="nodes-grid" id="nodes-grid"></div>
  <div class="chart-row">
    <div class="chart-card"><div class="card-title">Temperature — All Nodes</div>
      <div class="chart-wrap"><canvas id="chart-temp"></canvas></div></div>
    <div class="chart-card"><div class="card-title">Humidity — All Nodes</div>
      <div class="chart-wrap"><canvas id="chart-hum"></canvas></div></div>
  </div>
  <div class="alerts-card">
    <table><thead><tr><th>Time</th><th>Node</th><th>Alert</th><th>Value</th><th>Message</th></tr></thead>
    <tbody id="alert-body"></tbody></table>
  </div>
</main>
<script>
const COLORS = {'node-bari':'#58a6ff','node-roof':'#3fb950','node-cellar':'#d29922','node-outdoor':'#f85149'};
const MAX=25;
const labels=[];
const tempData={},humData={};
let tempChart,humChart;

function makeChart(id,datasets){
  return new Chart(document.getElementById(id),{
    type:'line',
    data:{labels,datasets},
    options:{responsive:true,maintainAspectRatio:false,animation:{duration:200},
      plugins:{legend:{labels:{color:'#8b949e',font:{size:10}}}},
      scales:{x:{display:false},
              y:{grid:{color:'#21262d'},ticks:{color:'#8b949e',font:{size:10}}}}}
  });
}

function initCharts(nodes){
  const tDS=nodes.map(n=>({label:n,data:[],borderColor:COLORS[n]||'#fff',
    backgroundColor:(COLORS[n]||'#fff')+'22',borderWidth:1.5,pointRadius:0,fill:true,tension:.3}));
  const hDS=nodes.map(n=>({label:n,data:[],borderColor:COLORS[n]||'#fff',
    backgroundColor:(COLORS[n]||'#fff')+'22',borderWidth:1.5,pointRadius:0,fill:true,tension:.3}));
  nodes.forEach(n=>{tempData[n]=tDS.find(d=>d.label===n);humData[n]=hDS.find(d=>d.label===n);});
  tempChart=makeChart('chart-temp',tDS);
  humChart =makeChart('chart-hum',hDS);
}

function metricClass(type,val){
  if(type==='temp') return val>35?'alert':val<5?'warn':'ok';
  if(type==='hum')  return val>90?'alert':val<25?'warn':'ok';
  return 'ok';
}

function updateNodeCards(readings){
  const grid=document.getElementById('nodes-grid');
  const latest={};
  readings.forEach(r=>{latest[r.node_id]=r;});
  Object.entries(latest).forEach(([nid,r])=>{
    let card=document.getElementById('card-'+nid);
    if(!card){card=document.createElement('div');card.className='node-card';
      card.id='card-'+nid;grid.appendChild(card);}
    card.innerHTML=`<div class="node-name">${nid}</div>
      <div class="metric"><span class="metric-label">Temperature</span>
        <span class="metric-value ${metricClass('temp',r.temperature)}">${r.temperature}°C</span></div>
      <div class="metric"><span class="metric-label">Humidity</span>
        <span class="metric-value ${metricClass('hum',r.humidity)}">${r.humidity}%</span></div>
      <div class="metric"><span class="metric-label">Pressure</span>
        <span class="metric-value ok">${r.pressure} hPa</span></div>
      <div class="metric"><span class="metric-label">Heat Index</span>
        <span class="metric-value ok">${r.heat_index}°C</span></div>`;
  });
}

function updateCharts(readings){
  if(!tempChart) return;
  if(labels.length===0||labels[labels.length-1]!==readings[readings.length-1]?.timestamp?.slice(11,19)){
    const t=readings[readings.length-1]?.timestamp?.slice(11,19)||'';
    labels.push(t);
    if(labels.length>MAX)labels.shift();
    const latest={};
    readings.forEach(r=>{latest[r.node_id]=r;});
    Object.entries(latest).forEach(([nid,r])=>{
      if(tempData[nid]){tempData[nid].data.push(r.temperature);if(tempData[nid].data.length>MAX)tempData[nid].data.shift();}
      if(humData[nid]){humData[nid].data.push(r.humidity);if(humData[nid].data.length>MAX)humData[nid].data.shift();}
    });
    tempChart.update('quiet');humChart.update('quiet');
  }
}

function updateAlerts(alerts){
  const tbody=document.getElementById('alert-body');
  tbody.innerHTML='';
  if(!alerts.length){tbody.innerHTML='<tr><td colspan="5" style="color:#8b949e;text-align:center">No alerts</td></tr>';return;}
  const typeClass={'HIGH_TEMP':'badge-heat','LOW_TEMP':'badge-cold','HIGH_HUM':'badge-hum','LOW_PRES':'badge-pres'};
  alerts.forEach(a=>{
    const tr=document.createElement('tr');
    const cls=typeClass[a.alert_type]||'';
    tr.innerHTML=`<td>${a.triggered_at?.slice(11,19)||''}</td><td>${a.node_id}</td>
      <td><span class="badge ${cls}">${a.alert_type}</span></td>
      <td>${a.value}</td><td>${a.message}</td>`;
    tbody.appendChild(tr);
  });
}

async function poll(){
  try{
    const [readings,alerts]=await Promise.all([
      fetch('/api/readings?n=40').then(r=>r.json()),
      fetch('/api/alerts').then(r=>r.json())
    ]);
    updateNodeCards(readings);
    updateCharts(readings);
    updateAlerts(alerts);
    document.getElementById('status-bar').textContent=
      `Last update: ${new Date().toLocaleTimeString('it-IT')} — ${readings.length} readings in buffer`;
  }catch(e){document.getElementById('status-bar').textContent='Connection error…';}
}

(async()=>{
  const nodes=await fetch('/api/nodes').then(r=>r.json());
  initCharts(nodes);
  poll();
  setInterval(poll,2500);
})();
</script>
</body>
</html>"""

@app.route("/")
def dashboard():
    return DASHBOARD

if __name__ == "__main__":
    print("="*50)
    print("  IoT Weather Node — Dashboard")
    print("  http://127.0.0.1:5001")
    print("="*50)
    app.run(debug=True, port=5001)
