"use client";

import { useEffect, useState } from "react";
import { Shell } from "@/components/Shell";
import { Card } from "@/components/ui";
import { api, Org } from "@/lib/api";
import { units } from "@/lib/data";

const steps = ["Organization", "Structure", "Units", "People", "AI settings", "Review"];
const unitTypes = ["Department", "Team", "Division", "Project group", "Custom"];

function UnitTree({ parentId, depth = 0 }: { parentId: string | null; depth?: number }) {
  const children = units.filter((u) => u.parentId === parentId);
  if (children.length === 0) return null;
  return (
    <ul className={depth === 0 ? "tree" : "tree-children"}>
      {children.map((unit) => (
        <li key={unit.id} className="tree-item">
          <div className="tree-row">
            <div>
              <div className="tree-name">{unit.name}</div>
              <div className="tree-type">{unit.type}</div>
            </div>
            <span className="tree-meta">{units.filter((u) => u.parentId === unit.id).length} child units</span>
          </div>
          <UnitTree parentId={unit.id} depth={depth + 1} />
        </li>
      ))}
    </ul>
  );
}

export default function SetupPage() {
  const [org, setOrg] = useState<Org | null>(null);
  const [name, setName] = useState("");
  const [timezone, setTimezone] = useState("UTC");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.org()
      .then((o) => { setOrg(o); setName(o.name); setTimezone(o.timezone); })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load organization"));
  }, []);

  async function save() {
    setError(""); setNotice(""); setSaving(true);
    try {
      await api.updateOrg({ name, timezone });
      setNotice("Organization details saved.");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Save failed");
    } finally { setSaving(false); }
  }

  return (
    <Shell title="Organization setup" subtitle="Configure your organization structure, units, and policies.">
      {error && <div className="notice" style={{ background: "var(--danger-soft)", color: "#a33f38", border: "1px solid #f2d6d3" }}>{error}</div>}
      {notice && <div className="notice notice-info">{notice}</div>}
      <Card title="Onboarding progress">
        <div className="steps" aria-label="Onboarding steps">
          {steps.map((step, i) => (
            <div key={step} className={`step ${i === 1 ? "active" : i < 1 ? "done" : ""}`}>
              <span className="step-num">{i < 1 ? "✓" : i + 1}</span>
              <span>{step}</span>
            </div>
          ))}
        </div>
        <p className="muted">Set up the basics now. You can adjust structure, roles, and AI settings later.</p>
      </Card>

      <div className="grid-2">
        <Card title="Organization details">
          <div className="field">
            <label htmlFor="org-name">Organization name</label>
            <input id="org-name" className="input" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="org-timezone">Default timezone</label>
              <select id="org-timezone" className="input" value={timezone} onChange={(e) => setTimezone(e.target.value)}>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York</option>
                <option value="Europe/London">Europe/London</option>
                <option value="Asia/Kolkata">Asia/Kolkata</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="org-size">Organization profile</label>
              <select id="org-size" className="input" defaultValue="small">
                <option value="small">Small team</option>
                <option value="medium">Growing organization</option>
                <option value="large">Large organization</option>
              </select>
              <div className="field-hint">Used for sensible defaults. All features remain configurable.</div>
            </div>
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="button" onClick={save} disabled={saving || !name.trim()}>{saving ? "Saving..." : "Save details"}</button>
          </div>
        </Card>

        <Card title="AI assignment settings">
          <p className="muted">Control how AI helps assign tasks. Managers remain responsible for final decisions in recommendation mode.</p>
          <div className="field">
            <label htmlFor="ai-mode">Assignment mode</label>
            <select id="ai-mode" className="input" defaultValue="recommendation">
              <option value="recommendation">Recommendation mode (manager confirms)</option>
              <option value="automatic">Automatic mode (policy-controlled)</option>
              <option value="off">Off</option>
            </select>
            <div className="field-hint">Automatic mode only applies within configured rules and permissions.</div>
          </div>
          <div className="field">
            <label>Assignment factors</label>
            <div className="simple-list">
              {["Skills match", "Working hours & timezone", "Current workload", "Deadlines & priority", "Approved leave"].map((f) => (
                <label key={f} className="simple-row" style={{ justifyContent: "flex-start", gap: 10 }}>
                  <input type="checkbox" defaultChecked readOnly />
                  <span className="td-primary" style={{ fontWeight: 400 }}>{f}</span>
                </label>
              ))}
            </div>
          </div>
          <div className="notice notice-info">AI never assigns work during approved leave and never bypasses role permissions.</div>
        </Card>
      </div>

      <div className="grid-2">
        <Card title="Organization structure" action={<button className="btn btn-secondary btn-sm" type="button">Add unit</button>}>
          <p className="muted">Default structure: Organization &gt; Departments &gt; Teams. Add custom unit types as needed.</p>
          <UnitTree parentId={null} />
        </Card>

        <Card title="Add organizational unit">
          <div className="field">
            <label htmlFor="unit-name">Unit name</label>
            <input id="unit-name" className="input" placeholder="e.g. Platform Team" />
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="unit-type">Unit type</label>
              <select id="unit-type" className="input" defaultValue="Team">
                {unitTypes.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
            <div className="field">
              <label htmlFor="unit-parent">Parent unit</label>
              <select id="unit-parent" className="input" defaultValue="eng">
                {units.map((u) => <option key={u.id} value={u.id}>{u.name}</option>)}
              </select>
            </div>
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="button">Create unit</button>
          </div>
          <div className="notice notice-warn" style={{ marginTop: 16, marginBottom: 0 }}>
            Structure editing is shown as a preview in this MVP build; persistence is completed in the next backend phase.
          </div>
        </Card>
      </div>
    </Shell>
  );
}
