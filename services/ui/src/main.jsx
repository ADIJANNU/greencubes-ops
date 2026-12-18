import React, { useState } from "react";
import { createRoot } from "react-dom/client";

const ROLES = [
  { key: "greencubes_admin", label: "GreenCubes Admin", scope: "All Companies & Platform" },
  { key: "company_admin", label: "Company Admin (Northstar)", scope: "Own Fleet & Workers" },
  { key: "company_worker", label: "Company Worker (Northstar)", scope: "Read-Only Telemetry & Sheets" },
];

function App() {
  const [role, setRole] = useState("company_worker");
  const current = ROLES.find((r) => r.key === role);

  return (
    <div style={{ fontFamily: "system-ui, sans-serif", maxWidth: 860, margin: "2rem auto", padding: "0 1rem" }}>
      <h1>GreenCubes Battery Telemetry</h1>
      <div style={{ marginBottom: "1rem" }}>
        <label style={{ marginRight: 8, fontWeight: 600 }}>Active Role:</label>
        <select value={role} onChange={(e) => setRole(e.target.value)} style={{ padding: "6px 10px" }}>
          {ROLES.map((r) => (
            <option key={r.key} value={r.key}>{r.label}</option>
          ))}
        </select>
        <span style={{ marginLeft: 12, color: "#555" }}>Scope: {current.scope}</span>
      </div>

      <div style={{ border: "1px solid #ddd", borderRadius: 8, padding: 16, marginBottom: 16 }}>
        <h3>Telemetry & Sheets (All Roles)</h3>
        <p>Viewing live/historical battery SoC, temperature, and voltage sheets.</p>
      </div>

      {(role === "company_admin" || role === "greencubes_admin") && (
        <div style={{ border: "1px solid #bbb", borderRadius: 8, padding: 16, marginBottom: 16 }}>
          <h3>Company Fleet & Worker Management</h3>
          <p>Add/remove company workers and manage assigned warehouse vehicles.</p>
        </div>
      )}

      {role === "greencubes_admin" && (
        <div style={{ border: "1px solid #999", borderRadius: 8, padding: 16 }}>
          <h3>Platform Admin Controls</h3>
          <p>Add/remove customer companies and manage global platform settings.</p>
        </div>
      )}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<App />);
