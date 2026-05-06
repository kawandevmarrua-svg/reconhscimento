"use client";

import { useCallback, useRef, useState } from "react";

interface UseCameraOptions {
  onFrame?: (base64: string) => void;
  frameIntervalMs?: number;
}

export function useCamera({ onFrame, frameIntervalMs = 500 }: UseCameraOptions = {}) {
  const webcamRef = useRef<any>(null);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const [streaming, setStreaming] = useState(false);

  const startStreaming = useCallback(() => {
    if (streaming) return;
    setStreaming(true);
    intervalRef.current = setInterval(() => {
      const screenshot = webcamRef.current?.getScreenshot();
      if (screenshot && onFrame) {
        // Strip data:image/jpeg;base64, prefix
        const base64 = screenshot.split(",")[1];
        onFrame(base64);
      }
    }, frameIntervalMs);
  }, [streaming, onFrame, frameIntervalMs]);

  const stopStreaming = useCallback(() => {
    setStreaming(false);
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const captureFrame = useCallback((): string | null => {
    const screenshot = webcamRef.current?.getScreenshot();
    if (!screenshot) return null;
    return screenshot.split(",")[1];
  }, []);

  return { webcamRef, streaming, startStreaming, stopStreaming, captureFrame };
}
