"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { AttendanceWebSocket } from "@/lib/websocket";
import { getToken, getUser } from "@/lib/auth";
import type { RecognitionResult, LivenessStatus, AttendanceLog } from "@/types";

export function useRecognitionWebSocket() {
  const wsRef = useRef<AttendanceWebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [lastResult, setLastResult] = useState<RecognitionResult | null>(null);
  const [lastAttendance, setLastAttendance] = useState<AttendanceLog | null>(null);
  const [livenessStatus, setLivenessStatus] = useState<LivenessStatus | null>(null);

  useEffect(() => {
    const token = getToken();
    const user = getUser();
    if (!token || !user) return;

    const ws = new AttendanceWebSocket(user.company_id, token);
    wsRef.current = ws;

    const unsubs = [
      ws.on("connect", () => setConnected(true)),
      ws.on("disconnect", () => setConnected(false)),
      ws.on("recognition", (data) => setLastResult(data as RecognitionResult)),
      ws.on("attendance", (data) => setLastAttendance(data as AttendanceLog)),
      ws.on("liveness", (data) => setLivenessStatus(data as LivenessStatus)),
    ];

    ws.connect();

    return () => {
      unsubs.forEach((unsub) => unsub());
      ws.disconnect();
    };
  }, []);

  const sendFrame = useCallback((base64: string) => {
    wsRef.current?.sendFrame(base64);
  }, []);

  const sendLivenessFrame = useCallback((base64: string) => {
    wsRef.current?.sendLivenessFrame(base64);
  }, []);

  return { connected, lastResult, lastAttendance, livenessStatus, sendFrame, sendLivenessFrame };
}
