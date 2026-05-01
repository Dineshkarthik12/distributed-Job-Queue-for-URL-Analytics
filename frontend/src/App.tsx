import { FormEvent, useMemo, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function api(path: string, method: string, body?: unknown, token?: string) {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: {
        "Content-Type": "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error(`Cannot reach backend at ${API_BASE}. Start FastAPI and retry.`);
  }
  if (!res.ok) {
    const text = await res.text();
    try {
      const parsed = JSON.parse(text) as { detail?: string };
      throw new Error(parsed.detail || text);
    } catch {
      throw new Error(text);
    }
  }
  return res.json();
}

export function App() {
  const [email, setEmail] = useState("demo@example.com");
  const [password, setPassword] = useState("password123");
  const [token, setToken] = useState("");
  const [url, setUrl] = useState("https://example.com");
  const [shortCode, setShortCode] = useState("");
  const [analyticsLinkId, setAnalyticsLinkId] = useState("");
  const [analytics, setAnalytics] = useState<{ total_clicks: number; daily: Array<{ day: string; clicks: number }> } | null>(null);
  const [jobType, setJobType] = useState("email");
  const [jobPayload, setJobPayload] = useState('{"to":"a@example.com"}');
  const [jobId, setJobId] = useState("");
  const [jobStatus, setJobStatus] = useState("");
  const [error, setError] = useState("");

  const authenticated = useMemo(() => token.length > 0, [token]);

  const doAuth = async (mode: "signup" | "login", e: FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const data = await api(`/${mode}`, "POST", { email, password });
      setToken(data.access_token);
    } catch (err) {
      setError(String(err));
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 p-6">
      <div className="max-w-4xl mx-auto space-y-6">
        <h1 className="text-2xl font-bold">Distributed Queue + Link Analytics</h1>
        {error && <p className="text-red-400 text-sm">{error}</p>}

        <section className="bg-slate-900 p-4 rounded-xl">
          <h2 className="font-semibold mb-3">Authentication</h2>
          <form className="grid gap-2 md:grid-cols-3" onSubmit={(e) => doAuth("login", e)}>
            <input className="bg-slate-800 p-2 rounded" value={email} onChange={(e) => setEmail(e.target.value)} />
            <input className="bg-slate-800 p-2 rounded" type="password" value={password} onChange={(e) => setPassword(e.target.value)} />
            <div className="flex gap-2">
              <button className="bg-blue-600 px-3 rounded" onClick={(e) => void doAuth("signup", e)}>Signup</button>
              <button className="bg-emerald-600 px-3 rounded" type="submit">Login</button>
            </div>
          </form>
        </section>

        <section className="bg-slate-900 p-4 rounded-xl">
          <h2 className="font-semibold mb-3">Create Short Link</h2>
          <div className="flex gap-2">
            <input className="bg-slate-800 p-2 rounded flex-1" value={url} onChange={(e) => setUrl(e.target.value)} />
            <button
              className="bg-purple-600 px-3 rounded disabled:opacity-50"
              disabled={!authenticated}
              onClick={async () => {
                setError("");
                try {
                  const data = await api("/links", "POST", { original_url: url }, token);
                  setShortCode(data.short_code);
                  setAnalyticsLinkId(String(data.id));
                } catch (err) {
                  setError(String(err));
                }
              }}
            >
              Create
            </button>
          </div>
          {shortCode && <p className="mt-2 text-sm">Short URL: {API_BASE}/{shortCode}</p>}
        </section>

        <section className="bg-slate-900 p-4 rounded-xl">
          <h2 className="font-semibold mb-3">Analytics</h2>
          <div className="flex gap-2">
            <input className="bg-slate-800 p-2 rounded" placeholder="link id" value={analyticsLinkId} onChange={(e) => setAnalyticsLinkId(e.target.value)} />
            <button
              className="bg-amber-600 px-3 rounded disabled:opacity-50"
              disabled={!authenticated || !analyticsLinkId}
              onClick={async () => {
                setError("");
                try {
                  const data = await api(`/analytics/links/${analyticsLinkId}`, "GET", undefined, token);
                  setAnalytics(data);
                } catch (err) {
                  setError(String(err));
                }
              }}
            >
              Load
            </button>
          </div>
          {analytics && (
            <div className="mt-3 text-sm">
              <p>Total Clicks: {analytics.total_clicks}</p>
              <ul className="mt-1 list-disc pl-5">
                {analytics.daily.map((d) => (
                  <li key={d.day}>{d.day}: {d.clicks}</li>
                ))}
              </ul>
            </div>
          )}
        </section>

        <section className="bg-slate-900 p-4 rounded-xl">
          <h2 className="font-semibold mb-3">Job Queue</h2>
          <div className="grid gap-2 md:grid-cols-4">
            <input className="bg-slate-800 p-2 rounded" value={jobType} onChange={(e) => setJobType(e.target.value)} />
            <input className="bg-slate-800 p-2 rounded md:col-span-2" value={jobPayload} onChange={(e) => setJobPayload(e.target.value)} />
            <button
              className="bg-cyan-600 px-3 rounded disabled:opacity-50"
              disabled={!authenticated}
              onClick={async () => {
                setError("");
                try {
                  const idempotencyKey = `${Date.now()}-${Math.random()}`;
                  const data = await api("/jobs", "POST", { type: jobType, payload: JSON.parse(jobPayload), idempotency_key: idempotencyKey }, token);
                  setJobId(String(data.id));
                  setJobStatus(data.status);
                } catch (err) {
                  setError(String(err));
                }
              }}
            >
              Submit
            </button>
          </div>
          <div className="mt-2 flex gap-2">
            <input className="bg-slate-800 p-2 rounded" placeholder="job id" value={jobId} onChange={(e) => setJobId(e.target.value)} />
            <button
              className="bg-indigo-600 px-3 rounded disabled:opacity-50"
              disabled={!authenticated || !jobId}
              onClick={async () => {
                setError("");
                try {
                  const data = await api(`/jobs/${jobId}`, "GET", undefined, token);
                  setJobStatus(data.status);
                } catch (err) {
                  setError(String(err));
                }
              }}
            >
              Refresh
            </button>
          </div>
          {jobStatus && <p className="mt-2 text-sm">Job Status: {jobStatus}</p>}
        </section>
      </div>
    </div>
  );
}
