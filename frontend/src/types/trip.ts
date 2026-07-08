export type TripStatus = "draft" | "planning" | "planned" | "active" | "completed" | "cancelled";

export interface Trip {
  id: string;
  user_id: string;
  title: string;
  destination: string;
  start_date: string | null;
  end_date: string | null;
  duration_days: number | null;
  budget_total: number | null;
  budget_currency: string;
  status: TripStatus;
  travel_style: string | null;
  group_size: number;
  interests: string[];
  food_preferences: string[];
  accessibility_needs: string | null;
  preferred_transport: string | null;
  notes: string | null;
  cover_image_url: string | null;
  is_public: boolean;
  created_at: string;
  updated_at: string;
}

export interface TripListResponse {
  items: Trip[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface TripCreate {
  title: string;
  destination: string;
  start_date?: string;
  end_date?: string;
  budget_total?: number;
  budget_currency?: string;
  travel_style?: string;
  group_size?: number;
  interests?: string[];
  food_preferences?: string[];
  notes?: string;
}

// AI plan data — stored in localStorage after generation
export interface PlanData {
  destination: string;
  duration_days: number;
  budget_total: number;
  travel_style: string;
  destination_info: Record<string, unknown>;
  weather_info: Record<string, unknown>;
  flight_options: Array<Record<string, unknown>>;
  hotel_options: Array<Record<string, unknown>>;
  activities: Array<Record<string, unknown>>;
  restaurants: Array<Record<string, unknown>>;
  budget_breakdown: Record<string, unknown>;
  visa_info: Record<string, unknown>;
  packing_list: string[];
  local_guide: Record<string, unknown>;
  itinerary: {
    days?: Array<{
      day: number;
      theme?: string;
      title?: string;
      summary?: string;
      morning?: Array<Record<string, unknown>> | string;
      afternoon?: Array<Record<string, unknown>> | string;
      evening?: Array<Record<string, unknown>> | string;
      accommodation?: string;
      meals?: { breakfast?: string; lunch?: string; dinner?: string };
      estimated_daily_cost_inr?: number;
      estimated_cost?: number;
    }>;
    overview?: string;
    summary?: string;
    highlights?: string[];
    tips?: string[];
    important_notes?: string[];
    total_estimated_cost_inr?: number;
  };
  agents_completed: string[];
  generated_at: string;
}

export const PLAN_KEY = (userId: string, tripId?: string | null) =>
  `voyagerai:plan:${userId}:${tripId ?? "latest"}`;
