import { useEffect, useState } from 'react'
import EventCard from '../components/events/EventCard'
import LoadingSkeleton from '../components/common/LoadingSkeleton'
import EmptyState from '../components/common/EmptyState'
import { getMyEvents, removeMyEvent } from '../services/events'

export default function MyEvents() {
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    getMyEvents()
      .then(setEvents)
      .catch((e) => setError(e?.response?.data?.detail || 'Kaydedilen etkinlikler yüklenemedi.'))
      .finally(() => setLoading(false))
  }, [])

  const toggleSave = async (event) => {
    try {
      await removeMyEvent(event.id)
      setEvents((prev) => prev.filter((e) => e.id !== event.id))
    } catch (e) { console.error(e) }
  }

  return (
    <div className="page">
      <div className="container">
        <div className="page-head">
          <p className="section-kicker">Planların</p>
          <h1>Kaydettiğim Etkinlikler</h1>
          <p className="page-sub">Gitmeyi planladığın veya kaydettiğin etkinlikler.</p>
        </div>
        {loading ? <LoadingSkeleton /> : error ? <div className="error-box">{error}</div> : events.length === 0 ? (
          <EmptyState icon="🔖" title="Henüz kaydettiğin etkinlik yok" message="İlginç etkinlikleri kaydederek planını kolayca takip edebilirsin." />
        ) : (
          <div className="events-grid">
            {events.map((ev) => <EventCard key={ev.id} event={ev} onToggleFavorite={() => {}} onToggleSave={toggleSave} showSave />)}
          </div>
        )}
      </div>
    </div>
  )
}
