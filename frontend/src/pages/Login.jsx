import { useState } from 'react'
import { Link, useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const from = location.state?.from?.pathname || '/'

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(email, password)
      navigate(from, { replace: true })
    } catch (err) {
      setError(err?.response?.data?.detail || 'Giriş yapılamadı. Lütfen bilgilerinizi kontrol edin.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page auth-page">
      <div className="container auth-container">
        <div className="auth-card">
          <p className="section-kicker">Tekrar Hoş Geldin</p>
          <h1>Giriş Yap</h1>
          <p className="page-sub">Favori etkinliklerini yönetmek için giriş yap.</p>
          {error && <div className="error-box">{error}</div>}
          <form onSubmit={handleSubmit} className="form">
            <label className="field">
              <span>E-posta</span>
              <input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required placeholder="ornek@email.com" />
            </label>
            <label className="field">
              <span>Şifre</span>
              <input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required placeholder="Şifreniz" />
            </label>
            <button className="btn btn-primary btn-block" type="submit" disabled={loading}>{loading ? 'Giriş yapılıyor...' : 'Giriş Yap'}</button>
          </form>
          <p className="auth-alt">Hesabın yok mu? <Link to="/register">Kayıt ol</Link></p>
        </div>
      </div>
    </div>
  )
}
