"use client";

import { useEffect, useState } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Sidebar } from "@/components/layout/Sidebar";

export function AppShell({ children }: { children: React.ReactNode }) {
    const pathname = usePathname();
    const router = useRouter();
    const [ready, setReady] = useState(false);

    const isLoginRoute = pathname === "/login";

    useEffect(() => {
        if (isLoginRoute) {
            setReady(true);
            return;
        }

        const token = localStorage.getItem("admin_token");
        if (!token) {
            router.replace(`/login?next=${encodeURIComponent(pathname)}`);
            return;
        }
        setReady(true);
    }, [isLoginRoute, pathname, router]);

    useEffect(() => {
        const sync = () => {
            if (isLoginRoute) return;
            const token = localStorage.getItem("admin_token");
            if (!token) {
                router.replace(`/login?next=${encodeURIComponent(pathname)}`);
            }
        };
        window.addEventListener("storage", sync);
        window.addEventListener("admin_token_changed", sync as EventListener);
        return () => {
            window.removeEventListener("storage", sync);
            window.removeEventListener(
                "admin_token_changed",
                sync as EventListener
            );
        };
    }, [isLoginRoute, pathname, router]);

    if (!ready) return null;

    if (isLoginRoute) {
        return <>{children}</>;
    }

    return (
        <div className="flex h-screen bg-gray-100 dark:bg-gray-900">
            <Sidebar />
            <main className="flex-1 overflow-y-auto">{children}</main>
        </div>
    );
}
