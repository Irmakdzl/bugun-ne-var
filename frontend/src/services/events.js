import api from './api'
import * as local from './localData'

const STATIC = local.isStaticMode()

export const getEvents = (params) => STATIC ? local.getEvents(params) : api.get('/api/events', { params }).then(r => r.data)
export const getPopularEvents = (city) => STATIC ? local.getPopularEvents(city) : api.get('/api/events/popular', { params: { city } }).then(r => r.data)
export const getUpcomingEvents = (city) => STATIC ? local.getUpcomingEvents(city) : api.get('/api/events/upcoming', { params: { city } }).then(r => r.data)
export const getCategories = () => STATIC ? local.getCategories() : api.get('/api/events/categories').then(r => r.data)
export const getEvent = (id) => STATIC ? local.getEvent(id) : api.get(`/api/events/${id}`).then(r => r.data)

export const getFavorites = () => STATIC ? local.getFavorites() : api.get('/api/favorites').then(r => r.data)
export const addFavorite = (id) => STATIC ? local.addFavorite(id) : api.post(`/api/favorites/${id}`).then(r => r.data)
export const removeFavorite = (id) => STATIC ? local.removeFavorite(id) : api.delete(`/api/favorites/${id}`).then(r => r.data)

export const getMyEvents = () => STATIC ? local.getMyEvents() : api.get('/api/my-events').then(r => r.data)
export const addMyEvent = (id) => STATIC ? local.addMyEvent(id) : api.post(`/api/my-events/${id}`).then(r => r.data)
export const removeMyEvent = (id) => STATIC ? local.removeMyEvent(id) : api.delete(`/api/my-events/${id}`).then(r => r.data)

export const getProfile = () => STATIC ? local.getProfile() : api.get('/api/profile').then(r => r.data)
