import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import EventCard from '../components/events/EventCard'
import LoadingSkeleton from '../components/common/LoadingSkeleton'
import EmptyState from '../components/common/EmptyState'
import { getProfile, getFavorites, removeFavorite, addFavorite } from '../services/events'
import { useAuth } from '../context/AuthContext'

export default function Profile() {
  const { user, logout } = useAuth()
  const [profile, setProfile] = useState(null)
  const [favorites, setFavorites] = useState([])
  const [loading, setLoading] = useState(true)
  const [favLoading, setFavLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    getProfile()
      .then(setProfile)
      .catch((e) => setError(e?.response?.data?.detail || 'Profil yüklenemedi.'))
      .finally(() => setLoading(false))

    getFavorites()
      .then(setFavorites)
      .catch(() => setFavorites([]))
      .finally(() => setFavLoading(false))
  }, [])

  const toggleFavorite = async (event) => {
    try {
      if (event.is_favorite) {
        await removeFavorite(event.id)
        setFavorites((prev) => prev.filter((e) => e.id !== event.id))
        setProfile((prev) => prev ? { ...prev, favorites_count: Math.max(0, prev.favorites_count - 1) } : prev)
      } else {
        const updated = await addFavorite(event.id)
        setFavorites((prev) => [updated, ...prev])
        setProfile((prev) => prev ? { ...prev, favorites_count: prev.favorites_count + 1 } : prev)
      }
    } catch (e) {
      console.error(e)
    }
  }

  if (loading) return <div className="page"><div className="container"><div className="page-loading"><div className="spinner" /></div></div></div>

  return (
    <div className="page">
      <div className="container">
        <div className="profile-layout">
          <div className="profile-card">
            <div className="profile-avatar">{(profile?.name || user?.name || 'U').charAt(0).toUpperCase()}</div>
            <p className="section-kicker">Profilim</p>
            <h1>{profile?.name || user?.name}</h1>
            <p className="profile-email">{profile?.email || user?.email}</p>
            {error && <div className="error-box">{error}</div>}

            <div className="profile-stats">
              <div className="profile-stat">
                <span className="profile-stat-num">{profile?.favorites_count ?? 0}</span>
                <span className="profile-stat-label">Favori Etkinlik</span>
              </div>
              <div className="profile-stat">
                <span className="profile-stat-num">{profile?.saved_events_count ?? 0}</span>
                <span className="profile-stat-label">Kaydedilen Etkinlik</span>
              </div>
            </div>

            <p className="profile-account-info">Hesap bilgileri · JWT ile korumalı oturum</p>

            <div className="profile-actions">
              <Link to="/favorites" className="btn btn-primary">Favorilerim</Link>
              <Link to="/my-events" className="btn btn-ghost">Kaydettiklerim</Link>
              <button className="btn btn-ghost" onClick={logout}>Çıkış Yap</button>
            </div>
          </div>
        </div>

        <section className="section">
          <div className="section-head">
            <div>
              <p className="section-kicker">Senin Seçtiklerin</p>
              <h2>Favori Etkinliklerim</h2>
            </div>
            <Link to="/favorites" className="btn btn-ghost btn-sm">Tümünü gör</Link>
          </div>
          {favLoading ? <LoadingSkeleton count={4} /> : favorites.length === 0 ? (
            <EmptyState icon="♡" title="Henüz favori etkinliğin yok" message="Şehrinde keşfedilecek çok şey var. Beğendiğin etkinlikleri kalp ikonuyla kaydedebilirsin." />
          ) : (
            <div className="events-grid">
              {favorites.slice(0, 8).map((ev) => (
                <EventCard key={ev.id} event={ev} onToggleFavorite={toggleFavorite} />
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  )
}
