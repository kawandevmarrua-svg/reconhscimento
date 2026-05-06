"use client";

import { Bell } from "lucide-react";
import { getUser } from "@/lib/auth";
import { useEffect, useState } from "react";
import type { User } from "@/types";

interface HeaderProps {
  title: string;
}

export function Header({ title }: HeaderProps) {
  const [user, setUser] = useState<User | null>(null);

  useEffect(() => {
    setUser(getUser());
  }, []);

  return (
    <header className="h-16 bg-surface-900 border-b border-surface-700 flex items-center justify-between px-6 sticky top-0 z-10">
      <h1 className="text-lg font-semibold text-white">{title}</h1>

      <div className="flex items-center gap-4">
        <button className="relative p-2 rounded-lg hover:bg-surface-800 text-surface-400 hover:text-white transition-colors">
          <Bell className="w-5 h-5" />
        </button>

        {user && (
          <div className="flex items-center gap-3">
            <div className="text-right hidden sm:block">
              <p className="text-sm font-medium text-white">{user.name}</p>
              <p className="text-xs text-surface-400 capitalize">{user.role}</p>
            </div>
            <div className="w-8 h-8 bg-brand-600 rounded-full flex items-center justify-center text-sm font-medium text-white">
              {user.name.charAt(0).toUpperCase()}
            </div>
          </div>
        )}
      </div>
    </header>
  );
}
