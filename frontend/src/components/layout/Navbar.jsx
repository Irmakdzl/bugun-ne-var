import { useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

export default function Navbar() {
  const { user, isAuthenticated, logout } = useAuth()
  const [open, setOpen] = useState(false)
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    setOpen(false)
    navigate('/')
  }

  const close = () => setOpen(false)

  return (
    <header className="navbar">
      <div className="container nav-inner">
        <Link to="/" className="brand" onClick={close}>
          <span className="brand-mark">◆</span>
          <span>Bugün Ne Var?</span>
        </Link>

        <button className="nav-toggle" onClick={() => setOpen(!open)} aria-label="Menüyü aç/kapat">
          <span /><span /><span />
        </button>

        <nav className={`nav-links ${open ? 'open' : ''}`}>
          <NavLink to="/" onClick={close} end>Ana Sayfa</NavLink>
          <NavLink to="/events" onClick={close}>Etkinlikler</NavLink>
          {isAuthenticated && <NavLink to="/favorites" onClick={close}>Favorilerim</NavLink>}
          {isAuthenticated && <NavLink to="/my-events" onClick={close}>Kaydettiklerim</NavLink>}
          {isAuthenticated ? (
            <>
              <NavLink to="/profile" onClick={close} className="nav-user">Merhaba, {user?.name?.split(' ')[0]}</NavLink>
              <button className="btn btn-ghost btn-sm" onClick={handleLogout}>Çıkış</button>
            </>
          ) : (
            <>
              <NavLink to="/login" onClick={close} className="btn btn-ghost btn-sm">Giriş Yap</NavLink>
              <NavLink to="/register" onClick={close} className="btn btn-primary btn-sm">Kayıt Ol</NavLink>
            </>
          )}
        </nav>
      </div>
    </header>
  )
}
