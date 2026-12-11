"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, ApiRequestError, Me } from "./api";

export function useAuth(allowedRoles?: string[]) {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const rolesKey = allowedRoles ? allowedRoles.join(",") : "";

  useEffect(() => {
    const roles = rolesKey ? rolesKey.split(",") : undefined;
    let mounted = true;
    api.me()
      .then((data) => {
        if (!mounted) return;
        if (roles && data.role && !roles.includes(data.role)) {
          setError("You do not have access to this page.");
          return;
        }
        setMe(data);
      })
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
  }, [router, rolesKey]);

  return { me, loading, error };
}
