# Yapılandırma: depo kökündeki .env dosyasını (yoksa yalnız ortam değişkenlerini) okur.
# Örnek değerler .env.ornek dosyasındadır. Yayın betikleri eksik değerde açık hata verir;
# --yerel (yerel deneme) eksik değerlerle de çalışır, alan adı için yer tutucu kullanır.
import os, re, sys

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

def _env_dosyasi():
    yol = os.path.join(KOK, os.environ.get('AYAR_DOSYASI', '.env'))  # ör. AYAR_DOSYASI=.env.matbaa (üçüncü site)
    if not os.path.exists(yol): return
    for satir in open(yol, encoding='utf-8'):
        satir = satir.strip()
        if not satir or satir.startswith('#') or '=' not in satir: continue
        k, v = satir.split('=', 1)
        v = re.split(r'\s+#', v, 1)[0]  # satır sonu açıklaması
        k, v = k.strip(), v.strip().strip('"').strip("'")
        if k and k not in os.environ: os.environ[k] = v

_env_dosyasi()

def deger(ad, varsayilan=''):
    v = os.environ.get(ad, '').strip()
    return v if v and not v.startswith('...') else varsayilan

def zorunlu(*adlar):
    """Yayından önce çağrılır: eksik değer varsa hangi değişkenin gerektiğini yazıp çıkar."""
    eksik = [a for a in adlar if not deger(a)]
    if eksik:
        sys.stderr.write('HATA: şu ayarlar eksik: ' + ', '.join(eksik) + '\n'
                         '  .env.ornek dosyasını .env adıyla kopyalayıp doldurun (bkz. KURULUM.md › Yapılandırma).\n')
        sys.exit(2)
    return [deger(a) for a in adlar]
