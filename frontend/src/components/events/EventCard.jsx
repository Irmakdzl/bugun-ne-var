import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

function formatDate(dateStr) {
  if (!dateStr) return 'Tarih belirtilmedi'
  const d = new Date(dateStr + 'T00:00:00')
  return d.toLocaleDateString('tr-TR', { day: 'numeric', month: 'long' })
}

export default function EventCard({ event, onToggleFavorite, onToggleSave, showSave = false }) {
  const { isAuthenticated } = useAuth()
  const navigate = useNavigate()

  const handleFav = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (!isAuthenticated) {
      navigate('/login')
      return
    }
    onToggleFavorite?.(event)
  }

  const handleSave = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (!isAuthenticated) {
      navigate('/login')
      return
    }
    onToggleSave?.(event)
  }

  return (
    <article className="event-card">
      <Link to={`/events/${event.id}`} className="event-card-image-wrap">
        <img
          src={event.image_url || 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=800&q=80'}
          alt={event.title}
          className="event-card-image"
          loading="lazy"
          onError={(e) => { e.target.src = 'https://images.unsplash.com/photo-1492684223066-81342ee5ff30?w=800&q=80' }}
        />
        <span className="event-card-category">{event.category}</span>
        {event.is_free && <span className="event-card-badge">Ücretsiz</span>}
      </Link>
      <div className="event-card-body">
        <div className="event-card-meta">
          <span>📅 {formatDate(event.date)}</span>
          {event.time && <span>🕐 {event.time}</span>}
        </div>
        <Link to={`/events/${event.id}`} className="event-card-title">{event.title}</Link>
        <p className="event-card-venue">📍 {event.venue || event.city}{event.city ? `, ${event.city}` : ''}</p>
        <div className="event-card-footer">
          <span className={`event-price ${event.is_free ? 'free' : ''}`}>{event.price || 'Fiyat bilgisi yok'}</span>
          <div className="event-card-actions">
            {showSave && (
              <button className={`icon-btn ${event.is_saved ? 'active' : ''}`} onClick={handleSave} title={event.is_saved ? 'Kaydedilenlerden çıkar' : 'Kaydet'}>
                {event.is_saved ? '🔖' : '🏷️'}
              </button>
            )}
            <button className={`icon-btn fav-btn ${event.is_favorite ? 'active' : ''}`} onClick={handleFav} title={event.is_favorite ? 'Favorilerden çıkar' : 'Favorilere ekle'}>
              {event.is_favorite ? '♥' : '♡'}
            </button>
          </div>
        </div>
      </div>
    </article>
  )
}
