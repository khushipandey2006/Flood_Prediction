import { useEffect, useState } from "react";
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
} from "recharts";
import { Info } from "lucide-react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const CLASSES = ["High", "Moderate", "Low"];

export default function FeatureImportanceChart() {
  const [riskClass, setRiskClass] = useState("High");
  const [data, setData] = useState([]);
  const [sampleSize, setSampleSize] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    setSampleSize(null);

    fetch(`${API_URL}/feature-importance?risk_class=${riskClass}`)
      .then(res => {
        if (!res.ok) throw new Error("Could not load feature importance");
        return res.json();
      })
      .then(json => {
        if (!cancelled) {
          setSampleSize(json.sample_size);
          setData(json.features.map(f => ({
            label: f.label,
            importance: f.importance,
            share: f.share,
          })));
        }
      })
      .catch(e => {
        if (!cancelled) {
          setError(
            e.message === "Failed to fetch"
              ? "Cannot reach the backend. Is the server running on port 8000?"
              : e.message
          );
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });

    return () => { cancelled = true; };
  }, [riskClass]);

  return (
    <article className="panel">
      <div className="panel-heading">
        <div>
          <h2>Overall feature importance</h2>
          <p>Class-specific feature importance across the synthetic dataset</p>
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          {CLASSES.map(c => (
            <button
              key={c}
              className="outline-btn"
              onClick={() => setRiskClass(c)}
              style={c === riskClass ? { fontWeight: 700 } : undefined}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="result-note"><Info size={15} /> {error}</div>}
      {loading && !error && <p>Loading...</p>}

      {!loading && !error && sampleSize != null && (
        <p style={{
          fontSize: 12,
          color: "var(--theme-muted, #64748b)",
          marginBottom: 12
        }}>
          Selected class: {riskClass} · Sample size:{" "}
          {sampleSize.toLocaleString()} dataset records
        </p>
      )}

      {!loading && !error && data.length > 0 && (
        <div style={{ width: "100%", height: 340 }}>
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} layout="vertical" margin={{ top: 5, right: 16, left: 20, bottom: 20 }}>
              <CartesianGrid stroke="var(--theme-grid, #eaf0f6)" strokeDasharray="4 5" horizontal={false} />
              <XAxis
                type="number"
                axisLine={false}
                tickLine={false}
                height={40}
                tick={{ fill: "var(--theme-muted, #8190a5)", fontSize: 11 }}
                label={{
                  value: "Mean absolute grouped SHAP value",
                  position: "insideBottom",
                  offset: 0,
                  fontSize: 11
                }}
              />
              <YAxis
                type="category"
                dataKey="label"
                width={140}
                axisLine={false}
                tickLine={false}
                tick={{ fill: "var(--theme-muted, #8190a5)", fontSize: 12 }}
              />
              <Tooltip
                formatter={(value, name, item) => [`${value} (${item.payload.share}% of total)`, "Mean |SHAP|"]}
                contentStyle={{ border: "1px solid var(--line)", borderRadius: 12, fontSize: 12 }}
              />
              <Bar dataKey="importance" fill="#1685e5" radius={[0, 6, 6, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      <div className="explain-foot">
        <Info size={15} /> Mean absolute grouped SHAP contributions across a
        sample of the synthetic dataset, for the selected
        class's raw model score. The sample includes records
        regardless of their predicted class. This describes
        model behaviour, not real-world flood causation.
      </div>
    </article>
  );
}