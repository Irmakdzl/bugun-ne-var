export default function Footer() {
  return (
    <footer className="footer">
      <div className="container footer-inner">
        <div>
          <div className="brand"><span className="brand-mark">◆</span><span>Bugün Ne Var?</span></div>
          <p className="footer-text">Şehrindeki etkinlikleri keşfet, favorilerine ekle, planını yap.</p>
        </div>
        <div className="footer-meta">
          <p>Etkinlik verileri Ticketmaster Discovery API üzerinden sağlanmaktadır.</p>
          <p>Harita verileri © OpenStreetMap katkıda bulunanlar</p>
        </div>
      </div>
    </footer>
  )
}
