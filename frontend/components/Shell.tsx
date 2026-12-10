"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { ReactNode, useEffect, useState } from "react";
import { api, Me } from "@/lib/api";

const navItems = [
  { href: "/", label: "Dashboard", roles: ["owner", "admin", "department_manager", "team_leader", "employee"] },
  { href: "/setup", label: "Organization", roles: ["owner", "admin"] },
  { href: "/people", label: "People", roles: ["owner", "admin", "department_manager", "team_leader"] },
  { href: "/tasks", label: "Tasks", roles: ["owner", "admin", "department_manager", "team_leader", "employee"] },
  { href: "/availability", label: "Availability", roles: ["owner", "admin", "department_manager", "team_leader", "employee"] },
];

const roleLabel: Record<string, string> = {
  owner: "Organization Owner",
  admin: "Organization Admin",
  department_manager: "Department Manager",
  team_leader: "Team Leader",
  employee: "Employee",
};

export function Shell({ title, subtitle, children }: { title: string; subtitle?: string; children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let mounted = true;
    api.me()
      .then((data) => { if (mounted) setMe(data); })
      .catch(() => { router.replace("/login"); })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [router]);

  async function onLogout() {
    try { await api.logout(); } finally { router.replace("/login"); }
  }

  if (loading) {
    return <div className="auth-page"><div className="card auth-card"><p className="muted">Loading workspace...</p></div></div>;
  }
  if (!me) return null;

  const role = me.role || "employee";
  const visibleNav = navItems.filter((n) => n.roles.includes(role));

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">WM</div>
          <div>
            <div className="brand-name">Workforce</div>
            <div className="brand-sub">Organization workspace</div>
          </div>
        </div>
        <nav className="nav" aria-label="Primary">
          {visibleNav.map((item) => {
            const active = pathname === item.href;
            return (
              <Link key={item.href} href={item.href} className={`nav-link ${active ? "active" : ""}`}>
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="sidebar-foot">
          <div className="who">Signed in as</div>
          <div className="who-name">{me.user.name}</div>
          <div className="who-role">{roleLabel[role] || role}</div>
          <button className="btn btn-secondary btn-sm" type="button" style={{ marginTop: 10 }} onClick={onLogout}>Sign out</button>
        </div>
      </aside>
      <div className="main-wrap">
        <header className="topbar">
          <div>
            <p className="crumb">Workspace</p>
            <h1 className="page-title">{title}</h1>
            {subtitle ? <p className="page-sub">{subtitle}</p> : null}
          </div>
          <div className="topbar-right">
            <span className="pill pill-neutral">AI: Recommendation mode</span>
          </div>
        </header>
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
