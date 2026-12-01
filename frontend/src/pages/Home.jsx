import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import EventCard from '../components/events/EventCard'
import LoadingSkeleton from '../components/common/LoadingSkeleton'
import EmptyState from '../components/common/EmptyState'
import { getEvents, getPopularEvents, getUpcomingEvents } from '../services/events'
import { useEventActions } from '../hooks/useEventActions'

const CITIES = ['İstanbul', 'Ankara', 'İzmir', 'Eskişehir', 'Antalya', 'Bursa']

const CATEGORIES = [
  { name: 'Konser', icon: '🎵' },
  { name: 'Tiyatro', icon: '🎭' },
  { name: 'Sinema', icon: '🎬' },
  { name: 'Sergi', icon: '🖼️' },
  { name: 'Festival', icon: '🎪' },
  { name: 'Atölye', icon: '🛠️' },
  { name: 'Spor', icon: '⚽' },
  { name: 'Diğer', icon: '✨' },
]

function Section({ title, subtitle, events, loading, error, onToggleFavorite, link }) {
  return (
    <section className="section">
      <div className="container">
        <div className="section-head">
          <div>
            <p className="section-kicker">{subtitle}</p>
            <h2>{title}</h2>
          </div>
          {link && <Link to={link} className="btn btn-ghost btn-sm">Tümünü gör</Link>}
        </div>
        {loading ? <LoadingSkeleton count={4} /> : error ? (
          <div className="error-box">{error}</div>
        ) : events.length === 0 ? (
          <EmptyState icon="🎭" title="Etkinlik bulunamadı" message="Bu bölüm için şu anda etkinlik bulunmuyor." />
        ) : (
          <div className="events-grid">
            {events.map((ev) => <EventCard key={ev.id} event={ev} onToggleFavorite={onToggleFavorite} />)}
          </div>
        )}
      </div>
    </section>
  )
}

export default function Home() {
  const [city, setCity] = useState(localStorage.getItem('selectedCity') || 'İstanbul')
  const [searchTerm, setSearchTerm] = useState('')
  const [today, setToday] = useState([])
  const [popular, setPopular] = useState([])
  const [upcoming, setUpcoming] = useState([])
  const [free, setFree] = useState([])
  const [concerts, setConcerts] = useState([])
  const [theater, setTheater] = useState([])
  const [exhibitions, setExhibitions] = useState([])
  const [workshops, setWorkshops] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const navigate = useNavigate()

  const { toggleFavorite: favToday } = useEventActions(setToday)
  const { toggleFavorite: favPopular } = useEventActions(setPopular)
  const { toggleFavorite: favUpcoming } = useEventActions(setUpcoming)
  const { toggleFavorite: favFree } = useEventActions(setFree)
  const { toggleFavorite: favConcerts } = useEventActions(setConcerts)
  const { toggleFavorite: favTheater } = useEventActions(setTheater)
  const { toggleFavorite: favExhibitions } = useEventActions(setExhibitions)
  const { toggleFavorite: favWorkshops } = useEventActions(setWorkshops)

  const load = async (selectedCity) => {
    setLoading(true)
    setError('')
    try {
      const [td, pop, up, fr, co, th, ex, ws] = await Promise.allSettled([
        getEvents({ city: selectedCity, period: 'today', page_size: 4 }),
        getPopularEvents(selectedCity),
        getUpcomingEvents(selectedCity),
        getEvents({ city: selectedCity, is_free: true, page_size: 4 }),
        getEvents({ city: selectedCity, category: 'Konser', page_size: 4 }),
        getEvents({ city: selectedCity, category: 'Tiyatro', page_size: 4 }),
        getEvents({ city: selectedCity, category: 'Sergi', page_size: 4 }),
        getEvents({ city: selectedCity, category: 'Atölye', page_size: 4 }),
      ])
      const getVal = (r, key) => r.status === 'fulfilled' ? (key ? r.value[key] : r.value) : []
      const getErr = (r) => r.status === 'rejected' ? (r.reason?.response?.data?.detail || r.reason?.message) : null

      setToday(getVal(td, 'items'))
      setPopular(getVal(pop))
      setUpcoming(getVal(up))
      setFree(getVal(fr, 'items'))
      setConcerts(getVal(co, 'items'))
      setTheater(getVal(th, 'items'))
      setExhibitions(getVal(ex, 'items'))
      setWorkshops(getVal(ws, 'items'))

      const firstErr = [td, pop, up, fr, co, th, ex, ws].map(getErr).find(Boolean)
      if (firstErr && !getVal(pop).length && !getVal(up).length && !getVal(td).length) setError(firstErr)
    } catch (e) {
      setError(e?.response?.data?.detail || 'Etkinlikler yüklenirken bir hata oluştu.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load(city) }, [city])

  const handleCityChange = (e) => {
    const c = e.target.value
    setCity(c)
    localStorage.setItem('selectedCity', c)
  }

  const handleSearch = (e) => {
    e.preventDefault()
    const term = searchTerm.trim()
    navigate(`/events?city=${encodeURIComponent(city)}${term ? `&q=${encodeURIComponent(term)}` : ''}`)
  }

  const sectionLink = (extra = '') => `/events?city=${encodeURIComponent(city)}${extra}`

  return (
    <div>
      <section className="hero">
        <div className="hero-bg" />
        <div className="container hero-inner">
          <p className="hero-kicker">Şehrin Ritmini Yakala</p>
          <h1>Bugün şehirde ne var?</h1>
          <p className="hero-sub">Şehrindeki etkinlikleri keşfet.</p>
          <form className="hero-search" onSubmit={handleSearch}>
            <label className="hero-label" htmlFor="city-select">Şehir seç</label>
            <div className="hero-controls">
              <select id="city-select" value={city} onChange={handleCityChange} className="city-select">
                {CITIES.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
              <input
                className="input hero-search-input"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Konser, sergi, sanatçı ara..."
                aria-label="Etkinlik ara"
              />
              <button type="submit" className="btn btn-primary">Etkinlikleri Keşfet</button>
            </div>
          </form>
          <div className="hero-stats">
            <div className="stat"><span className="stat-num">{today.length + popular.length + upcoming.length}</span><span className="stat-label">Etkinlik</span></div>
            <div className="stat"><span className="stat-num">{CITIES.length}</span><span className="stat-label">Şehir</span></div>
            <div className="stat"><span className="stat-num">{CATEGORIES.length}</span><span className="stat-label">Kategori</span></div>
          </div>
        </div>
      </section>

      {error && <div className="container"><div className="error-box" style={{marginTop:24}}>{error}</div></div>}

      <section className="section category-section">
        <div className="container">
          <div className="section-head">
            <div>
              <p className="section-kicker">Ne Arıyorsun?</p>
              <h2>Kategoriler</h2>
            </div>
          </div>
          <div className="category-grid">
            {CATEGORIES.map((cat) => (
              <Link key={cat.name} to={sectionLink(`&category=${encodeURIComponent(cat.name)}`)} className="category-tile">
                <span className="category-tile-icon">{cat.icon}</span>
                <span>{cat.name}</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <Section title="Bugünün Etkinlikleri" subtitle="Bugün Ne Var?" events={today} loading={loading} onToggleFavorite={favToday} link={sectionLink('&period=today')} />
      <Section title="Popüler Etkinlikler" subtitle="Öne Çıkanlar" events={popular} loading={loading} onToggleFavorite={favPopular} link={sectionLink()} />
      <Section title="Yaklaşan Etkinlikler" subtitle="Takvimini Planla" events={upcoming} loading={loading} onToggleFavorite={favUpcoming} link={sectionLink('&period=week')} />
      <Section title="Ücretsiz Etkinlikler" subtitle="Bütçe Dostu" events={free} loading={loading} onToggleFavorite={favFree} link={sectionLink('&is_free=true')} />
      <Section title="Konserler" subtitle="Müzik" events={concerts} loading={loading} onToggleFavorite={favConcerts} link={sectionLink('&category=Konser')} />
      <Section title="Tiyatro" subtitle="Sahne" events={theater} loading={loading} onToggleFavorite={favTheater} link={sectionLink('&category=Tiyatro')} />
      <Section title="Sergiler" subtitle="Sanat" events={exhibitions} loading={loading} onToggleFavorite={favExhibitions} link={sectionLink('&category=Sergi')} />
      <Section title="Atölyeler" subtitle="Keşfet & Öğren" events={workshops} loading={loading} onToggleFavorite={favWorkshops} link={sectionLink('&category=Atölye')} />
    </div>
  )
}
