// Browser-mode data layer for the permanently-free static deployment.
// Real event data is produced at build time by GitHub Actions and stored in
// events.json. User accounts/favorites live in IndexedDB with PBKDF2 hashes —
// no paid server, no backend secret in the bundle.

const DB_NAME = 'bugun_ne_var_local'
const DB_VERSION = 1
const PBKDF2_ITERATIONS = 150000

let dbPromise = null
let eventsCache = null

export const isStaticMode = () => import.meta.env.VITE_STATIC_MODE === 'true'

function apiError(message, status = 400) {
  const err = new Error(message)
  err.response = { status, data: { detail: message } }
  return err
}

function openDB() {
  if (dbPromise) return dbPromise
  dbPromise = new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION)
    request.onupgradeneeded = () => {
      const db = request.result
      if (!db.objectStoreNames.contains('users')) db.createObjectStore('users', { keyPath: 'id' })
      if (!db.objectStoreNames.contains('sessions')) db.createObjectStore('sessions', { keyPath: 'token' })
      if (!db.objectStoreNames.contains('favorites')) db.createObjectStore('favorites', { keyPath: 'key' })
      if (!db.objectStoreNames.contains('saved')) db.createObjectStore('saved', { keyPath: 'key' })
    }
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
  return dbPromise
}

function asPromise(request) {
  return new Promise((resolve, reject) => {
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

async function get(store, key) {
  const db = await openDB()
  return asPromise(db.transaction(store, 'readonly').objectStore(store).get(key))
}

async function getAll(store) {
  const db = await openDB()
  return asPromise(db.transaction(store, 'readonly').objectStore(store).getAll())
}

async function put(store, value) {
  const db = await openDB()
  return asPromise(db.transaction(store, 'readwrite').objectStore(store).put(value))
}

async function remove(store, key) {
  const db = await openDB()
  return asPromise(db.transaction(store, 'readwrite').objectStore(store).delete(key))
}

function toBase64(buffer) {
  return btoa(String.fromCharCode(...new Uint8Array(buffer)))
}

function fromBase64(value) {
  return Uint8Array.from(atob(value), (c) => c.charCodeAt(0)).buffer
}

function randomId() {
  return globalThis.crypto?.randomUUID?.() || `${Date.now()}-${Math.random().toString(36).slice(2)}`
}

async function deriveHash(password, salt) {
  const key = await crypto.subtle.importKey(
    'raw', new TextEncoder().encode(password), 'PBKDF2', false, ['deriveBits']
  )
  const bits = await crypto.subtle.deriveBits({
    name: 'PBKDF2', salt: fromBase64(salt), iterations: PBKDF2_ITERATIONS, hash: 'SHA-256',
  }, key, 256)
  return toBase64(bits)
}

async function findUserByEmail(email) {
  const normalized = String(email || '').trim().toLocaleLowerCase('tr-TR')
  const users = await getAll('users')
  return users.find((u) => u.email === normalized) || null
}

async function currentUser() {
  const token = localStorage.getItem('token')
  if (!token) return null
  const session = await get('sessions', token)
  if (!session) {
    localStorage.removeItem('token')
    return null
  }
  return get('users', session.user_id) || null
}

async function requireUser() {
  const user = await currentUser()
  if (!user) throw apiError('Oturum süresi doldu. Lütfen tekrar giriş yapın.', 401)
  return user
}

async function createSession(userId) {
  const token = randomId()
  await put('sessions', { token, user_id: userId, created_at: new Date().toISOString() })
  localStorage.setItem('token', token)
  return token
}

// --- Auth -----------------------------------------------------------------

export async function register({ name, email, password }) {
  const cleanName = String(name || '').trim()
  const cleanEmail = String(email || '').trim().toLocaleLowerCase('tr-TR')
  if (cleanName.length < 2) throw apiError('Ad en az 2 karakter olmalıdır.', 422)
  if (!/^\S+@\S+\.\S+$/.test(cleanEmail)) throw apiError('Geçerli bir e-posta adresi girin.', 422)
  if (!password || password.length < 6) throw apiError('Şifre en az 6 karakter olmalıdır.', 422)
  if (await findUserByEmail(cleanEmail)) throw apiError('Bu e-posta adresi zaten kayıtlı.', 400)

  const salt = toBase64(crypto.getRandomValues(new Uint8Array(16)).buffer)
  const user = {
    id: randomId(), name: cleanName, email: cleanEmail, salt,
    password_hash: await deriveHash(password, salt), created_at: new Date().toISOString(),
  }
  await put('users', user)
  await createSession(user.id)
  return { id: user.id, name: user.name, email: user.email }
}

export async function login({ email, password }) {
  const user = await findUserByEmail(email)
  if (!user || !password) throw apiError('E-posta veya şifre hatalı.', 401)
  const candidate = await deriveHash(password, user.salt)
  if (candidate !== user.password_hash) throw apiError('E-posta veya şifre hatalı.', 401)
  await createSession(user.id)
  return { id: user.id, name: user.name, email: user.email }
}

export async function me() {
  const user = await requireUser()
  return { id: user.id, name: user.name, email: user.email }
}

export async function logout() {
  const token = localStorage.getItem('token')
  if (token) await remove('sessions', token)
  localStorage.removeItem('token')
  return { ok: true }
}

// --- Events ----------------------------------------------------------------

async function loadEvents() {
  if (eventsCache) return eventsCache
  const base = import.meta.env.BASE_URL || '/'
  const response = await fetch(`${base}events.json`, { cache: 'no-cache' })
  if (!response.ok) throw apiError('Canlı etkinlik verisi yüklenemedi.', 503)
  const data = await response.json()
  if (data.error && !(data.items || []).length) throw apiError(data.error, 503)
  eventsCache = data
  return data
}

async function annotate(event, user) {
  if (!user) return { ...event, is_favorite: false, is_saved: false }
  const fav = await get('favorites', `${user.id}:${event.id}`)
  const saved = await get('saved', `${user.id}:${event.id}`)
  return { ...event, is_favorite: !!fav, is_saved: !!saved }
}

function dateOnly(value) {
  if (!value) return null
  return String(value).slice(0, 10)
}

function matchesPeriod(value, period) {
  if (!period) return true
  const raw = dateOnly(value)
  if (!raw) return period !== 'today'
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const d = new Date(`${raw}T00:00:00`)
  const diff = Math.round((d - today) / 86400000)
  if (period === 'today') return diff === 0
  if (period === 'week') return diff >= 0 && diff <= 7
  if (period === 'month') return d.getFullYear() === today.getFullYear() && d.getMonth() === today.getMonth()
  return true
}

function normalizeText(value) {
  return String(value || '').toLocaleLowerCase('tr-TR')
}

function applyFilters(items, params = {}) {
  const q = normalizeText(params.q).trim()
  const city = normalizeText(params.city).trim()
  const category = normalizeText(params.category).trim()
  const isFree = params.is_free === true || params.is_free === 'true'
  const period = params.period || ''
  const dateFrom = dateOnly(params.date_from)
  const dateTo = dateOnly(params.date_to)

  let result = (items || []).filter((event) => {
    if (city && normalizeText(event.city) !== city) return false
    if (category && normalizeText(event.category) !== category) return false
    if (isFree && !event.is_free) return false
    if (!matchesPeriod(event.date, period)) return false
    if (dateFrom && (!event.date || dateOnly(event.date) < dateFrom)) return false
    if (dateTo && (!event.date || dateOnly(event.date) > dateTo)) return false
    if (q) {
      const haystack = normalizeText(`${event.title} ${event.description || ''} ${event.category} ${event.city} ${event.venue || ''}`)
      if (!haystack.includes(q)) return false
    }
    return true
  })

  const sort = params.sort || 'date_asc'
  result = [...result].sort((a, b) => {
    if (sort === 'title_asc') return String(a.title).localeCompare(String(b.title), 'tr')
    if (sort === 'newest') return Number(b.id) - Number(a.id)
    const da = dateOnly(a.date)
    const db = dateOnly(b.date)
    if (!da && !db) return 0
    if (!da) return 1
    if (!db) return -1
    const cmp = da.localeCompare(db)
    if (sort === 'date_desc') return -cmp
    return cmp
  })

  return result
}

async function decorate(items, user) {
  const out = []
  for (const item of items) out.push(await annotate(item, user))
  return out
}

function slicePage(items, params) {
  const page = Math.max(1, Number(params.page) || 1)
  const pageSize = Math.max(1, Number(params.page_size) || 12)
  return items.slice((page - 1) * pageSize, page * pageSize)
}

export async function getEvents(params = {}) {
  const data = await loadEvents()
  const user = await currentUser()
  const filtered = applyFilters(data.items, params)
  const page = Math.max(1, Number(params.page) || 1)
  const pageSize = Math.max(1, Number(params.page_size) || 12)
  return {
    items: await decorate(slicePage(filtered, { ...params, page, page_size: pageSize }), user),
    total: filtered.length, page, page_size: pageSize,
  }
}

export async function getEvent(id) {
  const data = await loadEvents()
  const event = data.items.find((e) => String(e.id) === String(id))
  if (!event) throw apiError('Etkinlik bulunamadı.', 404)
  return annotate(event, await currentUser())
}

export async function getPopularEvents(city) {
  const data = await loadEvents()
  const user = await currentUser()
  const filtered = applyFilters(data.items, { city, sort: 'date_asc', page_size: 8 }).slice(0, 8)
  if (!filtered.length && data.error) throw apiError(data.error, 503)
  return decorate(filtered, user)
}

export async function getUpcomingEvents(city) {
  const data = await loadEvents()
  const user = await currentUser()
  const today = new Date().toISOString().slice(0, 10)
  const filtered = applyFilters(data.items, { city, date_from: today, sort: 'date_asc' }).slice(0, 8)
  if (!filtered.length && data.error) throw apiError(data.error, 503)
  return decorate(filtered, user)
}

export async function getCategories() {
  const defaults = ['Konser', 'Tiyatro', 'Sinema', 'Sergi', 'Festival', 'Atölye', 'Spor', 'Ücretsiz']
  try {
    const data = await loadEvents()
    const found = [...new Set((data.items || []).map((e) => e.category).filter(Boolean))]
    for (const d of defaults) if (!found.includes(d)) found.push(d)
    return found
  } catch {
    return defaults
  }
}

// --- Favorites / saved -----------------------------------------------------

function keyFor(userId, eventId) {
  return `${userId}:${eventId}`
}

async function findEvent(eventId) {
  const data = await loadEvents()
  const event = data.items.find((e) => String(e.id) === String(eventId))
  if (!event) throw apiError('Etkinlik bulunamadı.', 404)
  return event
}

async function listStore(store) {
  const user = await requireUser()
  const rows = (await getAll(store)).filter((r) => r.user_id === user.id)
  rows.sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))
  const data = await loadEvents()
  const byId = new Map(data.items.map((e) => [String(e.id), e]))
  const out = []
  for (const row of rows) {
    const event = byId.get(String(row.event_id))
    if (event) out.push(await annotate(event, user))
  }
  return out
}

async function addToStore(store, eventId) {
  const user = await requireUser()
  const event = await findEvent(eventId)
  await put(store, { key: keyFor(user.id, event.id), user_id: user.id, event_id: event.id, created_at: new Date().toISOString() })
  return annotate(event, user)
}

async function removeFromStore(store, eventId) {
  const user = await requireUser()
  await remove(store, keyFor(user.id, eventId))
  return { ok: true }
}

export const getFavorites = () => listStore('favorites')
export const addFavorite = (id) => addToStore('favorites', id)
export const removeFavorite = (id) => removeFromStore('favorites', id)
export const getMyEvents = () => listStore('saved')
export const addMyEvent = (id) => addToStore('saved', id)
export const removeMyEvent = (id) => removeFromStore('saved', id)

export async function getProfile() {
  const user = await requireUser()
  const favorites = (await getAll('favorites')).filter((r) => r.user_id === user.id).length
  const saved = (await getAll('saved')).filter((r) => r.user_id === user.id).length
  return { id: user.id, name: user.name, email: user.email, favorites_count: favorites, saved_events_count: saved }
}
