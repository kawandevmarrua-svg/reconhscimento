"use client";

import { useEffect, useState, useCallback } from "react";
import { Header } from "@/components/layout/Header";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { attendanceApi } from "@/lib/api";
import type { AttendanceLog } from "@/types";
import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { RefreshCw, Filter } from "lucide-react";

export default function AttendancePage() {
  const [logs, setLogs] = useState<AttendanceLog[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [startDate, setStartDate] = useState(format(new Date(), "yyyy-MM-dd"));
  const [endDate, setEndDate] = useState(format(new Date(), "yyyy-MM-dd"));
  const [typeFilter, setTypeFilter] = useState("");

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await attendanceApi.list({
        start_date: startDate,
        end_date: endDate,
        type: typeFilter || undefined,
        limit: 200,
      });
      setLogs(data.items);
      setTotal(data.total);
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, typeFilter]);

  useEffect(() => { fetchLogs(); }, [fetchLogs]);

  return (
    <div>
      <Header title="Registro de Presenças" />
      <div className="p-6 space-y-6">

        {/* Filters */}
        <Card>
          <div className="flex flex-wrap items-end gap-4">
            <div>
              <label className="text-xs text-surface-400 block mb-1">Data Início</label>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="bg-surface-900 border border-surface-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
            <div>
              <label className="text-xs text-surface-400 block mb-1">Data Fim</label>
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="bg-surface-900 border border-surface-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
            <div>
              <label className="text-xs text-surface-400 block mb-1">Tipo</label>
              <select
                value={typeFilter}
                onChange={(e) => setTypeFilter(e.target.value)}
                className="bg-surface-900 border border-surface-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
              >
                <option value="">Todos</option>
                <option value="entry">Entradas</option>
                <option value="exit">Saídas</option>
              </select>
            </div>
            <Button variant="secondary" onClick={fetchLogs} size="sm">
              <RefreshCw className="w-4 h-4" />
              Atualizar
            </Button>
          </div>
        </Card>

        {/* Table */}
        <Card padding="none">
          <div className="px-6 py-4 border-b border-surface-700 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">{total} registros</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-surface-700">
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase">Funcionário</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase">Tipo</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase">Data/Hora</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase">Confiança</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase">Origem</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-700">
                {loading ? (
                  <tr><td colSpan={5} className="text-center py-12 text-surface-400">Carregando…</td></tr>
                ) : logs.length === 0 ? (
                  <tr><td colSpan={5} className="text-center py-12 text-surface-400">Nenhum registro encontrado</td></tr>
                ) : logs.map((log) => (
                  <tr key={log.id} className="hover:bg-surface-700/30 transition-colors">
                    <td className="px-6 py-4 text-sm font-medium text-white">{log.employee_name}</td>
                    <td className="px-6 py-4">
                      <Badge variant={log.type === "entry" ? "success" : "info"}>
                        {log.type === "entry" ? "Entrada" : "Saída"}
                      </Badge>
                    </td>
                    <td className="px-6 py-4 text-sm text-surface-300">
                      {format(new Date(log.logged_at), "dd/MM/yyyy HH:mm:ss", { locale: ptBR })}
                    </td>
                    <td className="px-6 py-4 text-sm text-surface-300">
                      {log.is_manual ? "—" : `${(log.confidence * 100).toFixed(1)}%`}
                    </td>
                    <td className="px-6 py-4">
                      <Badge variant={log.is_manual ? "warning" : "neutral"}>
                        {log.is_manual ? "Manual" : "Auto"}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      </div>
    </div>
  );
}
