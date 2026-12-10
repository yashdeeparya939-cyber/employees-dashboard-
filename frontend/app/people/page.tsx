"use client";

import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { Avatar, Badge, Card } from "@/components/ui";
import { api, Member } from "@/lib/api";

const roleLabel: Record<string, string> = {
  owner: "Owner",
  admin: "Admin",
  department_manager: "Department Manager",
  team_leader: "Team Leader",
  employee: "Employee",
};

export default function PeoplePage() {
  const [members, setMembers] = useState<Member[]>([]);
  const [meRole, setMeRole] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("employee");
  const [inviteName, setInviteName] = useState("");
  const [loading, setLoading] = useState(false);

  async function load() {
    try {
      const [m, me] = await Promise.all([api.members(), api.me()]);
      setMembers(m);
      setMeRole(me.role);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load members");
    }
  }

  useEffect(() => { load(); }, []);

  async function onInvite(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setNotice("");
    setLoading(true);
    try {
      const res = await api.invite({ email: inviteEmail, role: inviteRole });
      setNotice(`Invitation created for ${res.email}. Share this token/link: /invite?token=${res.token}`);
      setInviteEmail("");
      setInviteName("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to invite");
    } finally {
      setLoading(false);
    }
  }

  const canInvite = meRole === "owner" || meRole === "admin";

  return (
    <Shell title="People" subtitle="Manage employees, roles, and team membership.">
      {error && <div className="notice" style={{ background: "var(--danger-soft)", color: "#a33f38", border: "1px solid #f2d6d3" }}>{error}</div>}
      {notice && <div className="notice notice-info">{notice}</div>}
      <Card title="Organization members">
        <div className="table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Member</th>
                <th>Email</th>
                <th>Role</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {members.map((m) => (
                <tr key={m.id}>
                  <td>
                    <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                      <Avatar name={m.name} />
                      <div>
                        <div className="td-primary">{m.name}</div>
                      </div>
                    </div>
                  </td>
                  <td className="td-secondary">{m.email}</td>
                  <td>{roleLabel[m.role] || m.role}</td>
                  <td><Badge tone="ok">Active</Badge></td>
                </tr>
              ))}
              {members.length === 0 && (
                <tr><td colSpan={4} className="td-secondary">No members found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <div className="grid-2">
        <Card title="Invite employee">
          {!canInvite ? (
            <p className="muted">Only organization owners and admins can invite employees.</p>
          ) : (
            <form onSubmit={onInvite}>
              <div className="form-row">
                <div className="field">
                  <label htmlFor="invite-name">Full name (for your reference)</label>
                  <input id="invite-name" className="input" placeholder="Name" value={inviteName} onChange={(e) => setInviteName(e.target.value)} />
                </div>
                <div className="field">
                  <label htmlFor="invite-email">Work email</label>
                  <input id="invite-email" className="input" type="email" placeholder="name@company.com" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} required />
                </div>
              </div>
              <div className="field">
                <label htmlFor="invite-role">Role</label>
                <select id="invite-role" className="input" value={inviteRole} onChange={(e) => setInviteRole(e.target.value)}>
                  <option value="admin">Admin</option>
                  <option value="department_manager">Department Manager</option>
                  <option value="team_leader">Team Leader</option>
                  <option value="employee">Employee</option>
                </select>
              </div>
              <div className="form-actions">
                <button className="btn btn-primary" type="submit" disabled={loading}>{loading ? "Creating invite..." : "Create invite"}</button>
              </div>
              <p className="field-hint">MVP: invitation token is shown after creation. Email delivery can be added later.</p>
            </form>
          )}
        </Card>

        <Card title="Role permissions">
          <ul className="simple-list">
            <li className="simple-row"><div><div className="td-primary">Organization Owner</div><div className="td-secondary">Full control, structure, users, policies.</div></div></li>
            <li className="simple-row"><div><div className="td-primary">Organization Admin</div><div className="td-secondary">Configuration, employee management, operations.</div></div></li>
            <li className="simple-row"><div><div className="td-primary">Department Manager</div><div className="td-secondary">Manages assigned departments and teams.</div></div></li>
            <li className="simple-row"><div><div className="td-primary">Team Leader</div><div className="td-secondary">Manages team tasks and day-to-day workload.</div></div></li>
            <li className="simple-row"><div><div className="td-primary">Employee</div><div className="td-secondary">Own profile, tasks, schedule, and leave.</div></div></li>
          </ul>
          <p className="field-hint" style={{ marginTop: 14 }}>Permissions are enforced by the server. UI visibility is not authorization.</p>
        </Card>
      </div>
    </Shell>
  );
}
