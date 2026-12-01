import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import App from './App'
import { AuthProvider } from './context/AuthContext'
import './styles/global.css'
import 'leaflet/dist/leaflet.css'

// GitHub Pages serves the app from /bugun-ne-var/; local dev stays at "/".
const basename = (import.meta.env.BASE_URL || '/').replace(/\/$/, '') || '/'

// Restore deep links captured by the GitHub Pages 404.html fallback.
const savedRedirect = sessionStorage.getItem('bnv:redirect')
if (savedRedirect) {
  sessionStorage.removeItem('bnv:redirect')
  window.history.replaceState(null, '', `${basename}${savedRedirect}`)
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter basename={basename}>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>,
)
