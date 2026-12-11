"use client";

import { useEffect, useMemo, useState } from "react";
import { Shell } from "@/components/Shell";
import { Badge, Card } from "@/components/ui";
import { api, Member, Task } from "@/lib/api";

type Rec = { recommended_user_id: number | null; explanation: string; needs_human_review: boolean; applied: boolean; candidates: any[] };

const columns: { key: Task["status"]; label: string }[] = [
  { key: "assigned", label: "Assigned" },
  { key: "in_progress", label: "In progress" },
  { key: "blocked", label: "Blocked" },
  { key: "completed", label: "Completed" },
];

const priorityTone: Record<string, "neutral" | "ok" | "warn" | "danger" | "info"> = {
  low: "neutral", medium: "info", high: "warn", urgent: "danger",
};

function parseSkills(v?: string | null) { if (!v) return []; try { return JSON.parse(v) as string[]; } catch { return []; } }

export default function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [meRole, setMeRole] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [filter, setFilter] = useState("");
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState("medium");
  const [deadline, setDeadline] = useState("");
  const [effort, setEffort] = useState(4);
  const [assignee, setAssignee] = useState("");
  const [skills, setSkills] = useState("");
  const [saving, setSaving] = useState(false);
  const [recTaskId, setRecTaskId] = useState<number | "">("");
  const [rec, setRec] = useState<Rec | null>(null);
  const [recLoading, setRecLoading] = useState(false);

  async function load() {
    try {
      const [t, me, m] = await Promise.all([api.tasks(), api.me(), api.members().catch(() => [])]);
      setTasks(t); setMeRole(me.role); setMembers(m);
    } catch (e) { setError(e instanceof Error ? e.message : "Failed to load tasks"); }
  }
  useEffect(() => { load(); }, []);

  const memberName = (id?: number | null) => members.find((m) => m.id === id)?.name || (id ? `User ${id}` : "Unassigned");
  const visible = useMemo(() => tasks.filter((t) => !filter || String(t.assignee_user_id || "") === filter), [tasks, filter]);
  const canManage = meRole !== null && ["owner", "admin", "department_manager", "team_leader"].includes(meRole);

  async function create(e: React.FormEvent) {
    e.preventDefault(); setError(""); setNotice(""); setSaving(true);
    try {
      await api.createTask({ title, description, required_skills: skills.split(",").map(s=>s.trim()).filter(Boolean), effort_hours: effort, priority, deadline: deadline || undefined, assignee_user_id: assignee ? Number(assignee) : null });
      setTitle(""); setDescription(""); setSkills(""); setAssignee(""); setDeadline(""); setNotice("Task created.");
      await load();
    } catch (e) { setError(e instanceof Error ? e.message : "Failed to create task"); } finally { setSaving(false); }
  }

  async function move(task: Task, status: Task["status"]) {
    setError("");
    try { await api.updateTaskStatus(task.id, { status }); await load(); } catch (e) { setError(e instanceof Error ? e.message : "Failed to update task"); }
  }

  async function recommend() {
    if (!recTaskId) return;
    setError(""); setNotice(""); setRecLoading(true); setRec(null);
    try {
      const r = await api.aiRecommend({ task_id: Number(recTaskId), mode: "recommendation" });
      setRec(r);
      if (r.recommended_user_id) setAssignee(String(r.recommended_user_id));
      setNotice(r.needs_human_review ? "Recommendation needs human review." : "Recommendation ready. Review before assigning.");
    } catch (e) { setError(e instanceof Error ? e.message : "AI recommendation failed"); }
    finally { setRecLoading(false); }
  }

  async function confirmAssignment() {
    if (!recTaskId || !rec?.recommended_user_id) return;
    setError(""); setNotice("");
    try {
      await api.assignTask(Number(recTaskId), rec.recommended_user_id);
      setNotice("AI recommendation confirmed and assigned.");
      setRec(null);
      await load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to confirm assignment");
    }
  }

  return (
    <Shell title="Tasks" subtitle="Create, assign, and track work across teams.">
      {error && <div className="notice" style={{ background: "var(--danger-soft)", color: "#a33f38", border: "1px solid #f2d6d3" }}>{error}</div>}
      {notice && <div className="notice notice-info">{notice}</div>}
      <Card title="Task board">
        <div className="toolbar">
          <div className="toolbar-left">
            <select className="input" aria-label="Filter by assignee" value={filter} onChange={(e)=>setFilter(e.target.value)}>
              <option value="">All assignees</option>
              {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
          </div>
        </div>
        <div className="board">
          {columns.map((col) => {
            const colTasks = visible.filter((t) => t.status === col.key);
            return (
              <div key={col.key} className="column" aria-label={col.label}>
                <div className="column-head">
                  <span className="column-title">{col.label}</span>
                  <span className="column-count">{colTasks.length}</span>
                </div>
                {colTasks.map((task) => (
                  <article key={task.id} className="task-card">
                    <h3 className="task-card-title">{task.title}</h3>
                    <div className="task-meta">
                      <Badge tone={priorityTone[task.priority]}>{task.priority}</Badge>
                      <span className="td-secondary">{task.effort_hours ?? 0}h</span>
                    </div>
                    <div className="td-secondary" style={{ marginBottom: 10 }}>Due {task.deadline || "—"}</div>
                    <div className="task-foot" style={{ marginBottom: 8 }}>
                      <span>{memberName(task.assignee_user_id)}</span>
                      <span>{parseSkills(task.required_skills_json)[0] || ""}</span>
                    </div>
                    <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
                      {task.status !== "in_progress" && task.status !== "completed" && <button className="btn btn-secondary btn-sm" type="button" onClick={()=>move(task,"in_progress")}>Start</button>}
                      {task.status !== "blocked" && task.status !== "completed" && <button className="btn btn-secondary btn-sm" type="button" onClick={()=>move(task,"blocked")}>Block</button>}
                      {task.status !== "completed" && <button className="btn btn-primary btn-sm" type="button" onClick={()=>move(task,"completed")}>Complete</button>}
                    </div>
                  </article>
                ))}
                {colTasks.length === 0 && <p className="empty">No tasks</p>}
              </div>
            );
          })}
        </div>
      </Card>

      {canManage && <div className="grid-2">
        <Card title="Create task">
          <form onSubmit={create}>
            <div className="field">
              <label htmlFor="task-title">Title</label>
              <input id="task-title" className="input" value={title} onChange={(e)=>setTitle(e.target.value)} required minLength={2} />
            </div>
            <div className="field">
              <label htmlFor="task-desc">Description</label>
              <textarea id="task-desc" className="input" value={description} onChange={(e)=>setDescription(e.target.value)} />
            </div>
            <div className="form-row">
              <div className="field">
                <label htmlFor="task-priority">Priority</label>
                <select id="task-priority" className="input" value={priority} onChange={(e)=>setPriority(e.target.value)}>
                  <option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="urgent">Urgent</option>
                </select>
              </div>
              <div className="field">
                <label htmlFor="task-deadline">Deadline</label>
                <input id="task-deadline" className="input" type="date" value={deadline} onChange={(e)=>setDeadline(e.target.value)} />
              </div>
            </div>
            <div className="form-row">
              <div className="field">
                <label htmlFor="task-effort">Estimated effort (hours)</label>
                <input id="task-effort" className="input" type="number" min={0} value={effort} onChange={(e)=>setEffort(Number(e.target.value))} />
              </div>
              <div className="field">
                <label htmlFor="task-assignee">Assignee</label>
                <select id="task-assignee" className="input" value={assignee} onChange={(e)=>setAssignee(e.target.value)}>
                  <option value="">Unassigned</option>
                  {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
                </select>
              </div>
            </div>
            <div className="field">
              <label htmlFor="task-skills">Required skills</label>
              <input id="task-skills" className="input" placeholder="e.g. python, fastapi" value={skills} onChange={(e)=>setSkills(e.target.value)} />
            </div>
            <div className="form-actions">
              <button className="btn btn-primary" type="submit" disabled={saving}>{saving ? "Creating..." : "Create task"}</button>
            </div>
          </form>
        </Card>
        <Card title="AI recommendation">
          <p className="muted">Get a recommendation for an existing task. AI considers skills, workload, leave, and deadlines. Managers confirm before assignment.</p>
          <div className="field">
            <label htmlFor="rec-task">Task</label>
            <select id="rec-task" className="input" value={recTaskId} onChange={(e)=>setRecTaskId(e.target.value ? Number(e.target.value) : "")}> 
              <option value="">Select a task</option>
              {tasks.filter(t=>t.status!=="completed").map(t => <option key={t.id} value={t.id}>{t.title}</option>)}
            </select>
          </div>
          <div className="form-actions">
            <button className="btn btn-secondary" type="button" onClick={recommend} disabled={recLoading || !recTaskId}>{recLoading ? "Requesting..." : "Get AI recommendation"}</button>
          </div>
          {rec && (
            <div className="callout" style={{ marginTop: 12 }}>
              <div className="td-primary">Recommended assignee: {rec.recommended_user_id ? memberName(rec.recommended_user_id) : "None (human review needed)"}</div>
              <div className="td-secondary" style={{ marginTop: 6 }}>{rec.explanation}</div>
              <div className="td-secondary" style={{ marginTop: 6 }}>Needs human review: {rec.needs_human_review ? "Yes" : "No"}</div>
              {rec.recommended_user_id && !rec.needs_human_review && (
                <div className="form-actions" style={{ marginTop: 12 }}>
                  <button className="btn btn-primary" type="button" onClick={confirmAssignment}>Confirm assignment</button>
                </div>
              )}
            </div>
          )}
        </Card>
      </div>}
    </Shell>
  );
}
