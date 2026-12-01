# Bugün Ne Var?

Şehrindeki güncel etkinlikleri — konser, tiyatro, sinema, sergi, festival, atölye, spor ve diğer kültür/sanat etkinliklerini — tek bir yerden keşfetmeni sağlayan full-stack web uygulaması.

Etkinlikler **Ticketmaster Discovery API** üzerinden gerçek zamanlı alınır; backend’de uygulamanın kendi `Event` modeline dönüştürülür, veritabanına yazılır ve TTL ile cache’lenir. Arayüzde statik/demo etkinlik gösterilmez: API anahtarı tanımlı değilse kullanıcıya açıklayıcı bir hata mesajı gösterilir.

---

## Özellikler

- **Dinamik etkinlik akışı:** React → FastAPI → Ticketmaster API → veri dönüştürme → SQLite/DB cache → React.
- **Ana sayfa:** şehir seçimi, hero arama kutusu, bugünün etkinlikleri, popüler/yaklaşan etkinlikler, ücretsiz etkinlikler ve kategori kartları.
- **`/events`:** metin arama, şehir, kategori, tarih aralığı/belirli gün, “bugün/hafta/ay”, sadece ücretsiz filtresi ve sıralama (tarih artan/azalan, isim, en yeni). Filtreler backend’de uygulanır; URL ile paylaşılabilir.
- **`/events/:id`:** görsel, açıklama, tarih/saat, kategori, mekan/adres, ücret, harita, kaynak ve resmi etkinlik linki.
- **Kullanıcı sistemi:** kayıt, giriş, JWT oturum, sayfa yenilemede oturum doğrulaması, güvenli logout.
- **Favoriler:** kullanıcı bazlı `♡ / ♥` favori ekleme/çıkarma; kullanıcılar aynı etkinliği bağımsız favorileyebilir.
- **Kaydedilen etkinlikler:** ayrı bir “Kaydettiklerim” listesi.
- **Profil:** ad, e-posta, favori/kayıt sayaçları ve favori etkinlik listesi.
- **Harita:** Leaflet + OpenStreetMap (Google Maps kullanılmaz). Koordinat yoksa bilinen şehir merkezi koordinatı fallback’i kullanılır; bu konum bilgisi şehir merkezini temsil eder, etkinlik konumu olarak uydurulmaz.
- **UI/UX:** modern koyu tema, görsel ağırlıklı kartlar, loading skeleton, kullanıcı dostu hata ve boş durum mesajları, mobil/tablet/masaüstü uyumu.
- **Güvenlik:** API key ve `SECRET_KEY` yalnızca backend `.env` dosyasında; kaynak koda gizli anahtar yazılmaz. Şifreler bcrypt ile hash’lenir. Kullanıcıya özel endpointler backend’de JWT ile korunur. CORS yapılandırılmıştır.

---

## Kullanılan Teknolojiler

| Katman | Teknoloji |
| --- | --- |
| Frontend | React 18, Vite 6, React Router 6, Axios |
| Harita | Leaflet, React-Leaflet, OpenStreetMap |
| Backend | Python 3, FastAPI, Uvicorn |
| Veritabanı | SQLAlchemy 2.0, SQLite (varsayılan) / PostgreSQL (opsiyonel) |
| Auth | JWT (`python-jose`), bcrypt (`passlib`) |
| Doğrulama | Pydantic 2, pydantic-settings |
| HTTP | `httpx` |
| Test | pytest, FastAPI TestClient |

---

## Proje Mimari

```
frontend/ (React + Vite)
   │  HTTP / JSON + Bearer JWT
   ▼
backend/ (FastAPI)
   │  Ticketmaster Discovery API v2  (httpx, backend-only API key)
   ▼
normalize → Event modeli → SQLite / api_cache (TTL) → JSON response
```

Dizin yapısı:

```
bugun-ne-var/
├── backend/
│   ├── app/
│   │   ├── core/       # config, security, JWT bağımlılıkları
│   │   ├── db/         # SQLAlchemy engine / session
│   │   ├── models/     # User, Event, Favorite, SavedEvent, ApiCache
│   │   ├── routers/    # auth, events, favorites, my_events, profile
│   │   ├── schemas/    # Pydantic request/response modelleri
│   │   └── services/   # Ticketmaster entegrasyonu + cache servisi
│   ├── tests/          # pytest test suite
│   ├── requirements.txt
│   └── .env            # yerel, gitignore edilir
├── frontend/
│   ├── src/
│   │   ├── components/ # EventCard, MapView, ortak bileşenler
│   │   ├── context/    # AuthContext
│   │   ├── hooks/      # useEventActions
│   │   ├── pages/      # Home, Events, EventDetail, Login, Register,
│   │   │               # Favorites, MyEvents, Profile
│   │   └── services/   # api.js (Axios), events.js
│   └── package.json
├── .env.example
├── .gitignore
└── README.md
```

---

## Kurulum

Gereksinimler: **Python 3.10+**, **Node.js 18+**, ücretsiz bir **Ticketmaster API key**.

```bash
git clone <repository-url>
cd bugun-ne-var
```

### Backend

```bash
cd backend
python -m venv .venv

# Windows
.\.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
cp ..\.env.example .env      # Windows: copy ..\.env.example .env
```

`.env` dosyasında en azından `TICKETMASTER_API_KEY` değerini gerçek anahtarınla değiştir. `SECRET_KEY` placeholder olarak bırakıldığında geliştirme ortamında otomatik olarak gitignore edilmiş `backend/.dev_secret_key` dosyasına rastgele bir anahtar yazılır; production’da gerçek bir `SECRET_KEY` zorunludur.

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API: `http://127.0.0.1:8000` · Swagger: `http://127.0.0.1:8000/docs` · Sağlık: `/api/health`

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Uygulama: `http://localhost:5173`. Vite proxy `/api` isteklerini `http://localhost:8000` adresine yönlendirir (bkz. `frontend/vite.config.js`). Farklı bir backend adresi için `frontend/.env` dosyasında `VITE_API_URL` tanımlayabilirsin.

Prodüksiyon derlemesi:

```bash
npm run build
npm run preview
```

---

## Environment Variables

Root `.env.example` dosyasını `backend/.env` olarak kopyala. **Gerçek değerleri asla commit etme.**

| Değişken | Açıklama | Varsayılan |
| --- | --- | --- |
| `APP_NAME` | Uygulama adı | `BugunNeVar` |
| `APP_ENV` | `development` / `production` | `development` |
| `SECRET_KEY` | JWT imzalama anahtarı (production’da zorunlu) | dev’de otomatik üretilir |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token ömrü | `10080` (7 gün) |
| `DATABASE_URL` | SQLAlchemy bağlantı adresi | `sqlite:///./bugun_ne_var.db` |
| `TICKETMASTER_API_KEY` | Ticketmaster API anahtarı | boş → 503 + açıklayıcı mesaj |
| `TICKETMASTER_BASE_URL` | Discovery API v2 adresi | resmi Ticketmaster URL’i |
| `FRONTEND_ORIGINS` | Virgülle ayrılmış CORS origin’leri | `http://localhost:5173,...` |
| `EVENTS_CACHE_TTL_SECONDS` | Etkinlik sorgu cache süresi | `600` |
| `GEOCODE_CACHE_TTL_SECONDS` | Geocode cache süresi | `86400` |

Placeholder değerler (`your_api_key_here`, `your_secret_key_here`, `change-me-in-production`) tanımlı sayılmaz; API key placeholder ise “anahtar yok” olarak ele alınır.

### Ticketmaster API kurulumu

1. [Ticketmaster Developer Portal](https://developer.ticketmaster.com/) adresinden ücretsiz hesap aç ve bir API key oluştur.
2. `backend/.env` dosyasında `TICKETMASTER_API_KEY=gercek_anahtarin` satırını güncelle.
3. Backend’i yeniden başlat (settings import sırasında okunur).
4. `/api/events?city=İstanbul` çağrısı gerçek veri döndürmelidir.

Anahtar yoksa uygulama çalışmaya devam eder; ancak etkinlik endpoint’leri `503` döner ve arayüz “API anahtarı tanımlı değil” mesajını gösterir. Sahte etkinlikler gerçek veri gibi sunulmaz.

Ticketmaster’da ücretsiz etkinlikler çoğu zaman `priceRanges` alanını içermez. Bu durumda yalnızca kaynak metinde “ücretsiz / free admission / free entry” geçiyorsa `is_free=true` işaretlenir; aksi halde fiyat “Fiyat bilgisi yok” olarak gösterilir.

API istekleri `EVENTS_CACHE_TTL_SECONDS` süresince DB tabanlı `api_cache` tablosunda tutulur; cache anahtarı API anahtarının fingerprint’ini de içerir. Böylece aynı sorgu için Ticketmaster’a tekrar tekrar istek atılmaz.

### Veritabanı

Varsayılan olarak `backend/bugun_ne_var.db` SQLite dosyası kullanılır ve tablolar uygulama açılışında otomatik oluşturulur. Ayrı bir migration aracı gerekmez.

PostgreSQL kullanmak için `psycopg2-binary` requirements’ta dahildir; `DATABASE_URL` değerini `postgresql://kullanici:sifre@host:5432/veritabani` biçiminde ayarla. `.db`, `.sqlite` dosyaları gitignore kapsamındadır.

---

## Kullanım

1. Ana sayfadan şehir seç, istersen arama kutusuna bir sanatçı/etkinlik adı yaz ve **Etkinlikleri Keşfet**’e bas.
2. Kategori kartlarıyla hızlıca filtrele; “Tümünü gör” bağlantıları `/events` sayfasına hazır filtrelerle götürür.
3. `/events` sayfasında arama, şehir, kategori, tarih, sıralama ve ücretsiz filtrelerini birleştir.
4. Bir etkinliğe tıkla; detay sayfasında haritayı gör, resmi etkinlik sayfasına git.
5. Giriş yaptıktan sonra kalp ikonuyla favorilere ekle, yer imi ikonuyla kaydet.
6. `/profile` sayfasından istatistiklerini ve favorilerini takip et.

### Authentication

- `POST /api/auth/register` → ad, e-posta, şifre ile kayıt ve JWT döner.
- `POST /api/auth/login` → e-posta/şifre ile JWT döner.
- `GET /api/auth/me` → token’daki kullanıcıyı döner (sayfa yenilemede oturum kontrolü).
- `POST /api/auth/logout` → istemci token’ı siler; endpoint best-effort çağrılır (JWT stateless).
- Token localStorage’da tutulur, her istekte `Authorization: Bearer <token>` olarak gönderilir. Süresi dolan token otomatik temizlenir ve React oturum durumu güncellenir.
- Favoriler, kaydedilenler ve profil endpointleri `get_current_user` bağımlılığıyla korunur; yetkisiz istek `401` döner.

### API Endpointleri

| Method | Path | Açıklama |
| --- | --- | --- |
| GET | `/api/health` | Sağlık kontrolü |
| POST | `/api/auth/register` | Kayıt ol, JWT döner |
| POST | `/api/auth/login` | Giriş yap, JWT döner |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/auth/me` | Oturumdaki kullanıcı |
| GET | `/api/events` | Filtreli/sıralı etkinlik listesi |
| GET | `/api/events/popular` | Popüler etkinlikler |
| GET | `/api/events/upcoming` | Yaklaşan etkinlikler |
| GET | `/api/events/categories` | Kategori listesi |
| GET | `/api/events/{id}` | Etkinlik detayı |
| GET | `/api/favorites` | Kullanıcının favorileri |
| POST | `/api/favorites/{id}` | Favoriye ekle |
| DELETE | `/api/favorites/{id}` | Favoriden çıkar |
| GET | `/api/my-events` | Kaydedilen etkinlikler |
| POST | `/api/my-events/{id}` | Etkinliği kaydet |
| DELETE | `/api/my-events/{id}` | Kaydı sil |
| GET | `/api/profile` | Profil ve sayaçlar |

`/api/events` query parametreleri: `city`, `q`, `category`, `is_free`, `period` (`today`/`week`/`month`), `date_from`, `date_to`, `sort` (`date_asc`/`date_desc`/`title_asc`/`newest`), `page`, `page_size`.

Tam interaktif dokümantasyon: `http://127.0.0.1:8000/docs`.

---

## Test

```bash
cd backend
.\.venv\Scripts\python -m pytest tests -q
```

Suite; health, kayıt/giriş/JWT, şifre hash’leme, yetkisiz erişim, logout, filtre/sıralama/sayfalama, kullanıcı bazlı favori izolasyonu, kaydedilen etkinlikler, profil sayaçları, Ticketmaster payload dönüşümü, şehir merkezi fallback’i, cache davranışı ve API anahtarı yokken dönen hatayı kapsar.

Frontend prodüksiyon derlemesi:

```bash
cd frontend
npm run build
```

---

## GitHub Kurulumu

Depo zaten gitignore kurallarıyla hazırdır: `.env`, `.venv`, `node_modules`, `dist`, `__pycache__`, `*.db`, log dosyaları ve `.dev_secret_key` asla track edilmez. `.env.example` placeholder değerlerle commit edilir.

Yeni bir public repository yayınlamak için:

```bash
cd bugun-ne-var
git init
git add .
git commit -m "Initial commit: Bugün Ne Var?"
git remote add origin https://github.com/<kullanici>/bugun-ne-var.git
git branch -M main
git push -u origin main
```

Push öncesi kontrol:

```bash
git status --short
git check-ignore -v backend/.env backend/.dev_secret_key frontend/node_modules frontend/dist backend/test_bugun_ne_var.db
```

Çıktıda gerçek API key veya `SECRET_KEY` içeren bir dosya görünmemelidir.

---

## Ücretsiz Canlı Yayın (GitHub Pages)

Canlı site: **https://irmakdzl.github.io/bugun-ne-var/**

Bu yayın tamamen ücretsizdir: GitHub Pages (kredi kartı yok, sürekli ücretsiz), GitHub Actions (public repo için ücretsiz) ve resmî belediye/kültür portallarının anahtarsız açık veri API’leri kullanılır. Ücretli hosting, ücretli veritabanı veya deneme süresi olan servis yoktur.

`.github/workflows/deploy-pages.yml` iş akışı günde dört kez ve her `main` push’unda:

1. Anahtar gerektirmeyen resmî kaynaklardan güncel etkinlikleri çeker:
   - İstanbul Kültür Sanat Portalı (`kultur.istanbul`) REST API,
   - Ankara Kültür Sanat Portalı (`kultursanat.ankara.bel.tr`),
   - Antalya Büyükşehir Belediyesi Etkinlikler API’si,
   - İzmir Büyükşehir Belediyesi Açık Veri API’si,
   - Bursa Büyükşehir Belediyesi Açık Veri API’si.
2. `TICKETMASTER_API_KEY` repository secret’ı eklenmişse Ticketmaster verisini de ekler; eklenmemişse bu adımı atlar (secret koda yazılmaz).
3. `frontend/public/events.json` dosyasını üretir,
4. frontend’i `/bugun-ne-var/` base path ile derler,
5. GitHub Pages’e yayınlar.

Bu sayede **API anahtarı olmadan da canlı site gerçek etkinliklerle çalışır**. Ticketmaster anahtarı yalnızca ek veri/kapsam isterseniz gereklidir; ücretsizdir ve repo **Settings → Secrets and variables → Actions** yoluna `TICKETMASTER_API_KEY` olarak eklenir. Hiçbir ücretli servis kullanılmaz.

### Statik mod

GitHub Pages dağıtımında `VITE_STATIC_MODE=true` kullanılır:

- Etkinlikler build sırasında anahtarsız resmî açık veri kaynaklarından (ve varsa Ticketmaster secret’ından) çekilen gerçek `events.json` dosyasından gelir.
- Arama, filtreleme, sıralama ve harita tarayıcıda çalışır.
- Kayıt/giriş, favoriler ve kaydedilen etkinlikler IndexedDB’de tutulur; şifreler Web Crypto PBKDF2 ile hash’lenir, düz metin saklanmaz.
- Bu modda oturum yalnızca aynı tarayıcıda geçerlidir (sunucu masrafı yoktur). Sunucu tarafı JWT/favori akışı korunur ve backend bir ücretsiz host’a bağlandığında `VITE_STATIC_MODE` kaldırılarak etkinleştirilir.

## Bilinen Sınırlamalar

- Anahtarsız resmî kaynaklar İstanbul, Ankara, Antalya, İzmir ve Bursa’yı kapsar. Diğer şehirler için Ticketmaster secret’ı eklenmesi gerekir (API kotası ücretsizdir; kayıt şirket e-postası/onay isteyebilir).
- Bazı etkinliklerde görsel, fiyat veya koordinat bulunmayabilir. Koordinat yoksa haritada şehir merkezi kullanılır.
- JWT stateless olduğundan logout yalnızca istemci tarafında token’ı siler; sunucu tarafında token iptali (blacklist) uygulanmaz.
- Varsayılan SQLite kurulumu tek sunucu/low-traffic kullanım içindir; yüksek trafik için `DATABASE_URL` ile PostgreSQL önerilir.
- `SECRET_KEY` production’da mutlaka güçlü ve benzersiz bir değer olarak ortam değişkeninden verilmelidir; aksi halde uygulama başlatımda hata verir.
- GitHub Pages statik modunda hesaplar yalnızca kullanılan tarayıcıda saklanır; cihazlar arası senkronizasyon için backend’in ücretsiz bir host’a bağlanması gerekir. Bu, ücretli servis kullanmadan elde edilebilen en güvenli sınırdır.
