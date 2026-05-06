"use client";

import { useEffect, useState, useCallback } from "react";
import { Plus, Search, Users, Trash2, Image } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Input } from "@/components/ui/Input";
import { Badge } from "@/components/ui/Badge";
import { EmployeeForm } from "@/components/employees/EmployeeForm";
import { employeesApi } from "@/lib/api";
import type { Employee } from "@/types";
import { format } from "date-fns";
import toast from "react-hot-toast";

export default function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [uploadTarget, setUploadTarget] = useState<Employee | null>(null);

  const fetchEmployees = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await employeesApi.list({ search: search || undefined, limit: 100 });
      setEmployees(data.items);
      setTotal(data.total);
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    const t = setTimeout(fetchEmployees, 300);
    return () => clearTimeout(t);
  }, [fetchEmployees]);

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`Excluir ${name}? Esta ação não pode ser desfeita.`)) return;
    try {
      await employeesApi.delete(id);
      toast.success("Funcionário excluído");
      fetchEmployees();
    } catch {
      toast.error("Erro ao excluir funcionário");
    }
  };

  const handlePhotoUpload = async (employee: Employee, files: FileList) => {
    try {
      const fileArr = Array.from(files);
      const { data } = await employeesApi.uploadPhotos(employee.id, fileArr);
      const ok = data.results.filter((r: any) => r.status === "ok").length;
      toast.success(`${ok} foto(s) processada(s) para ${employee.name}`);
      fetchEmployees();
    } catch {
      toast.error("Erro ao fazer upload das fotos");
    }
  };

  return (
    <div>
      <Header title="Funcionários" />
      <div className="p-6 space-y-6">

        {/* Toolbar */}
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-3 flex-1 min-w-0">
            <div className="relative flex-1 max-w-xs">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-surface-400" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Buscar funcionário…"
                className="w-full bg-surface-800 border border-surface-700 rounded-lg pl-9 pr-3 py-2 text-sm text-white placeholder-surface-400 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
            <p className="text-sm text-surface-400 whitespace-nowrap">{total} funcionários</p>
          </div>
          <Button onClick={() => setShowForm(!showForm)}>
            <Plus className="w-4 h-4" />
            Novo Funcionário
          </Button>
        </div>

        {/* New employee form */}
        {showForm && (
          <Card>
            <h2 className="text-base font-semibold text-white mb-4">Novo Funcionário</h2>
            <EmployeeForm onSuccess={() => { setShowForm(false); fetchEmployees(); }} />
          </Card>
        )}

        {/* Table */}
        <Card padding="none">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-surface-700">
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase tracking-wider">Funcionário</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase tracking-wider">Departamento</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase tracking-wider">Status</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase tracking-wider">Reconhecimento</th>
                  <th className="text-left px-6 py-3 text-xs font-medium text-surface-400 uppercase tracking-wider">Cadastro</th>
                  <th className="px-6 py-3"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-surface-700">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="text-center py-12 text-surface-400">Carregando…</td>
                  </tr>
                ) : employees.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="text-center py-12">
                      <Users className="w-8 h-8 text-surface-600 mx-auto mb-2" />
                      <p className="text-surface-400 text-sm">Nenhum funcionário cadastrado</p>
                    </td>
                  </tr>
                ) : employees.map((emp) => (
                  <tr key={emp.id} className="hover:bg-surface-700/30 transition-colors">
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 bg-brand-600/20 rounded-full flex items-center justify-center text-brand-400 font-semibold text-sm">
                          {emp.name.charAt(0)}
                        </div>
                        <div>
                          <p className="text-sm font-medium text-white">{emp.name}</p>
                          <p className="text-xs text-surface-400">{emp.email || emp.badge_number || "—"}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm text-surface-300">{emp.department || "—"}</td>
                    <td className="px-6 py-4">
                      <Badge variant={emp.status === "active" ? "success" : emp.status === "suspended" ? "danger" : "neutral"}>
                        {emp.status === "active" ? "Ativo" : emp.status === "suspended" ? "Suspenso" : "Inativo"}
                      </Badge>
                    </td>
                    <td className="px-6 py-4">
                      <Badge variant={emp.embedding_count > 0 ? "success" : "warning"}>
                        {emp.embedding_count > 0 ? `${emp.embedding_count} foto(s)` : "Sem fotos"}
                      </Badge>
                    </td>
                    <td className="px-6 py-4 text-xs text-surface-400">
                      {format(new Date(emp.created_at), "dd/MM/yyyy")}
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center gap-2 justify-end">
                        {/* Photo upload */}
                        <label className="cursor-pointer">
                          <Button variant="ghost" size="sm" as="span">
                            <Image className="w-4 h-4" />
                          </Button>
                          <input
                            type="file"
                            accept="image/*"
                            multiple
                            className="hidden"
                            onChange={(e) => e.target.files && handlePhotoUpload(emp, e.target.files)}
                          />
                        </label>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleDelete(emp.id, emp.name)}
                          className="text-red-400 hover:text-red-300"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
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
