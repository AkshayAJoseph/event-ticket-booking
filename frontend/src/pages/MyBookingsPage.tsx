import { useEffect, useState } from 'react'
import { api } from '../api/client'
import type { BookingItem } from '../types'

export function MyBookingsPage() {
  const [bookings, setBookings] = useState<BookingItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  const loadBookings = async () => {
    setLoading(true)
    setError('')
    try {
      setBookings(await api.getMyBookings())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load bookings')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadBookings()
  }, [])

  const handleCancel = async (booking: BookingItem) => {
    if (!window.confirm(`Cancel your ${booking.tickets} ticket(s) for "${booking.event.name}"?`)) {
      return
    }
    setError('')
    setNotice('')
    try {
      await api.cancelBooking(booking.id)
      setNotice(`Cancelled booking #${booking.id}. Seats have been returned.`)
      loadBookings()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Cancellation failed')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">My Bookings</h1>
        <p className="text-sm text-slate-500">View your ticket receipts and cancel before an event starts.</p>
      </div>

      {notice && (
        <div className="rounded-lg bg-emerald-50 border border-emerald-200 px-4 py-2.5 text-sm text-emerald-800">
          {notice}
        </div>
      )}
      {error && (
        <div className="rounded-lg bg-red-50 border border-red-200 px-4 py-2.5 text-sm text-red-700">
          {error}
        </div>
      )}

      {loading ? (
        <p className="text-sm text-slate-500">Loading your bookings...</p>
      ) : bookings.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500 text-sm">
          You have not booked any tickets yet.
        </div>
      ) : (
        <div className="space-y-3">
          {bookings.map((booking) => {
            const eventStarted = new Date(booking.event.event_time) <= new Date()
            const canCancel = booking.status === 'confirmed' && !eventStarted

            return (
              <div
                key={booking.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <h3 className="font-bold text-slate-900">{booking.event.name}</h3>
                    <span
                      className={`px-2 py-0.5 text-xs font-semibold rounded-full ${
                        booking.status === 'confirmed'
                          ? 'bg-emerald-100 text-emerald-800'
                          : 'bg-slate-200 text-slate-600'
                      }`}
                    >
                      {booking.status}
                    </span>
                  </div>
                  <p className="text-sm text-slate-600">
                    {booking.event.venue} · {new Date(booking.event.event_time).toLocaleString()}
                  </p>
                  <p className="text-xs text-slate-500">
                    {booking.tickets} ticket(s) · Total: <strong className="text-slate-800">₹{Number(booking.total_price).toFixed(2)}</strong> · Booked on{' '}
                    {new Date(booking.booked_at).toLocaleString()}
                  </p>
                </div>

                {canCancel && (
                  <button
                    onClick={() => handleCancel(booking)}
                    className="self-start sm:self-center px-4 py-2 text-sm font-medium text-red-600 border border-red-200 rounded-lg hover:bg-red-50 transition"
                  >
                    Cancel Booking
                  </button>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}