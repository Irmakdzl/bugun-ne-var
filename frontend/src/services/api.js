import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      const wasAuthenticated = !!localStorage.getItem('token')
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      if (wasAuthenticated && typeof window !== 'undefined') {
        // Keep React auth state in sync when a token expires mid-session.
        window.dispatchEvent(new Event('auth:unauthorized'))
      }
    }
    return Promise.reject(err)
  }
)

export default api
