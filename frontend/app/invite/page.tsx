"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { api } from "@/lib/api";

function InviteForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [name, setName] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await api.acceptInvite({ token, name, password });
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not accept invitation");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-card card">
        <p className="eyebrow" style={{ color: "var(--brand)", fontWeight: 600, fontSize: 13, textTransform: "uppercase", letterSpacing: "0.04em", margin: "0 0 8px" }}>Team invitation</p>
        <h1 className="page-title" style={{ marginBottom: 8 }}>Accept invitation</h1>
        <p className="muted">Create your account to join the organization.</p>
        {error && <div className="notice" style={{ background: "var(--danger-soft)", color: "#a33f38", border: "1px solid #f2d6d3" }}>{error}</div>}
        <form onSubmit={onSubmit}>
          <div className="field">
            <label htmlFor="token">Invitation token</label>
            <input id="token" className="input" value={token} onChange={(e) => setToken(e.target.value)} required />
          </div>
          <div className="field">
            <label htmlFor="name">Full name</label>
            <input id="name" className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
          </div>
          <div className="field">
            <label htmlFor="password">Password</label>
            <input id="password" className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={8} />
            <div className="field-hint">At least 8 characters.</div>
          </div>
          <div className="form-actions">
            <button className="btn btn-primary" type="submit" disabled={loading}>{loading ? "Joining..." : "Join organization"}</button>
          </div>
        </form>
        <p className="muted" style={{ marginTop: 16 }}>
          Already have an account? <Link href="/login">Sign in</Link>
        </p>
      </div>
    </main>
  );
}

export default function InvitePage() {
  return (
    <Suspense fallback={<main className="auth-page"><div className="card auth-card"><p className="muted">Loading...</p></div></main>}>
      <InviteForm />
    </Suspense>
  );
}
