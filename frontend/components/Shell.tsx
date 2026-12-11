"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { createContext, ReactNode, useContext, useEffect, useState } from "react";
import { api, ApiRequestError, Me } from "@/lib/api";
import { ChatSidebar } from "./ChatSidebar";

const ChatContext = createContext<{ openChat: () => void }>({ openChat: () => {} });

export function useChat() {
  return useContext(ChatContext);
}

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
  const [error, setError] = useState("");
  const [chatOpen, setChatOpen] = useState(false);

  useEffect(() => {
    let mounted = true;
    api.me()
      .then((data) => { if (mounted) setMe(data); })
      .catch((e) => {
        if (!mounted) return;
        if (e instanceof ApiRequestError && e.status === 401) {
          router.replace("/login");
          return;
        }
        setError(e instanceof Error ? e.message : "Failed to load your session");
      })
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [router]);

  async function onLogout() {
    try { await api.logout(); } finally { router.replace("/login"); }
  }

  if (loading) {
    return <div className="auth-page"><div className="card auth-card"><p className="muted">Loading workspace...</p></div></div>;
  }
  if (!me) {
    if (error) {
      return (
        <div className="auth-page">
          <div className="card auth-card">
            <p className="muted">{error}</p>
            <button className="btn btn-secondary" type="button" onClick={() => router.replace("/login")}>Back to sign in</button>
          </div>
        </div>
      );
    }
    return null;
  }

  const role = me.role || "employee";
  const visibleNav = navItems.filter((n) => n.roles.includes(role));

  return (
    <ChatContext.Provider value={{ openChat: () => setChatOpen(true) }}>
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
              <button className="btn btn-secondary btn-sm" type="button" onClick={() => setChatOpen(true)}>Ask AI</button>
              <span className="pill pill-neutral">AI: Recommendation mode</span>
            </div>
          </header>
          <main className="content">{children}</main>
        </div>
        <ChatSidebar open={chatOpen} onClose={() => setChatOpen(false)} />
      </div>
    </ChatContext.Provider>
  );
}
