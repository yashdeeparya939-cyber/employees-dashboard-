"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Shell, useChat } from "@/components/Shell";
import { Avatar, Badge, Card, Progress, Stat } from "@/components/ui";
import { api, AvailabilityRow, Leave, Member, Task } from "@/lib/api";

const statusTone: Record<string, "neutral" | "ok" | "warn" | "danger" | "info"> = {
  assigned: "info", in_progress: "warn", blocked: "danger", completed: "ok",
};
const priorityTone: Record<string, "neutral" | "ok" | "warn" | "danger" | "info"> = {
  low: "neutral", medium: "info", high: "warn", urgent: "danger",
};

export default function DashboardPage() {
  const { openChat } = useChat();
  const [meRole, setMeRole] = useState<string>("employee");
  const [meName, setMeName] = useState<string>("");
  const [tasks, setTasks] = useState<Task[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [leave, setLeave] = useState<Leave[]>([]);
  const [availability, setAvailability] = useState<AvailabilityRow[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    (async () => {
      try {
        const me = await api.me();
        setMeRole(me.role || "employee");
        setMeName(me.user.name);
        const [t, l] = await Promise.all([api.tasks(), api.leave()]);
        setTasks(t);
        setLeave(l);
        const manager = ["owner", "admin", "department_manager", "team_leader"].includes(me.role || "");
        if (manager) {
          const [m, a] = await Promise.all([api.members().catch(() => []), api.availability().catch(() => [])]);
          setMembers(m);
          setAvailability(a);
        }
      } catch (e) {
        setError(e instanceof Error ? e.message : "Failed to load dashboard");
      }
    })();
  }, []);

  const isManager = ["owner", "admin", "department_manager", "team_leader"].includes(meRole);
  const openTasks = tasks.filter((t) => t.status !== "completed");
  const pendingLeave = leave.filter((l) => l.status === "pending");
  const avgWorkload = availability.length ? Math.round(availability.reduce((s, r) => s + r.workload_percent, 0) / availability.length) : 0;
  const memberName = (id?: number | null) => members.find((m) => m.id === id)?.name || (id ? `User ${id}` : "Unassigned");

  return (
    <Shell
      title={isManager ? "Manager dashboard" : "My dashboard"}
      subtitle={isManager ? "Overview of tasks, workload, and team availability." : "Your tasks, schedule, and leave in one place."}
    >
      {error && <div className="notice" style={{ background: "var(--danger-soft)", color: "#a33f38", border: "1px solid #f2d6d3" }}>{error}</div>}
      {isManager ? (
        <>
          <div className="stats-grid">
            <Stat label="Open tasks" value={openTasks.length} note={`${tasks.length} total`} />
            <Stat label="Team members" value={members.length || "—"} note="In your organization" />
            <Stat label="Average workload" value={`${avgWorkload}%`} note="Based on assigned work" />
            <Stat label="Pending leave" value={pendingLeave.length} note="Needs review" />
          </div>

          <div className="grid-2">
            <Card title="Task overview" action={<Link className="link-action" href="/tasks">View all tasks</Link>}>
              <div className="table-wrap">
                <table className="table">
                  <thead><tr><th>Task</th><th>Assignee</th><th>Priority</th><th>Status</th><th>Due</th></tr></thead>
                  <tbody>
                    {tasks.slice(0, 5).map((task) => (
                      <tr key={task.id}>
                        <td><div className="td-primary">{task.title}</div><div className="td-secondary">{task.effort_hours ?? 0}h estimated</div></td>
                        <td>{memberName(task.assignee_user_id)}</td>
                        <td><Badge tone={priorityTone[task.priority]}>{task.priority}</Badge></td>
                        <td><Badge tone={statusTone[task.status]}>{task.status.replace("_", " ")}</Badge></td>
                        <td className="td-secondary">{task.deadline || "—"}</td>
                      </tr>
                    ))}
                    {tasks.length === 0 && <tr><td colSpan={5} className="td-secondary">No tasks yet.</td></tr>}
                  </tbody>
                </table>
              </div>
            </Card>

            <Card title="Team workload" action={<Link className="link-action" href="/people">Manage people</Link>}>
              <ul className="list">
                {availability.map((row) => (
                  <li key={row.user_id} className="list-row">
                    <Avatar name={row.name} />
                    <div className="list-main">
                      <div className="list-top">
                        <span className="td-primary">{row.name}</span>
                        <span className="td-secondary">{row.workload_percent}%</span>
                      </div>
                      <Progress value={row.workload_percent} />
                      <div className="td-secondary">{row.title || row.role}</div>
                    </div>
                    <Badge tone={row.schedule_status === "available" ? "ok" : row.schedule_status === "busy" ? "warn" : row.schedule_status === "on_leave" ? "info" : "neutral"}>
                      {row.schedule_status.replace("_", " ")}
                    </Badge>
                  </li>
                ))}
                {availability.length === 0 && <li className="td-secondary">No team data yet.</li>}
              </ul>
            </Card>
          </div>

          <div className="grid-2">
            <Card title="Pending leave requests" action={<Link className="link-action" href="/availability">Review</Link>}>
              {pendingLeave.length === 0 ? <p className="empty">No pending leave requests.</p> : (
                <ul className="simple-list">
                  {pendingLeave.map((req) => (
                    <li key={req.id} className="simple-row">
                      <div><div className="td-primary">{req.user_name || `User ${req.user_id}`}</div><div className="td-secondary">{req.start_date} to {req.end_date}</div></div>
                      <Badge tone="warn">pending</Badge>
                    </li>
                  ))}
                </ul>
              )}
            </Card>

            <Card title="AI assignment" action={<Link className="link-action" href="/tasks">Open tasks</Link>}>
              <p className="muted">Recommendation mode is configured. Use the Tasks page to create work and request an AI recommendation.</p>
              <div className="callout">
                <div className="td-primary">AI recommendations</div>
                <div className="td-secondary">Recommendations consider skills, workload, deadlines, working hours, and approved leave. Final assignment requires confirmation.</div>
              </div>
              <div className="form-actions" style={{ marginTop: 12 }}>
                <button className="btn btn-secondary" type="button" onClick={openChat}>Open AI assistant</button>
              </div>
            </Card>
          </div>
        </>
      ) : (
        <>
          <div className="stats-grid">
            <Stat label="My open tasks" value={openTasks.length} note={`${tasks.length} assigned to you`} />
            <Stat label="Completed" value={tasks.filter((t)=>t.status==="completed").length} note="All time" />
            <Stat label="Pending leave" value={pendingLeave.length} note="Awaiting review" />
            <Stat label="My requests" value={leave.length} note="Total leave requests" />
          </div>
          <div className="grid-2">
            <Card title="My tasks" action={<Link className="link-action" href="/tasks">View all</Link>}>
              <ul className="simple-list">
                {tasks.map((task) => (
                  <li key={task.id} className="simple-row">
                    <div><div className="td-primary">{task.title}</div><div className="td-secondary">Due {task.deadline || "—"} · {task.effort_hours ?? 0}h</div></div>
                    <div style={{ display: "flex", gap: 8 }}>
                      <Badge tone={priorityTone[task.priority]}>{task.priority}</Badge>
                      <Badge tone={statusTone[task.status]}>{task.status.replace("_", " ")}</Badge>
                    </div>
                  </li>
                ))}
                {tasks.length === 0 && <li className="td-secondary">No tasks assigned yet.</li>}
              </ul>
            </Card>
            <Card title="My schedule & availability">
              <div className="detail-row"><span className="detail-label">Name</span><span className="detail-value">{meName}</span></div>
              <div className="detail-row"><span className="detail-label">Role</span><span className="detail-value">{meRole}</span></div>
              <div className="detail-row"><span className="detail-label">Leave requests</span><span className="detail-value">{leave.length}</span></div>
              <div className="form-actions">
                <Link className="btn btn-secondary" href="/availability">Request leave</Link>
              </div>
            </Card>
          </div>
        </>
      )}
    </Shell>
  );
}


