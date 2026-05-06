"use client";

import { useState } from "react";
import { Header } from "@/components/layout/Header";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { reportsApi } from "@/lib/api";
import { format } from "date-fns";
import { FileSpreadsheet, FileText, Download } from "lucide-react";
import toast from "react-hot-toast";

export default function ReportsPage() {
  const today = format(new Date(), "yyyy-MM-dd");
  const [startDate, setStartDate] = useState(today);
  const [endDate, setEndDate] = useState(today);
  const [loading, setLoading] = useState<"excel" | "pdf" | null>(null);

  const download = async (type: "excel" | "pdf") => {
    setLoading(type);
    try {
      const params = { start_date: startDate, end_date: endDate };
      const { data } = type === "excel"
        ? await reportsApi.excel(params)
        : await reportsApi.pdf(params);

      const ext = type === "excel" ? "xlsx" : "pdf";
      const mime = type === "excel"
        ? "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        : "application/pdf";

      const blob = new Blob([data], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `presenca_${startDate}_${endDate}.${ext}`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success("Relatório baixado com sucesso");
    } catch {
      toast.error("Erro ao gerar relatório");
    } finally {
      setLoading(null);
    }
  };

  return (
    <div>
      <Header title="Relatórios" />
      <div className="p-6 space-y-6">
        <Card className="max-w-lg">
          <h2 className="text-base font-semibold text-white mb-4">Exportar Relatório de Presença</h2>

          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-xs text-surface-400 block mb-1">Data Início</label>
                <input
                  type="date"
                  value={startDate}
                  onChange={(e) => setStartDate(e.target.value)}
                  className="w-full bg-surface-900 border border-surface-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
              <div>
                <label className="text-xs text-surface-400 block mb-1">Data Fim</label>
                <input
                  type="date"
                  value={endDate}
                  onChange={(e) => setEndDate(e.target.value)}
                  className="w-full bg-surface-900 border border-surface-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:ring-2 focus:ring-brand-500"
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4 pt-2">
              <Button
                variant="secondary"
                onClick={() => download("excel")}
                loading={loading === "excel"}
                className="gap-2"
              >
                <FileSpreadsheet className="w-4 h-4 text-emerald-400" />
                Exportar Excel
              </Button>
              <Button
                variant="secondary"
                onClick={() => download("pdf")}
                loading={loading === "pdf"}
                className="gap-2"
              >
                <FileText className="w-4 h-4 text-red-400" />
                Exportar PDF
              </Button>
            </div>
          </div>
        </Card>

        <Card className="max-w-lg">
          <div className="flex items-start gap-4">
            <Download className="w-6 h-6 text-brand-400 mt-0.5 shrink-0" />
            <div>
              <h3 className="text-sm font-medium text-white">Como usar os relatórios</h3>
              <ul className="text-sm text-surface-400 mt-2 space-y-1 list-disc list-inside">
                <li>Selecione o período desejado</li>
                <li>Excel: planilha com formatação para folha de ponto</li>
                <li>PDF: relatório imprimível com cabeçalho da empresa</li>
                <li>Ambos incluem: funcionário, tipo, horário, confiança</li>
              </ul>
            </div>
          </div>
        </Card>
      </div>
    </div>
  );
}
