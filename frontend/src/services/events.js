import api from './api'

export const getEvents = (params) => api.get('/api/events', { params }).then(r => r.data)
export const getPopularEvents = (city) => api.get('/api/events/popular', { params: { city } }).then(r => r.data)
export const getUpcomingEvents = (city) => api.get('/api/events/upcoming', { params: { city } }).then(r => r.data)
export const getCategories = () => api.get('/api/events/categories').then(r => r.data)
export const getEvent = (id) => api.get(`/api/events/${id}`).then(r => r.data)

export const getFavorites = () => api.get('/api/favorites').then(r => r.data)
export const addFavorite = (id) => api.post(`/api/favorites/${id}`).then(r => r.data)
export const removeFavorite = (id) => api.delete(`/api/favorites/${id}`).then(r => r.data)

export const getMyEvents = () => api.get('/api/my-events').then(r => r.data)
export const addMyEvent = (id) => api.post(`/api/my-events/${id}`).then(r => r.data)
export const removeMyEvent = (id) => api.delete(`/api/my-events/${id}`).then(r => r.data)

export const getProfile = () => api.get('/api/profile').then(r => r.data)
