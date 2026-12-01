import { useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import EventCard from '../components/events/EventCard'
import LoadingSkeleton from '../components/common/LoadingSkeleton'
import EmptyState from '../components/common/EmptyState'
import { getEvents, getCategories } from '../services/events'
import { useEventActions } from '../hooks/useEventActions'

const CITIES = ['', 'İstanbul', 'Ankara', 'İzmir', 'Eskişehir', 'Antalya', 'Bursa']

export default function Events() {
  const [searchParams, setSearchParams] = useSearchParams()
  const [events, setEvents] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [categories, setCategories] = useState([])

  const [q, setQ] = useState(searchParams.get('q') || '')
  const [appliedQ, setAppliedQ] = useState(searchParams.get('q') || '')
  const [city, setCity] = useState(searchParams.get('city') || '')
  const [category, setCategory] = useState(searchParams.get('category') || '')
  const [period, setPeriod] = useState(searchParams.get('period') || '')
  const [selectedDate, setSelectedDate] = useState(searchParams.get('date') || '')
  const [sort, setSort] = useState(searchParams.get('sort') || 'date_asc')
  const [isFree, setIsFree] = useState(searchParams.get('is_free') === 'true')
  const [page, setPage] = useState(Number(searchParams.get('page') || 1))

  const { toggleFavorite } = useEventActions((updater) => {
    setEvents((prev) => typeof updater === 'function' ? updater(prev) : updater)
  })

  useEffect(() => {
    getCategories().then(setCategories).catch(() => {})
  }, [])

  useEffect(() => {
    const load = async () => {
      setLoading(true)
      setError('')
      const params = { page, page_size: 12 }
      if (appliedQ) params.q = appliedQ
      if (city) params.city = city
      if (category) params.category = category
      if (period) params.period = period
      if (selectedDate) {
        params.date_from = selectedDate
        params.date_to = selectedDate
      }
      if (sort) params.sort = sort
      if (isFree) params.is_free = true

      const sp = {}
      Object.entries({ q: appliedQ, city, category, period, date: selectedDate, sort, page: page > 1 ? page : '' })
        .forEach(([k, v]) => { if (v && !(k === 'sort' && v === 'date_asc')) sp[k] = v })
      if (isFree) sp.is_free = 'true'
      setSearchParams(sp)

      try {
        const data = await getEvents(params)
        setEvents(data.items || [])
        setTotal(data.total || 0)
      } catch (e) {
        setError(e?.response?.data?.detail || 'Etkinlikler şu anda yüklenemiyor.')
        setEvents([])
        setTotal(0)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [appliedQ, city, category, period, selectedDate, sort, isFree, page])

  const handleSearch = (e) => {
    e.preventDefault()
    setPage(1)
    setAppliedQ(q)
  }

  const clearFilters = () => {
    setQ(''); setAppliedQ(''); setCity(''); setCategory(''); setPeriod(''); setSelectedDate(''); setSort('date_asc'); setIsFree(false); setPage(1)
  }

  const totalPages = Math.max(1, Math.ceil(total / 12))

  return (
    <div className="page">
      <div className="container">
        <div className="page-head">
          <p className="section-kicker">Keşfet</p>
          <h1>Tüm Etkinlikler</h1>
          <p className="page-sub">Şehrindeki konser, tiyatro, sergi ve daha fazlasını filtrele.</p>
        </div>

        <form className="filters-panel" onSubmit={handleSearch}>
          <div className="filter-row">
            <input className="input" placeholder="Etkinlik, sanatçı veya mekan ara..." value={q} onChange={(e) => setQ(e.target.value)} />
            <button type="submit" className="btn btn-primary">Ara</button>
          </div>
          <div className="filter-row filters-grid">
            <select className="input" value={city} onChange={(e) => { setCity(e.target.value); setPage(1) }}>
              <option value="">Tüm Şehirler</option>
              {CITIES.filter(Boolean).map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
            <select className="input" value={category} onChange={(e) => { setCategory(e.target.value); setPage(1) }}>
              <option value="">Tüm Kategoriler</option>
              {categories.filter(c => c !== 'Ücretsiz').map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
            <select className="input" value={period} onChange={(e) => { setPeriod(e.target.value); setSelectedDate(''); setPage(1) }}>
              <option value="">Tüm Tarihler</option>
              <option value="today">Bugün</option>
              <option value="week">Bu Hafta</option>
              <option value="month">Bu Ay</option>
            </select>
            <input
              className="input"
              type="date"
              value={selectedDate}
              onChange={(e) => { setSelectedDate(e.target.value); setPeriod(''); setPage(1) }}
              aria-label="Belirli bir tarih seç"
            />
            <select className="input" value={sort} onChange={(e) => { setSort(e.target.value); setPage(1) }} aria-label="Sıralama">
              <option value="date_asc">Tarih (artan)</option>
              <option value="date_desc">Tarih (azalan)</option>
              <option value="title_asc">İsim (A-Z)</option>
              <option value="newest">En yeni eklenen</option>
            </select>
            <label className="check-filter">
              <input type="checkbox" checked={isFree} onChange={(e) => { setIsFree(e.target.checked); setPage(1) }} />
              <span>Sadece Ücretsiz</span>
            </label>
            <button type="button" className="btn btn-ghost" onClick={clearFilters}>Temizle</button>
          </div>
        </form>

        {loading ? <LoadingSkeleton /> : error ? (
          <div className="error-box">{error}</div>
        ) : events.length === 0 ? (
          <EmptyState icon="🎫" title="Bu filtrelere uygun etkinlik bulunamadı." message="Farklı bir şehir, kategori veya tarih aralığı deneyebilirsin." />
        ) : (
          <>
            <p className="results-info">{total} etkinlik bulundu</p>
            <div className="events-grid">
              {events.map((ev) => <EventCard key={ev.id} event={ev} onToggleFavorite={toggleFavorite} />)}
            </div>
            {totalPages > 1 && (
              <div className="pagination">
                <button className="btn btn-ghost btn-sm" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>Önceki</button>
                <span>Sayfa {page} / {totalPages}</span>
                <button className="btn btn-ghost btn-sm" disabled={page >= totalPages} onClick={() => setPage(p => p + 1)}>Sonraki</button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
