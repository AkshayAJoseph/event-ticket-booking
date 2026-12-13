export interface User {
  id: number
  name: string
  email: string
  role: 'user' | 'admin'
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface EventItem {
  id: number
  event_code: string
  name: string
  venue: string
  category: string
  event_time: string
  ticket_price: string
  seats_available: number
  total_seats: number
}

export interface EventPayload {
  event_code: string
  name: string
  venue: string
  category: string
  event_time: string
  ticket_price: number
  seats_available: number
}

export interface BookingItem {
  id: number
  user_id: number
  event_id: number
  tickets: number
  total_price: string
  booked_at: string
  status: 'confirmed' | 'cancelled'
  event: {
    id: number
    event_code: string
    name: string
    venue: string
    category: string
    event_time: string
    deleted_at: string | null
  }
}

export interface EventSearchParams {
  name?: string
  venue?: string
  category?: string
  start_date?: string
  end_date?: string
  min_price?: string
  max_price?: string
}