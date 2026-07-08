"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { TopNav } from "./TopNav";
import { useAuthStore } from "@/store/auth";
import { fetchMe } from "@/lib/auth";
import { PageSpinner } from "@/components/ui/Spinner";

interface Props {
  children: React.ReactNode;
}

export function AppLayout({ children }: Props) {
  const router = useRouter();
  const { user, hydrated, setUser, setHydrated } = useAuthStore();

  useEffect(() => {
    if (hydrated) return;
    fetchMe().then((u) => {
      if (!u) {
        router.replace("/login");
      } else {
        setUser(u);
        setHydrated(true);
      }
    });
  }, [hydrated, router, setUser, setHydrated]);

  if (!hydrated) return <PageSpinner />;

  return (
    <div className="min-h-screen bg-slate-950 text-white">
      <TopNav />
      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8">
        {children}
      </main>
    </div>
  );
}
