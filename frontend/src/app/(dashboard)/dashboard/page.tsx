"use client";

import { useEffect, useState } from "react";
import { Users, UserCheck, UserX, Clock, LogIn, LogOut } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { StatsCard } from "@/components/dashboard/StatsCard";
import { AttendanceChart } from "@/components/dashboard/AttendanceChart";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { attendanceApi } from "@/lib/api";
import type { DashboardStats, HourlyAttendance, AttendanceLog } from "@/types";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [hourly, setHourly] = useState<HourlyAttendance[]>([]);
  const [recent, setRecent] = useState<AttendanceLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      attendanceApi.stats(),
      attendanceApi.hourly(),
      attendanceApi.list({ limit: 10 }),
    ]).then(([statsRes, hourlyRes, recentRes]) => {
      setStats(statsRes.data);
      setHourly(hourlyRes.data);
      setRecent(recentRes.data.items);
    }).finally(() => setLoading(false));

    // Refresh every 60s
    const interval = setInterval(() => {
      attendanceApi.stats().then((r) => setStats(r.data));
      attendanceApi.hourly().then((r) => setHourly(r.data));
    }, 60000);
    return () => clearInterval(interval);
  }, []);

  return (
    <div>
      <Header title="Dashboard" />

      <div className="p-6 space-y-6">
        {/* Date */}
        <p className="text-sm text-surface-400">
          {format(new Date(), "EEEE, dd 'de' MMMM 'de' yyyy", { locale: ptBR })}
        </p>

        {/* Stats grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
          <StatsCard
            title="Total de Funcionários"
            value={loading ? "—" : (stats?.total_employees ?? 0)}
            icon={Users}
            color="blue"
          />
          <StatsCard
            title="Presentes Hoje"
            value={loading ? "—" : (stats?.present_today ?? 0)}
            subtitle={stats ? `${stats.entries_today} entradas, ${stats.exits_today} saídas` : undefined}
            icon={UserCheck}
            color="green"
          />
          <StatsCard
            title="Ausentes Hoje"
            value={loading ? "—" : (stats?.absent_today ?? 0)}
            icon={UserX}
            color="red"
          />
          <StatsCard
            title="Atrasados"
            value={loading ? "—" : (stats?.late_today ?? 0)}
            subtitle="Após 09:30"
            icon={Clock}
            color="yellow"
          />
          <StatsCard
            title="Entradas"
            value={loading ? "—" : (stats?.entries_today ?? 0)}
            subtitle="Hoje"
            icon={LogIn}
            color="purple"
          />
          <StatsCard
            title="Saídas"
            value={loading ? "—" : (stats?.exits_today ?? 0)}
            subtitle="Hoje"
            icon={LogOut}
            color="blue"
          />
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
          {/* Chart */}
          <Card className="xl:col-span-2">
            <h2 className="text-base font-semibold text-white mb-4">Entradas por Hora</h2>
            <AttendanceChart data={hourly} />
          </Card>

          {/* Recent records */}
          <Card>
            <h2 className="text-base font-semibold text-white mb-4">Registros Recentes</h2>
            <div className="space-y-3">
              {recent.length === 0 ? (
                <p className="text-surface-400 text-sm text-center py-4">Nenhum registro hoje</p>
              ) : (
                recent.map((log) => (
                  <div key={log.id} className="flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-white truncate">{log.employee_name}</p>
                      <p className="text-xs text-surface-400">
                        {format(new Date(log.logged_at), "HH:mm:ss")}
                      </p>
                    </div>
                    <Badge variant={log.type === "entry" ? "success" : "info"}>
                      {log.type === "entry" ? "Entrada" : "Saída"}
                    </Badge>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
