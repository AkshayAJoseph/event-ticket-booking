import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { api } from '../api/client'
import { BookModal } from '../components/BookModal'
import { EventFormModal } from '../components/EventFormModal'
import { useAuth } from '../context/AuthContext'
import type { EventItem } from '../types'

export function EventsPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'

  const [events, setEvents] = useState<EventItem[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  // Search/filter state
  const [name, setName] = useState('')
  const [venue, setVenue] = useState('')
  const [category, setCategory] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [minPrice, setMinPrice] = useState('')
  const [maxPrice, setMaxPrice] = useState('')

  // Modals
  const [bookingEvent, setBookingEvent] = useState<EventItem | null>(null)
  const [editingEvent, setEditingEvent] = useState<EventItem | null | undefined>(undefined)

  const loadEvents = useCallback(async (useFilters = false) => {
    setLoading(true)
    setError('')
    try {
      const data = useFilters
        ? await api.searchEvents({
            name,
            venue,
            category,
            start_date: startDate ? new Date(`${startDate}T00:00:00`).toISOString() : undefined,
            end_date: endDate ? new Date(`${endDate}T23:59:59`).toISOString() : undefined,
            min_price: minPrice,
            max_price: maxPrice,
          })
        : await api.getEvents()
      setEvents(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load events')
    } finally {
      setLoading(false)
    }
  }, [name, venue, category, startDate, endDate, minPrice, maxPrice])

  useEffect(() => {
    loadEvents(false)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const handleSearch = (e: FormEvent) => {
    e.preventDefault()
    loadEvents(true)
  }

  const handleReset = () => {
    setName('')
    setVenue('')
    setCategory('')
    setStartDate('')
    setEndDate('')
    setMinPrice('')
    setMaxPrice('')
    loadEvents(false)
  }

  const handleDelete = async (event: EventItem) => {
    if (!window.confirm(`Delete "${event.name}"? Existing user bookings will remain in their history.`)) {
      return
    }
    try {
      await api.deleteEvent(event.id)
      setNotice(`Deleted "${event.name}".`)
      loadEvents(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Delete failed')
    }
  }

  const handleAddSeats = async (event: EventItem) => {
    const raw = window.prompt(`How many seats to add to "${event.name}"?`, '20')
    if (!raw) return
    const seats = Number(raw)
    if (!Number.isInteger(seats) || seats < 1) {
      setError('Please enter a whole number of at least 1 seat.')
      return
    }
    try {
      await api.addSeats(event.id, seats)
      setNotice(`Added ${seats} seat(s) to "${event.name}".`)
      loadEvents(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not add seats')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Upcoming Events</h1>
          <p className="text-sm text-slate-500">Browse, search, and reserve your seats instantly.</p>
        </div>
        {isAdmin && (
          <button
            onClick={() => setEditingEvent(null)}
            className="self-start sm:self-auto px-4 py-2 rounded-lg bg-indigo-600 text-white text-sm font-semibold hover:bg-indigo-700 transition"
          >
            + Add Event
          </button>
        )}
      </div>

      {/* Search & Filter Bar */}
      <form
        onSubmit={handleSearch}
        className="bg-white rounded-2xl border border-slate-200 p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <input
          type="text"
          placeholder="Search event name..."
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          type="text"
          placeholder="Venue..."
          value={venue}
          onChange={(e) => setVenue(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
        >
          <option value="">All Categories</option>
          <option value="concert">Concert</option>
          <option value="conference">Conference</option>
          <option value="sports">Sports</option>
          <option value="theatre">Theatre</option>
          <option value="workshop">Workshop</option>
        </select>
        <div className="grid grid-cols-2 gap-2">
          <input
            type="number"
            min={0}
            placeholder="Min ₹"
            value={minPrice}
            onChange={(e) => setMinPrice(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            min={0}
            placeholder="Max ₹"
            value={maxPrice}
            onChange={(e) => setMaxPrice(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
        </div>
        <input
          type="date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          aria-label="Start date"
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <input
          type="date"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          aria-label="End date"
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
        />
        <div className="sm:col-span-2 flex items-center gap-2 justify-end">
          <button
            type="button"
            onClick={handleReset}
            className="px-4 py-2 text-sm font-medium text-slate-600 hover:bg-slate-100 rounded-lg"
          >
            Reset
          </button>
          <button
            type="submit"
            className="px-4 py-2 text-sm font-semibold text-white bg-slate-900 hover:bg-slate-800 rounded-lg"
          >
            Search
          </button>
        </div>
      </form>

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
        <p className="text-sm text-slate-500">Loading events...</p>
      ) : events.length === 0 ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-10 text-center text-slate-500 text-sm">
          No matching upcoming events found.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {events.map((event) => {
            const isPast = new Date(event.event_time) <= new Date()
            const isSoldOut = event.seats_available === 0
            const bookDisabled = isPast || isSoldOut

            return (
              <div
                key={event.id}
                className="bg-white rounded-2xl border border-slate-200 p-5 flex flex-col justify-between shadow-xs hover:shadow-md transition"
              >
                <div>
                  <div className="flex items-center justify-between gap-2 mb-2">
                    <span className="px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wide rounded-full bg-indigo-50 text-indigo-700">
                      {event.category}
                    </span>
                    <span className="text-xs font-mono text-slate-400">{event.event_code}</span>
                  </div>

                  <h3 className="text-lg font-bold text-slate-900">{event.name}</h3>
                  <p className="text-sm text-slate-600 mt-1">{event.venue}</p>
                  <p className="text-xs text-slate-500 mt-1">
                    {new Date(event.event_time).toLocaleString()}
                  </p>

                  <div className="mt-4 flex items-center justify-between pt-3 border-t border-slate-100">
                    <span className="text-lg font-bold text-slate-900">
                      ₹{Number(event.ticket_price).toFixed(2)}
                    </span>
                    <span
                      className={`text-xs font-semibold px-2 py-1 rounded-md ${
                        isSoldOut
                          ? 'bg-red-50 text-red-700'
                          : 'bg-emerald-50 text-emerald-700'
                      }`}
                    >
                      {isSoldOut
                        ? 'Sold Out'
                        : `${event.seats_available} / ${event.total_seats} seats left`}
                    </span>
                  </div>
                </div>

                <div className="mt-4 space-y-2">
                  <button
                    disabled={bookDisabled}
                    onClick={() => {
                      setNotice('')
                      setBookingEvent(event)
                    }}
                    className="w-full py-2 rounded-lg text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-200 disabled:text-slate-500 disabled:cursor-not-allowed transition"
                  >
                    {isPast ? 'Event Started' : isSoldOut ? 'Sold Out' : 'Book Tickets'}
                  </button>

                  {isAdmin && (
                    <div className="grid grid-cols-3 gap-1.5 pt-1">
                      <button
                        onClick={() => handleAddSeats(event)}
                        className="py-1.5 text-xs font-medium rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50"
                      >
                        + Seats
                      </button>
                      <button
                        onClick={() => setEditingEvent(event)}
                        className="py-1.5 text-xs font-medium rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50"
                      >
                        Edit
                      </button>
                      <button
                        onClick={() => handleDelete(event)}
                        className="py-1.5 text-xs font-medium rounded-lg border border-red-200 text-red-600 hover:bg-red-50"
                      >
                        Delete
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {bookingEvent && (
        <BookModal
          event={bookingEvent}
          onClose={() => setBookingEvent(null)}
          onBooked={() => {
            setNotice(`Booked tickets for "${bookingEvent.name}"! Check My Bookings.`)
            setBookingEvent(null)
            loadEvents(false)
          }}
        />
      )}

      {editingEvent !== undefined && (
        <EventFormModal
          event={editingEvent}
          onClose={() => setEditingEvent(undefined)}
          onSaved={() => {
            setNotice(editingEvent ? 'Event updated.' : 'New event created.')
            setEditingEvent(undefined)
            loadEvents(false)
          }}
        />
      )}
    </div>
  )
}