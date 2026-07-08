import axios from "axios";
import type { TokenResponse, User } from "@/types/auth";
import api from "./api";

export function saveTokens(tokens: TokenResponse) {
  localStorage.setItem("access_token", tokens.access_token);
  localStorage.setItem("refresh_token", tokens.refresh_token);
}

export function clearTokens() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export async function fetchMe(): Promise<User | null> {
  try {
    const res = await api.get<User>("/api/auth/me");
    return res.data;
  } catch {
    return null;
  }
}

export function parseApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) return detail.map((d: { msg: string }) => d.msg).join(", ");
  }
  return "Something went wrong. Please try again.";
}
