"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { getAccessToken } from "@/lib/auth";

export interface WSMessage {
  type: "history" | "typing" | "message" | "error";
  text?: string;
  messages?: Array<{ role: string; content: string }>;
  count?: number;
  trip_id?: string;
}

interface UseWebSocketOptions {
  tripId?: string;
  onMessage?: (msg: WSMessage) => void;
}

export function useWebSocket({ tripId, onMessage }: UseWebSocketOptions = {}) {
  const wsRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const connect = useCallback(() => {
    const token = getAccessToken();
    if (!token) {
      setError("Not authenticated");
      return;
    }

    const apiUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    const wsProtocol = apiUrl.startsWith("https") ? "wss" : "ws";
    const wsHost = apiUrl.replace(/^https?:\/\//, "");
    const params = new URLSearchParams({ token });
    if (tripId) params.set("trip_id", tripId);

    const url = `${wsProtocol}://${wsHost}/ws/chat?${params.toString()}`;
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setConnected(true);
      setError(null);
    };

    ws.onmessage = (event) => {
      try {
        const data: WSMessage = JSON.parse(event.data);
        onMessage?.(data);
      } catch {
        console.error("Invalid WS message", event.data);
      }
    };

    ws.onerror = () => {
      setError("WebSocket connection failed");
    };

    ws.onclose = () => {
      setConnected(false);
      wsRef.current = null;
    };
  }, [tripId, onMessage]);

  useEffect(() => {
    connect();
    return () => {
      wsRef.current?.close();
    };
  }, [connect]);

  const send = useCallback(
    (message: string, msgTripId?: string) => {
      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(JSON.stringify({ message, trip_id: msgTripId ?? tripId }));
      }
    },
    [tripId]
  );

  return { connected, error, send };
}
