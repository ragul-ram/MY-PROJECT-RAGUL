import { NavLink, Route, Routes } from "react-router-dom";
import { useEffect, useRef, useState } from "react";
import {
  Activity, AlertTriangle, BarChart3, Camera, CircleGauge, Crosshair,
  LayoutDashboard, Map, Settings, TrainFront,
} from "lucide-react";
import api from "./services/api";
import {
  ResponsiveContainer, PieChart, Pie, Cell, AreaChart, Area, CartesianGrid,
  XAxis, YAxis, Tooltip,
} from "recharts";

const nav = [
  ["/", "Dashboard", LayoutDashboard],
  ["/live", "Live Monitoring", Activity],
  ["/prediction", "AI Risk Prediction", CircleGauge],
  ["/detection", "Camera Detection", Camera],
  ["/alerts", "Alert Management", AlertTriangle],
  ["/crossings", "Crossings", Crosshair],
  ["/analytics", "Analytics", BarChart3],
  ["/map", "Map Monitoring", Map],
  ["/settings", "Admin Settings", Settings],
];

function Shell() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><TrainFront /><div><strong>RAILSAFE</strong><small>CONTROL CENTER</small></div></div>
        <nav>{nav.map(([to, label, Icon]) => (
          <NavLink key={to} to={to} end={to === "/"}><Icon size={18} /><span>{label}</span></NavLink>
        ))}</nav>
        <div className="environment"><span className="pulse" /> SIMULATION ENVIRONMENT</div>
      </aside>
      <main className="main">
        <header className="topbar">
          <div><small>NETWORK STATUS</small><strong><span className="pulse" /> Systems operational</strong></div>
          <div className="top-actions"><span className="badge">SIMULATION</span><div className="avatar">OP</div></div>
        </header>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/live" element={<Live />} />
          <Route path="/prediction" element={<Prediction />} />
          <Route path="/detection" element={<Detection />} />
          <Route path="/alerts" element={<Alerts />} />
          <Route path="/crossings" element={<Crossings />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/map" element={<MapPage />} />
          <Route path="/settings" element={<Placeholder title="Admin Settings" />} />
        </Routes>
      </main>
    </div>
  );
}

function PageTitle({ eyebrow, title, action }) {
  return <div className="page-title"><div><small>{eyebrow}</small><h1>{title}</h1></div>{action}</div>;
}

function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [distribution, setDistribution] = useState([]);
  useEffect(() => {
    api.get("/api/dashboard/summary").then(r => setSummary(r.data)).catch(() => setSummary({crossings: 4, active_trains: 2, safe_crossings: 2, high_risk_crossings: 1, critical_alerts: 0, obstacles_detected: 3, sensor_health: "96%"}));
    api.get("/api/dashboard/risk-distribution").then(r => setDistribution(r.data)).catch(() => setDistribution([]));
  }, []);
  const cards = [
    ["Crossings", summary?.crossings, "Total monitored"],
    ["Approaching trains", summary?.active_trains, "Simulation"],
    ["Safe crossings", summary?.safe_crossings, "Operational"],
    ["High-risk crossings", summary?.high_risk_crossings, "Requires review"],
  ];
  const trend = [
    {time:"08:00", trains:12},{time:"10:00", trains:18},{time:"12:00", trains:15},
    {time:"14:00", trains:24},{time:"16:00", trains:20},{time:"18:00", trains:27},
  ];
  return <div className="content">
    <PageTitle eyebrow="RAILWAY NETWORK / OVERVIEW" title="Safety Command Dashboard" action={<span className="live-label">● LIVE SIMULATION</span>} />
    <div className="metric-grid">{cards.map(([label,value,sub],i)=><div className="metric" key={label}><div className={`metric-icon c${i}`}><Activity size={20}/></div><div><small>{label}</small><strong>{value ?? "—"}</strong><em>{sub}</em></div></div>)}</div>
    <div className="grid-2">
      <section className="panel"><div className="panel-head"><div><small>RISK DISTRIBUTION</small><h3>Crossing status</h3></div></div>
        <div className="chart"><ResponsiveContainer><PieChart><Pie data={distribution} dataKey="value" innerRadius={58} outerRadius={88} paddingAngle={3}>{distribution.map((entry,i)=><Cell key={entry.name} fill={["#34d399","#fbbf24","#fb923c","#ef4444"][i]}/>)}</Pie><Tooltip/></PieChart></ResponsiveContainer></div>
      </section>
      <section className="panel"><div className="panel-head"><div><small>TRAIN MOVEMENT</small><h3>Approaching traffic</h3></div></div>
        <div className="chart"><ResponsiveContainer><AreaChart data={trend}><defs><linearGradient id="train" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#22d3ee" stopOpacity={.35}/><stop offset="95%" stopColor="#22d3ee" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#1e3550" strokeDasharray="3 3"/><XAxis dataKey="time" stroke="#71869d"/><YAxis stroke="#71869d"/><Tooltip/><Area type="monotone" dataKey="trains" stroke="#22d3ee" fill="url(#train)"/></AreaChart></ResponsiveContainer></div>
      </section>
    </div>
  </div>;
}

function Live() {
  const [readings,setReadings]=useState([]); const [status,setStatus]=useState("stopped");
  useEffect(()=>{
    const load=()=>api.get("/api/monitoring/live").then(r=>{setReadings(r.data.readings||[]);setStatus(r.data.state?.state||"stopped")}).catch(()=>{});
    load(); const timer=setInterval(load,3000); return()=>clearInterval(timer);
  },[]);
  const action=(name)=>api.post(`/api/simulation/${name}`).then(r=>setStatus(r.data.state));
  return <div className="content"><PageTitle eyebrow="REAL-TIME MONITORING" title="Live Railway Crossings" action={<div className="button-row"><button onClick={()=>action("start")}>Start</button><button onClick={()=>action("pause")}>Pause</button><button onClick={()=>action("resume")}>Resume</button><button className="danger" onClick={()=>action("stop")}>Stop</button></div>} />
    <div className="notice">SIMULATION ONLY — no live railway hardware or certified telemetry is connected.</div>
    <div className="crossing-grid">{readings.map(r=><section className="crossing-card" key={r.crossing_id}><div className="crossing-head"><strong>{r.crossing_id}</strong><span className={r.obstacle_detected?"risk critical":"risk low"}>{r.obstacle_detected?"OBSTACLE":"CLEAR"}</span></div><div className="crossing-data"><div><small>TRAIN DISTANCE</small><strong>{r.train_distance_m} m</strong></div><div><small>ETA</small><strong>{r.eta_seconds}s</strong></div><div><small>SPEED</small><strong>{r.train_speed_kmph} km/h</strong></div><div><small>BARRIER</small><strong>{r.barrier_status}</strong></div></div><p>Signal: {r.warning_signal_status} · Weather: {r.weather} · Sensors: {r.sensor_health}</p></section>)}</div>
  </div>;
}

function Prediction() {
  const [form,setForm]=useState({train_detected:true,train_distance_m:650,train_speed_kmph:72,vehicle_detected:false,pedestrian_detected:false,other_obstacle_detected:false,obstacle_on_crossing:false,barrier_status:"closed",warning_signal_status:"normal",weather:"clear",visibility_m:1000,track_occupancy:"clear",sensor_health:"good"});
  const [result,setResult]=useState(null); const [error,setError]=useState("");
  const update=(key,value)=>setForm(f=>({...f,[key]:value}));
  const submit=async()=>{setError("");try{const r=await api.post("/api/ai/predict-risk",form);setResult(r.data)}catch(e){setError(e.response?.data?.detail?.[0]?.msg||"Prediction failed")}};
  const Input=({label,name,type="number",children})=>{const value=form[name]; return <label>{label}{type==="select"?<select value={value} onChange={e=>update(name,e.target.value)}>{children}</select>:type==="checkbox"?<input type="checkbox" checked={value} onChange={e=>update(name,e.target.checked)}/>:<input type={type} value={value} onChange={e=>update(name,type==="number"?Number(e.target.value):e.target.value)}/>}</label>}
  return <div className="content"><PageTitle eyebrow="DECISION SUPPORT" title="AI Risk Prediction" /><div className="form-layout"><section className="panel form-panel">
    <div className="form-grid"><Input label="Train distance (m)" name="train_distance_m"/><Input label="Train speed (km/h)" name="train_speed_kmph"/><Input label="Visibility (m)" name="visibility_m"/>
    <Input label="Barrier status" name="barrier_status" type="select"><option>closed</option><option>open</option><option>fault</option></Input>
    <Input label="Warning signal" name="warning_signal_status" type="select"><option>normal</option><option>malfunction</option><option>off</option></Input>
    <Input label="Weather" name="weather" type="select"><option>clear</option><option>rain</option><option>fog</option><option>storm</option></Input>
    <Input label="Track occupancy" name="track_occupancy" type="select"><option>clear</option><option>occupied</option><option>uncertain</option></Input>
    <Input label="Sensor health" name="sensor_health" type="select"><option>good</option><option>degraded</option><option>failed</option></Input></div>
    <div className="checks"><Input label="Vehicle detected" name="vehicle_detected" type="checkbox"/><Input label="Pedestrian detected" name="pedestrian_detected" type="checkbox"/><Input label="Other obstacle" name="other_obstacle_detected" type="checkbox"/><Input label="Obstacle on crossing" name="obstacle_on_crossing" type="checkbox"/></div>
    {error&&<div className="notice error">{error}</div>}<button className="primary" onClick={submit}>Run Risk Prediction</button>
  </section><section className="panel result-panel"><small>PREDICTED RISK</small>{result?<><div className={`risk-ring ${result.risk_level.toLowerCase()}`}>{result.risk_level}</div><div className="confidence">Model confidence: <strong>{Math.round(result.confidence*100)}%</strong></div><h3>{result.alert_recommendation}</h3><p>{result.explanation}</p><h4>Contributing factors</h4><ul>{result.important_factors.map(x=><li key={x}>{x}</li>)}</ul><div className="notice">{result.disclaimer}</div></>:<div className="empty">Submit the crossing inputs to generate a decision-support estimate.</div>}</section></div></div>;
}

function Detection(){const [file,setFile]=useState(null);const [result,setResult]=useState(null);const [busy,setBusy]=useState(false);const [cameraActive,setCameraActive]=useState(false);const [cameraError,setCameraError]=useState("");const [detectorStatus,setDetectorStatus]=useState(null);const videoRef=useRef(null);const streamRef=useRef(null);
 useEffect(()=>{api.get("/api/detection/status").then(r=>setDetectorStatus(r.data)).catch(()=>setDetectorStatus(null))},[]);
 useEffect(()=>()=>{if(streamRef.current)streamRef.current.getTracks().forEach(track=>track.stop())},[]);
 const submit=async()=>{if(!file)return;setBusy(true);const data=new FormData();data.append("file",file);try{const r=await api.post(file.type.startsWith("video")?"/api/detection/video":"/api/detection/image",data);setResult(r.data)}catch(e){setResult({status:"Upload failed",note:e.response?.data?.detail||e.message})}finally{setBusy(false)}};
 const startCamera=async()=>{setCameraError("");if(!navigator.mediaDevices?.getUserMedia){setCameraError("Camera access is not supported by this browser.");return}try{const stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"environment"},audio:false});streamRef.current=stream;if(videoRef.current){videoRef.current.srcObject=stream;await videoRef.current.play()}setCameraActive(true)}catch(e){setCameraError(e.message||"Camera permission was denied.")}};
 const stopCamera=()=>{if(streamRef.current)streamRef.current.getTracks().forEach(track=>track.stop());streamRef.current=null;setCameraActive(false)};
 const captureFrame=()=>{if(!videoRef.current)return;const canvas=document.createElement("canvas");canvas.width=videoRef.current.videoWidth;canvas.height=videoRef.current.videoHeight;canvas.getContext("2d").drawImage(videoRef.current,0,0);canvas.toBlob(blob=>{if(blob){const frame=new File([blob],"camera-frame.jpg",{type:"image/jpeg"});setFile(frame);setResult({status:"camera frame captured","note":"Captured frame ready for uploaded-media analysis. The browser camera is real, but detections require configured pretrained weights."})}},"image/jpeg",0.9)};
 return <div className="content"><PageTitle eyebrow="COMPUTER VISION" title="Camera & Object Detection"/><div className="grid-2"><section className="panel"><h3>Upload media</h3><p>Image or video uploads are processed; this is not live railway hardware monitoring.</p>{detectorStatus&&<div className="notice">Detector: {detectorStatus.status}</div>}<input type="file" accept="image/*,video/*" onChange={e=>setFile(e.target.files[0])}/>{file&&<p>{file.name}</p>}<button className="primary" disabled={!file||busy} onClick={submit}>{busy?"Processing…":"Analyze uploaded media"}</button><hr/><h3>Browser camera</h3><div className="notice">REAL CAMERA PREVIEW — approval is browser-controlled. Captured frames are still uploaded media and must not be treated as certified safety telemetry.</div><video ref={videoRef} className="camera-preview" muted playsInline/><div className="button-row camera-actions">{cameraActive?<><button onClick={captureFrame}>Capture frame</button><button className="danger" onClick={stopCamera}>Stop camera</button></>:<button onClick={startCamera}>Start real camera</button>}</div>{cameraError&&<div className="notice error">{cameraError}</div>}</section><section className="panel"><h3>Detection result</h3>{result?<><div className="notice">{result.status}</div><p>{result.note}</p>{result.filename&&<p>File: {result.filename}</p>}{result.detections?.length>0&&<ul>{result.detections.map((d,i)=><li key={i}>{d.label} ({d.class_name}) — {Math.round(d.confidence*100)}%</li>)}</ul>}</>:<div className="empty">No media analyzed.</div>}</section></div></div>;
}

/* ------------------------------------------------------------------ */
/* Shared helpers for Alerts / Crossings / Analytics                   */
/* ------------------------------------------------------------------ */

// Builds a readable message from an axios error.
function errText(e, url) {
  if (!e.response) return `Cannot reach the backend (${url}). Is the API running?`;
  const d = e.response.data?.detail;
  const detail = d ? ": " + (typeof d === "string" ? d : JSON.stringify(d)) : "";
  return `${e.response.status} error from ${url}${detail}`;
}

// Loads a GET endpoint and exposes data / loading / error / reload.
function useFetch(url) {
  const [state, setState] = useState({ data: null, loading: true, error: null });
  const [tick, setTick] = useState(0);
  useEffect(() => {
    let cancelled = false;
    setState(s => ({ ...s, loading: true, error: null }));
    api.get(url)
      .then(r => { if (!cancelled) setState({ data: r.data, loading: false, error: null }); })
      .catch(e => { if (!cancelled) setState({ data: null, loading: false, error: errText(e, url) }); });
    return () => { cancelled = true; };
  }, [url, tick]);
  return { ...state, reload: () => setTick(t => t + 1) };
}

// Shows loading / error (with retry) / empty messages.
function Status({ loading, error, empty, emptyText, onRetry }) {
  if (loading) return <div className="empty">Loading…</div>;
  if (error) return <div className="empty" style={{ color: "#f87171" }}>{error} <button onClick={onRetry}>Retry</button></div>;
  if (empty) return <div className="empty">{emptyText}</div>;
  return null;
}

function riskClass(severity) {
  const s = String(severity || "").toLowerCase();
  if (s === "critical") return "critical";
  if (s === "low") return "low";
  return "high";
}

/* ------------------------------------------------------------------ */
/* Alert Management                                                    */
/* ------------------------------------------------------------------ */

function Alerts() {
  const { data, loading, error, reload } = useFetch("/api/alerts");
  const [alerts, setAlerts] = useState([]);
  const [busyId, setBusyId] = useState(null);
  const [actionError, setActionError] = useState("");

  // Copy the fetched list into local state so rows can update after an action.
  useEffect(() => {
    setAlerts(Array.isArray(data) ? data : data?.alerts ?? []);
  }, [data]);

  const exportCsv = async () => {
    setActionError("");
    try {
      const r = await api.get("/api/analytics/export", { responseType: "blob" });
      const url = URL.createObjectURL(r.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = "railway-alerts.csv";
      a.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setActionError("CSV export failed: " + errText(e, "/api/analytics/export"));
    }
  };

  const action = async (id, name) => {
    setActionError("");
    setBusyId(id);
    const url = `/api/alerts/${id}/${name}`;
    try {
      const r = await api.post(url);
      const next = r.data?.status ?? (name === "resolve" ? "resolved" : "acknowledged");
      setAlerts(v => v.map(a => (a.id === id ? { ...a, status: next } : a)));
    } catch (e) {
      setActionError(`Could not ${name} alert #${id}. ` + errText(e, url));
    } finally {
      setBusyId(null);
    }
  };

  const ready = !loading && !error && alerts.length > 0;

  return <div className="content">
    <PageTitle eyebrow="INCIDENT OPERATIONS" title="Alert Management" action={<button onClick={exportCsv}>Export CSV</button>} />
    {actionError && <div className="notice error">{actionError}</div>}
    <section className="panel table-wrap">
      {ready && <table>
        <thead><tr><th>ID</th><th>Crossing</th><th>Severity</th><th>Reason</th><th>Status</th><th>Actions</th></tr></thead>
        <tbody>{alerts.map(a => {
          const st = String(a.status || "").toLowerCase();
          const busy = busyId === a.id;
          return <tr key={a.id}>
            <td>#{a.id}</td>
            <td>{a.crossing_id}</td>
            <td><span className={`risk ${riskClass(a.severity)}`}>{a.severity ?? "—"}</span></td>
            <td>{a.reason}</td>
            <td>{a.status}</td>
            <td>
              <button disabled={busy || st === "acknowledged" || st === "resolved"} onClick={() => action(a.id, "acknowledge")}>Acknowledge</button>
              <button disabled={busy || st === "resolved"} onClick={() => action(a.id, "resolve")}>Resolve</button>
            </td>
          </tr>;
        })}</tbody>
      </table>}
      <Status loading={loading} error={error} empty={!alerts.length} emptyText="No alert history." onRetry={reload} />
    </section>
  </div>;
}

/* ------------------------------------------------------------------ */
/* Crossings                                                           */
/* ------------------------------------------------------------------ */

function formatLocation(c) {
  if (c.location && typeof c.location === "object") {
    const { latitude, longitude, lat, lng, lon } = c.location;
    const la = latitude ?? lat, lo = longitude ?? lng ?? lon;
    return la != null && lo != null ? `${la}, ${lo}` : JSON.stringify(c.location);
  }
  if (c.location) return c.location;
  if (c.latitude != null && c.longitude != null) return `${c.latitude}, ${c.longitude}`;
  return "—";
}

function Crossings() {
  const { data, loading, error, reload } = useFetch("/api/crossings");
  const list = Array.isArray(data) ? data : data?.crossings ?? [];
  const ready = !loading && !error && list.length > 0;
  return <div className="content">
    <PageTitle eyebrow="INFRASTRUCTURE" title="Railway Crossing Management" />
    <section className="panel table-wrap">
      {ready && <table>
        <thead><tr><th>Code</th><th>Name</th><th>Location</th><th>Barrier</th><th>Status</th><th>Operator</th></tr></thead>
        <tbody>{list.map(c => <tr key={c.id ?? c.code}>
          <td>{c.code}</td>
          <td>{c.name}</td>
          <td>{formatLocation(c)}</td>
          <td>{c.barrier_status ?? "—"}</td>
          <td>{c.status ?? "—"}</td>
          <td>{c.operator_name ?? c.operator ?? "Unassigned"}</td>
        </tr>)}</tbody>
      </table>}
      <Status loading={loading} error={error} empty={!list.length} emptyText="No crossings found." onRetry={reload} />
    </section>
  </div>;
}

/* ------------------------------------------------------------------ */
/* Analytics                                                           */
/* ------------------------------------------------------------------ */

function Analytics() {
  const { data, loading, error, reload } = useFetch("/api/analytics/trends");
  const trends = Array.isArray(data) ? data : data?.trends ?? [];
  const totalAlerts = trends.reduce((s, d) => s + (Number(d.alerts) || 0), 0);
  const totalSafe = trends.reduce((s, d) => s + (Number(d.safe) || 0), 0);
  const peak = trends.reduce((p, d) => ((Number(d.alerts) || 0) > (Number(p?.alerts) || 0) ? d : p), null);
  const stats = [
    ["Total alerts", totalAlerts],
    ["Safe (total)", totalSafe],
    ["Peak alert day", peak ? `${peak.day} (${peak.alerts})` : "—"],
  ];
  const ready = !loading && !error && trends.length > 0;
  return <div className="content">
    <PageTitle eyebrow="REPORTS" title="Safety Analytics" />
    {ready && <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit,minmax(180px,1fr))", gap: 12, marginBottom: 12 }}>
      {stats.map(([label, value]) => <section className="panel" key={label}>
        <div style={{ color: "#71869d", fontSize: 12 }}>{label}</div>
        <div style={{ fontSize: 24, fontWeight: 700 }}>{value}</div>
      </section>)}
    </div>}
    <section className="panel">
      {ready && <div className="chart"><ResponsiveContainer><AreaChart data={trends}>
        <CartesianGrid stroke="#1e3550" strokeDasharray="3 3" />
        <XAxis dataKey="day" stroke="#71869d" /><YAxis stroke="#71869d" /><Tooltip />
        <Area type="monotone" dataKey="alerts" stroke="#f59e0b" fill="#f59e0b33" />
        <Area type="monotone" dataKey="safe" stroke="#34d399" fill="#34d39922" />
      </AreaChart></ResponsiveContainer></div>}
      <Status loading={loading} error={error} empty={!trends.length} emptyText="No trend data available yet." onRetry={reload} />
    </section>
  </div>;
}

function MapPage(){return <div className="content"><PageTitle eyebrow="GEOGRAPHIC VIEW" title="Map Monitoring"/><section className="panel map-panel"><div className="map-grid"><div className="map-pin p1">RX-001</div><div className="map-pin p2">RX-002</div><div className="map-pin p3">RX-003</div><div className="map-pin p4">RX-004</div></div><div className="notice">SIMULATED LOCATIONS — no real railway infrastructure coordinates are displayed.</div></section></div>}

function Placeholder({title}){return <div className="content"><PageTitle eyebrow="ADMINISTRATION" title={title}/><section className="panel"><div className="empty">This module is available through the implemented backend APIs and ready for role-specific configuration.</div></section></div>}

export default function App(){return <Shell/>}