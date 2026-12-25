<p align="center">
  <img src="assets/logo.svg" alt="eksi-api logo" width="120" height="120" />
</p>

<h1 align="center">eksi-api</h1>

<p align="center">
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.10%2B-blue.svg" alt="Python 3.10+" /></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT" /></a>
  <a href="#sorumluluk-reddi-ve-yasal-uyarı"><img src="https://img.shields.io/badge/status-unofficial-orange.svg" alt="Unofficial" /></a>
</p>

<p align="center">
  <strong>Türkçe</strong> · <a href="README_EN.md">English</a>
</p>

---

[ekşi sözlük](https://eksisozluk.com) üzerindeki herkese açık verileri okumak için hafif, tiplenmiş ve **gayriresmî** bir Piton istemcisi. Gündem, DEBE, sayfalandırılmış ve filtrelenebilir başlık entry'leri, arama, yazar profilleri, kanallar ve isteğe bağlı oturum açma/oy verme işlemlerini destekler.

---

## Sorumluluk Reddi ve Yasal Uyarı

> [!WARNING]
> **Resmî Olmayan Proje — Ekşi Teknoloji ile Bağlantısı Yoktur**
>
> Bu proje bağımsız ve resmî olmayan bir istemcidir; **Ekşi Teknoloji ve Bilişim A.Ş.** ile hiçbir bağlantısı, ortaklığı veya onayı bulunmamaktadır. `ekşi`, `ekşi sözlük`, `ekşi şeyler` ve `sour times` markaları tescilli olup tüm hakları sahiplerine aittir.

Bu kütüphaneyi kullanmadan önce aşağıdaki hususları dikkate alın:

1. **Yalnızca Kişisel ve Eğitim Amaçlı Kullanım:** Ekşi Sözlük [Kullanım Koşulları](https://eksisozluk.com/entry/19784395) uyarınca site içeriği ve hizmetleri yalnızca şahsi kullanım içindir; Ekşi Teknoloji'den yazılı izin alınmadan ticari amaçla kullanılamaz.
2. **`robots.txt` ve Yapay Zekâ Kısıtlamalarına Saygı:** Ekşi Sözlük'ün [`robots.txt`](https://eksisozluk.com/robots.txt) dosyasında `Content-Signal: ai-train=no, search=yes, ai-input=no` kuralı açıkça tanımlıdır. Bu istemciyi yapay zekâ eğitim veri seti, RAG arşivi veya ticari veri ürünü oluşturmak için **kullanmayın**.
3. **Telif Hakları ve Kişisel Veriler:** Entry'ler ve derleme eser hakları **5846 sayılı Fikir ve Sanat Eserleri Kanunu (FSEK)** kapsamında, yazar profil verileri ise **6698 sayılı Kişisel Verilerin Korunması Kanunu (KVKK)** kapsamında korunmaktadır. Başlıkların veya entry'lerin tamamını kopyalamayın, aynalamayın veya yeniden yayınlamayın.
4. **İstek Sıklığı (Rate Limiting):** Site altyapısına gereksiz yük bindirmemek için `request_delay` ve `delay` parametrelerini kullanın.
5. **MIT Lisansının Kapsamı:** [MIT Lisansı](LICENSE) **yalnızca bu depodaki kaynak kod için geçerlidir**; Ekşi Sözlük'e veya yazarlarına ait içerik, veri ya da markaları kapsamaz. Bu aracın kullanımından doğabilecek tüm sorumluluk kullanıcıya aittir.

---

## Özellikler

- **Akışlar:** Gündem, DEBE (dünün en beğenilen entry'leri), Popüler, Tarihte Bugün, Başıboşlar
- **Başlıklar ve Entry'ler:** Sayfalandırılmış entry listesi, kronolojik ve `popular` sıralama, tarih (`day`) ve yazar (`nick`) filtreleme, tekil entry getirme ve bekleme süreli sayfa gezici (`iter_topic_entries`)
- **Arama ve Otomatik Tamamlama:** Gelişmiş arama (anahtar kelime, yazar, tarih aralığı), hızlı arama ve başlık otomatik tamamlama *(oturum açma gerektirir)*
- **Yazarlar:** Yazar profili (rütbe, istatistikler, biyografi, kayıt tarihi, rozetler) ve yazarın entry'leri
- **Kanallar:** Tüm kanalları listeleme ve kanal bazlı başlık getirme
- **Tiplenmiş Veri Modelleri:** Temiz Python `dataclass` modelleri (`Topic`, `Entry`, `UserProfile`)
- **Dahili Hız Sınırlama:** İsteğe bağlı istek arası bekleme (`request_delay`) ve sayfalandırmada varsayılan `1.0` saniye bekleme (`delay=1.0`)

---

## Kurulum

### `uv` ile

```bash
git clone https://github.com/c4kar/eksi-api.git
cd eksi-api
uv sync
```

### `pip` ile

```bash
git clone https://github.com/c4kar/eksi-api.git
cd eksi-api
pip install .
```

Veya doğrudan GitHub üzerinden kurun:

```bash
pip install "git+https://github.com/c4kar/eksi-api.git"
```

---

## Hızlı Başlangıç

Tüm **salt okunur (read-only) uç noktalar kullanıcı girişi olmadan çalışır**.

```python
from eksi_api import EksiSozlukClient

# İstekler arasında bekleme süresi (saniye) vererek siteye nazik davranın
client = EksiSozlukClient(request_delay=0.5)

# 1. Gündem başlıkları
gundem = client.get_gundem(page=1)
for topic in gundem["topics"][:5]:
    print(f"[{topic.entry_count}] {topic.title} ({topic.slug})")

# 2. Dünün en beğenilen entry'leri (DEBE)
for item in client.get_debe()[:5]:
    print(f"{item.title} -> {item.slug}")

# 3. Başlık entry'leri (sayfalandırılmış ve filtrelenebilir)
page = client.get_topic_entries("istanbul--32102", page=1)
for entry in page["entries"][:3]:
    print(f"#{entry.entry_id} @{entry.author} ({entry.date}): {entry.content[:100]}")

# Birden fazla sayfayı varsayılan 1 saniye bekleme ile gezme
for entry in client.iter_topic_entries("istanbul--32102", max_pages=3, delay=1.0):
    print(entry.entry_id, entry.author)

# 4. Arama
results = client.search("python", date_from="2024-01-01", date_to="2024-12-31")
for topic in results["topics"][:5]:
    print(topic.title)

# 5. Yazar profili
profile = client.get_user_profile("ssg")
print(f"@{profile.nick} | {profile.rank} | {profile.entry_count} entry")

# 6. Kanallar
channels = client.get_channels()
spor = client.get_channel_topics("spor", page=1)
```

Dahili demoyu çalıştırmak için:

```bash
uv run python -m eksi_api
```

---

## Kimlik Doğrulama (İsteğe Bağlı)

Oturum açma yalnızca **oy verme** ve **başlık otomatik tamamlama** işlemleri için gereklidir. `.env.example` dosyasını `.env` olarak kopyalayın:

```bash
cp .env.example .env
```

```env
EKSI_USERNAME=eposta_veya_kullanici_adiniz
EKSI_PASSWORD=sifreniz
EKSI_IQ_COOKIE=  # isteğe bağlı
```

```python
client = EksiSozlukClient()
if client.login():
    suggestions = client.autocomplete_title("istan")
    client.vote_entry(entry_id=6881, rate=1)
    client.remove_vote_entry(entry_id=6881)
```

> `.env` dosyasını veya oturum çerezlerini asla sürüm kontrolüne (git) eklemeyin.

---

## API Referansı

| Metot | Uç Nokta | Oturum | Açıklama |
| :--- | :--- | :---: | :--- |
| `get_gundem(page=1)` | `GET /basliklar/gundem` | Hayır | Sayfalandırılmış gündem başlıkları |
| `get_debe()` | `GET /debe` | Hayır | Dünün en beğenilen entry'leri |
| `get_popular(page=1)` | `GET /basliklar/m/populer` | Hayır | Popüler başlıklar |
| `get_tarihte_bugun(page=1)` | `GET /basliklar/tarihte-bugun` | Hayır | Tarihte bugün başlıkları |
| `get_basiboslar(page=1)` | `GET /basliklar/basiboslar` | Hayır | Rastgele / kategorisiz başlıklar |
| `get_channels()` | `GET /kanallar` | Hayır | Tüm kanalları listeler |
| `get_channel_topics(slug, page=1)` | `GET /basliklar/kanal/{slug}` | Hayır | Belirli bir kanaldaki başlıklar |
| `get_topic_entries(slug, page, sort, day, nick)` | `GET /{slug}` | Hayır | Başlık entry'leri (`sort="popular"`, `day="YYYY-MM-DD"`) |
| `iter_topic_entries(slug, ..., max_pages, delay=1.0)` | `GET /{slug}` | Hayır | Sayfalar arası bekleme süreli entry üreteci |
| `get_entry(entry_id)` | `GET /entry/{id}` | Hayır | Kimlik (ID) ile tekil entry |
| `search(keywords, author, date_from, date_to, page)` | `GET /basliklar/ara` | Hayır | Gelişmiş başlık araması |
| `quick_search(query)` | `GET /?q={query}` | Hayır | Birebir eşleşmede başlığa, aksi halde aramaya yönlendirir |
| `get_user_profile(username)` | `GET /biri/{username}` | Hayır | Yazar profil bilgileri ve istatistikleri |
| `get_user_entries(username, page=1)` | `GET /biri/{username}/usertopic` | Hayır | Yazarın girdiği entry'ler |
| `autocomplete_title(query)` | `GET /autocomplete/title` | Evet | Başlık önerileri (giriş yapılmadıysa `[]` döner) |
| `login(username, password)` | `POST /giris` | — | Çerez + CSRF (`__RequestVerificationToken`) ile giriş |
| `vote_entry(entry_id, rate)` | `POST /entry/vote` | Evet | Entry oylama (`1`: şükela, `-1`: kötü) |
| `remove_vote_entry(entry_id)` | `POST /entry/removevote` | Evet | Verilen oyu geri alma |

---

## Veri Modelleri

### `Topic`
| Alan | Tip | Açıklama |
| :--- | :--- | :--- |
| `slug` | `str` | URL slug'ı (örn. `"istanbul--32102"`) |
| `title` | `str` | Başlık metni |
| `entry_count` | `int` | Listede görünen entry sayısı |
| `topic_id` | `int \| None` | Slug içinden çıkarılan sayısal başlık kimliği |

### `Entry`
| Alan | Tip | Açıklama |
| :--- | :--- | :--- |
| `entry_id` | `int` | Benzersiz entry kimliği |
| `author` | `str` | Yazar kullanıcı adı (nick) |
| `author_id` | `int` | Yazar sayısal kimliği |
| `content` | `str` | Entry metni |
| `date` | `str` | Oluşturulma / düzenlenme tarihi |
| `favorite_count` | `int` | Favori sayısı |
| `like_count` | `int` | Beğeni sayısı |
| `permalink` | `str` | Göreli bağlantı (`/entry/{id}`) |

### `UserProfile`
| Alan | Tip | Açıklama |
| :--- | :--- | :--- |
| `nick` | `str` | Yazar kullanıcı adı |
| `rank` | `str` | Rütbe bilgisi |
| `entry_count` | `int` | Toplam entry sayısı |
| `follower_count` | `int` | Takipçi sayısı |
| `following_count` | `int` | Takip edilen sayısı |
| `biography` | `str` | Profil biyografisi |
| `registration_date` | `str` | Kayıt tarihi |
| `badges` | `list[str]` | Profil rozetleri |

---

## Bilinen Kısıtlamalar

- **HTML ayrıştırma (parsing):** `eksisozluk.com` halka açık resmî bir API sunmadığından bu istemci sunucu tarafından üretilen HTML ve XHR parçalarını ayrıştırır. Sitedeki HTML değişiklikleri seçicileri etkileyebilir.
- **Cloudflare koruması:** Yüksek sıklıkta istek göndermek Cloudflare doğrulamasına veya IP engeline yol açabilir. Daima makul bir `request_delay` değeri kullanın.
- **Popüler sıralama (`sort="popular"`):** Yalnızca günün öne çıkan entry'lerini döndürür (çoklu sayfa desteği yoktur).

---

## Yol Haritası (Roadmap)

### Tamamlandı — v0.2: Sağlamlık ve Kalite
- [x] Özel hata sınıfları (`EksiError`, `NotFoundError`, `RateLimitedError`, `LoginRequiredError`)
- [x] Otomatik yeniden deneme ve üstel geri çekilme (`429`/`502`/`503`/`504`, `Retry-After` desteği)
- [x] Çevrimdışı HTML fixture'ları ile `pytest` ayrıştırıcı ve HTTP testleri
- [x] GitHub Actions CI (`ruff` + `pytest`, Python 3.10–3.13)
- [x] `py.typed` ile tip desteği

### Sıradaki
- [ ] PyPI'da yayın (`pip install eksi-api`)
- [ ] Oturum gerektiren uç noktaların (`login`, oy verme, otomatik tamamlama) gerçek hesapla doğrulanması
- [ ] DEBE sonuçları için ayrı bir veri modeli (şu an `Topic` içinde entry URL'si taşıyor)
- [ ] Sitenin HTML yapısı değiştiğinde uyaran zamanlanmış "canary" testi

### Talep olursa değerlendirilecek
Bunlar faydalı olabilir ama proje için zorunlu değil; ihtiyaç ve talep oldukça eklenecek:
- Komut satırı arayüzü (CLI) ve asenkron istemci (`httpx`)
- Disk önbelleği, proxy ve yerleşik hız sınırlayıcı
- `(bkz: ...)` ve bağlantıları koruyan Markdown/HTML çıktısı
- Oturumlu salt okunur özellikler (favoriler, bildirimler, mesaj kutusu)
- Dokümantasyon sitesi

### Kapsam Dışı (Planlanmıyor)
- Toplu veri seti çıkarma, site aynalama (mirror) veya yapay zekâ eğitim verisi oluşturma
- Cloudflare / bot korumasını aşma girişimleri
- Entry yazma veya otomatik oy verme botları (spam / manipülasyon riski)

> Önerileriniz için [Issues](https://github.com/c4kar/eksi-api/issues) bölümünde yeni bir konu açabilirsiniz.

---

## Katkıda Bulunma

1. Depoyu fork'layın ve yeni bir dal açın: `git checkout -b ozellik/yeni-ozellik`
2. Değişikliklerinizi yapın; ayrıştırıcı değişikliklerinde çevrimdışı HTML fixture'ı ile test ekleyin
3. `uv run ruff check .` ve `uv run pytest` çalıştırın, ardından Pull Request açın
4. **Gerçek entry / kullanıcı verisini testlere veya örneklere eklemeyin**

---

## Lisans

Bu projenin kaynak kodu [MIT Lisansı](LICENSE) altında yayınlanmıştır. Üçüncü taraf içerik ve markalar için yukarıdaki [Sorumluluk Reddi ve Yasal Uyarı](#sorumluluk-reddi-ve-yasal-uyarı) bölümüne bakın.

Sevgilerimle 💚
