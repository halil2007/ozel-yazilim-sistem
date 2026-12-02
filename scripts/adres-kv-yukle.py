#!/usr/bin/env python3
# Türkiye il/ilçe/mahalle listesini (veri/tohumexpress/adres/*.json) KV'ye yükler: "adres:iller" ve "adres:<plaka>".
# Ödeme sayfası ve panelde manuel sipariş il/ilçe/mahalle seçimi bu anahtarlardan beslenir; her mağazanın KV'sine bir kez yüklenir.
#   python3 scripts/adres-kv-yukle.py --uzak            # birinci mağazanın KV'si (TE_KV_ID)
#   python3 scripts/adres-kv-yukle.py --uzak --ikinci   # ikinci mağazanın KV'si (IP_KV_ID)
#   python3 scripts/adres-kv-yukle.py --yerel <klasör>  # yerel deneme: <klasör>/.wrangler/state içine (wrangler dev aynı klasörden çalışmalı)
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ayar

A = os.path.join(ayar.KOK, 'veri', 'tohumexpress', 'adres')
toplu = [{'key': 'adres:' + f[:-5], 'value': open(os.path.join(A, f), encoding='utf-8').read()} for f in sorted(os.listdir(A)) if f.endswith('.json')]
dosya = os.path.join(tempfile.mkdtemp(prefix='adres-'), 'adres.json'); json.dump(toplu, open(dosya, 'w', encoding='utf-8'), ensure_ascii=False)
arg = sys.argv[1:]
if '--yerel' in arg:
    d = os.path.abspath(arg[arg.index('--yerel') + 1])
    if not os.path.exists(os.path.join(d, 'wrangler.json')):
        json.dump({'name': 'yerel', 'main': 'worker.mjs', 'compatibility_date': '2025-09-01', 'kv_namespaces': [{'binding': 'SIPARIS', 'id': 'yerel'}]}, open(os.path.join(d, 'wrangler.json'), 'w'))
    komut, cwd, env = ['npx', '-y', 'wrangler@4', 'kv', 'bulk', 'put', dosya, '--binding', 'SIPARIS', '--local'], d, os.environ
elif '--uzak' in arg:
    ad = 'IP_KV_ID' if '--ikinci' in arg else 'TE_KV_ID'
    hesap, kv = ayar.zorunlu('CLOUDFLARE_HESAP_ID', ad)
    komut, cwd, env = ['npx', '-y', 'wrangler@4', 'kv', 'bulk', 'put', dosya, '--namespace-id', kv, '--remote'], ayar.KOK, {**os.environ, 'CLOUDFLARE_ACCOUNT_ID': hesap}
else:
    sys.exit(__doc__ or 'Kullanım: --uzak [--ikinci] | --yerel <klasör>')
print(len(toplu), 'anahtar yükleniyor...')
sys.exit(subprocess.run(komut, cwd=cwd, env=env).returncode)
