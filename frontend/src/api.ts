// Types mirror the backend's response models in app/*/schemas.py.
export type Role = "member" | "coach" | "admin";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  credit_balance: number;
}

export interface LoginResponse {
  token: string;
  token_type: "bearer";
  expires_at: string;
  user: User;
}

export interface GymClass {
  id: number;
  title: string;
  coach_name: string;
  starts_at: string;
  capacity: number;
  spots_left: number;
}

export interface Booking {
  id: number;
  class_id: number;
  member_id: number;
  created_at: string;
}

export interface Attendee {
  booking_id: number;
  member_name: string;
  booked_at: string;
}

interface ErrorBody {
  error?: { code?: string; message?: string; fields?: { field: string; message: string }[] };
}

/** A failed API call, carrying the API's own error code and message. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** Calls the API through the Vite proxy (/api/... goes to FastAPI). Throws ApiError on any non-2xx. */
async function request<T>(
  method: string,
  path: string,
  token: string | null,
  body?: unknown,
): Promise<T> {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return undefined as T;

  const data: unknown = await response.json().catch(() => null);
  if (!response.ok) throw toApiError(response.status, data as ErrorBody | null);
  return data as T;
}

function toApiError(status: number, body: ErrorBody | null): ApiError {
  const error = body?.error;
  const fields = error?.fields?.map((f) => `${f.field}: ${f.message}`).join("; ");
  return new ApiError(
    status,
    error?.code ?? "HTTP_ERROR",
    fields || error?.message || `Request failed (${status})`,
  );
}

export const api = {
  login: (email: string, password: string) =>
    request<LoginResponse>("POST", "/auth/login", null, { email, password }),
  logout: (token: string) => request<void>("POST", "/auth/logout", token),
  me: (token: string) => request<User>("GET", "/me", token),
  classes: (token: string) => request<GymClass[]>("GET", "/classes", token),
  book: (token: string, classId: number) =>
    request<Booking>("POST", `/classes/${classId}/bookings`, token),
  attendees: (token: string, classId: number) =>
    request<Attendee[]>("GET", `/classes/${classId}/bookings`, token),
  cancelBooking: (token: string, bookingId: number) =>
    request<void>("DELETE", `/bookings/${bookingId}`, token),
};
