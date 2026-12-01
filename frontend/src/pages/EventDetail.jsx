import { useEffect, useState } from 'react'
import { useParams, Link, useNavigate } from 'react-router-dom'
import MapView from '../components/map/MapView'
import { getEvent, addFavorite, removeFavorite, addMyEvent, removeMyEvent } from '../services/events'
import { useAuth } from '../context/AuthContext'

function formatDate(dateStr) {
  if (!dateStr) return 'Tarih belirtilmedi'
  const d = new Date(dateStr + 'T00:00:00')
  return d.toLocaleDateString('tr-TR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
}

export default function EventDetail() {
  const { id } = useParams()
  const [event, setEvent] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const { isAuthenticated } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    setLoading(true)
    getEvent(id)
      .then(setEvent)
      .catch((e) => setError(e?.response?.data?.detail || 'Etkinlik yüklenemedi.'))
      .finally(() => setLoading(false))
  }, [id])

  const requireAuth = () => {
    if (!isAuthenticated) { navigate('/login'); return false }
    return true
  }

  const toggleFav = async () => {
    if (!requireAuth() || !event) return
    try {
      if (event.is_favorite) { await removeFavorite(event.id); setEvent({ ...event, is_favorite: false }) }
      else { await addFavorite(event.id); setEvent({ ...event, is_favorite: true }) }
    } catch (e) { console.error(e) }
  }

  const toggleSave = async () => {
    if (!requireAuth() || !event) return
    try {
      if (event.is_saved) { await removeMyEvent(event.id); setEvent({ ...event, is_saved: false }) }
      else { await addMyEvent(event.id); setEvent({ ...event, is_saved: true }) }
    } catch (e) { console.error(e) }
  }

  if (loading) return <div className="page"><div className="container"><div className="page-loading"><div className="spinner" /></div></div></div>
  if (error || !event) return <div className="page"><div className="container"><div className="error-box">{error || 'Etkinlik bulunamadı.'}</div><Link to="/events" className="btn btn-ghost" style={{marginTop:16}}>Etkinliklere dön</Link></div></div>

  return (
    <div className="page">
      <div className="container">
        <Link to="/events" className="back-link">← Etkinliklere dön</Link>
        <div className="detail-layout">
          <div className="detail-media">
            <img src={event.image_url || 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=1200&q=80'} alt={event.title} onError={(e) => { e.target.src = 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=1200&q=80' }} />
            <div className="detail-badges">
              <span className="event-card-category">{event.category}</span>
              {event.is_free && <span className="event-card-badge">Ücretsiz</span>}
            </div>
          </div>
          <div className="detail-body">
            <h1>{event.title}</h1>
            <p className="detail-desc">{event.description || 'Bu etkinlik için açıklama henüz eklenmemiş.'}</p>

            <div className="detail-info-grid">
              <div className="info-item"><span className="info-label">📅 Tarih</span><span>{formatDate(event.date)}</span></div>
              <div className="info-item"><span className="info-label">🕐 Saat</span><span>{event.time || 'Belirtilmedi'}</span></div>
              <div className="info-item"><span className="info-label">📍 Mekan</span><span>{event.venue || 'Belirtilmedi'}</span></div>
              <div className="info-item"><span className="info-label">🏙️ Şehir</span><span>{event.city}</span></div>
              <div className="info-item"><span className="info-label">📌 Adres</span><span>{event.address || 'Belirtilmedi'}</span></div>
              <div className="info-item"><span className="info-label">💰 Ücret</span><span className={event.is_free ? 'free-text' : ''}>{event.price || 'Belirtilmedi'}</span></div>
              <div className="info-item"><span className="info-label">🏷️ Kategori</span><span>{event.category}</span></div>
              <div className="info-item"><span className="info-label">🔗 Kaynak</span><span>{event.source === 'ticketmaster' ? 'Ticketmaster' : event.source}</span></div>
            </div>

            <div className="detail-actions">
              <button className={`btn ${event.is_favorite ? 'btn-primary' : 'btn-ghost'}`} onClick={toggleFav}>
                {event.is_favorite ? '♥ Favorilerden Çıkar' : '♡ Favorilere Ekle'}
              </button>
              <button className={`btn ${event.is_saved ? 'btn-primary' : 'btn-ghost'}`} onClick={toggleSave}>
                {event.is_saved ? '🔖 Kaydedilenlerden Çıkar' : '🔖 Etkinliği Kaydet'}
              </button>
              {event.source_url && (
                <a href={event.source_url} target="_blank" rel="noreferrer" className="btn btn-ghost">Etkinlik sayfasına git ↗</a>
              )}
            </div>
          </div>
        </div>

        <div className="detail-map-section">
          <h2>Konum</h2>
          {event.latitude != null && event.longitude != null ? (
            <MapView lat={event.latitude} lng={event.longitude} title={event.title} venue={event.venue || event.city} />
          ) : (
            <div className="empty-state small"><p>Bu etkinlik için harita konumu mevcut değil.</p></div>
          )}
        </div>
      </div>
    </div>
  )
}
