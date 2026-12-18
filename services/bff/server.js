import express from "express";

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;
const ANALYTICS_URL = process.env.ANALYTICS_URL || "http://127.0.0.1:8000";

function authContext(req, res, next) {
  const role = req.header("x-user-role") || "company_worker";
  const companyId = Number(req.header("x-company-id") || "2");
  if (!["greencubes_admin", "company_admin", "company_worker"].includes(role)) {
    return res.status(400).json({ error: "Invalid role header" });
  }
  req.user = { role, companyId };
  next();
}

app.get("/health", (_req, res) => {
  res.json({ status: "ok", service: "fleet-bff" });
});

app.get("/api/telemetry/latest", authContext, async (req, res) => {
  const limit = Number(req.query.limit || 10);
  try {
    const resp = await fetch(`${ANALYTICS_URL}/telemetry/latest?limit=${limit}`);
    const data = await resp.json();
    res.json({ actor: req.user, telemetry: data });
  } catch (err) {
    res.status(502).json({ error: "Analytics service unreachable", detail: String(err) });
  }
});

app.post("/api/company/workers", authContext, (req, res) => {
  if (!["company_admin", "greencubes_admin"].includes(req.user.role)) {
    return res.status(403).json({ error: "Forbidden: read-only worker cannot add users" });
  }
  res.status(201).json({ created: req.body, by: req.user });
});

app.post("/api/platform/companies", authContext, (req, res) => {
  if (req.user.role !== "greencubes_admin") {
    return res.status(403).json({ error: "Forbidden: greencubes_admin required" });
  }
  res.status(201).json({ company: req.body, by: req.user });
});

app.listen(PORT, "0.0.0.0", () => {
  console.log(`[BFF] Listening on :${PORT}`);
});
