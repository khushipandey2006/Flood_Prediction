
import { useState, useEffect, useRef } from "react";
import {
  Activity, AlertTriangle, Bell, ChevronDown, CloudRain,
  Droplets, LayoutDashboard, MapPin, Menu, Search,
  ShieldCheck, TrendingUp, Waves, Clock3, ArrowUpRight,
  History, Settings, Info, Zap, Sun, Moon, PanelLeftClose, PanelLeftOpen
} from "lucide-react";
import {
  AreaChart, Area, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, BarChart, Bar, Cell, ReferenceLine, PieChart, Pie, LabelList
} from "recharts";
import "./App.css";
import "leaflet/dist/leaflet.css";
import {
  MapContainer, TileLayer, CircleMarker,
  Popup, useMap
} from "react-leaflet";
import FeatureImportanceChart from "./FeatureImportanceChart";



const locations = [
  { name: "Bengaluru", region: "Karnataka", risk: "Moderate", probability: 46, rainfall: 42, water: 2.8 },
  { name: "Chennai", region: "Tamil Nadu", risk: "High", probability: 76, rainfall: 78, water: 4.2 },
  { name: "Kochi", region: "Kerala", risk: "Very High", probability: 89, rainfall: 112, water: 5.1 },
  { name: "Hyderabad", region: "Telangana", risk: "Low", probability: 18, rainfall: 12, water: 1.4 },
];

const zones = [
  { name: "North Zone", x: 27, y: 23, risk: "moderate" },
  { name: "Central Zone", x: 48, y: 39, risk: "low" },
  { name: "East Zone", x: 71, y: 29, risk: "high" },
  { name: "West Zone", x: 20, y: 56, risk: "low" },
  { name: "South Zone", x: 49, y: 68, risk: "moderate" },
  { name: "River Belt", x: 76, y: 63, risk: "very-high" },
  { name: "Lake Area", x: 34, y: 43, risk: "high" },
];



function usePersistentState(key, initialValue) {
  const storageKey = `clariflood.v1.${key}`;

  const [value, setValue] = useState(() => {
    try {
      const saved = localStorage.getItem(storageKey);

      if (saved !== null) {
        return JSON.parse(saved);
      }
    } catch {
      // Fall back to the initial state.
    }

    return typeof initialValue === "function"
      ? initialValue()
      : initialValue;
  });

  useEffect(() => {
    try {
      localStorage.setItem(
        storageKey,
        JSON.stringify(value)
      );
    } catch {
      console.warn("Browser storage unavailable.");
    }
  }, [storageKey, value]);

  return [value, setValue];
}

function apiError(data, fallback) {
  if (Array.isArray(data?.detail)) {
    return data.detail.map(item =>
      `${item.loc?.slice(1).join(" ") || "Input"}: ${item.msg}`
    ).join("; ");
  }

  return typeof data?.detail === "string"
    ? data.detail
    : fallback;
}


function DrainageReliabilityWarning({ inputs }) {
  if (!inputs) return null;

  const density = inputs.drainage_density_km_per_km2;

  if (density != null && String(density).trim() !== "") {
    return null;
  }

  return (
    <div
      role="alert"
      style={{
        display: "flex",
        alignItems: "flex-start",
        gap: 10,
        textAlign: "left",
        background: "var(--warning-bg, #fff7ed)",
        border: "1px solid var(--warning-border, #fdba74)",
        color: "var(--warning-text, #9a3412)",
        borderRadius: 12,
        padding: 14,
        margin: "16px 0",
        fontSize: 13,
        lineHeight: 1.6
      }}
    >
      <AlertTriangle size={20} style={{ flexShrink: 0 }} />
      <div>
        <strong>Prediction reliability warning</strong>
        <p style={{ margin: "5px 0" }}>
          Drainage density is unavailable. Testing showed
          that missing drainage density can substantially
          change the predicted risk and produce very high
          model confidence.
        </p>
        <p style={{ margin: 0 }}>
          Do not interpret this result as evidence of safety.
          Provide a reliable drainage density value when available.
        </p>
      </div>
    </div>
  );
}

function RiskProbabilityChart({ result }) {
  if (!result?.probabilities) return null;

  const colors = {
    Low: "#168764",
    Moderate: "#e5a43d",
    High: "#d36b2e"
  };

  const data = ["Low", "Moderate", "High"].map(name => ({
    name,
    value: Number(result.probabilities[name]) * 100,
    color: colors[name]
  }));

  return (
    <div style={{ marginTop: 20 }}>
      <h3 style={{ fontSize: 14 }}>
        Risk probability distribution
      </h3>

      <div style={{
        position: "relative",
        width: "100%",
        height: 240
      }}>
        <ResponsiveContainer>
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={76}
              outerRadius={105}
              paddingAngle={2}
              stroke="none"
            >
              {data.map(item => (
                <Cell
                  key={item.name}
                  fill={item.color}
                />
              ))}
            </Pie>

            <Tooltip formatter={value =>
              Number(value).toFixed(2) + "%"
            } />
          </PieChart>
        </ResponsiveContainer>

        <div style={{
          position: "absolute",
          top: "50%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          textAlign: "center",
          pointerEvents: "none"
        }}>
          <div style={{
            fontSize: 30,
            fontWeight: 800,
            color: colors[result.risk_level]
          }}>
            {(result.confidence * 100).toFixed(1)}%
          </div>

          <strong style={{ fontSize: 13 }}>
            {result.risk_level} risk
          </strong>

          <div style={{
            fontSize: 10,
            color: "var(--theme-muted, #8190a5)",
            marginTop: 5
          }}>
            Model confidence
          </div>
        </div>
      </div>

      <div style={{
        display: "flex",
        justifyContent: "center",
        flexWrap: "wrap",
        gap: 22,
        marginBottom: 15
      }}>
        {data.map(item => (
          <div key={item.name} style={{
            textAlign: "center"
          }}>
            <div style={{
              fontSize: 12,
              color: item.color,
              fontWeight: 700
            }}>
              {item.name}
            </div>

            <div style={{
              fontSize: 18,
              fontWeight: 800
            }}>
              {item.value.toFixed(2)}%
            </div>
          </div>
        ))}
      </div>

      <div className="explain-foot">
        <Info size={15} />
        Model class probabilities, not validated
        real-world flood probabilities.
      </div>
    </div>
  );
}

function RiskBadge({ risk }) {
  const cls = risk.toLowerCase().replace(" ", "-");
  return <span className={`risk-badge ${cls}`}>{risk}</span>;
}

function StatCard({ title, value, unit, note, icon: Icon, color }) {
  return (
    <article className="stat-card">
      <div className="stat-top">
        <span className={`stat-icon ${color}`}><Icon size={20} /></span>
        <span className="stat-note"><TrendingUp size={13} /> {note}</span>
      </div>
      <p className="stat-label">{title}</p>
      <div className="stat-value">{value}<span>{unit}</span></div>
    </article>
  );
}

function MapCenter({ latitude, longitude, hasMarkers }) {
  const map = useMap();

  useEffect(() => {
    if (hasMarkers) map.setView([latitude, longitude], 14);
  }, [map, latitude, longitude, hasMarkers]);

  useEffect(() => {
    const observer = new ResizeObserver(() => map.invalidateSize({ pan: false }));
    observer.observe(map.getContainer());
    return () => observer.disconnect();
  }, [map]);
  return null;
}

function RiskMap({ latest, recent }) {
  const colors = {
    Low: "#168764",
    Moderate: "#e5a43d",
    High: "#d36b2e",
  };

  const valid = inputs =>
    inputs &&
    inputs.latitude != null &&
    inputs.longitude != null &&
    Number.isFinite(Number(inputs.latitude)) &&
    Number.isFinite(Number(inputs.longitude)) &&
    Math.abs(Number(inputs.latitude)) <= 90 &&
    Math.abs(Number(inputs.longitude)) <= 180;

  const points = new Map();

  for (const record of recent) {
    if (!valid(record.inputs)) continue;

    const key = `${record.inputs.latitude},${record.inputs.longitude}`;

    if (!points.has(key)) {
      points.set(key, {
        inputs: record.inputs,
        result: record,
        location: key,
      });
    }
  }

  if (latest && valid(latest.inputs)) {
    const key = `${latest.inputs.latitude},${latest.inputs.longitude}`;
    points.set(key, latest);
  }

  const markers = [...points.values()];

  const center = latest && valid(latest.inputs)
    ? [Number(latest.inputs.latitude), Number(latest.inputs.longitude)]
    : markers.length
      ? [Number(markers[0].inputs.latitude), Number(markers[0].inputs.longitude)]
      : [20.5937, 78.9629];

  return (
    <div>
      <div className="real-map">
        <MapContainer
          center={center}
          zoom={markers.length ? 14 : 5}
          scrollWheelZoom={false}
          style={{ height: "100%", width: "100%" }}
        >
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />

          <MapCenter latitude={center[0]} longitude={center[1]} hasMarkers={markers.length > 0} />

          {markers.map(point => {
            const { inputs, result, location } = point;
            const color = colors[result.risk_level] || "#64748b";

            return (
              <CircleMarker
                key={`${inputs.latitude},${inputs.longitude}`}
                center={[
                  Number(inputs.latitude),
                  Number(inputs.longitude)
                ]}
                radius={12}
                pathOptions={{
                  color: "#ffffff",
                  weight: 3,
                  fillColor: color,
                  fillOpacity: 0.95,
                }}
              >
                <Popup>
                  <strong>{location}</strong>
                  <p>Predicted risk: {result.risk_level}</p>
                  <p>Model confidence: {(result.confidence * 100).toFixed(1)}%</p>
                  <p>Rainfall: {inputs.historical_rainfall_intensity_mm_hr ?? "Unknown"} mm/hr</p>
                  <p>Elevation: {inputs.elevation_m ?? "Unknown"} m</p>
                  <small>Experimental point assessment</small>
                </Popup>
              </CircleMarker>
            );
          })}
        </MapContainer>
      </div>

      <div className="real-map-legend">
        <span><i className="dot low-dot" /> Low</span>
        <span><i className="dot moderate-dot" /> Moderate</span>
        <span><i className="dot high-dot" /> High</span>
      </div>

      <div className="explain-foot">
        <Info size={15} />
        Markers represent individual model assessments,
        not verified flood zones.
      </div>
    </div>
  );
}

function Dashboard({ selected, setSelected, onAnalyze, latest, onRestore }) {
  const inputs = latest?.inputs || {};
  const result = latest?.result;
  const factors = latest?.explanation?.factors || [];
  const confidence = result
    ? Math.round(result.confidence * 100)
    : "—";
  const [recent, setRecent] = useState([]);
  const [historyError, setHistoryError] = useState("");

  const [year, setYear] = useState(2024);
  const [trend, setTrend] = useState(null);
  const [trendLoading, setTrendLoading] = useState(false);
  const [trendError, setTrendError] = useState("");

  const trendInputs = latest?.inputs
    ? JSON.stringify(latest.inputs)
    : null;

  useEffect(() => {
    setTrend(null);
    setTrendError("");

    if (!trendInputs) {
      setTrendLoading(false);
      return;
    }

    const controller = new AbortController();
    let active = true;

    setTrendLoading(true);

    fetch(`${API_URL}/environmental-trend`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      signal: controller.signal,
      body: JSON.stringify({
        year,
        inputs: JSON.parse(trendInputs)
      })
    })
      .then(async response => {
        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            typeof data.detail === "string"
              ? data.detail
              : "Historical trend unavailable."
          );
        }

        return data;
      })
      .then(data => {
        if (active) setTrend(data);
      })
      .catch(error => {
        if (active && error.name !== "AbortError") {
          setTrendError(error.message);
        }
      })
      .finally(() => {
        if (active) setTrendLoading(false);
      });

    return () => {
      active = false;
      controller.abort();
    };
  }, [trendInputs, year]);


  useEffect(() => {
    let active = true;
    fetch(`${API_URL}/history?limit=10`)
      .then(r => {
        if (!r.ok) throw new Error("History unavailable");
        return r.json();
      })
      .then(data => {
        if (active) setRecent(data);
      })
      .catch(e => {
        if (active) setHistoryError(e.message);
      });
    return () => { active = false; };
  }, [latest]);

  return (
    <>
      <div className="welcome-row">
        <div>
          <div className="eyebrow"><span className="live-dot" /> LOCATION-AWARE RISK OVERVIEW</div>
          <h1>Good afternoon <span>👋</span></h1>
          <p className="subtitle">Understand flood risk. Make informed decisions.</p>
        </div>
        <button className="primary-btn" onClick={onAnalyze}>
          <Activity size={17} /> Analyze risk <ArrowUpRight size={16} />
        </button>
      </div>

      <div className="prototype-notice">
        <Info size={17} />
        <span><strong>Prototype preview:</strong> Experimental model trained on synthetic data. Historical rainfall uses ERA5 data; risk scenarios are simulated. Not a validated flood forecast.</span>
      </div>

      <section className="location-row">
        <div className="location-copy">
          <span className="location-icon"><MapPin size={19} /></span>
          <div><strong>Selected location</strong><span>Enter a location or coordinates to analyze</span></div>
        </div>
        <div className="location-actions">
          <input
            className="dashboard-location-input"
            value={selected}
            onChange={e => setSelected(e.target.value)}
            placeholder="Location or coordinates"
            aria-label="Location or coordinates"
            onKeyDown={e => {
              if (e.key === "Enter") onAnalyze();
            }}
          />
          <button className="outline-btn" onClick={onAnalyze}>View analysis</button>
        </div>
      </section>

      <div className="prototype-notice">
        <Info size={17} />
        <span>
          {latest
            ? `Latest assessment: ${latest.location}. Final inputs: ${Object.values(inputs).filter(v => v != null && v !== "").length}/10 available.`
            : "No assessment in this session. Analyze a location to populate the dashboard."}
        </span>
      </div>

      <section className="stats-grid">
        <StatCard title="Model confidence" value={confidence} unit={result ? "%" : ""} note="Predicted class" icon={Activity} color="blue" />
        <article className="stat-card">
          <div className="stat-top">
            <span className="stat-icon amber"><AlertTriangle size={20} /></span>
            <span className="mini-label">Current assessment</span>
          </div>
          <p className="stat-label">Risk classification</p>
          <div className="risk-value">{result
      ? <RiskBadge risk={result.risk_level} />
      : <span>Not analyzed</span>}</div>
          <p className="stat-foot">Experimental XGBoost classification</p>
        </article>
        <StatCard title="Rainfall intensity" value={inputs.historical_rainfall_intensity_mm_hr ?? "—"} unit=" mm/hr" note="Model input" icon={CloudRain} color="teal" />
        <StatCard title="Elevation" value={inputs.elevation_m ?? "—"} unit=" m" note="Model input" icon={Waves} color="purple" />
      </section>

      <section className="main-grid">
        <article className="panel map-panel">
          <div className="panel-heading">
            <div><h2>Flood-risk map</h2><p>Geographic view of analyzed locations</p></div>
            <button
      className="icon-button"
      title="Map information"
      aria-label="Map information"
      onClick={() => window.alert(
        "Click a marker to view its assessment. Use the zoom controls or drag the map to explore. Markers are experimental predictions, not official flood zones."
      )}
    >
      <Info size={17} />
    </button>
          </div>
          <RiskMap latest={latest} recent={recent} />
        </article>

        <article className="panel explain-panel">
          <div className="panel-heading">
            <div><h2>Why this prediction?</h2><p>Location-specific model explanation</p></div>
            <span className="ai-icon"><Zap size={16} /></span>
          </div>
          <div className="explain-intro">
            <span className="explain-check"><ShieldCheck size={20} /></span>
            <div>
      <strong>{result ? result.risk_level + " risk assessment" : "Awaiting assessment"}</strong>
      <p>{latest?.explanation?.summary || "Run a prediction to obtain SHAP contributions."}</p>
    </div>
          </div>
          {result && (
            <DrainageReliabilityWarning inputs={inputs} />
          )}
          {result && <RiskProbabilityChart result={result} />}
          {factors.slice(0, 5).map(f => (
            <div className="factor" key={f.feature}>
              <div className="factor-label">
                <span>{f.label}</span>
                <small>{f.share}% · {f.effect}</small>
              </div>
              <div className="factor-track">
                <div
                  className={`factor-fill ${f.effect === "supports" ? "bar-blue" : "bar-amber"}`}
                  style={{ width: `${Math.min(100, f.share)}%` }}
                />
              </div>
            </div>
          ))}
          <div className="explain-foot"><Info size={15} /> Actual grouped SHAP contributions for this assessment.
            Percentages represent shares of total absolute
            contributions to the predicted class's raw score.</div>
        </article>
      </section>
      {latest?.explanation?.base_value != null &&
        latest?.explanation?.score != null &&
        factors.length > 0 && (
          <article className="panel" style={{ marginBottom: 18 }}>
            <WaterfallChart
              baseValue={latest.explanation.base_value}
              score={latest.explanation.score}
              factors={factors}
            />
          </article>
        )}

      <section style={{ marginBottom: 18 }}>
        <FeatureImportanceChart />
      </section>

      <section className="bottom-grid">
        <article className="panel chart-panel">
          <div className="panel-heading">
            <div><h2>Environmental trend</h2><p>Historical rainfall and simulated risk</p></div>
            <select
              className="outline-btn"
              value={year}
              aria-label="Historical rainfall year"
              onChange={e => setYear(Number(e.target.value))}
            >
              {[2020, 2021, 2022, 2023, 2024].map(y => (
                <option key={y} value={y}>{y}</option>
              ))}
            </select>
          </div>
          <div className="chart-legend"><span><i className="legend-line rain-line" />Rainfall (mm/hr)</span><span><i className="legend-line risk-line" />High-risk model score (%)</span></div>
          {!latest && <p>Analyze a location to load historical trends.</p>}
          {trendLoading && <p>Loading historical rainfall and model scenarios...</p>}
          {trendError && <div className="result-note">{trendError}</div>}
          {trend && !trendLoading && !trendError && (
          <>
          <p style={{ fontSize: 12, color: "var(--theme-muted, #64748b)" }}>
            {latest.location} · {year} · {trend.months_available}/12 months available
          </p>
          <div className="chart-area">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trend.series} margin={{ top: 10, right: 8, left: -18, bottom: 0 }}>
                <defs>
                  <linearGradient id="rainFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#1685e5" stopOpacity={0.2} /><stop offset="100%" stopColor="#1685e5" stopOpacity={0} /></linearGradient>
                  <linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#16b8a6" stopOpacity={0.15} /><stop offset="100%" stopColor="#16b8a6" stopOpacity={0} /></linearGradient>
                </defs>
                <CartesianGrid stroke="var(--theme-grid, #eaf0f6)" strokeDasharray="4 5" vertical={false} />
                <XAxis dataKey="time" axisLine={false} tickLine={false} tick={{ fill: "var(--theme-muted, #8190a5)", fontSize: 11 }} />
                <YAxis yAxisId="rain" unit=" mm/h" width={65} axisLine={false} tickLine={false} tick={{ fill: "var(--theme-muted, #8190a5)", fontSize: 11 }} />
                <YAxis
                  yAxisId="risk"
                  orientation="right"
                  domain={[0, 100]}
                  unit="%"
                  width={45}
                  tick={{ fontSize: 11 }}
                />
                <Tooltip contentStyle={{ border: "1px solid var(--line)", borderRadius: 12, fontSize: 12 }} />
                <Area yAxisId="rain" connectNulls={false} type="linear" dataKey="rainfall" name="Rainfall (mm/hr)" stroke="#1685e5" strokeWidth={2.5} fill="url(#rainFill)" />
                <Area yAxisId="risk" connectNulls={false} type="linear" dataKey="risk" name="High-risk model score (%)" stroke="#16b8a6" strokeWidth={2.5} fill="url(#riskFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        <div className="explain-foot">
            <Info size={15} />
            Source: Open-Meteo ERA5. Rainfall shows monthly
            maximum hourly intensity. Risk scores are simulated
            using fixed site conditions, not observed floods.
          </div>
          </>
          )}
        </article>

        <article className="panel history-panel">
          <div className="panel-heading">
            <div><h2>Location overview</h2><p>Recently analyzed locations</p></div>
            <History size={18} className="heading-icon" />
          </div>
          <div className="location-list">
            {historyError && <p>{historyError}</p>}
            {!historyError && recent.length === 0 && (
              <p>No saved assessments yet.</p>
            )}
            {recent.map(record => (
              <button
                className="location-item"
                key={record.id}
                onClick={() => onRestore(record)}
              >
                <span className={`location-avatar ${record.risk_level.toLowerCase()}`}>
                  <MapPin size={16} />
                </span>
                <span className="location-details">
                  <strong>
                    {Number(record.inputs.latitude).toFixed(4)},
                    {" "}{Number(record.inputs.longitude).toFixed(4)}
                  </strong>
                  <small>{formatTime(record.created_at)}</small>
                </span>
                <span className="location-risk">
                  <RiskBadge risk={record.risk_level} />
                  <small>{Math.round(record.confidence * 100)}% confidence</small>
                </span>
              </button>
            ))}
          </div>
          <p className="list-foot"><Info size={13} /> Not live or official risk information.</p>
        </article>
      </section>

      <footer className="footer"><span>🌊 ClariFlood <span className="footer-muted">· Explainable flood-risk research prototype</span></span><span><Clock3 size={14} /> Research prototype · Not an official warning service</span></footer>
    </>
  );
}

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const locationCoords = {
  Bengaluru: { latitude: "12.9716", longitude: "77.5946" },
  Chennai: { latitude: "13.0827", longitude: "80.2707" },
  Kochi: { latitude: "9.9312", longitude: "76.2673" },
  Hyderabad: { latitude: "17.3850", longitude: "78.4867" },
};

const NUMERIC_FIELDS = [
  "latitude", "longitude", "elevation_m", "drainage_density_km_per_km2",
  "storm_drain_proximity_m", "historical_rainfall_intensity_mm_hr", "return_period_years",
];


function WaterfallChart({ baseValue, score, factors }) {
  const top = factors.slice(0, 5);
  const restSum = factors.slice(5).reduce((s, f) => s + f.contribution, 0);
  const steps = [
    ...top.map(f => ({ name: f.label, delta: f.contribution })),
    { name: "Other inputs", delta: restSum },
  ];

  const data = [{
    name: "Starting value",
    range: [Math.min(0, baseValue), Math.max(0, baseValue)],
    kind: "total",
    display: baseValue,
  }];
  let running = baseValue;
  for (const s of steps) {
    const start = running;
    const end = running + s.delta;
    data.push({
      name: s.name,
      range: [Math.min(start, end), Math.max(start, end)],
      kind: s.delta >= 0 ? "up" : "down",
      display: s.delta,
    });
    running = end;
  }
  data.push({
    name: "Final score",
    range: [Math.min(0, score), Math.max(0, score)],
    kind: "total",
    display: score,
  });

  const colors = { total: "#64748b", up: "#2563eb", down: "#f59e0b" };

  return (
    <div style={{ marginTop: 18 }}>
      <h3>Step-by-step (waterfall)</h3>
      <div style={{ width: "100%", height: 320 }}>
        <ResponsiveContainer>
          <BarChart
              data={data}
              layout="vertical"
              margin={{ left: 10, right: 75, bottom: 24 }}
            >
            <XAxis
              type="number"
              height={45}
              label={{
                value: "Raw model score (logit)",
                position: "insideBottom",
                offset: 0,
                fontSize: 11
              }}
            />
            <YAxis type="category" dataKey="name" width={155} tick={{ fontSize: 11 }} />
            <ReferenceLine x={0} stroke="#94a3b8" />
            <Tooltip formatter={(v, n, p) => [
              p.payload.display.toFixed(4),
              p.payload.kind === "total"
                ? "Raw score"
                : "SHAP contribution"
            ]} />
            <Bar dataKey="range">
              {data.map((d, i) => <Cell key={i} fill={colors[d.kind]} />)}
              <LabelList
                dataKey="display"
                position="right"
                fontSize={11}
                fill="var(--theme-secondary, #475569)"
                formatter={value =>
                  `${value > 0 ? "+" : ""}${Number(value).toFixed(4)}`
                }
              />
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
      <div className="explain-foot">
        <Info size={15} /> Starts at the model's base score. Positive SHAP
        contributions increase the predicted class's raw score
        (blue), while negative contributions decrease it (amber).
        Other inputs combines the remaining five features.
        The final score is a raw model score, not a probability.
        Small differences may occur due to rounding.
      </div>
    </div>
  );
}



function DataCompleteness({ form, collection, restored }) {
  const entries = Object.entries(form);

  const available = value =>
    value != null && String(value).trim() !== "";

  const automatic = entries.filter(([key, value]) =>
    key !== "return_period_years" &&
    available(value) &&
    available(collection?.features?.[key]) &&
    String(value) === String(collection.features[key])
  ).length;

  const filled = entries.filter(
    ([key, value]) => available(value)
  ).length;

  const scenario = available(form.return_period_years)
    ? 1 : 0;

  const manual = filled - automatic - scenario;
  const missing = entries.length - filled;

  const percent = Math.round(
    filled / entries.length * 100
  );

  const items = [
    { label: "Automatic", count: automatic, color: "#168764" },
    { label: restored ? "Saved (source unknown)" : "Manual",
      count: manual, color: "#1685e5" },
    { label: "Return period (selected)", count: scenario, color: "#e5a43d" },
    { label: "Missing", count: missing, color: "#94a3b8" }
  ];

  return (
    <div style={{
      padding: 16,
      margin: "18px 0",
      border: "1px solid var(--line)",
      borderRadius: 12,
      background: "var(--theme-soft, #f8fafc)"
    }}>
      <div style={{
        display: "flex",
        justifyContent: "space-between",
        alignItems: "center"
      }}>
        <strong>Data completeness</strong>

        <strong style={{
          fontSize: 24,
          color: "#1678d3"
        }}>
          {percent}%
        </strong>
      </div>

      <p style={{
        fontSize: 12,
        color: "var(--theme-muted, #64748b)"
      }}>
        {filled}/{entries.length} model inputs available
      </p>

      <div style={{
        display: "flex",
        height: 10,
        borderRadius: 8,
        overflow: "hidden",
        margin: "12px 0 16px",
        background: "#e7edf4"
      }}>
        {items.map(item => (
          <div
            key={item.label}
            title={`${item.label}: ${item.count}`}
            style={{
              width: `${item.count / entries.length * 100}%`,
              background: item.color,
              transition: "width 0.3s"
            }}
          />
        ))}
      </div>

      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(2, 1fr)",
        gap: 12
      }}>
        {items.map(item => (
          <div key={item.label}>
            <span style={{
              color: item.color,
              fontSize: 12,
              fontWeight: 700
            }}>
              {item.label}
            </span>

            <div style={{
              fontSize: 20,
              fontWeight: 800
            }}>
              {item.count}
            </div>
          </div>
        ))}
      </div>

      {missing > 0 && (
        <p style={{
          fontSize: 12,
          color: "var(--theme-muted, #64748b)",
          marginTop: 14
        }}>
          Missing: {entries
            .filter(([key, value]) => !available(value))
            .map(([key]) => key.replaceAll("_", " "))
            .join(", ")}
        </p>
      )}

      <div className="explain-foot">
        <Info size={15} />
        Completeness measures populated inputs,
        not their accuracy or model confidence.
        Return period is a selected scenario.
      </div>
    </div>
  );
}

function PredictionPage({
  selected,
  onPrediction,
  restored,
  onRestoreExplanation,
  onStartNew,
  onEditSaved,
  draftInputs,
  workspaceKey
}) {
  const [form, setForm] = usePersistentState(`form.${workspaceKey}`, () => (restored || draftInputs)
    ? Object.fromEntries(
        Object.entries(restored?.inputs || draftInputs).map(
          ([key, value]) => [
            key, value == null ? "" : String(value)
          ]
        )
      )
    : {
    latitude: "",
    longitude: "",
    elevation_m: "",
    land_use: "",
    soil_group: "",
    drainage_density_km_per_km2: "",
    storm_drain_proximity_m: "",
    storm_drain_type: "",
    historical_rainfall_intensity_mm_hr: "",
    return_period_years: "10",
  });

  const [locationQuery, setLocationQuery] = usePersistentState(`locationQuery.${workspaceKey}`, selected);

  const activeWorkspace = useRef(true);
  const requestBusy = useRef(false);

  useEffect(() => {
    activeWorkspace.current = true;

    return () => {
      activeWorkspace.current = false;
    };
  }, []);
  const [collecting, setCollecting] = useState(false);
  const [collection, setCollection] = usePersistentState(`collection.${workspaceKey}`, null);
  const [collectionError, setCollectionError] = useState("");

  const [result, setResult] = usePersistentState(`result.${workspaceKey}`, restored?.result || null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [factors, setFactors] = usePersistentState(`factors.${workspaceKey}`, []);
  const [summary, setSummary] = usePersistentState(`summary.${workspaceKey}`, "");
  const [baseValue, setBaseValue] = usePersistentState(`baseValue.${workspaceKey}`, null);
  const [score, setScore] = usePersistentState(`score.${workspaceKey}`, null);

  const [restoringExplanation, setRestoringExplanation] =
    useState(Boolean(restored));

  const [restoreError, setRestoreError] = useState("");

  useEffect(() => {
    if (!restored) return;

    const controller = new AbortController();
    let active = true;

    fetch(`${API_URL}/explain`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      signal: controller.signal,
      body: JSON.stringify(restored.inputs)
    })
      .then(async response => {
        const data = await response.json();

        if (!response.ok) {
          throw new Error(
            "Historical explanation unavailable."
          );
        }

        if (data.risk_level !== restored.result.risk_level ||
            Math.abs(data.confidence -
              restored.result.confidence) > 0.0001) {
          throw new Error(
            "The current model differs from the saved result. Original prediction retained."
          );
        }

        return data;
      })
      .then(data => {
        if (!active) return;

        setFactors(data.factors);
        setSummary(data.summary || "");
        setBaseValue(data.base_value);
        setScore(data.score);

        onRestoreExplanation(
          restored.historyId,
          data
        );
      })
      .catch(error => {
        if (active && error.name !== "AbortError") {
          setRestoreError(error.message);
        }
      })
      .finally(() => {
        if (active) setRestoringExplanation(false);
      });

    return () => {
      active = false;
      controller.abort();
    };
  }, [restored]);

  function update(field, value) {
    if (restored || collecting || loading) return;

    setForm(f => ({ ...f, [field]: value }));
    setError("");
    setResult(null);
    setFactors([]);
    setSummary("");
    setBaseValue(null);
    setScore(null);
  }

  async function collectLocation() {
    if (restored || requestBusy.current) return;
    if (!locationQuery.trim()) {
      setCollectionError("Please enter a location.");
      return;
    }

    requestBusy.current = true;
    setCollecting(true);
    setCollectionError("");
    setCollection(null);
    setResult(null);
    setFactors([]);
    setSummary("");
    setBaseValue(null);
    setScore(null);
    setError("");

    setForm(previous => ({
      ...Object.fromEntries(
        Object.keys(previous).map(key => [key, ""])
      ),
      return_period_years: previous.return_period_years,
    }));

    try {
      const response = await fetch(
        `${API_URL}/location-features`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            location: locationQuery.trim(),
            return_period_years: Number(form.return_period_years),
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Location collection failed."
        );
      }

      if (!activeWorkspace.current) return;

      setForm(Object.fromEntries(
        Object.entries(data.features).map(
          ([key, value]) => [key, value == null ? "" : String(value)]
        )
      ));

      setCollection(data);

    } catch (error) {
      if (activeWorkspace.current) {
        setCollectionError(error.message);
      }
    } finally {
      requestBusy.current = false;
      if (activeWorkspace.current) setCollecting(false);
    }
  }

  async function analyze() {
    if (restored) {
      setError("Click Edit & Reanalyze to unlock this assessment.");
      return;
    }

    if (requestBusy.current) {
      setError("An assessment request is already running.");
      return;
    }

    setError("");

    const rules = [
      ["latitude", "Latitude", -90, 90, true],
      ["longitude", "Longitude", -180, 180, true],
      ["elevation_m", "Elevation", -Infinity, Infinity, true],
      ["drainage_density_km_per_km2", "Drainage density", 0, Infinity, false],
      ["storm_drain_proximity_m", "Storm drain distance", 0, Infinity, false],
      ["historical_rainfall_intensity_mm_hr", "Rainfall intensity", 0, Infinity, true],
      ["return_period_years", "Return period", 1, Infinity, true]
    ];

    for (const [key, label, min, max, required] of rules) {
      const raw = form[key];

      if (raw == null || String(raw).trim() === "") {
        if (required) {
          setError(`${label} is required.`);
          return;
        }
        continue;
      }

      const value = Number(raw);

      if (!Number.isFinite(value)) {
        setError(`${label} must be a valid number.`);
        return;
      }

      if (value < min || value > max) {
        setError(
          Number.isFinite(max)
            ? `${label} must be between ${min} and ${max}.`
            : `${label} must be at least ${min}.`
        );
        return;
      }
    }

    requestBusy.current = true;

    setLoading(true);
    setError("");
    setResult(null);
    setFactors([]);
    setSummary("");
    setBaseValue(null);
    setScore(null);

    const payload = {};
    for (const [key, value] of Object.entries(form)) {
      if (value === "") payload[key] = null;
      else payload[key] = NUMERIC_FIELDS.includes(key) ? Number(value) : value;
    }

    try {
      const options = {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      };
      const locationName = locationQuery.trim();

      const predRes = await fetch(
        `${API_URL}/predict`, {
          ...options,
          body: JSON.stringify({
            ...payload,
            location_name: locationName || null,
          }),
        }
      );

      if (!activeWorkspace.current) return;

      const predData = await predRes.json();
      if (!predRes.ok) {
        throw new Error(
          apiError(predData, "Prediction failed.")
        );
      }
      if (!activeWorkspace.current) return;
      setResult(predData);

      const assessment = {
        location: locationQuery.trim() ||
          `${payload.latitude},${payload.longitude}`,
        inputs: { ...payload },
        result: predData,
        explanation: null,
      };

      onPrediction(assessment);

      try {
        const explRes = await fetch(
          `${API_URL}/explain`, options
        );

        const explData = await explRes.json();

        if (!activeWorkspace.current) return;

        if (!explRes.ok) {
          throw new Error(
            apiError(explData, "SHAP explanation unavailable.")
          );
        }

        onPrediction({
          ...assessment,
          explanation: explData,
        });
        setFactors(explData.factors);
        setSummary(explData.summary || "");
        setBaseValue(explData.base_value);
        setScore(explData.score);
      } catch (e) {
        if (activeWorkspace.current) {
          setError(
            "Prediction saved, but explanation unavailable: " +
            e.message
          );
        }
      }
    } catch (e) {
      if (!activeWorkspace.current) return;
      setError(
        e.message === "Failed to fetch"
          ? "Cannot reach the backend. Is the server running on port 8000?"
          : e.message
      );
    } finally {
      requestBusy.current = false;
      if (activeWorkspace.current) setLoading(false);
    }
  }

  return (
    <section className="page-section">
      <div className="welcome-row">
        <div>
          <div className="eyebrow">PREDICTION WORKSPACE</div>
          <h1>Explore a risk scenario</h1>
          <p className="subtitle">Enter site conditions and get a prediction from the trained XGBoost model.</p>
        </div>
      </div>
      <div className="prototype-notice">
        <Info size={17} />
        <span>Model trained on synthetic data. Classification probabilities are not verified real-world flood probabilities. Not a validated flood warning system.</span>
      </div>
      <div className="prediction-grid">
        <article className="panel form-panel">
          <h2>Site inputs</h2>

          {restored && (
            <div className="prototype-notice">
              <Info size={17} />
              <div>
                <strong>Saved assessment #{restored.historyId}</strong>
                <p>{formatTime(restored.createdAt)}</p>
                <p>
                  Viewing original saved inputs and model result.
                  No new prediction has been created.
                </p>
                <button
                  className="outline-btn"
                  style={{ marginRight: 8 }}
                  onClick={onEditSaved}
                >
                  Edit & Reanalyze
                </button>

                <button
                  className="outline-btn"
                  onClick={onStartNew}
                >
                  Start new assessment
                </button>
              </div>
            </div>
          )}
          {!restored && draftInputs && (
            <div className="prototype-notice">
              <Info size={17} />
              <span>
                <strong>Editable assessment</strong>
                <p>
                  Modify the saved inputs and click Predict flood risk
                  to create a new assessment.
                </p>
              </span>
            </div>
          )}

          <p className="form-subtitle">Collect environmental features automatically or enter known site conditions.</p>

          <fieldset
            disabled={Boolean(restored) || collecting || loading}
            style={{
              border: 0,
              padding: 0,
              margin: 0,
              minWidth: 0
            }}
          >
          <label>Location or coordinates
            <input
              type="text"
              placeholder="e.g. Whitefield, Bengaluru"
              value={locationQuery}
              disabled={collecting || loading}
              onChange={e => {
                setLocationQuery(e.target.value);
                setCollection(null);
                setResult(null);
                setFactors([]);
                setSummary("");
                setBaseValue(null);
                setScore(null);
                setForm(previous => ({
                  ...Object.fromEntries(
                    Object.keys(previous).map(key => [key, ""])
                  ),
                  return_period_years: previous.return_period_years,
                }));
              }}
            />
          </label>

          <button
            className="primary-btn full-btn"
            onClick={collectLocation}
            disabled={collecting || loading}
          >
            <MapPin size={17} />
            {collecting ? "Collecting environmental data..." : "Collect location data"}
          </button>

          {collecting && (
            <p>External data collection may take several minutes.</p>
          )}

          {collectionError && (
            <div className="result-note">{collectionError}</div>
          )}

          {collection && (
            <div className="prototype-notice">
              <div>
                <strong>
                  Collected data completeness: {collection.data_completeness_percent}%
                </strong>
                <p>
                  {collection.features_available}/{collection.total_features}
                  {" "}features available, including the selected return period.
                </p>
                {collection.missing_features.length > 0 && (
                  <p>
                    Unavailable: {collection.missing_features
                      .map(x => x.replaceAll("_", " ")).join(", ")}
                  </p>
                )}
                <p>Only enter missing values if known.</p>
              </div>
            </div>
          )}

          <DataCompleteness
            form={form}
            collection={collection}
            restored={restored || draftInputs}
          />

          <label>Latitude
            <input type="number" step="any" value={form.latitude} onChange={e => update("latitude", e.target.value)} />
          </label>
          <label>Longitude
            <input type="number" step="any" value={form.longitude} onChange={e => update("longitude", e.target.value)} />
          </label>
          <label>Elevation (m)
            <input type="number" step="any" value={form.elevation_m} onChange={e => update("elevation_m", e.target.value)} />
          </label>
          <label>Land use
            <select value={form.land_use} onChange={e => update("land_use", e.target.value)}>
              <option value="">Unknown</option>
              {["Institutional", "Residential", "Industrial", "Roads", "Commercial", "Green", "Water", "Mixed", "Informal"]
                .map(v => <option key={v} value={v}>{v}</option>)}
            </select>
          </label>
          <label>Soil group
            <select value={form.soil_group} onChange={e => update("soil_group", e.target.value)}>
              <option value="">Unknown</option>
              {["A", "B", "C", "D"].map(v => <option key={v} value={v}>{v}</option>)}
            </select>
          </label>
          <label>Drainage density (km/km²)
            <input type="number" step="any" min="0" value={form.drainage_density_km_per_km2} onChange={e => update("drainage_density_km_per_km2", e.target.value)} />
          </label>
          <label>Storm drain distance (m)
            <input type="number" step="any" min="0" value={form.storm_drain_proximity_m} onChange={e => update("storm_drain_proximity_m", e.target.value)} />
          </label>
          <label>Storm drain type
            <select value={form.storm_drain_type} onChange={e => update("storm_drain_type", e.target.value)}>
              <option value="">Unknown</option>
              {["CurbInlet", "OpenChannel", "Manhole", "GratedInlet"].map(v => <option key={v} value={v}>{v}</option>)}
            </select>
          </label>
          <label>Rainfall intensity (mm/hr)
            <input type="number" step="any" min="0" value={form.historical_rainfall_intensity_mm_hr} onChange={e => update("historical_rainfall_intensity_mm_hr", e.target.value)} />
          </label>
          <label>Return period (years)
            <input type="number" step="any" min="1" value={form.return_period_years} onChange={e => update("return_period_years", e.target.value)} />
          </label>

          {error && (
            <div
              role="alert"
              style={{
                background: "var(--error-bg, #fef2f2)",
                color: "var(--error-text, #b91c1c)",
                border: "1px solid var(--error-border, #fecaca)",
                borderRadius: 10,
                padding: 12,
                margin: "12px 0",
                fontSize: 13,
                fontWeight: 600
              }}
            >
              {error}
            </div>
          )}

          <button
            type="button"
            className="primary-btn full-btn"
            onClick={analyze}
            disabled={Boolean(restored) || loading || collecting}
          >
            <Activity size={17} /> {loading ? "Analyzing..." : "Predict flood risk"}
          </button>
          </fieldset>
        </article>

        <article className="panel result-panel">
          <div className="panel-heading">
            <div><h2>Assessment result</h2><p>Model output</p></div>
            <span className="ai-icon"><Zap size={16} /></span>
          </div>

          {restoringExplanation && (
            <p>Recalculating SHAP for saved inputs...</p>
          )}

          {restoreError && (
            <div className="result-note">
              {restoreError}
            </div>
          )}

          {restored && (
            <div className="explain-foot">
              <Info size={15} />
              Original saved prediction. Explanation,
              when available, uses the current model.
            </div>
          )}

          {error && <div className="result-note"><Info size={15} /> {error}</div>}

          {!result && !error && (
            <div className="empty-result">
              <span className="empty-icon"><CloudRain size={30} /></span>
              <h3>Ready to explore?</h3>
              <p>Fill in the site inputs and run the prediction.</p>
            </div>
          )}

          {result && (
            <div className="demo-result">
              <span className="result-caption">PREDICTED RISK LEVEL</span>
              <div className="result-number">{Math.round(result.confidence * 100)}<small>% model confidence</small></div>
              <RiskBadge risk={result.risk_level} />
              <DrainageReliabilityWarning
                inputs={restored?.inputs || form}
              />
              <RiskProbabilityChart result={result} />
              <div className="result-meter"><div style={{ width: `${Math.round(result.confidence * 100)}%` }} /></div>
              <p>
                {Object.entries(result.probabilities).map(([name, p]) => (
                  <span key={name} style={{ display: "block" }}>{name}: {(p * 100).toFixed(1)}%</span>
                ))}
              </p>
            </div>
          )}
          {factors.length > 0 && (
            <div style={{ marginTop: 18 }}>
              <h3>Why this prediction?</h3>
              {summary && <p style={{ margin: "6px 0 14px", fontWeight: 500 }}>{summary}</p>}
              {factors.slice(0, 5).map(f => (
                <div className="factor" key={f.feature}>
                  <div className="factor-label">
                    <span>{f.label}{f.value != null ? ` (${f.value})` : " (Unknown)"}</span>
                    <small>{f.share}% · {f.effect}</small>
                  </div>
                  <div className="factor-track">
                    <div
                      className={`factor-fill ${f.effect === "supports" ? "bar-blue" : "bar-amber"}`}
                      style={{ width: `${Math.min(100, f.share)}%` }}
                    />
                  </div>
                </div>
              ))}
              <div className="explain-foot">
                <Info size={15} /> Share of total absolute grouped SHAP contributions.
                Supports means a positive contribution to the
                predicted class's raw score; opposes means a
                negative contribution. These are not causal
                effects or probability changes.
              </div>
              {baseValue !== null && score !== null && (
                <WaterfallChart baseValue={baseValue} score={score} factors={factors} />
              )}
            </div>
          )}
        </article>
      </div>
    </section>
  );
}

function formatTime(iso) {
  const t = iso.endsWith("Z") ? iso : iso + "Z";
  return new Date(t).toLocaleString();
}

function HistoryPage({ onRestore }) {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${API_URL}/history?limit=50`);
      if (!res.ok) throw new Error("Could not load history");
      setRows(await res.json());
    } catch (e) {
      setError(
        e.message === "Failed to fetch"
          ? "Cannot reach the backend. Is the server running on port 8000?"
          : e.message
      );
    } finally {
      setLoading(false);
    }
  }

  async function remove(id) {
    try {
      const response = await fetch(
        `${API_URL}/history/${id}`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error("Deletion failed.");
      }
      setRows(r => r.filter(x => x.id !== id));
    } catch {
      setError("Could not delete that record.");
    }
  }

  useEffect(() => { load(); }, []);

  return (
    <section className="page-section">
      <div className="welcome-row">
        <div>
          <div className="eyebrow">RECORDS & TRENDS</div>
          <h1>Prediction history</h1>
          <p className="subtitle">Every prediction made through the app is saved here.</p>
        </div>
        <button className="outline-btn" onClick={load}>Refresh</button>
      </div>
      <article className="panel table-panel">
        <div className="panel-heading">
          <div><h2>Recent assessments</h2><p>Saved by the backend database</p></div>
          <History size={18} className="heading-icon" />
        </div>
        {error && <div className="result-note"><Info size={15} /> {error}</div>}
        {loading && <p>Loading...</p>}
        {!loading && !error && rows.length === 0 && (
          <p>No predictions saved yet. Run one on the Predictions page.</p>
        )}
        {rows.length > 0 && (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Time</th><th>Location Name</th><th>Coordinates</th><th>Rainfall</th><th>Elevation</th>
                  <th>Risk</th><th>Confidence</th><th></th>
                </tr>
              </thead>
              <tbody>
                {rows.map(r => (
                  <tr key={r.id}>
                    <td>{formatTime(r.created_at)}</td>
                    <td>{r.inputs.location_name?.trim() || "Not recorded"}</td>
                    <td>{Number(r.inputs.latitude).toFixed(2)}, {Number(r.inputs.longitude).toFixed(2)}</td>
                    <td>{r.inputs.historical_rainfall_intensity_mm_hr} mm/hr</td>
                    <td>{r.inputs.elevation_m ?? "n/a"} m</td>
                    <td><RiskBadge risk={r.risk_level} /></td>
                    <td>{Math.round(r.confidence * 100)}%</td>
                    <td>
                      <div style={{
                        display: "flex",
                        gap: 8
                      }}>
                        <button
                          className="outline-btn"
                          onClick={() => onRestore(r)}
                        >
                          View
                        </button>
                        <button
                          className="outline-btn"
                          onClick={() => remove(r.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>
    </section>
  );
}

export default function App() {
  const [page, setPage] = useState("Dashboard");
  const [dark, setDark] = usePersistentState("darkTheme", false);
  const [collapsed, setCollapsed] = usePersistentState("sidebarCollapsed", false);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark]);
  const [selected, setSelected] = usePersistentState("selected", "");
  const [latest, setLatest] = usePersistentState("latest", null);
  const [restored, setRestored] = usePersistentState("restored", null);
  const [draftInputs, setDraftInputs] = usePersistentState("draftInputs", null);

  function editSavedAssessment() {
    if (!restored) return;

    setDraftInputs({ ...restored.inputs });
    setSelected(restored.location);
    setRestored(null);
    setWorkspaceKey(crypto.randomUUID());
    navigate("Predictions");
  }
  const [workspaceKey, setWorkspaceKey] = usePersistentState("workspaceKey", 0);

  function restoreAssessment(record) {
    const { location_name, ...modelInputs } = record.inputs;

    const assessment = {
      historyId: record.id,
      createdAt: record.created_at,
      location: location_name?.trim() ||
        `${record.inputs.latitude},${record.inputs.longitude}`,
      inputs: { ...modelInputs },
      result: {
        risk_level: record.risk_level,
        confidence: record.confidence,
        probabilities: record.probabilities
      },
      explanation: null
    };

    setDraftInputs(null);
    setRestored(assessment);
    setLatest(assessment);
    setSelected(assessment.location);
    setWorkspaceKey(crypto.randomUUID());
    navigate("Predictions");
  }

  function restoreExplanation(id, explanation) {
    setLatest(current =>
      current?.historyId === id
        ? { ...current, explanation }
        : current
    );
  }

  function changeDashboardLocation(value) {
    setSelected(value);
    setRestored(null);
    setDraftInputs(null);
    setWorkspaceKey(crypto.randomUUID());
  }

  function startNewAssessment() {
    setDraftInputs(null);
    setRestored(null);
    setWorkspaceKey(crypto.randomUUID());
  }


  const [notifications, setNotifications] = usePersistentState("notifications", []);
  const [notificationsOpen, setNotificationsOpen] = useState(false);

  const notificationRef = useRef(null);

  useEffect(() => {
    if (!notificationsOpen) return;

    function handleOutside(event) {
      if (
        notificationRef.current &&
        !notificationRef.current.contains(event.target)
      ) {
        setNotificationsOpen(false);
      }
    }

    function handleEscape(event) {
      if (event.key === "Escape") {
        setNotificationsOpen(false);
      }
    }

    document.addEventListener("pointerdown", handleOutside);
    document.addEventListener("keydown", handleEscape);

    return () => {
      document.removeEventListener("pointerdown", handleOutside);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [notificationsOpen]);


  const unreadCount = notifications.filter(
    item => !item.read
  ).length;

  function addNotification(title, message, type = "info") {
    setNotifications(previous => [
      {
        id: crypto.randomUUID(),
        title,
        message,
        type,
        time: new Date().toLocaleString(),
        read: false
      },
      ...previous
    ].slice(0, 50));
  }


  function saveAssessment(assessment) {
    setLatest(assessment);
    setSelected(assessment.location);

    // Notify once for the prediction, not again for SHAP.
    if (assessment.explanation !== null) return;

    const result = assessment.result;
    const missing = Object.entries(assessment.inputs)
      .filter(([key, value]) => value == null || value === "")
      .map(([key]) => key.replaceAll("_", " "));

    addNotification(
      "Assessment completed",
      `${assessment.location}: ${result.risk_level} risk with ${(result.confidence * 100).toFixed(1)}% model confidence.`,
      "success"
    );

    if (result.risk_level === "High") {
      addNotification(
        "High-risk model assessment",
        `${assessment.location} was classified as High risk by the experimental model. This is not an official flood warning.`,
        "warning"
      );
    }

    if (missing.length > 0) {
      addNotification(
        "Incomplete assessment inputs",
        `Missing features: ${missing.join(", ")}.`,
        "warning"
      );
    }
  }
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notice, setNotice] = useState(false);

  function navigate(next) {
    setPage(next);
    setMobileOpen(false);
  }

  const navItems = [
    { name: "Dashboard", icon: LayoutDashboard },
    { name: "Predictions", icon: Activity },
    { name: "History", icon: History },
  ];

  return (
    <div className={`app-shell ${collapsed ? "sidebar-collapsed" : ""}`}>
      <aside
        className={`sidebar ${mobileOpen ? "sidebar-open" : ""}`}
        onClick={event => {
          if (!window.matchMedia("(min-width: 851px)").matches) return;
          if (event.target.closest("button, nav, a")) return;
          setCollapsed(value => !value);
        }}
      >
        <div
          className="brand"
          role="button"
          tabIndex={0}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          aria-expanded={!collapsed}
          onKeyDown={event => {
            if (!window.matchMedia("(min-width: 851px)").matches) return;
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault();
              setCollapsed(value => !value);
            }
          }}
        ><span className="brand-mark"><Waves size={23} /></span><span>Clari<span className="brand-accent">Flood</span><small>RISK INTELLIGENCE</small></span></div>

        <div className="nav-caption">WORKSPACE</div>
        <nav>{navItems.map(({ name, icon: Icon }) => <button key={name} className={`nav-link ${page === name ? "active" : ""}`} title={name} aria-label={name} aria-current={page === name ? "page" : undefined} onClick={() => navigate(name)}><Icon size={18} /><span>{name}</span></button>)}</nav>

      </aside>

      {mobileOpen && <button className="mobile-overlay" aria-label="Close menu" onClick={() => setMobileOpen(false)} />}

      <main className="main-content">
        <header className="topbar">
          <button className="mobile-menu" aria-label="Open menu" onClick={() => setMobileOpen(!mobileOpen)}><Menu size={21} /></button>
          <div className="breadcrumbs"><span>Workspace</span><span className="crumb-sep">/</span><strong>{page}</strong></div>
          <div className="topbar-right">
            <button type="button" className="top-icon" title={dark ? "Switch to light mode" : "Switch to dark mode"} aria-label={dark ? "Switch to light mode" : "Switch to dark mode"} aria-pressed={dark} onClick={() => setDark(v => !v)}>
              {dark ? <Sun size={18} /> : <Moon size={18} />}
            </button>


            <div ref={notificationRef} style={{ position: "relative" }}>
              <button
                className="top-icon"
                title="Notifications"
                aria-label={`Notifications: ${unreadCount} unread`}
                aria-expanded={notificationsOpen}
                onClick={() => setNotificationsOpen(v => !v)}
              >
                <Bell size={18} />

                {unreadCount > 0 && (
                  <span style={{
                    position: "absolute",
                    top: -5,
                    right: -5,
                    background: "#d36b2e",
                    color: "white",
                    fontSize: 10,
                    fontWeight: 700,
                    borderRadius: 20,
                    minWidth: 18,
                    padding: 3
                  }}>
                    {unreadCount}
                  </span>
                )}
              </button>

              {notificationsOpen && (
                <div style={{
                  position: "absolute",
                  right: 0,
                  top: 48,
                  width: "min(360px, 85vw)",
                  background: "var(--panel)",
                  border: "1px solid var(--line)",
                  borderRadius: 14,
                  boxShadow: "0 12px 35px #102b4926",
                  zIndex: 1000,
                  overflow: "hidden"
                }}>
                  <div style={{
                    padding: 16,
                    borderBottom: "1px solid var(--line)"
                  }}>
                    <strong>Notifications</strong>
                    <p style={{
                      fontSize: 12,
                      color: "var(--theme-muted, #64748b)"
                    }}>
                      {unreadCount} unread notifications
                    </p>

                    <div style={{
                      display: "flex",
                      gap: 8,
                      flexWrap: "wrap"
                    }}>
                      <button
                        className="outline-btn"
                        onClick={() => setNotifications(
                          items => items.map(item => ({
                            ...item, read: true
                          }))
                        )}
                      >
                        Mark all as read
                      </button>

                      <button
                        className="outline-btn"
                        onClick={() => setNotifications([])}
                      >
                        Clear all
                      </button>
                    </div>
                  </div>

                  <div style={{
                    maxHeight: 380,
                    overflowY: "auto"
                  }}>
                    {notifications.length === 0 && (
                      <p style={{
                        padding: 24,
                        textAlign: "center",
                        color: "var(--theme-muted, #64748b)"
                      }}>
                        No notifications yet.
                      </p>
                    )}

                    {notifications.map(item => (
                      <button
                        key={item.id}
                        onClick={() => setNotifications(
                          items => items.map(n =>
                            n.id === item.id
                              ? { ...n, read: true }
                              : n
                          )
                        )}
                        style={{
                          display: "block",
                          width: "100%",
                          padding: 16,
                          textAlign: "left",
                          border: 0,
                          borderBottom: "1px solid var(--line)",
                          background: item.read
                            ? "var(--panel)" : "var(--theme-unread, #f0f7ff)",
                          cursor: "pointer"
                        }}
                      >
                        <strong style={{
                          color: item.type === "warning"
                            ? "var(--warning-text, #b7791f)" : "var(--success-text, #168764)",
                          fontSize: 13
                        }}>
                          {item.title}
                        </strong>

                        <p style={{
                          fontSize: 12,
                          color: "var(--theme-secondary, #475569)",
                          lineHeight: 1.6
                        }}>
                          {item.message}
                        </p>

                        <small style={{
                          color: "#94a3b8",
                          fontSize: 10
                        }}>
                          {item.time}
                        </small>
                      </button>
                    ))}
                  </div>

                  <div style={{
                    padding: 12,
                    fontSize: 11,
                    color: "var(--theme-muted, #64748b)",
                    background: "var(--theme-soft, #f8fafc)"
                  }}>
                    Application notifications only.
                    Not an official flood warning service.
                  </div>
                </div>
              )}
            </div>


          </div>
        </header>
        <div className="content-wrap">
          {page === "Dashboard" && <Dashboard selected={selected} setSelected={changeDashboardLocation} latest={latest}
            onRestore={restoreAssessment}
            onAnalyze={() => {
              if (restored) startNewAssessment();
              navigate("Predictions");
            }} />}
          <div hidden={page !== "Predictions"}>
            <PredictionPage
              key={workspaceKey}
              workspaceKey={workspaceKey}
              selected={selected}
              restored={restored}
              onPrediction={saveAssessment}
              onRestoreExplanation={restoreExplanation}
              onStartNew={startNewAssessment}
              onEditSaved={editSavedAssessment}
              draftInputs={draftInputs}
            />
          </div>
          {page === "History" &&
            <HistoryPage onRestore={restoreAssessment} />}
        </div>
      </main>
    </div>
  );
}
