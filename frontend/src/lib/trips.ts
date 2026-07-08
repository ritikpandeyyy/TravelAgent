import api from "./api";
import type { Trip, TripCreate, TripListResponse } from "@/types/trip";

export const tripsApi = {
  list: (page = 1, pageSize = 20) =>
    api.get<TripListResponse>("/api/trips", { params: { page, page_size: pageSize } }).then((r) => r.data),

  get: (id: string) =>
    api.get<Trip>(`/api/trips/${id}`).then((r) => r.data),

  create: (data: TripCreate) =>
    api.post<Trip>("/api/trips", data).then((r) => r.data),

  update: (id: string, data: Partial<TripCreate>) =>
    api.put<Trip>(`/api/trips/${id}`, data).then((r) => r.data),

  delete: (id: string) =>
    api.delete(`/api/trips/${id}`).then((r) => r.data),
};

export const STATUS_COLORS: Record<string, string> = {
  draft:      "bg-slate-700 text-slate-300",
  planning:   "bg-blue-900 text-blue-300",
  planned:    "bg-violet-900 text-violet-300",
  active:     "bg-green-900 text-green-300",
  completed:  "bg-teal-900 text-teal-300",
  cancelled:  "bg-red-900 text-red-400",
};

export const TRAVEL_STYLES = ["adventure", "luxury", "budget", "cultural", "family", "romantic", "business", "backpacker"];

export const INTERESTS = [
  "History", "Culture", "Food", "Nature", "Adventure", "Photography",
  "Architecture", "Music", "Art", "Shopping", "Beaches", "Hiking",
  "Wildlife", "Temples", "Nightlife", "Sports",
];
