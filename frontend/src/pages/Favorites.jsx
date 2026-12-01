import { useEffect, useState } from 'react'
import EventCard from '../components/events/EventCard'
import LoadingSkeleton from '../components/common/LoadingSkeleton'
import EmptyState from '../components/common/EmptyState'
import { getFavorites, removeFavorite, addFavorite } from '../services/events'

export default function Favorites() {
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const load = async () => {
    setLoading(true)
    try {
      const data = await getFavorites()
      setEvents(data)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Favoriler yüklenemedi.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  const toggleFavorite = async (event) => {
    try {
      if (event.is_favorite) {
        await removeFavorite(event.id)
        setEvents((prev) => prev.filter((e) => e.id !== event.id))
      } else {
        const updated = await addFavorite(event.id)
        setEvents((prev) => [updated, ...prev])
      }
    } catch (e) { console.error(e) }
  }

  return (
    <div className="page">
      <div className="container">
        <div className="page-head">
          <p className="section-kicker">Senin Seçtiklerin</p>
          <h1>Favori Etkinliklerin</h1>
          <p className="page-sub">Beğendiğin etkinlikleri burada bulabilirsin.</p>
        </div>
        {loading ? <LoadingSkeleton /> : error ? <div className="error-box">{error}</div> : events.length === 0 ? (
          <EmptyState icon="♡" title="Henüz favori etkinliğin yok" message="Şehrinde keşfedilecek çok şey var. Beğendiğin etkinlikleri kalp ikonuyla kaydedebilirsin." />
        ) : (
          <div className="events-grid">
            {events.map((ev) => <EventCard key={ev.id} event={ev} onToggleFavorite={toggleFavorite} />)}
          </div>
        )}
      </div>
    </div>
  )
}
