# Özel E-Ticaret Sistemi (Cloudflare Workers)

Tek bir Cloudflare Worker üzerinde çalışan, sunucusuz ve veritabanı kurulumu gerektirmeyen bir e-ticaret altyapısı.
Mağaza vitrini, ödeme sayfası, üyelik, yönetim paneli ve uygulamalar aynı Worker'da çalışır. Veriler Cloudflare KV'de,
canlı ziyaretçi takibi ile ürün görselleri iki Durable Object'te tutulur.

Bu depo **yalnız sistemi** içerir. Mağaza içeriği, sipariş ve müşteri verisi, blog yazıları, şifreler ve anahtarlar
depoda **yoktur**. Mağazaya özel bilgilerin (unvan, adres, telefon, e-posta, IBAN, sosyal hesaplar, ölçüm kimlikleri)
yerinde yer tutucular durur. Bu bilgiler kurulumdan sonra yönetim panelinden girilir (bkz. [KURULUM.md](KURULUM.md)).

- Kurulum adımları: **[KURULUM.md](KURULUM.md)**
- Mimari, modüller, KV anahtarları ve güvenlik notları: **[MIMARI.md](MIMARI.md)**

## Özellikler

**Vitrin**
- Ana sayfa, kategori (sayfalama, fiyat filtresi), ürün sayfası (sürüklenebilir galeri, varyant, paket ürün),
  arama ve "Ürün Bul" menüsü
- Sepet, kalıcı sepet ve terk edilen sepet hatırlatması
- Ödeme sayfası: Türkiye il, ilçe ve mahalle listesi; havale/EFT; kartla ödeme (Ziraat Katılım sanal POS, 3D)
- Üyelik: e-posta ya da SMS kodu (NetGSM) ile kayıt ve giriş, şifre sıfırlama, Hesabım, adresler, siparişler,
  mağaza puanı ve cüzdan
- Yorumlar, soru-cevap, "Gelince haber ver", favoriler
- Kurumsal ve yasal sayfalar (Hakkımızda, İletişim, Mesafeli Satış, Gizlilik, Teslimat ve İade, Ön Bilgilendirme).
  Hepsi panelden düzenlenir.
- SEO: kalıcı (301) yönlendirmeler, site haritası, robots.txt, yapılandırılmış veri, IndexNow, arama motoru doğrulama
  etiketleri

**Yönetim paneli (`/yonetim`)**
- Genel bakış ve raporlar: satış, dönüşüm, satış kaynakları, birlikte alınanlar, canlı ziyaretçi haritası
- Siparişler: detay ve zaman çizelgesi, durum, kargo (Kargonomi), iade/iptal (POS), taslaklar, etiketler, hediye
  kartları, özel tahsilat ve ödeme linki
- Ürünler: basit, varyantlı ve paket ürün; kişiselleştirme; KDV; Excel ile içe/dışa aktarma; Google ürün kategorisi;
  tanımlamalar; çoklu depo; stok sayımı; tedarikçiler
- Müşteriler, segmentler, müşteri grupları
- Kampanyalar ve kuponlar (geri sayım, hediye ürün, adede göre indirim), çapraz satış teklifi
- Pazarlama: popup, bildirim barı, e-posta ve SMS kampanyaları (yalnız izinli alıcılar), otomasyonlar
- Ayarlar: mağaza bilgileri, kargo, ödeme, e-posta (SMTP), SMS (NetGSM), mesaj şablonları, ölçüm ve reklam
  (GA4, Meta, TikTok), eklentiler, SEO, temalar, kullanıcılar ve izinler, API anahtarları ve webhook'lar
- Tema: ana sayfa kodsuz düzenleme ve **tema havuzu**. Havuzdaki temalar her sitede görünür ve tek tıkla etkinleşir.
  Hazır temalar: Tohum Express (tarım), İlaçlama Pompası, Matbaa ve Promosyon, Pet Shop, Market, Giyim ve İş Makinesi
  Kiralama (talep toplama). Tema dosyaları `veri/<tema>/` altındadır; renkler panelden türetilebilir.
- Ödeme altyapısı: Ziraat Katılım sanal POS'un yanında seçilebilir sağlayıcılar (iyzico, PayTR, Sipay, Paratika,
  Moka United, QNBpay, Paynkolay, Esnekpos, Lidio, Tami, Tosla) `src/tohumexpress/odeme/` altında.
- E-posta takibi: müşteriye giden e-postalarda gönderildi, açıldı ve tıklandı bilgisi (sipariş ve terk edilmiş sepet
  detayında).
  "Matbaa ve Promosyon" teması seçilince Baskı uygulaması da otomatik açılır.

**Uygulamalar (panelden açılır)**
- Baskı ve Promosyon Stüdyosu (matbaa: seçenek, adet kademesi, dosya yükleme, tasarım ücreti, teklif)
- Fiyat teklifi formu, Kur endeksli fiyat, Bayi / toptan fiyat ve cari hesap, Ön sipariş, Stok tahmini
- Tedarikçi XML ve dropshipping, Moda ve beden, Dijital ürün teslimi
- İndirim çarkı ve kazı kazan, Arkadaşını getir, Ürün soru-cevap

## Klasör yapısı

```
src/tohumexpress/        Worker kaynak kodu (ES modülleri; tüm iş mantığı ve API'ler). Bkz. MIMARI.md
taslak/                  Sayfa şablonları (tohumexpress-*.html), yönetim paneli (tohumexpress-panel.html),
                         sabit görseller (tohumexpress-foto/) ve Ürün Bul verisi (tohumexpress-urunbul/)
public/pm-search.js      Ürün Bul arama bileşeni (derlenmiş; olduğu gibi gömülür)
veri/tohumexpress/       Birinci mağazanın örnek katalog verisi, il/ilçe/mahalle listesi (adres/),
                         Türkiye haritası (harita/), varsayılan kurumsal sayfalar (sayfalar/)
veri/ilaclamapompasi/    İkinci mağaza örneği: başka bir ürün grubuna uyarlanmış site (ana sayfa, kategoriler, logo)
veri/matbaa/             Matbaa ve Promosyon teması: sayfalar, kategori metinleri, örnek ürünler
scripts/
  tohumexpress-taslak-yayinla.py   Birinci mağazayı derler ve yayınlar (--yerel: yalnız derler)
  ilaclamapompasi-yayinla.py       İkinci mağazayı derler ve yayınlar (aynı çekirdek, farklı marka ve veri)
  matbaa-sablon.py                 Matbaa temasının sayfalarını üretir (yayın betikleri otomatik çağırır)
  ayar.py                          .env okuyucu; eksik ayarda açık hata
  adres-kv-yukle.py                İl/ilçe/mahalle listesini KV'ye yükler
  tohumexpress-gorsel-yukle.py     Ürün görsellerini Worker'ın görsel deposuna yükler
  tohumexpress-*_panel.py/.js      Panelin tarihsel yama zinciri (bkz. MIMARI.md; normal kurulumda çalıştırılmaz)
  tohumexpress-kargonomi-test.mjs  Kargonomi modülünün çevrim dışı sınaması
.env.ornek               Yapılandırma örneği (.env olarak kopyalanır; gizli anahtar içermez)
```

## Örnek veri hakkında

Derlemenin bozulmaması için **en küçük örnek veri seti** bırakıldı:

- **Ürün kataloğu:** Şablonlara gömülü örnek ürün listesi (ad, fiyat, kategori, varyant) birinci mağazanın demo
  kataloğudur. Kod bazı ürün kısa adlarına (slug) doğrudan başvurduğu için silinmedi. Gerçek mağazada ürünler
  panelden (Ürünler › Ürün ekle ya da Excel ile içe aktar) eklenir. Demo ürünler panelden gizlenir ya da silinir.
- **Ürün açıklamaları ve yorumlar boşaltıldı.** Yorumlar gerçek kişi adı içerdiği için hiçbiri depoda yok.
- **Görseller:** Ürün, logo ve tema görselleri aynı boyutta gri yer tutucularla değiştirildi. Gerçek görseller
  panelden ya da `scripts/tohumexpress-gorsel-yukle.py` ile yüklenir.
- **Blog:** Yazı yok (`veri/tohumexpress/blog/yazilar.json` = `[]`). Blog sistemi çalışır, yazılar panelden eklenir.
- **İl/ilçe/mahalle listesi:** Tam liste (`veri/tohumexpress/adres/`, kaynak: PTT posta kodu listesi,
  npm "turkey-neighbourhoods", MIT). Ödeme sayfası için gereklidir.

## Lisans ve üçüncü taraf

- Türkiye il haritası: `veri/tohumexpress/harita/` (lisans dosyası klasörde)
- Adres verisi: "turkey-neighbourhoods" (MIT)
- Google ürün taksonomisi: Google Merchant Center herkese açık listesi
