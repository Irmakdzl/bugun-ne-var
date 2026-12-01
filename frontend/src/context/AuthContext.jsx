import { createContext, useContext, useEffect, useState } from 'react'
import api from '../services/api'
import * as local from '../services/localData'

const AuthContext = createContext(null)
const STATIC = local.isStaticMode()

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const token = localStorage.getItem('token')
    if (!token) {
      setLoading(false)
      return
    }
    const restore = STATIC ? local.me() : api.get('/api/auth/me').then((res) => res.data)
    restore
      .then(setUser)
      .catch(() => {
        localStorage.removeItem('token')
        setUser(null)
      })
      .finally(() => setLoading(false))

    const handleUnauthorized = () => setUser(null)
    window.addEventListener('auth:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('auth:unauthorized', handleUnauthorized)
  }, [])

  const login = async (email, password) => {
    if (STATIC) {
      const signedIn = await local.login({ email, password })
      setUser(signedIn)
      return signedIn
    }
    const res = await api.post('/api/auth/login', { email, password })
    localStorage.setItem('token', res.data.access_token)
    const me = await api.get('/api/auth/me')
    setUser(me.data)
    return me.data
  }

  const register = async (name, email, password) => {
    if (STATIC) {
      const created = await local.register({ name, email, password })
      setUser(created)
      return created
    }
    const res = await api.post('/api/auth/register', { name, email, password })
    localStorage.setItem('token', res.data.access_token)
    const me = await api.get('/api/auth/me')
    setUser(me.data)
    return me.data
  }

  const logout = async () => {
    if (STATIC) {
      await local.logout()
      setUser(null)
      return
    }
    // Stateless JWT logout: the client drops the token; the backend endpoint is
    // called best-effort so integrations can hook into it later.
    try {
      await api.post('/api/auth/logout')
    } catch {
      // Ignore network errors — local logout must always succeed.
    }
    localStorage.removeItem('token')
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, isAuthenticated: !!user }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
