# Kurulum

Bu belge sistemi sıfırdan, kendi Cloudflare hesabınıza kurmanızı adım adım anlatır.
Komutlar depo kökünden çalıştırılır.

> **Gizli bilgiler depoya girmez.** Şifreler Worker gizlisi olarak (`wrangler secret put`) saklanır. SMTP, POS,
> NetGSM, Kargonomi ve ölçüm bilgileri ise yönetim panelinden girilir ve KV'de durur. `.env` dosyası
> `.gitignore` içindedir ve yalnız kimlik numaraları ile alan adlarını tutar.

---

## 1. Gereksinimler

| Gereken | Not |
|---|---|
| Cloudflare hesabı | Workers Paid planı (aylık 5 $) önerilir. Durable Objects (SQLite) ve cron ücretsiz planda da çalışır, ancak KV yazma sınırı (günde 1000) gerçek bir mağaza için yetmez. |
| Alan adı | Cloudflare'de yönetilen bir alan (DNS Cloudflare'de). Önce `workers.dev` adresiyle de denenebilir. |
| Python 3.9+ | Derleme betikleri için. Ek paket: `pip install pillow` (görsel hazırlama). Excel içe aktarma betikleri `openpyxl` ister. |
| Node.js 18+ ve npm | `npx wrangler@4` için. Ayrıca kurulum gerekmez, `npx` indirir. |
| (İsteğe bağlı) SMTP hesabı | Sipariş e-postaları için (cPanel e-posta ya da başka bir SMTP sunucusu; 465/SSL ya da 587/STARTTLS). |
| (İsteğe bağlı) Ziraat Katılım sanal POS | Kartla ödeme için banka sözleşmesi ve üye işyeri bilgileri. |
| (İsteğe bağlı) NetGSM hesabı | SMS bildirimleri ve SMS ile giriş için. |
| (İsteğe bağlı) Kargonomi hesabı | Kargo etiketi ve takip için. |

---

## 2. Cloudflare hazırlığı

### 2.1 Wrangler girişi

```bash
npx wrangler@4 login
```

Tarayıcıda Cloudflare hesabınızla izin verin. Sunucuda ya da CI'de çalışıyorsanız bunun yerine bir API anahtarı
oluşturun. Gereken yetkiler: *Workers Scripts: Edit*, *Workers KV Storage: Edit*, *Workers Routes: Edit*,
*Zone: Read*. Anahtarı kabukta `export CLOUDFLARE_API_TOKEN=...` ile verin. Depoya ya da `.env`'e yazmayın.

### 2.2 Hesap kimliği

Cloudflare panelinde **Workers & Pages** sayfasının sağ sütunundaki **Account ID** değerini kopyalayın.

### 2.3 KV deposu

Her mağaza için ayrı bir KV deposu açın:

```bash
npx wrangler@4 kv namespace create magazam-kv
```

Çıktıdaki `id` değerini not edin. İkinci bir mağaza kuracaksanız onun için de ayrı bir depo açın.

### 2.4 Yapılandırma dosyası

```bash
cp .env.ornek .env
```

`.env` içindeki alanları doldurun:

| Değişken | Açıklama |
|---|---|
| `CLOUDFLARE_HESAP_ID` | 2.2'deki Account ID |
| `TE_WORKER_ADI` | Worker adı (ör. `magazam`). `https://magazam.<alt-alanınız>.workers.dev` olarak da açılır. |
| `TE_KV_ID` | 2.3'teki KV id |
| `TE_ALAN_ADI` | Mağaza alan adı, `https://` ve `www` olmadan (ör. `magazam.com`) |
| `TE_ALAN_BAGLA` | `evet` yazarsanız alan adı ve `www.` alt alanı yayında Worker'a otomatik bağlanır (alan bu hesapta olmalı) |
| `IP_*` | İkinci mağaza için aynı alanlar (bkz. bölüm 8) |

Değer eksikse yayın betiği hangi değişkenin eksik olduğunu yazar ve durur:

```
HATA: şu ayarlar eksik: CLOUDFLARE_HESAP_ID, TE_KV_ID, TE_ALAN_ADI
```

### 2.5 Durable Objects, cron ve bağlamalar

Bunları ayrıca kurmanız gerekmez. Yayın betiği `wrangler.json` dosyasını kendisi üretir:

| Bağlama | Tür | Görev |
|---|---|---|
| `SIPARIS` | KV | Tüm mağaza verisi: siparişler, ürün kataloğu, üyeler, ayarlar (anahtar listesi MIMARI.md'de) |
| `CANLI` | Durable Object (`Canli`, SQLite, migration `v1`) | Canlı ziyaretçi takibi, dönüşüm sayaçları, giriş deneme sınırı, bot kaydı |
| `GORSEL` | Durable Object (`Gorsel`, SQLite, migration `v2`) | Ürün görselleri ve videoları (`/g/...` adresinden sunulur) |
| Cron `5 6 * * *` | Zamanlanmış görev | Her gün 09.05 (TSİ): ekim hatırlatmaları, günlük işler |
| Cron `12 * * * *` | Zamanlanmış görev | Saatte bir: kur güncelleme, baskı dosyası hatırlatması, havale/kart iptal kontrolü, dropshipping, kampanya gönderimleri |

---

## 3. Gizli değişkenler (Worker secrets)

| Gizli | Zorunlu | Görevi |
|---|---|---|
| `PANEL_SIFRE` | **Evet** | Yönetim paneli (`/yonetim`) giriş şifresi. Panel oturum çerezlerini, üye oturumlarını ve imzalı ödeme bağlantılarını imzalamakta da kullanılır. Tanımlı değilse panel "Panel şifresi henüz tanımlanmadı" der. |
| `API_ANAHTARI` | Önerilir | Ana API anahtarı (tüm izinler; entegrasyonlar için `Authorization: Bearer ...`). İmzaların ikinci bileşenidir: **sonradan değiştirilirse açık panel ve üye oturumları ile gönderilmiş ödeme linkleri geçersiz olur.** |
| `GORSEL_YUKLE` | Görsel yüklemek için | `scripts/tohumexpress-gorsel-yukle.py` ilk çalıştığında rastgele üretip kendisi kaydeder. |
| `KARGONOMI_TOKEN` | Hayır | Kargonomi API anahtarı. Panelden (Ayarlar › Kargonomi) de girilebilir. Panel değeri önceliklidir. |

Uzun ve rastgele değerler kullanın. Gizliler ilk yayından sonra eklenir, çünkü Worker'ın var olması gerekir:

```bash
npx wrangler@4 secret put PANEL_SIFRE --name magazam
```

```bash
npx wrangler@4 secret put API_ANAHTARI --name magazam
```

(`magazam` yerine `TE_WORKER_ADI` değerinizi yazın. Değer sorulur, ekranda görünmez.)

---

## 4. Yerel deneme (yayınlamadan)

### 4.1 Derle

```bash
mkdir -p deneme
```

```bash
python3 scripts/tohumexpress-taslak-yayinla.py --yerel deneme
```

`deneme/worker.mjs` oluşur. `--yerel` modu `.env` olmadan da çalışır. Alan adı o durumda `ornek-magaza.com`
yer tutucusu olarak kalır.

### 4.2 Yerel wrangler ayarı

`deneme/wrangler.json` dosyasını oluşturun:

```json
{"name":"deneme","main":"worker.mjs","compatibility_date":"2025-09-01",
 "kv_namespaces":[{"binding":"SIPARIS","id":"yerel"}],
 "durable_objects":{"bindings":[{"name":"CANLI","class_name":"Canli"},{"name":"GORSEL","class_name":"Gorsel"}]},
 "migrations":[{"tag":"v1","new_sqlite_classes":["Canli"]},{"tag":"v2","new_sqlite_classes":["Gorsel"]}]}
```

Yerel panel şifresi için `deneme/.dev.vars` dosyasını oluşturun (bu dosya `.gitignore` içindedir):

```
PANEL_SIFRE="yerel-deneme-sifresi"
```

### 4.3 Adres verisini yerel KV'ye yükle

```bash
python3 scripts/adres-kv-yukle.py --yerel deneme
```

### 4.4 Çalıştır

```bash
cd deneme && npx wrangler@4 dev --local --port 8787
```

- Mağaza: http://localhost:8787/
- Panel: http://localhost:8787/yonetim

`localhost` ve `*.workers.dev` adresleri "taslak" sayılır: arama motorlarına kapalıdır (`noindex`).

---

## 5. İlk yayın

```bash
python3 scripts/tohumexpress-taslak-yayinla.py
```

Ardından:

1. Gizlileri ekleyin (bölüm 3).
2. Adres verisini canlı KV'ye yükleyin. Ödeme sayfasındaki il/ilçe/mahalle seçimi buna bağlıdır:
   ```bash
   python3 scripts/adres-kv-yukle.py --uzak
   ```
3. **Alan adını bağlayın.** İki yol var:
   - `.env` içinde `TE_ALAN_BAGLA=evet` yapıp yayını tekrarlayın.
   - Ya da Cloudflare panelinde **Workers & Pages › (worker) › Settings › Domains & Routes › Add › Custom Domain**
     yolundan `magazam.com` ve `www.magazam.com` ekleyin.

   `www` istekleri ana alana 301 ile yönlenir.
4. **Görselleri yükleyin** (isteğe bağlı; depodaki görseller gri yer tutucudur):
   ```bash
   python3 scripts/tohumexpress-gorsel-yukle.py
   ```
   Alan adı henüz bağlı değilse `.env` içine `TE_SITE=https://magazam.<alt-alan>.workers.dev` yazın.
   Ürün görselleri sonradan panelden (ürün düzenle › Görseller) tek tek de yüklenebilir.

---

## 6. İlk panel girişi ve ilk ayarlar

`https://magazam.com/yonetim` adresini açın ve `PANEL_SIFRE` ile girin. Ardından sırayla:

| Adım | Panelde yeri | Not |
|---|---|---|
| Mağaza bilgileri | **Ayarlar › Mağaza bilgileri** | Unvan, adres, telefon, WhatsApp, e-posta, çalışma saatleri, sosyal hesaplar, **mağaza adı ve logo** (logo yüklenir ya da `https://` adresi verilir). Sayfalardaki `[FİRMA UNVANI]`, `[FİRMA ADRESİ]`, `0500 000 00 00`, `info@ornek-magaza.com` yer tutucuları bu değerlerle değişir. |
| Kargo | **Ayarlar › Kargo** | Ücretsiz kargo eşiği ve kargo ücreti |
| Yasal metinler | **Ayarlar › Yasal metinler** ve kurumsal sayfalar | Mesafeli Satış, Gizlilik, Teslimat ve İade, Ön Bilgilendirme metinlerini kendi firmanıza göre gözden geçirin. Vergi dairesi/no, MERSİS gibi bilgileri buraya yazın. |
| Havale/EFT | **Ayarlar › Ödeme** | IBAN ve hesap adı. Depodaki IBAN sıfırlarla doldurulmuş bir yer tutucudur. |
| E-posta (SMTP) | **Ayarlar › E-posta** | Sunucu, port (465 SSL ya da 587 STARTTLS), kullanıcı, şifre, gönderen adı. "Deneme gönder" ile sınayın. Cloudflare Workers 25 numaralı portu açamaz. |
| Ziraat Katılım sanal POS | **Ayarlar › Ödeme** | Üye işyeri no, kullanıcı kodu, şifre, 3D anahtarı (banka verir). Önce test modunda deneyin. Bankaya bildirilecek dönüş adresleri panelde gösterilir. |
| NetGSM | **Ayarlar › SMS** | Kullanıcı kodu, şifre, onaylı başlık. SMS ile giriş isteğe bağlı açılır. |
| **İYS notu** | — | Ticari e-posta ve SMS kampanyaları yalnız onay vermiş alıcılara gider. İzinleri İleti Yönetim Sistemi'ne (İYS) kaydetmek mağazanın yükümlülüğüdür. Sipariş bildirimleri gibi işlem iletileri İYS kapsamı dışındadır. |
| Kargonomi | **Ayarlar › Kargonomi** | API anahtarı ve depo. Webhook adresi: `https://<alan>/kargonomi/webhook` |
| Ölçüm ve reklam | **Ayarlar › Ölçüm ve reklam** / **Eklentiler** | GA4 ölçüm kimliği (`G-...`), GTM, Meta Pixel ve Conversions API, TikTok Pixel. Depoda hiçbir gerçek kimlik yoktur (`G-XXXXXXXXXX` yer tutucudur). |
| Google raporları | **Ayarlar › Analiz ve izleme kodları** | Panelde GA4 ve Search Console verisini görmek için Google hizmet hesabı JSON'u ve mülk kimliği |
| Arama motoru doğrulama ve IndexNow | **Ayarlar › SEO ve yönlendirmeler** / **Eklentiler** | Google, Bing ve Yandex doğrulama kodları. IndexNow anahtarını panel üretir ve `/<anahtar>.txt` adresinden sunar. |
| Kullanıcılar | **Ayarlar › Kullanıcılar ve izinler** | Personel hesapları ve izinleri |
| Ürünler | **Ürünler** | Demo ürünleri gizleyin ya da silin. Kendi ürünlerinizi ekleyin ya da Excel şablonuyla içe aktarın. |

Ayar değişiklikleri birkaç saniye ile 1 dakika arasında yansır (önbellek ve KV yayılımı).

---

## 7. Tema seçimi

**Ayarlar › Temalar** ekranındaki tema havuzu, her sitede aynı tema listesini gösterir: Tohum Express (varsayılan),
İlaçlama Pompası, Matbaa ve Promosyon.

- Temalar "Önizle" ile denenir ve "Etkinleştir" ile açılır. Geri dönmek için önceki temayı yeniden etkinleştirin.
- Havuz temalarında mağaza adı ve logo **Ayarlar › Mağaza bilgileri** ekranından gelir.
- Varsayılan temanın HTML'inde demo marka adı ("Tohum Express") yazılıdır. Bunu değiştirmenin iki yolu var: bir
  havuz teması kullanmak ya da `taslak/tohumexpress-*.html` şablonlarını düzenleyip yeniden yayınlamak.
- **Ayarlar › Tema** ekranında ana sayfa bölümleri kodsuz düzenlenir: sıra, gizle/göster, metin, görsel, bağlantı.

---

## 8. İkinci siteyi üretmek

`scripts/ilaclamapompasi-yayinla.py` aynı çekirdeği başka bir ürün grubuna uyarlar: marka, renk, menü, ana sayfa
ve kategoriler `veri/ilaclamapompasi/` klasöründen gelir. İkinci sitenin siparişleri, üyeleri ve stoğu ayrıdır
(ayrı Worker, ayrı KV, ayrı Durable Object).

1. Yeni bir KV açın: `npx wrangler@4 kv namespace create ikinci-kv`
2. `.env` içine `IP_WORKER_ADI`, `IP_KV_ID`, `IP_ALAN_ADI` ve `IP_MAGAZA_ADI` yazın.
3. Yerel deneme:
   ```bash
   python3 scripts/ilaclamapompasi-yayinla.py --yerel deneme2
   ```
4. Yayın:
   ```bash
   python3 scripts/ilaclamapompasi-yayinla.py
   ```
5. Adres verisi:
   ```bash
   python3 scripts/adres-kv-yukle.py --uzak --ikinci
   ```
6. Gizliler için bölüm 3'teki komutları `--name <IP_WORKER_ADI>` ile çalıştırın. Ardından bölüm 6'daki ilk ayarları
   bu sitenin panelinde yapın.

Kendi ürün grubunuz için bir site üretmek istiyorsanız `veri/ilaclamapompasi/` klasörünü kopyalayıp düzenleyin
(ana-sayfa.html, kategori-metin.json, logo.png, urunler.json). Betikteki `KAT` / `ADRES` sabitlerini de
kategorilerinize göre güncelleyin.

## 9. Yeni bir site açmak (ör. matbaa) ve Matbaa temasını etkinleştirmek

Ayrı bir matbaa sitesi, birinci mağaza betiğinin farklı bir ayar dosyasıyla yayınlanmasıyla kurulur:

1. Yeni KV açın: `npx wrangler@4 kv namespace create matbaa-kv`
2. `.env.ornek` dosyasını `.env.matbaa` adıyla kopyalayın (`.env.*` dosyaları `.gitignore` kapsamındadır).
   `TE_WORKER_ADI`, `TE_KV_ID` ve `TE_ALAN_ADI` bu sitenin değerleri olsun, `CLOUDFLARE_HESAP_ID` aynı kalır.
3. Yayınlayın:
   ```bash
   AYAR_DOSYASI=.env.matbaa python3 scripts/tohumexpress-taslak-yayinla.py
   ```
4. Adres verisini yükleyin:
   ```bash
   AYAR_DOSYASI=.env.matbaa python3 scripts/adres-kv-yukle.py --uzak
   ```
5. Bölüm 3'teki gizlileri `--name <yeni worker>` ile ekleyin.
6. Panelde **Ayarlar › Temalar › Matbaa ve Promosyon › Etkinleştir** deyin. Tema etkinleşince **Baskı ve Promosyon
   Stüdyosu** uygulaması ile **Fiyat teklifi** formu otomatik açılır. Uygulamanın mevcut ayarları korunur.
   Başka bir temaya geçilirse açılan uygulamalar kendiliğinden kapanmaz; panel hangilerinin kapatılacağını sorar.
   "Geri al" son tema değişikliğini, istenirse uygulamaların önceki durumuyla birlikte geri alır.
7. Ayarlar › Mağaza bilgileri ekranında firma adını ve logoyu girin. Matbaa ürünlerini panelden ekleyin. Örnek ürün
   yapısı `veri/matbaa/urunler-ornek.json` dosyasındadır, hazır seçenek şablonları ise Baskı uygulamasındadır.

## 10. `/matbaa-demo` (geçici) ve kaldırılması

`/matbaa-demo` adresi, aktif temadan bağımsız olarak Matbaa temasının salt okunur bir önizlemesini gösterir. Firma
bilgileri yerine yer tutucular kullanılır, `noindex` etiketi taşır ve form gönderimleri engellenir. Bu adres
geçicidir. Kaldırmak için:

1. `src/tohumexpress/worker.js` dosyasında `if (url.pathname === '/matbaa-demo' || ...` ile başlayan satırı silin.
   Aynı dosyanın en üstündeki `import { ... demoYanit ... } from './tema-havuz.js'` listesinden `demoYanit`
   adını çıkarın.
2. İsterseniz `src/tohumexpress/tema-havuz.js` dosyasındaki `// ---------- GEÇİCİ DEMO` bölümünü
   (`DEMO`, `demoIletisim`, `demoYanit`) de silin.
3. Yeniden yayınlayın. Arama motorlarında kalmış adresler 404 döner.

---

## 11. Güncelleme

1. Kodu güncelleyin (`git pull`).
2. Önce yerel derlemeyi deneyin: `--yerel deneme` ve `wrangler dev`.
3. Yayınlayın. Yayın, KV verisine dokunmaz; siparişler, ürünler ve ayarlar korunur.

Panel HTML'i (`taslak/tohumexpress-panel.html`) yamalanmış son hâliyle depodadır. `scripts/*_panel.py` yama
betikleri **çalıştırılmaz**. Bu betikler panelin hangi değişiklikle nasıl oluştuğunu belgeler (bkz. MIMARI.md).

## 12. Yedekleme (KV dışa aktarma)

Tüm mağaza verisi KV'dedir. Düzenli yedek alın. Anahtar listesini almak için:

```bash
npx wrangler@4 kv key list --namespace-id <TE_KV_ID> --remote > kv-anahtarlar.json
```

Her anahtarın değerini indirmek için (`jq` gerekir; `kv-yedek/` klasörü `.gitignore` kapsamındadır):

```bash
mkdir -p kv-yedek && jq -r '.[].name' kv-anahtarlar.json | while read -r k; do npx wrangler@4 kv key get "$k" --namespace-id <TE_KV_ID> --remote > "kv-yedek/$(printf %s "$k" | base64 -w0 | tr '/+' '_-')"; done
```

Panelde **Ayarlar › Yedekleme ve dışa aktarma** ekranı da yöneticiye sipariş ve müşteri dökümü verir.
Yedekler kişisel veri içerir: şifreli bir yerde saklayın, depoya koymayın.
Geri yükleme `npx wrangler@4 kv bulk put <dosya.json> --namespace-id <id> --remote` ile yapılır. Dosya biçimi
`[{"key": "...", "value": "..."}]` olmalıdır.

Ürün görselleri `GORSEL` Durable Object'tedir. Kaynak görsellerinizi ayrıca saklayın.

## 13. Sorun giderme

| Belirti | Neden ve çözüm |
|---|---|
| **429 Too Many Requests** | (1) Cloudflare API hız sınırı: yayın ya da toplu KV yüklemesi sırasında birkaç dakika bekleyip yeniden deneyin. (2) KV aynı anahtara saniyede bir yazma kabul eder: toplu işlemleri yavaşlatın. (3) Sitenin kendi sınırları: panel girişi, SMS kodu, baskı dosya yükleme ve canlı takip, kısa sürede çok istek gelince 429 döner. Biraz sonra yeniden deneyin. |
| **401 Unauthorized** | Yayın sırasında: `wrangler login` süresi dolmuş ya da `CLOUDFLARE_API_TOKEN` yetkileri eksik (bölüm 2.1). Panelde: oturum süresi dolmuş, yeniden girin. `API_ANAHTARI` değiştiyse eski oturumlar geçersizdir. Kargonomi 401: API anahtarı yanlış ya da süresi dolmuş, Ayarlar › Kargonomi ekranında yenileyin. Entegrasyon API'si 401: `Authorization: Bearer <anahtar>` başlığını ve anahtarın iptal edilmediğini kontrol edin. |
| **Ayar değişti ama sitede görünmüyor** | KV, yazılan değeri diğer veri merkezlerine 60 saniyeye kadar gecikmeyle yayar. Worker da ayarları yaklaşık 30 saniye önbellekte tutar. 1 dakika bekleyin. Hemen ardından yapılan okumada eski değer gelmesi normaldir. |
| **SMTP "Stream was cancelled"** | SMTP bağlantısı geçici olarak koptu. Sistem gönderilmemiş iletiyi kendiliğinden 3 kez yeniden dener. Sürekli oluyorsa portu kontrol edin (465 ise SSL, 587 ise STARTTLS). Sunucunun Cloudflare IP'lerini engellemediğinden emin olun. Günlük gönderim kotasına da bakın. |
| Ödeme sayfasında il listesi boş | Adres verisi KV'ye yüklenmemiş: `python3 scripts/adres-kv-yukle.py --uzak` |
| Panel "şifre henüz tanımlanmadı" | `PANEL_SIFRE` gizlisi eksik (bölüm 3) |
| Görseller gri | Depodaki görseller yer tutucudur. Gerçek görselleri yükleyin (bölüm 5.4). |
| `HATA: şu ayarlar eksik` | `.env` eksik ya da boş (bölüm 2.4) |
| Kartla ödemede banka hatası | POS bilgilerini ve test/canlı modunu kontrol edin. Banka tarafında dönüş adresinin (alan adınız) tanımlı olması gerekir. |
