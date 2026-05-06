import { type LucideIcon } from "lucide-react";
import { clsx } from "clsx";

interface StatsCardProps {
  title: string;
  value: number | string;
  subtitle?: string;
  icon: LucideIcon;
  color?: "blue" | "green" | "yellow" | "red" | "purple";
}

const colorMap = {
  blue: { icon: "text-blue-400", bg: "bg-blue-500/10", border: "border-blue-500/20" },
  green: { icon: "text-emerald-400", bg: "bg-emerald-500/10", border: "border-emerald-500/20" },
  yellow: { icon: "text-amber-400", bg: "bg-amber-500/10", border: "border-amber-500/20" },
  red: { icon: "text-red-400", bg: "bg-red-500/10", border: "border-red-500/20" },
  purple: { icon: "text-purple-400", bg: "bg-purple-500/10", border: "border-purple-500/20" },
};

export function StatsCard({ title, value, subtitle, icon: Icon, color = "blue" }: StatsCardProps) {
  const c = colorMap[color];

  return (
    <div className={clsx("bg-surface-800 border rounded-xl p-6 flex items-center gap-4", c.border)}>
      <div className={clsx("w-12 h-12 rounded-xl flex items-center justify-center flex-shrink-0", c.bg)}>
        <Icon className={clsx("w-6 h-6", c.icon)} />
      </div>
      <div>
        <p className="text-sm text-surface-400">{title}</p>
        <p className="text-2xl font-bold text-white mt-0.5">{value}</p>
        {subtitle && <p className="text-xs text-surface-400 mt-0.5">{subtitle}</p>}
      </div>
    </div>
  );
}
