import type {
  AuthResponse,
  BookingItem,
  EventItem,
  EventPayload,
  EventSearchParams,
  User,
} from '../types'

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function getToken(): string | null {
  return localStorage.getItem('token')
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  }
  if (token) {
    headers.Authorization = `Bearer ${token}`
  }

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })

  if (res.status === 204) {
    return undefined as T
  }

  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const message =
      typeof data?.detail === 'string'
        ? data.detail
        : Array.isArray(data?.detail)
          ? data.detail.map((d: { msg?: string }) => d.msg).join(', ')
          : `Request failed (${res.status})`
    throw new Error(message)
  }

  return data as T
}

export const api = {
  register: (name: string, email: string, password: string) =>
    request<User>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name, email, password }),
    }),

  login: (email: string, password: string) =>
    request<AuthResponse>('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    }),

  me: () => request<User>('/api/auth/me'),

  getEvents: () => request<EventItem[]>('/api/events'),

  searchEvents: (params: EventSearchParams) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value && value.trim() !== '') qs.set(key, value.trim())
    })
    const query = qs.toString()
    return request<EventItem[]>(query ? `/api/events/search?${query}` : '/api/events')
  },

  createEvent: (payload: EventPayload) =>
    request<EventItem>('/api/events', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  updateEvent: (id: number, payload: Partial<EventPayload>) =>
    request<EventItem>(`/api/events/${id}`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),

  deleteEvent: (id: number) =>
    request<void>(`/api/events/${id}`, { method: 'DELETE' }),

  addSeats: (id: number, seats: number) =>
    request<EventItem>(`/api/events/${id}/add-seats`, {
      method: 'POST',
      body: JSON.stringify({ seats }),
    }),

  bookTickets: (id: number, tickets: number) =>
    request<BookingItem>(`/api/events/${id}/book`, {
      method: 'POST',
      body: JSON.stringify({ tickets }),
    }),

  getMyBookings: () => request<BookingItem[]>('/api/bookings/me'),

  cancelBooking: (id: number) =>
    request<BookingItem>(`/api/bookings/${id}/cancel`, { method: 'POST' }),
}