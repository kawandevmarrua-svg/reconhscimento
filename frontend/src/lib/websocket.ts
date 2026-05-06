import type { WsEvent } from "@/types";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000";

export class AttendanceWebSocket {
  private ws: WebSocket | null = null;
  private companyId: string;
  private token: string;
  private handlers: Map<string, ((data: unknown) => void)[]> = new Map();
  private pingInterval: ReturnType<typeof setInterval> | null = null;
  private reconnectTimeout: ReturnType<typeof setTimeout> | null = null;
  private shouldReconnect = true;

  constructor(companyId: string, token: string) {
    this.companyId = companyId;
    this.token = token;
  }

  connect(): void {
    const url = `${WS_URL}/api/v1/recognition/stream/${this.companyId}?token=${this.token}`;
    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      this.emit("connect", null);
      this._startPing();
    };

    this.ws.onmessage = (event) => {
      try {
        const msg: WsEvent = JSON.parse(event.data);
        this.emit(msg.event, "data" in msg ? msg.data : null);
      } catch {
        /* ignore malformed messages */
      }
    };

    this.ws.onerror = () => {
      this.emit("error", { message: "WebSocket error" });
    };

    this.ws.onclose = () => {
      this._stopPing();
      this.emit("disconnect", null);
      if (this.shouldReconnect) {
        this.reconnectTimeout = setTimeout(() => this.connect(), 3000);
      }
    };
  }

  sendFrame(base64Frame: string): void {
    this._send({ type: "frame", data: base64Frame });
  }

  sendLivenessFrame(base64Frame: string): void {
    this._send({ type: "liveness_check", data: base64Frame });
  }

  on(event: string, handler: (data: unknown) => void): () => void {
    if (!this.handlers.has(event)) this.handlers.set(event, []);
    this.handlers.get(event)!.push(handler);
    // Return unsubscribe function
    return () => {
      const list = this.handlers.get(event) ?? [];
      this.handlers.set(event, list.filter((h) => h !== handler));
    };
  }

  disconnect(): void {
    this.shouldReconnect = false;
    this._stopPing();
    if (this.reconnectTimeout) clearTimeout(this.reconnectTimeout);
    this.ws?.close();
  }

  get isConnected(): boolean {
    return this.ws?.readyState === WebSocket.OPEN;
  }

  private _send(data: object): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }

  private emit(event: string, data: unknown): void {
    this.handlers.get(event)?.forEach((h) => h(data));
  }

  private _startPing(): void {
    this.pingInterval = setInterval(() => {
      this._send({ type: "ping" });
    }, 30000);
  }

  private _stopPing(): void {
    if (this.pingInterval) clearInterval(this.pingInterval);
  }
}
