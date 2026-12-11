"use client";

import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { Avatar, Badge, Card, Progress } from "@/components/ui";
import { api, AvailabilityRow, Leave } from "@/lib/api";

export default function AvailabilityPage() {
  const [rows, setRows] = useState<AvailabilityRow[]>([]);
  const [leave, setLeave] = useState<Leave[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [reason, setReason] = useState("");
  const [canReview, setCanReview] = useState(false);
  const [title, setTitle] = useState("");
  const [timezone, setTimezone] = useState("UTC");
  const [workStart, setWorkStart] = useState("");
  const [workEnd, setWorkEnd] = useState("");
  const [presence, setPresence] = useState<"online"|"offline">("offline");
  const [skills, setSkills] = useState("");

  async function load() {
    setError("");
    try {
      const me = await api.me();
      const reviewer = ["owner","admin","department_manager","team_leader"].includes(me.role || "");
      setCanReview(reviewer);
      const [l] = await Promise.all([api.leave()]);
      setLeave(l);
      const profile = await api.myProfile();
      if (profile.profile) {
        setTitle(profile.profile.title || "");
        setTimezone(profile.profile.timezone || "UTC");
        setWorkStart(profile.profile.work_hours_start || "");
        setWorkEnd(profile.profile.work_hours_end || "");
        setPresence(profile.profile.presence_status || "offline");
      }
      setSkills(profile.skills.join(", "));
      if (reviewer) setRows(await api.availability());
      else setRows([]);
    } catch (e) { setError(e instanceof Error ? e.message : "Failed to load availability"); }
  }
  useEffect(() => { load(); }, []);

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setError(""); setNotice("");
    try { await api.createLeave({ start_date: start, end_date: end, reason: reason || undefined }); setStart(""); setEnd(""); setReason(""); setNotice("Leave request submitted."); await load(); }
    catch (e) { setError(e instanceof Error ? e.message : "Failed to submit leave"); }
  }

  async function decide(id: number, status: "approved"|"rejected") {
    setError("");
    try { await api.decideLeave(id, { status }); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Failed to update leave"); }
  }

  async function saveProfile(e: React.FormEvent) {
    e.preventDefault();
    setError(""); setNotice("");
    try {
      await api.updateMyProfile({
        title: title || undefined,
        timezone,
        work_hours_start: workStart || undefined,
        work_hours_end: workEnd || undefined,
        skills: skills.split(",").map((s) => s.trim()).filter(Boolean),
        presence_status: presence,
      });
      setNotice("Work profile updated.");
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to update profile");
    }
  }

  return (
    <Shell title="Availability & leave" subtitle="Understand capacity, schedules, and leave across the team.">
      {error && <div className="notice" style={{ background: "var(--danger-soft)", color: "#a33f38", border: "1px solid #f2d6d3" }}>{error}</div>}
      {notice && <div className="notice notice-info">{notice}</div>}
      <div className="grid-2">
        <Card title="Team availability">
          <p className="muted">Availability is based on working hours, assigned workload, and approved leave. Online/offline presence is shown separately.</p>
          {!canReview ? <p className="muted">Availability summary is visible to managers. You can still submit your own leave request.</p> : (
            <div className="table-wrap">
              <table className="table">
                <thead><tr><th>Employee</th><th>Workload</th><th>Presence</th><th>Schedule status</th></tr></thead>
                <tbody>
                  {rows.map((r) => (
                    <tr key={r.user_id}>
                      <td>
                        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                          <Avatar name={r.name} />
                          <div>
                            <div className="td-primary">{r.name}</div>
                            <div className="td-secondary">{(r.work_hours_start && r.work_hours_end) ? `${r.work_hours_start}-${r.work_hours_end}` : "Hours not set"} {r.timezone}</div>
                          </div>
                        </div>
                      </td>
                      <td style={{ minWidth: 140 }}>
                        <div className="td-secondary" style={{ marginBottom: 6 }}>{r.workload_percent}% ({r.open_tasks} open tasks)</div>
                        <Progress value={r.workload_percent} />
                      </td>
                      <td><Badge tone={r.presence_status === "offline" ? "neutral" : "ok"}>{r.presence_status === "offline" ? "Offline" : "Online"}</Badge></td>
                      <td><Badge tone={r.schedule_status === "available" ? "ok" : r.schedule_status === "busy" ? "warn" : r.schedule_status === "on_leave" ? "info" : "neutral"}>{r.schedule_status.replace("_"," ")}</Badge></td>
                    </tr>
                  ))}
                  {rows.length === 0 && <tr><td colSpan={4} className="td-secondary">No members found.</td></tr>}
                </tbody>
              </table>
            </div>
          )}
        </Card>

        <Card title="Leave requests">
          <div className="notice notice-info">Pending leave is visible to reviewers but does not count as approved leave.</div>
          <ul className="simple-list">
            {leave.map((req) => (
              <li key={req.id} className="simple-row">
                <div>
                  <div className="td-primary">{req.user_name || `User ${req.user_id}`}</div>
                  <div className="td-secondary">{req.start_date} to {req.end_date}</div>
                </div>
                <div style={{ display: "flex", gap: 8, alignItems: "center", flexWrap: "wrap" }}>
                  <Badge tone={req.status === "approved" ? "ok" : req.status === "pending" ? "warn" : "danger"}>{req.status}</Badge>
                  {canReview && req.status === "pending" && (
                    <>
                      <button className="btn btn-secondary btn-sm" type="button" onClick={()=>decide(req.id,"approved")}>Approve</button>
                      <button className="btn btn-secondary btn-sm" type="button" onClick={()=>decide(req.id,"rejected")}>Reject</button>
                    </>
                  )}
                </div>
              </li>
            ))}
            {leave.length === 0 && <li className="td-secondary">No leave requests.</li>}
          </ul>
          <form onSubmit={submit} style={{ marginTop: 20 }}>
            <div className="td-primary" style={{ marginBottom: 8 }}>Submit leave request</div>
            <div className="form-row">
              <div className="field">
                <label htmlFor="leave-start">Start date</label>
                <input id="leave-start" className="input" type="date" value={start} onChange={(e)=>setStart(e.target.value)} required />
              </div>
              <div className="field">
                <label htmlFor="leave-end">End date</label>
                <input id="leave-end" className="input" type="date" value={end} onChange={(e)=>setEnd(e.target.value)} required />
              </div>
            </div>
            <div className="field">
              <label htmlFor="leave-reason">Reason (optional)</label>
              <input id="leave-reason" className="input" placeholder="Visible only to authorized reviewers" value={reason} onChange={(e)=>setReason(e.target.value)} />
            </div>
            <button className="btn btn-primary" type="submit">Submit request</button>
          </form>
        </Card>
      </div>
      <Card title="My work profile">
        <form onSubmit={saveProfile}>
          <div className="form-row">
            <div className="field">
              <label htmlFor="profile-title">Job title</label>
              <input id="profile-title" className="input" value={title} onChange={(e)=>setTitle(e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="profile-timezone">Timezone</label>
              <select id="profile-timezone" className="input" value={timezone} onChange={(e)=>setTimezone(e.target.value)}>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York</option>
                <option value="Europe/London">Europe/London</option>
                <option value="Asia/Kolkata">Asia/Kolkata</option>
              </select>
            </div>
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="profile-start">Work starts</label>
              <input id="profile-start" className="input" type="time" value={workStart} onChange={(e)=>setWorkStart(e.target.value)} />
            </div>
            <div className="field">
              <label htmlFor="profile-end">Work ends</label>
              <input id="profile-end" className="input" type="time" value={workEnd} onChange={(e)=>setWorkEnd(e.target.value)} />
            </div>
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="profile-presence">Presence</label>
              <select id="profile-presence" className="input" value={presence} onChange={(e)=>setPresence(e.target.value as "online"|"offline")}>
                <option value="online">Online</option>
                <option value="offline">Offline</option>
              </select>
              <div className="field-hint">Presence does not determine future schedule availability.</div>
            </div>
            <div className="field">
              <label htmlFor="profile-skills">Skills</label>
              <input id="profile-skills" className="input" value={skills} onChange={(e)=>setSkills(e.target.value)} placeholder="python, fastapi" />
            </div>
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit">Save profile</button>
          </div>
        </form>
      </Card>
    </Shell>
  );
}
