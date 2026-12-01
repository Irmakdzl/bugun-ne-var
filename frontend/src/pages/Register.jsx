import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Register() {
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { register } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await register(name, email, password)
      navigate('/')
    } catch (err) {
      setError(err?.response?.data?.detail || 'Kayıt oluşturulamadı.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page auth-page">
      <div className="container auth-container">
        <div className="auth-card">
          <p className="section-kicker">Aramıza Katıl</p>
          <h1>Kayıt Ol</h1>
          <p className="page-sub">Etkinlikleri keşfet, favorilerini kaydet.</p>
          {error && <div className="error-box">{error}</div>}
          <form onSubmit={handleSubmit} className="form">
            <label className="field">
              <span>Ad</span>
              <input className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} placeholder="Adınız" />
            </label>
            <label className="field">
              <span>E-posta</span>
              <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="ornek@email.com" />
            </label>
            <label className="field">
              <span>Şifre</span>
              <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} placeholder="En az 6 karakter" />
            </label>
            <button className="btn btn-primary btn-block" type="submit" disabled={loading}>{loading ? 'Kayıt oluşturuluyor...' : 'Kayıt Ol'}</button>
          </form>
          <p className="auth-alt">Zaten hesabın var mı? <Link to="/login">Giriş yap</Link></p>
        </div>
      </div>
    </div>
  )
}
