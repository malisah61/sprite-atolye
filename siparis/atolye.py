#!/usr/bin/env python3
"""Sprite Atölye sipariş aracı — herhangi bir Claude oturumu (ya da kişi) için tek komutla sipariş.

Gerekli: gh (GitHub CLI, malisah61/sprite-atolye'ye okuma + Actions çalıştırma izni), git, python3 (+ Pillow ızgara için).
Ağ: yalnızca gh api ve git (github.com) kullanılır; Modal'a doğrudan istek yok.

  python3 siparis/atolye.py ver SIPARIS.json [--hedef malisah61/oyun] [--etiket ad] [--sadece a,b] [--hizli] [--bekle] [--al KLASOR]
      SIPARIS.json: liste ya da {"siparisler": [...]} (biçim: SIPARIS.md). Dosya hedef repoya konmaz; satır içi gönderilir.
      --hedef: referans görselleri ("referans": "assets/...") bu repodan okunur ve çıktı klasörü bu adla açılır.
               Varsayılan malisah61/sprite-atolye (referanssız siparişler için).
  python3 siparis/atolye.py ver-repo malisah61/oyun [--dosya assets/siparis.json] [--etiket ad] ...   (repodaki dosyadan)
  python3 siparis/atolye.py durum ETIKET              → çalışmanın durumu
  python3 siparis/atolye.py bekle ETIKET [--dk 60]   → bitene kadar bekler (en fazla dk)
  python3 siparis/atolye.py al ETIKET KLASOR          → deneme-sonuclari'ndan çıktıları KLASOR'e indirir + KLASOR/izgara.png
  python3 siparis/atolye.py son [REPO]                → son sipariş klasörleri

Çıktı klasöründe her sipariş için: gorsel.png (seçilen), aday_1..N.png, bilgi.json; kıyafet/komando hattında
<ad>_sprite_sheet.png + <ad>_sprite_sheet.json (8 yön × animasyonlar, Godot için düzen) + onizleme.png.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

REPO = "malisah61/sprite-atolye"
WF = "siparis.yml"


def gh(*a, girdi=None):
    r = subprocess.run(["gh", *a], capture_output=True, text=True, input=girdi)
    if r.returncode:
        sys.exit(f"gh hata: {' '.join(a[:4])}…\n{r.stderr.strip()}")
    return r.stdout


def otomatik_etiket():
    return time.strftime("s%m%d%H%M%S")


def dispatch(hedef, etiket, icerik="", dosya="assets/siparis.json", sadece="", hizli=False, dal="main", onceki=""):
    govde = {"ref": "main", "inputs": {"hedef": hedef, "dal": dal, "dosya": dosya, "sadece": sadece,
                                        "hizli": "true" if hizli else "false", "onceki": onceki,
                                        "icerik": icerik, "etiket": etiket}}
    gh("api", "-X", "POST", f"repos/{REPO}/actions/workflows/{WF}/dispatches", "--input", "-", girdi=json.dumps(govde))
    print(f"sipariş gönderildi: hedef={hedef} etiket={etiket}")
    # çalışmayı bul (run-name "Sipariş <hedef> <etiket>")
    for _ in range(20):
        time.sleep(4)
        run = bul(etiket)
        if run:
            print(f"çalışma: {run['html_url']}")
            return run
    print("çalışma henüz listede yok; 'durum' ile sonra bak")


def bul(etiket):
    out = gh("api", f"repos/{REPO}/actions/workflows/{WF}/runs?per_page=30")
    for r in json.loads(out)["workflow_runs"]:
        if (r.get("display_title") or r.get("name", "")).endswith(" " + etiket):
            return r
    return None


def ozet(run):
    j = json.loads(gh("api", f"repos/{REPO}/actions/runs/{run['id']}/jobs?per_page=100"))["jobs"]
    say = {}
    for x in j:
        k = x["conclusion"] or x["status"]
        say[k] = say.get(k, 0) + 1
    hata = [x["name"] for x in j if x["conclusion"] == "failure"]
    return f"{run['status']} {run.get('conclusion') or ''} | işler: {say}" + (f" | HATA: {hata}" if hata else "")


def bekle(etiket, dk=60):
    son = time.time() + dk * 60
    while time.time() < son:
        run = bul(etiket)
        if run:
            run = json.loads(gh("api", f"repos/{REPO}/actions/runs/{run['id']}"))
            print(time.strftime("%H:%M:%S"), ozet(run), flush=True)
            if run["status"] == "completed":
                return run
        time.sleep(30)
    print("süre doldu; hâlâ çalışıyor olabilir")


def klasorler():
    """deneme-sonuclari dalındaki siparis/<repo>/<zaman>[-etiket] klasörleri (git ağaç API'siyle)."""
    t = json.loads(gh("api", f"repos/{REPO}/git/trees/deneme-sonuclari:siparis"))
    sonuc = []
    for repo in t["tree"]:
        if repo["type"] != "tree":
            continue
        alt = json.loads(gh("api", f"repos/{REPO}/git/trees/{repo['sha']}"))
        sonuc += [f"siparis/{repo['path']}/{x['path']}" for x in alt["tree"] if x["type"] == "tree"]
    return sorted(sonuc, key=lambda s: s.split("/")[-1])


def al(etiket, hedef_klasor):
    eslesen = [k for k in klasorler() if k.endswith("-" + etiket)]
    if not eslesen:
        sys.exit(f"'{etiket}' etiketli çıktı yok (sipariş bitmemiş ya da başarısız olabilir)")
    yol = eslesen[-1]
    os.makedirs(hedef_klasor, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--sparse", "-b", "deneme-sonuclari",
                        f"https://github.com/{REPO}.git", tmp], check=True)
        subprocess.run(["git", "-C", tmp, "sparse-checkout", "set", yol], check=True)
        subprocess.run(["cp", "-r", os.path.join(tmp, yol) + "/.", hedef_klasor], check=True)
    print(f"indirildi: deneme-sonuclari/{yol} → {hedef_klasor}")
    izgara(hedef_klasor)
    return yol


def izgara(klasor):
    """Her sipariş bir satır: adaylar (aday_*.png) ya da onizleme.png. Claude'un tek bakışta seçmesi için."""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print("Pillow yok; izgara.png atlandı")
        return
    satirlar = []
    for ad in sorted(os.listdir(klasor)):
        d = os.path.join(klasor, ad)
        if not os.path.isdir(d):
            continue
        res = sorted(f for f in os.listdir(d) if f.startswith("aday_") and f.endswith(".png"))
        if os.path.exists(os.path.join(d, "onizleme.png")):
            res = ["onizleme.png"]
        elif not res and os.path.exists(os.path.join(d, "gorsel.png")):
            res = ["gorsel.png"]
        if res:
            satirlar.append((ad, [os.path.join(d, f) for f in res]))
    if not satirlar:
        return
    H = 200
    rows = []
    for ad, yollar in satirlar:
        ims = []
        for y in yollar:
            im = Image.open(y).convert("RGBA")
            im = im.resize((max(1, int(im.width * H / im.height)), H))
            ims.append(im)
        w = 140 + sum(i.width + 8 for i in ims)
        row = Image.new("RGB", (w, H), (30, 30, 36))
        ImageDraw.Draw(row).text((6, H // 2 - 6), ad[:20], fill="white")
        x = 140
        for im in ims:
            bg = Image.new("RGB", im.size, (70, 70, 78))
            bg.paste(im, mask=im.split()[3])
            row.paste(bg, (x, 0))
            x += im.width + 8
        rows.append(row)
    W = max(r.width for r in rows)
    out = Image.new("RGB", (W, len(rows) * (H + 6)), (20, 20, 24))
    for i, r in enumerate(rows):
        out.paste(r, (0, i * (H + 6)))
    p = os.path.join(klasor, "izgara.png")
    out.save(p)
    print("ızgara:", p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="k", required=True)
    for ad in ("ver", "ver-repo"):
        p = sub.add_parser(ad)
        p.add_argument("kaynak")
        p.add_argument("--hedef", default=REPO)
        p.add_argument("--dosya", default="assets/siparis.json")
        p.add_argument("--dal", default="main")
        p.add_argument("--etiket", default="")
        p.add_argument("--sadece", default="")
        p.add_argument("--onceki", default="")
        p.add_argument("--hizli", action="store_true")
        p.add_argument("--bekle", action="store_true")
        p.add_argument("--dk", type=int, default=60)
        p.add_argument("--al", default="")
    p = sub.add_parser("durum"); p.add_argument("etiket")
    p = sub.add_parser("bekle"); p.add_argument("etiket"); p.add_argument("--dk", type=int, default=60)
    p = sub.add_parser("al"); p.add_argument("etiket"); p.add_argument("klasor")
    p = sub.add_parser("son"); p.add_argument("repo", nargs="?", default="")
    a = ap.parse_args()

    if a.k in ("ver", "ver-repo"):
        etiket = a.etiket or otomatik_etiket()
        if a.k == "ver":
            d = json.load(open(a.kaynak))
            liste = d["siparisler"] if isinstance(d, dict) else d
            icerik = json.dumps({"siparisler": liste}, ensure_ascii=False, separators=(",", ":"))
            if len(icerik) > 60000:
                sys.exit("sipariş çok uzun (>60 KB); ikiye böl ya da ver-repo kullan")
            dosya = "assets/_atolye_siparis.json" if a.hedef != REPO else "siparis/_satir_ici.json"
            dispatch(a.hedef, etiket, icerik, dosya, a.sadece, a.hizli, a.dal, a.onceki)
        else:
            dispatch(a.kaynak, etiket, "", a.dosya, a.sadece, a.hizli, a.dal, a.onceki)
        print(f"ETIKET={etiket}")
        if a.bekle or a.al:
            run = bekle(etiket, a.dk)
            if a.al and run and run["status"] == "completed":
                al(etiket, a.al)
    elif a.k == "durum":
        run = bul(a.etiket)
        print(ozet(json.loads(gh("api", f"repos/{REPO}/actions/runs/{run['id']}"))) if run else "bulunamadı")
    elif a.k == "bekle":
        bekle(a.etiket, a.dk)
    elif a.k == "al":
        al(a.etiket, a.klasor)
    elif a.k == "son":
        for k in klasorler()[-15:] if not a.repo else [k for k in klasorler() if f"/{a.repo.split('/')[-1]}/" in k][-15:]:
            print(k)


if __name__ == "__main__":
    main()
