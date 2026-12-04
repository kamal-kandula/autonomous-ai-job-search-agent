import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import "./style.css";

type Job = {
  job_id: string; company?: string; title?: string; location?: string; url?: string;
  score: number; matched_skills: string[]; missing_skills: string[];
};

function App() {
  const [provider, setProvider] = useState("greenhouse");
  const [board, setBoard] = useState("");
  const [company, setCompany] = useState("");
  const [skills, setSkills] = useState("Python, SQL, Spark, FastAPI");
  const [experience, setExperience] = useState("4");
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const api = import.meta.env.VITE_API_URL || "http://localhost:8000";

  async function discover(event: React.FormEvent) {
    event.preventDefault(); setLoading(true); setError(""); setJobs([]);
    try {
      const response = await fetch(`${api}/discover`, {
        method: "POST", headers: {"Content-Type":"application/json"},
        body: JSON.stringify({
          provider, board, company_name: company || null,
          candidate_skills: skills.split(",").map(x => x.trim()).filter(Boolean),
          candidate_experience_years: Number(experience),
          candidate_location: "Remote - US", candidate_employment_type: "Full-time"
        })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || "Job discovery failed");
      setJobs(payload.ranked_jobs || []);
    } catch (e) { setError(e instanceof Error ? e.message : "Unexpected error"); }
    finally { setLoading(false); }
  }

  return <main>
    <header><p className="eyebrow">HUMAN-SUPERVISED AI WORKFLOW</p><h1>Job Search Agent</h1><p>Discover public ATS roles, compare requirements, and review transparent match signals.</p></header>
    <form onSubmit={discover}>
      <label>ATS provider<select value={provider} onChange={e => setProvider(e.target.value)}><option value="greenhouse">Greenhouse</option><option value="lever">Lever</option></select></label>
      <label>Public board token / site slug<input required value={board} onChange={e => setBoard(e.target.value)} placeholder="company-board-token" /></label>
      <label>Company display name<input value={company} onChange={e => setCompany(e.target.value)} placeholder="Optional company name" /></label>
      <label>Candidate skills<input value={skills} onChange={e => setSkills(e.target.value)} /></label>
      <label>Years of experience<input type="number" min="0" step="0.5" value={experience} onChange={e => setExperience(e.target.value)} /></label>
      <button disabled={loading}>{loading ? "Discovering…" : "Discover and rank jobs"}</button>
    </form>
    {error && <p className="error">{error}</p>}
    <section><h2>Ranked opportunities</h2>{jobs.length === 0 && <p className="muted">Enter a public Greenhouse board token or Lever site slug to begin.</p>}
      {jobs.map(job => <article key={job.job_id}>
        <div className="topline"><h3>{job.title}</h3><strong>{Math.round(job.score * 100)}% match</strong></div>
        <p>{job.company} · {job.location || "Location not listed"}</p>
        <p className="muted">Matched: {job.matched_skills.join(", ") || "None"} · Missing: {job.missing_skills.join(", ") || "None"}</p>
        {job.url && <a href={job.url} target="_blank" rel="noreferrer">View original posting ↗</a>}
        <small>Heuristic relevance signal only; not a hiring recommendation.</small>
      </article>)}
    </section>
  </main>;
}

createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);
