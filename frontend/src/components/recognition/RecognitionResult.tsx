import { format } from "date-fns";
import { ptBR } from "date-fns/locale";
import { CheckCircle, XCircle, LogIn, LogOut } from "lucide-react";
import type { RecognitionResult as TRecognitionResult } from "@/types";

interface Props {
  result: TRecognitionResult;
}

export function RecognitionResult({ result }: Props) {
  const now = new Date();

  return (
    <div className="bg-surface-800 border border-surface-700 rounded-xl p-4 animate-slide-up">
      <div className="flex items-center gap-3">
        <div className="shrink-0">
          {result.recognized ? (
            <CheckCircle className="w-5 h-5 text-emerald-400" />
          ) : (
            <XCircle className="w-5 h-5 text-red-400" />
          )}
        </div>

        <div className="flex-1 min-w-0">
          {result.recognized ? (
            <>
              <p className="font-medium text-white text-sm truncate">{result.employee_name}</p>
              {result.department && (
                <p className="text-xs text-surface-400 truncate">{result.department}</p>
              )}
            </>
          ) : (
            <p className="text-sm text-surface-400">{result.message}</p>
          )}
        </div>

        <div className="text-right shrink-0">
          {result.recognized && (
            <>
              <p className="text-xs font-medium text-surface-200">
                {(result.confidence * 100).toFixed(1)}%
              </p>
              {result.attendance_logged && (
                <div className="flex items-center gap-1 text-xs text-emerald-400 mt-0.5">
                  {result.attendance_type === "entry" ? (
                    <LogIn className="w-3 h-3" />
                  ) : (
                    <LogOut className="w-3 h-3" />
                  )}
                  {result.attendance_type === "entry" ? "Entrada" : "Saída"}
                </div>
              )}
            </>
          )}
          <p className="text-xs text-surface-600 mt-0.5">
            {format(now, "HH:mm:ss", { locale: ptBR })}
          </p>
        </div>
      </div>
    </div>
  );
}
