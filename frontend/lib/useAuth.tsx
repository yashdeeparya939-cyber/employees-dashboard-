"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api, Me } from "./api";

export function useAuth(allowedRoles?: string[]) {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let mounted = true;
    api.me()
      .then((data) => {
        if (!mounted) return;
        if (allowedRoles && data.role && !allowedRoles.includes(data.role)) {
          setError("You do not have access to this page.");
          return;
        }
        setMe(data);
      })
      .catch(() => router.replace("/login"))
      .finally(() => { if (mounted) setLoading(false); });
    return () => { mounted = false; };
  }, [router]);

  return { me, loading, error };
}
