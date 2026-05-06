import { Header } from "@/components/layout/Header";
import { WebcamCapture } from "@/components/recognition/WebcamCapture";
import { Card } from "@/components/ui/Card";

export default function RecognitionPage() {
  return (
    <div>
      <Header title="Reconhecimento Facial" />
      <div className="p-6">
        <Card>
          <div className="mb-4">
            <h2 className="text-base font-semibold text-white">Reconhecimento em Tempo Real</h2>
            <p className="text-sm text-surface-400 mt-1">
              O sistema detecta rostos automaticamente e registra a presença dos funcionários cadastrados.
            </p>
          </div>
          <WebcamCapture />
        </Card>
      </div>
    </div>
  );
}
