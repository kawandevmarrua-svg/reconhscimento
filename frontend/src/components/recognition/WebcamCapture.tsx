"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Webcam from "react-webcam";
import { Camera, CameraOff, Wifi, WifiOff } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { RecognitionResult } from "./RecognitionResult";
import { useRecognitionWebSocket } from "@/hooks/useWebSocket";
import type { RecognitionResult as TRecognitionResult, LivenessStatus } from "@/types";
import { clsx } from "clsx";

const FRAME_INTERVAL_MS = 800;  // Send a frame every 800ms
const LIVENESS_INTERVAL = 3;   // Every 3rd frame is a liveness frame

export function WebcamCapture() {
  const webcamRef = useRef<Webcam>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const frameCountRef = useRef(0);

  const [active, setActive] = useState(false);
  const [cameraReady, setCameraReady] = useState(false);
  const [lastResult, setLastResult] = useState<TRecognitionResult | null>(null);
  const [liveness, setLiveness] = useState<LivenessStatus | null>(null);
  const [recentResults, setRecentResults] = useState<TRecognitionResult[]>([]);

  const { connected, lastResult: wsResult, livenessStatus, sendFrame, sendLivenessFrame } = useRecognitionWebSocket();

  // Update results from WebSocket
  useEffect(() => {
    if (wsResult) {
      setLastResult(wsResult);
      if (wsResult.recognized) {
        setRecentResults((prev) => [wsResult, ...prev].slice(0, 5));
      }
    }
  }, [wsResult]);

  useEffect(() => {
    if (livenessStatus) setLiveness(livenessStatus);
  }, [livenessStatus]);

  const startStream = useCallback(() => {
    if (!connected) return;
    setActive(true);
    frameCountRef.current = 0;

    intervalRef.current = setInterval(() => {
      const screenshot = webcamRef.current?.getScreenshot();
      if (!screenshot) return;

      const base64 = screenshot.split(",")[1];
      frameCountRef.current++;

      // Every Nth frame → liveness check; rest → recognition
      if (frameCountRef.current % LIVENESS_INTERVAL === 0) {
        sendLivenessFrame(base64);
      } else {
        sendFrame(base64);
      }
    }, FRAME_INTERVAL_MS);
  }, [connected, sendFrame, sendLivenessFrame]);

  const stopStream = useCallback(() => {
    setActive(false);
    if (intervalRef.current) clearInterval(intervalRef.current);
  }, []);

  useEffect(() => () => { if (intervalRef.current) clearInterval(intervalRef.current); }, []);

  return (
    <div className="space-y-6">
      {/* Status bar */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className={clsx("flex items-center gap-1.5 text-sm", connected ? "text-emerald-400" : "text-red-400")}>
            {connected ? <Wifi className="w-4 h-4" /> : <WifiOff className="w-4 h-4" />}
            {connected ? "WebSocket conectado" : "Desconectado"}
          </div>
          {liveness && (
            <div className={clsx("flex items-center gap-1.5 text-xs px-2 py-1 rounded-full border",
              liveness.is_live
                ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                : "bg-amber-500/10 text-amber-400 border-amber-500/20"
            )}>
              {liveness.is_live ? "Prova de vida OK" : "Aguardando prova de vida…"}
            </div>
          )}
        </div>

        <div className="flex gap-3">
          <Button
            variant="primary"
            size="sm"
            onClick={active ? stopStream : startStream}
            disabled={!connected || !cameraReady}
          >
            {active ? <CameraOff className="w-4 h-4" /> : <Camera className="w-4 h-4" />}
            {active ? "Parar" : "Iniciar Reconhecimento"}
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
        {/* Camera feed */}
        <div className="lg:col-span-3">
          <div className="relative bg-surface-900 rounded-xl overflow-hidden aspect-video border border-surface-700">
            <Webcam
              ref={webcamRef}
              audio={false}
              screenshotFormat="image/jpeg"
              screenshotQuality={0.85}
              videoConstraints={{ facingMode: "user", width: 1280, height: 720 }}
              onUserMedia={() => setCameraReady(true)}
              onUserMediaError={() => setCameraReady(false)}
              className="w-full h-full object-cover"
            />

            {/* Recording indicator */}
            {active && (
              <div className="absolute top-4 left-4 flex items-center gap-2 bg-black/60 px-3 py-1.5 rounded-full">
                <div className="w-2 h-2 bg-red-500 rounded-full animate-pulse" />
                <span className="text-xs text-white font-medium">AO VIVO</span>
              </div>
            )}

            {/* Camera not ready */}
            {!cameraReady && (
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-surface-900">
                <CameraOff className="w-12 h-12 text-surface-600 mb-3" />
                <p className="text-surface-400 text-sm">Câmera não disponível</p>
              </div>
            )}

            {/* Face detection overlay — last result */}
            {lastResult?.recognized && (
              <div className="absolute bottom-4 left-4 right-4">
                <div className="bg-emerald-500/90 text-white px-4 py-2 rounded-lg flex items-center justify-between">
                  <div>
                    <p className="font-semibold text-sm">{lastResult.employee_name}</p>
                    {lastResult.department && (
                      <p className="text-xs text-emerald-100">{lastResult.department}</p>
                    )}
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-bold">{(lastResult.confidence * 100).toFixed(1)}%</p>
                    {lastResult.attendance_logged && (
                      <p className="text-xs text-emerald-100">
                        {lastResult.attendance_type === "entry" ? "Entrada registrada" : "Saída registrada"}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Recent recognitions */}
        <div className="lg:col-span-2 space-y-3">
          <h3 className="text-sm font-medium text-surface-400">Reconhecimentos recentes</h3>
          {recentResults.length === 0 ? (
            <div className="bg-surface-800 border border-surface-700 rounded-xl p-6 text-center">
              <Camera className="w-8 h-8 text-surface-600 mx-auto mb-2" />
              <p className="text-surface-400 text-sm">Nenhum reconhecimento ainda</p>
            </div>
          ) : (
            recentResults.map((r, i) => <RecognitionResult key={i} result={r} />)
          )}
        </div>
      </div>
    </div>
  );
}
