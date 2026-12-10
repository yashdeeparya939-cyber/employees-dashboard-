"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({ organization_name: "", admin_name: "", email: "", password: "", timezone: "UTC" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  function set<K extends keyof typeof form>(key: K, value: string) {
    setForm((f) => ({ ...f, [key]: value }));
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api.register(form);
      router.push("/setup");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-card card" style={{ maxWidth: 640 }}>
        <p className="eyebrow" style={{ color: "var(--brand)", fontWeight: 600, fontSize: 13, textTransform: "uppercase", letterSpacing: "0.04em", margin: "0 0 8px" }}>Get started</p>
        <h1 className="page-title" style={{ marginBottom: 8 }}>Create your organization</h1>
        <p className="muted">Set up an organization workspace for your team. You can invite employees after sign-in.</p>
        {error && <div className="notice" style={{ background: "var(--danger-soft)", color: "#a33f38", border: "1px solid #f2d6d3" }}>{error}</div>}
        <form onSubmit={onSubmit}>
          <div className="field">
            <label htmlFor="org">Organization name</label>
            <input id="org" className="input" value={form.organization_name} onChange={(e) => set("organization_name", e.target.value)} required minLength={2} />
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="name">Your name</label>
              <input id="name" className="input" value={form.admin_name} onChange={(e) => set("admin_name", e.target.value)} required minLength={2} />
            </div>
            <div className="field">
              <label htmlFor="tz">Timezone</label>
              <select id="tz" className="input" value={form.timezone} onChange={(e) => set("timezone", e.target.value)}>
                <option value="UTC">UTC</option>
                <option value="America/New_York">America/New_York</option>
                <option value="Europe/London">Europe/London</option>
                <option value="Asia/Kolkata">Asia/Kolkata</option>
              </select>
            </div>
          </div>
          <div className="form-row">
            <div className="field">
              <label htmlFor="email">Work email</label>
              <input id="email" className="input" type="email" value={form.email} onChange={(e) => set("email", e.target.value)} required />
            </div>
            <div className="field">
              <label htmlFor="password">Password</label>
              <input id="password" className="input" type="password" value={form.password} onChange={(e) => set("password", e.target.value)} required minLength={8} />
              <div className="field-hint">At least 8 characters.</div>
            </div>
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit" disabled={loading}>{loading ? "Creating..." : "Create organization"}</button>
          </div>
        </form>
        <p className="muted" style={{ marginTop: 16 }}>
          Already have an account? <Link href="/login">Sign in</Link>
        </p>
      </div>
    </main>
  );
}
