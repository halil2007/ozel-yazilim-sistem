# Mimari

## 1. Genel akış

```
Derleme (Python, yerel)                         Çalışma (Cloudflare)
───────────────────────                         ─────────────────────
taslak/tohumexpress-*.html  ┐                   ┌─ Worker (tek dosya worker.js)
veri/<site>/…               ├─ yayın betiği ──▶ │   ├─ KV  SIPARIS   (tüm veri)
src/tohumexpress/*.js       │  (sayfaları,      │   ├─ DO  CANLI     (canlı takip, sayaçlar)
public/pm-search.js         ┘   görselleri,     │   ├─ DO  GORSEL    (görsel/video deposu)
                                verileri gömer) │   └─ cron 06:05 UTC, saatte bir :12
                                                └─ Gizliler: PANEL_SIFRE, API_ANAHTARI, …
```

Yayın betiği (`scripts/tohumexpress-taslak-yayinla.py`) şu işleri yapar:

1. Sayfa şablonlarını okur ve ödeme, hesap, teklif gibi katmanları ekler. Ürün sayfasının büyük verilerini
   (`YALL`, `DESC`, `META`) ayrı parçalara böler.
2. Görselleri ve küçük dosyaları bir sözlük olarak Worker koduna gömer. Ortak büyük veri `/tv-<özet>.js`
   dosyalarına bölünür.
3. `src/tohumexpress/worker.js` dosyasını, yerel modül yollarını mutlaklaştırarak `worker.js` girişine bağlar.
   Wrangler tek bir pakette birleştirir.
4. `wrangler.json` üretir ve `wrangler deploy` çalıştırır. `.env` içindeki `TE_ALAN_ADI`, koddaki
   `ornek-magaza.com` yer tutucusunun yerine yazılır.

İkinci site betiği (`ilaclamapompasi-yayinla.py`) birinci betiği modül olarak yükler. `src` dosyalarını geçici bir
klasöre kopyalayıp marka, alan adı ve SMS imzasını değiştirir. Sayfaları kendi verisiyle yeniden üretir ve ayrı
bir Worker, KV ve Durable Object ile yayınlar.

## 2. İstek yönlendirme (`worker.js › isle`)

Sıra önemlidir. İlk eşleşen kural yanıt verir:

1. `www.<alan>` → ana alana 301
2. `/matbaa-demo…` → tema demosu (geçici; bkz. KURULUM.md bölüm 10)
3. `?pz=` pazarlama tıklaması → kaynak çerezi
4. Varlıklar: `/gorsel/…` (KV), `/g/…` (GORSEL DO), `/api/gorsel` (yükleme, `GORSEL_YUKLE` ile),
   `/adres/<plaka>.json`, `/sozlesme.js`, `/gkat.json`, `/urunbul/…`, `/tv-*.js`
5. Herkese açık API'ler: `/api/canli`, `/api/stok-bildirim`, `/api/iletisim`, sipariş kaydı, üyelik (`/hesap/…`),
   POS dönüşleri, Kargonomi webhook'u, IndexNow anahtar dosyası
6. Entegrasyon API'si: `/api/v1/…`. Kimlik `Authorization: Bearer` ile doğrulanır. Gereken izni
   `gerekenIzin(yol, yöntem)` belirler (bkz. bölüm 6).
7. Yönetim paneli: `/yonetim`, `/yonetim/giris`, `/yonetim/api/…`. Panel oturumu, API'ye "ana" ya da personel
   izinleriyle aktarılır (`paneldenApi`).
8. Panelden eklenen 301 yönlendirmeleri (KV `yonlendir`)
9. Sayfalar: ürün (`/<ürün-kısa-adı>`), kategori, sepet, ödeme, hesap, kurumsal ve yasal sayfalar, blog, 404
   (önerilerle). Yanıttan önce sırasıyla tema havuzu (`havuzSec`), tema düzenlemeleri (`tema.js`), mağaza bilgisi
   (`magazaUygula`), ürün ayarları, kampanya, popup ve ölçüm katmanları eklenir.
10. `basliklar()`: güvenlik başlıkları (CSP, X-Frame-Options, Referrer-Policy). Panelde daha sıkı bir CSP uygulanır.

`scheduled()`: kur güncelleme, baskı hatırlatma, ödenmemiş kart/havale iptali, dropshipping, tedarikçi XML, ön
sipariş, pazarlama gönderimleri ve günlük hatırlatmalar.

## 3. Modüller (`src/tohumexpress/`)

| Modül | Görev |
|---|---|
| `worker.js` | Giriş noktası: yönlendirme, sayfa birleştirme, güvenlik başlıkları, zamanlanmış görevler |
| `oturum.js` | Panel girişi (`PANEL_SIFRE`), imzalı HttpOnly oturum çerezi, deneme sınırı |
| `yetki-api.js` | API anahtarları (`te_…`, yalnız özeti saklanır), izinler, `gerekenIzin`, webhook'lar |
| `katalog-api.js` | Ürün kataloğu (gömülü + KV `katalog`), ürün API'si, Merchant akışı, kişisel veri dışa aktarma |
| `siparis-api.js` | Sipariş kaydı (sunucu tarafında fiyat hesabı), durum, stok düşümü, iletişim formu, stok bildirimi |
| `dizin.js` | Kayıt başına ayrı dizin anahtarı (eşzamanlı yazmada kayıp olmaz) |
| `uye-api.js` | Üyelik: kayıt, giriş, şifre sıfırlama, adresler, Hesabım |
| `sms.js` | NetGSM: bildirim, OTP ile giriş/kayıt |
| `eposta.js` | SMTP gönderimi (TLS soketi), şablonlar, yeniden deneme, gönderim kaydı |
| `mesaj.js`, `mesaj-api.js` | Panelden düzenlenen e-posta/SMS şablonları |
| `pos.js` | Ziraat Katılım sanal POS (PayFor): 3D Host / 3D Pay, iade/iptal, ödeme linki, özel tahsilat |
| `kargonomi.js`, `kargonomi-api.js` | Kargonomi: gönderi, etiket, fiyat karşılaştırma, webhook |
| `magaza.js` | Mağaza bilgileri ve kargo (KV `ayar:magaza`); sayfadaki yer tutucuları yayında günceller |
| `odemeayar.js`, `urunayar.js`, `otomasyon.js` | Ödeme sayfası, ürün/stok davranışları, otomasyonlar |
| `kampanya.js`, `capraz.js`, `cuzdan.js` | Kampanya/kupon hesabı (her zaman sunucuda), çapraz satış, mağaza puanı |
| `pazarlama.js`, `segment.js`, `sepet-terk.js` | Popup, e-posta/SMS kampanyaları, segmentler, terk edilen sepet |
| `rapor.js`, `canli.js` | Raporlar; `Canli` Durable Object (ziyaretçi, dönüşüm, bot, hız sınırı) |
| `gorsel.js` | `Gorsel` Durable Object: boyutlu webp görseller, videolar |
| `olcum.js`, `eklenti.js`, `google.js`, `indexnow.js` | GA4/GTM/Meta/TikTok, doğrulama etiketleri, GA4 Data API ve Search Console, IndexNow |
| `blog-api.js` | Blog (KV `blog:<slug>`); yayındaki statik yazılar `BLOG_STATIK` dizisinden okunur (bu depoda boş) |
| `tema.js` | Ana sayfa kodsuz düzenleyici (tema başına ayrı anahtar) |
| `tema-havuz.js` | Tema havuzu, tema → uygulama bağımlılığı, geri alma, `/matbaa-demo` |
| `matbaa-gorsel.js` | Matbaa temasının SVG görsel varlıkları |
| `baski*.js` | Baskı ve Promosyon Stüdyosu (hesap çekirdeği, hazır şablonlar, ürün sayfası yapılandırıcısı) |
| `fiyat-teklif.js` | Teklif iste formu ve panelde teklifler |
| `kur.js`, `kur-site.js` | Kur endeksli fiyat (TCMB) |
| `uygulama-ek.js`, `uygulama-ek-site.js` | Adede göre indirim, soru-cevap, arkadaşını getir, bayi/toptan ve cari |
| `onsiparis.js`, `stok-tahmin.js`, `dropship.js`, `depo.js`, `tanim.js` | Ön sipariş, stok tahmini, tedarikçi XML/dropshipping, çoklu depo, tanımlamalar |
| `dijital.js`, `dijital-site.js` | Dijital ürün teslimi |
| `moda.js`, `moda-site.js` | Moda ve beden |
| `kisisel.js` | Ürün kişiselleştirmeleri |
| `oyun.js` | İndirim çarkı, kazı kazan |
| `siparis-ek.js` | Sipariş taslakları, etiketler, hediye kartları |
| `urunbul.js`, `urunbul-site.js` | Ürün Bul menüsü özelleştirme |
| `sozlesme-site.js` | Sözleşme bağlantıları ve açılır pencereler |
| `google-kategori.js`, `google-taksonomi.js` | Google ürün kategorisi listesi |
| `temizlik.js` | İzin listeli HTML temizleyici (ürün açıklaması, kurumsal sayfalar) |
| `hatirlatma.js` | Aylık ekim hatırlatma e-postası |

## 4. KV anahtarları (`SIPARIS`)

`:` ile biten anahtarlar önektir: her kayıt için ayrı bir anahtar oluşur.

| Grup | Anahtarlar |
|---|---|
| Siparişler | `siparis:<no>`, `taslak-sip`, `siparis-etiketleri`, `eposta-sip:<no>`, `eposta-html:<no>:<id>`, `tahsilat:<id>`, `musteri-sip:`, `hediye:` |
| Üyeler ve müşteriler | `uye:`, `uye-tel:`, `uye-sip:`, `uye-sifirla:`, `uye-yorum:`, `otp-ok:`, `cuzdan:`, `cari:`, `abone:`, `abone-sms:`, `haber:` (stok bildirimi) |
| Katalog | `katalog`, `urun-tanim`, `kisisel-setler`, `yorum:`, `yorum-urun:`, `soru:`, `soru-u:`, `soru-liste`, `fav-say`, `say:` |
| Stok ve depo | `depolar`, `depo-stok`, `depo-hareket`, `transferler`, `stok-sayim`, `satinalma`, `tedarikciler` |
| Kampanya ve kupon | `kampanyalar`, `kupon:`, `kupon-k:`, `kupon-e:`, `kupon-genel`, `kupon-bekleyen`, `kmp-k:`, `kpn-k:`, `capraz-say:`, `sayac` |
| Pazarlama | `popuplar`, `segmentler`, `pz:ayar`, `pz:musteri`, `pz-kampanya`, `pz-alici:`, `pz-tik:`, `pz-wb-gun:`, `pz-wb-say`, `sl-tik:`, `sepet-linkleri`, `terk:`, `terk-s:`, `terk-l:`, `davet-e:`, `davet-log`, `oyun-s:`, `oyun-say`, `oyun-ip:` |
| Ayarlar | `ayar:magaza`, `ayar:mesaj`, `ayar:eposta`, `ayar:sms`, `ayar:pos`, `ayar:kargonomi`, `ayar:google`, `ayar:indexnow`, `ayar:dogrulama`, `olcum`, `odeme-ayar`, `urun-ayar`, `oto-ayar`, `fteklif-ayar`, `sayfa:` (kurumsal/yasal sayfalar), `yonlendir` |
| Tema | `site-tema`, `site-tema-log`, `tema:<tema>:…` |
| Uygulamalar | `app:<ad>` (baski, kur, drop, moda, onsiparis, stok…), `baski-sablon`, `baski-dosya:`, `baski-teklifler`, `kur-*`, `drop-*`, `moda-*`, `bayi-*`, `dijital-*` |
| Blog | `blog:<slug>`, `blog:dizin` |
| Erişim | `anahtarlar` (API anahtarı özetleri), `webhooklar`, `etkinlik` (panel işlem günlüğü, son 3000) |
| Sistem | `adres:iller`, `adres:<plaka>`, `gorsel:` (eski görsel yolu), `eposta:gunluk`, `sms:gunluk`, `sms:test-bekleyen`, `sid:` |

## 5. Panel yama zinciri

`taslak/tohumexpress-panel.html` tek dosyalık bir uygulamadır. Panelin her özelliği zaman içinde
`scripts/tohumexpress-*_panel.py` (ve birkaç `.js`) betikleriyle eklendi. Bu betiklerin ortak kuralları:

- Her betik HTML'e kendi **işaretini** (ör. `<!-- KUR_PANEL -->`) ekler. Başta bu işareti arar; bulursa
  `zaten` yazıp çıkar. Bu sayede betikler **idempotenttir**: iki kez çalıştırılsa da panel bozulmaz.
- Değişiklikler, `(eski, yeni)` metin çiftleriyle yapılır. Eski metin bulunamazsa betik hata verir.
- Depodaki panel **tüm yamalar uygulanmış** hâldedir. Kurulumda betik çalıştırılmaz. Betikler, hangi bölümün nereden
  geldiğini gösteren bir değişiklik geçmişi olarak durur.

Yeni bir panel özelliği eklerken de aynı kalıbı kullanın: yeni bir işaret seçin, betiği idempotent yazın, panel
HTML'ini ve betiği birlikte kaydedin.

## 6. Yetkilendirme

- **Panel:** `PANEL_SIFRE` ile girilir. HMAC imzalı, HttpOnly, `SameSite` çerez (`te_oturum`) verilir. Girişler
  `Canli` DO'da IP başına sınırlanır. Panel istekleri iç API'ye aktarılır.
- **Personel:** Ayarlar › Kullanıcılar ve izinler ekranında izin kümeleri tanımlanır. Kimi uçlar yalnız "ana" yetkiye
  açıktır.
- **API anahtarları:** `te_` önekli anahtarlar üretilir. KV'de yalnız SHA-256 özetleri saklanır, iptal edilebilir.
  `API_ANAHTARI` gizlisi tüm izinlere sahip ana anahtardır.
- **`gerekenIzin(yol, yöntem)`** (`yetki-api.js`), her `/api/v1` ucu için gereken izni döndürür:
  `orders:read`, `orders:write`, `products:read`, `products:write`, `webhooks:manage` ya da `ana`. Eşlenmemiş uçlar
  varsayılan olarak **yalnız ana yetkiye** açıktır (güvenli varsayılan). Yeni bir uç eklerken buraya kural yazın.
- Üye oturumları ve imzalı bağlantılar (ödeme linki, teklif kabulü) `API_ANAHTARI` ve `PANEL_SIFRE` gizlilerinden
  türetilen anahtarlarla imzalanır.

## 7. Tema sistemi

- **Varsayılan tema:** `taslak/tohumexpress-*.html` şablonlarıdır. Yayında gömülür.
- **Tema havuzu (`tema-havuz.js`):** Her temanın kimliği, adı, açıklaması, `gerekli` ve `onerilen` uygulamaları
  vardır. Etkin tema KV `site-tema` anahtarında durur. Etkinleştirme, gereken uygulamaları açar
  (`app:<ad>.aktif = true`) ve öncekini `site-tema-log` kaydına yazar. Geri alma, son kaydı geri uygular.
  Havuz temalarında marka ve logo `ayar:magaza` anahtarından doldurulur (`markaDoldur`).
- **Matbaa teması:** Sayfaları `scripts/matbaa-sablon.py` ve `veri/matbaa/` üretir. Yayın betikleri bunları
  pakete ekler. Etkinleştirilince `baski` uygulaması ve `fteklif-ayar` açılır.
- **Ana sayfa düzenleyici (`tema.js`):** Bölüm sırası, gizle/göster ve metin/görsel değişiklikleri, tema başına ayrı
  anahtarlarda saklanır. Sayfa sunulurken HTML'e uygulanır.

## 8. Güvenlik notları

- Gizliler kodda ya da depoda değil, Worker gizlisi ya da KV ayarı olarak tutulur. Depodaki tüm kimlikler yer
  tutucudur.
- Fiyat, kupon, kampanya ve kargo hesapları **her zaman sunucuda** yapılır. İstemciden gelen tutara güvenilmez.
- Kart bilgisi Worker'a hiç uğramaz: 3D Host'ta banka sayfasında, 3D Pay'de doğrudan bankaya gönderilen formda girilir.
- Panelde katı bir CSP, `X-Frame-Options: DENY` ve `Cross-Origin-Opener-Policy` uygulanır. Kullanıcı HTML'i
  `temizlik.js` izin listesinden geçer.
- Kişisel veri dışa aktarımı yalnız yöneticiye açıktır (Ayarlar › Yedekleme ve dışa aktarma).
- **Kabul edilmiş risk: KV sayaçları atomik değildir.** Kupon kullanım sayısı, stok, kampanya sayaçları ve günlük
  e-posta/SMS kotası gibi değerler KV'de oku-değiştir-yaz ile güncellenir. Aynı anda gelen iki istek, nadiren bir
  artışı kaybedebilir (ör. kullanım sınırı 1 olan bir kupon aynı saniyede iki kez kullanılabilir). Kayıt listeleri
  bu yüzden kayıt başına ayrı anahtarla tutulur (`dizin.js`). Kesin sayım gereken yerlerde Durable Object
  kullanılmalıdır. Mevcut ölçekte bu risk kabul edilmiştir.
- KV, yazılan değeri diğer veri merkezlerine 60 saniyeye kadar gecikmeyle yayar. Ayarlar ayrıca yaklaşık 30 saniye
  bellekte önbelleğe alınır.
- Hız sınırları: panel girişi, OTP, baskı dosya yükleme, teklif ve canlı takip uçları kısa sürede çok istek gelince
  429 döner.
