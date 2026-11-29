# Sprite Atölye — Sipariş Rehberi

Oyunların görsellerini (portre, eşya, doku, **hareketli 8 yönlü karakter**) atölyeye sipariş etmenin tek yolu.
Herhangi bir Claude oturumu (oyun sohbetleri, gece görevleri) ve Mehmet Ali bu rehberle sipariş verir.

## Hızlı başlangıç (Claude oturumu için)

```bash
# 1) atölyeyi bağla (okuma yeterli): add_repo owner=malisah61 repo=sprite-atolye  → klonla
git clone --depth 1 https://github.com/malisah61/sprite-atolye.git /home/claude/sprite-atolye
# 2) sipariş dosyasını yaz (biçim aşağıda) → gönder, bitince sonuçları indir
python3 /home/claude/sprite-atolye/siparis/atolye.py ver siparis.json --hedef malisah61/OYUN --etiket korsanlar --al /tmp/korsanlar
# 3) /tmp/korsanlar/izgara.png'ye Read ile BAK, en iyisini seç, oyuna koy
```

- `ver DOSYA`: sipariş **satır içi** gönderilir (oyun reposuna dosya koymak gerekmez).
  `--hedef` = oyun reposu: `"referans"` görselleri buradan okunur, çıktı klasörü bu adla açılır. Referanssız siparişte gerekmez.
- `ver-repo malisah61/OYUN`: oyun reposundaki `assets/siparis.json`'dan sipariş (eski yöntem; dosya önce gönderilmiş olmalı).
- `--etiket`: kendi siparişini bulmak için kısa ad (boşsa otomatik). Aynı anda çok oturum sipariş verebilir; etiket karışmayı önler.
- `--sadece a,b`: dosyadan yalnızca bu adlar. `--hizli`: hat siparişlerinde yalnızca idle/walk/death (deneme için, ~2 kat hızlı).
- `--bekle` / `--al KLASOR`: bitene kadar bekle / bitince indir. Ayrı ayrı: `durum ETIKET`, `bekle ETIKET`, `al ETIKET KLASOR`, `son [repo]`.
- Komut yalnızca `gh` ve `git` kullanır (GitHub). gh, malisah61/sprite-atolye'de Actions çalıştırabilmeli.
- **`gh workflow run` çalışmaz** (proxy GraphQL'i engelliyor); araç `gh api ... dispatches` kullanır.

Süre: görsel siparişi ~5-15 dk (GPU sırası), kıyafet hattı ~10-20 dk (GPU'suz, Blender), komando hattı ~25 dk.
Paralel en fazla 6 iş; 12 satırlık sipariş ~25-30 dk.

## Sipariş biçimi

Dosya: liste ya da `{"siparisler": [...]}`. Her satır bir iş; `ad` benzersiz (küçük harf, `a-z0-9_-`).

### A) Görsel (motor, yapay zekâ) — portre, eşya, düşman, sahne

```json
{"ad": "portre_zeus", "tur": "karakter", "stil": "pixel", "adet": 3, "seed": 7, "boyut": [1024, 1024],
 "tarif": "İngilizce ayrıntılı tarif, ..., plain flat solid medium gray background",
 "referans": "assets/kartlar/zeus.png", "ref_scale": 0.5, "cikti": "assets/kartlar/zeus.png"}
```
- `tur`: karakter | dusman | esya | sahne … ; `stil`: other | pixel | cartoon | chibi | dark
- `adet` 1-4 aday; araç ızgarada hepsini gösterir — **adaylara bakıp sen seç** (otomatik seçim `gorsel.png`).
- `referans` (isteğe bağlı): kimlik/tarz için hedef repodaki görsel (IP-Adapter). **Hedef repo herkese açık olmalı** (raw.githubusercontent).
- `doku: true` → dikişsiz zemin dokusu (arka plan temizlenmez). `ekstra: true` → iki aşamalı yüksek kalite.
- `cikti`: oyunda konacağı yol (bilgi amaçlı; teslimi sen yaparsın).

### B) Kıyafet hattı — hareketli 8 yönlü karakter (GPU'suz, en tutarlı)

Tek ortak iskeletli gövde (Quaternius UAL, CC0) giydirilir → **8 yön × animasyon** sprite sayfası. Bütün karakterler
aynı tarzda, aynı boyda çıkar; NPC kalabalıkları, oyuncu karakterleri, korsanlar, köylüler için ideal (Puzzle Pirates gibi).

```json
{"ad": "kaptan", "hat": "kiyafet", "kiyafet": {
  "ten": "#e6b38c", "sac": "#e6e6e0", "gomlek": "#f2f2f2", "yelek": "#26336f", "pantolon": "#262633",
  "sapka": "#26336f", "sapka_tur": "kaptan", "alet": "durbun", "sakal": true, "bot": "#38240f",
  "etek": false, "cocuk": false}}
```
- Renkler `"#rrggbb"` ya da `[r, g, b]` (0-1). Verilmeyenler varsayılan.
- `sapka_tur`: uckose | bandana | kaptan | fes | migfer | yok
- `alet` (elde): kilic | tahta_kilic | kupa | cekic | durbun | kure | kese | mizrak | yok
- `sakal`, `etek`, `cocuk` (küçük boy): true/false
- İnce ayar (genelde dokunma): `_aci` kamera açısı (30), `_ortho` yakınlık (2.7), `_bas` baş ölçeği (1.0).
- Animasyonlar: idle (6 kare), walk (8), run (8), crouch (8), action (6, vuruş), plant (8, diz çökme), shoot (5), death (8).
  `--hizli` ile yalnızca idle, walk, death.
- Çıktı: `<ad>_sprite_sheet.png` + `<ad>_sprite_sheet.json` + `onizleme.png` (aşağıda).

### B2) Chibi hattı — Puzzle Pirates tarzı büyük başlı karakterler (GPU'suz, önerilen)

**KayKit** karakterleri (CC0, Kay Lousberg — ticari kullanım serbest, isim gerekmez) giydirilir, boyanır ve 8 yönden çizilir.
Büyük baş, tombul gövde, çizgi film ışığı, koyu dış hat. 9 tip × parça karıştırma × renk × şapka × eşya → sonsuz karakter.

```json
{"ad": "kaptan", "hat": "chibi", "chibi": {
  "tip": "rogue",
  "parcalar": {"pelerin": "yok", "bas": "barbarian"},
  "renk": {"ust": "#1f3a8a", "alt": "#f2f2f2", "bot": "#2a1a12", "sac": "#3a2414", "ten": "#f0c09a"},
  "sapka_ek": "kaptan", "sapka_renk": "#1c2a6b", "sapka_ikinci": "#e8c04a",
  "sakal": "#3a2414", "goz_bandi": false,
  "sag_el": "kilic", "sol_el": "kalkan",
  "animasyonlar": ["idle", "walk", "run", "attack", "hit", "death"]}}
```
- `tip` (gövde ve iskelet): `rogue` (haydut), `rogue_hooded` (kukuletalı), `barbarian` (barbar), `knight` (şövalye), `mage` (büyücü),
  `iskelet_savasci`, `iskelet_buyucu`, `iskelet_haydut`, `iskelet_er` (düşman iskeletler).
- `parcalar`: `bas`, `govde`, `kollar`, `bacaklar`, `sapka`, `pelerin` → başka bir tip ya da `"yok"`. Hepsi aynı iskelette; karıştırılabilir
  (ör. barbar kafası + haydut gövdesi + şövalye bacakları). `sapka_ek` verilince tipin kendi şapkası/miğferi otomatik çıkar.
- `renk` rolleri: `ten`, `sac`, `ust` (ana kıyafet), `ust2` (ikinci kıyafet / pelerin), `alt` (pantolon), `bot`, `deri` (kemer,
  eldiven), `metal`. Doku hücresi gölgesiyle birlikte boyanır. İskelet tiplerinde renk yok.
- `sapka_ek`: `uckose` (üç köşe korsan), `kaptan` (büyük + şerit), `bandana` (`sapka_ikinci` verilirse puantiyeli), `fes`, `yok`.
- `sakal`: renk (yoksa sakalsız). `goz_bandi`: true.
- `sag_el` / `sol_el`: kilic, buyuk_kilic, hancer, balta, buyuk_balta, arbalet, buyuk_arbalet, kupa, bomba, asa, degnek,
  kalkan, kalkan_kare, kalkan_rozet, kalkan_dikenli, kalkan_barbar, kitap, acik_kitap, yok (sol elde kılıç/hançer/balta otomatik sol el modeli).
- `animasyonlar` (varsayılan idle, walk, run, attack, hit, death; en fazla 8 kare): idle, walk, run, attack (tek el kesme),
  attack2 (iki el), stab, shoot (arbalet), cast (büyü), block, hit, death, cheer, interact, pickup, jump, sit, punch, throw,
  dodge, idle_bos (silahsız bekleme), lie. Türkçe de olur (bekle, yuru, kos, saldir, ates, buyu, hasar, olum, sevinc, zipla, otur…).
  Ayrıca KayKit'in 76 animasyonunun adı doğrudan yazılabilir (ör. "Sit_Chair_Idle", "Spellcast_Long").
- İnce ayar: `kare` (128), `_aci` (40° kamera), `_olcek` (3.4), `dis_hat` (true), `golge` (true).
- Çıktı: `<ad>_sprite_sheet.png/.json` (düzen aşağıda), `onizleme.png`, `gorsel.png` (512 px tanıtım).
- Süre: hızlı ~8 dk, tam (6 animasyon) ~15-20 dk. Lisans notu: KayKit CC0; oyunun kredilerine "KayKit by Kay Lousberg" yazmak nazik ama zorunlu değil.

### C) Komando hattı — kendi tarifinden 3D'ye, 8 yönlü karakter

Görsel üretilir (T-poz) → TripoSR ile 3D → UAL iskeletine oturtulur → 8 yön × 8 animasyon. Kıyafet hattında olmayan
özel görünüşler için (üniforma, zırh, yaratık-insan). Daha yavaş ve daha az tutarlı.

```json
{"ad": "alman_dag", "hat": "komando", "tur": "karakter", "stil": "other", "adet": 3,
 "tarif": "German mountain trooper, grey-green uniform, edelweiss cap ...", "ekipman": ["rifle", "helmet"]}
```

## Sprite sayfası düzeni (B ve C)

`<ad>_sprite_sheet.json`:
```json
{"frame": 128, "cols": 16, "slot": 8, "slots_per_row": 2, "directions": 8, "display_px": 160,
 "anims": {"idle": {"slot": 0, "frames": 6, "fps": 6, "loop": true}, "walk": {"slot": 8, "frames": 8, "fps": 10, "loop": true}, ...},
 "pivot": [64.0, 96.8]}
```
- Kare `frame`×`frame` px. Her animasyon `slot`'tan başlar; yön `d` (0=Doğu 1=GD 2=Güney 3=GB 4=Batı 5=KB 6=Kuzey 7=KD,
  Godot açısı) için mutlak slot `s = slot + d`; satır `s // slots_per_row`, sütun başlangıcı `(s % slots_per_row) * slot`;
  kare `i` → x = (sütun başlangıcı + i) × frame, y = satır × frame.
- `pivot`: ayak noktası (karenin içinde). Godot'ta `AnimatedSprite2D.offset = (frame/2 - pivot)`.
- Komando reposundaki `commando.gd` / Sea of Puzzle `karakter.gd` bu düzeni okur — örnek oradan alınabilir.

## Çıktılar nerede

`malisah61/sprite-atolye` → `deneme-sonuclari` dalı → `siparis/<repo>/<zaman>[-etiket]/<ad>/`:
`gorsel.png` (seçilen), `aday_1..N.png`, `bilgi.json`, (hat) `<ad>_sprite_sheet.png/.json`, `onizleme.png`, `kiyafet.json`.
`atolye.py al` bunları indirir ve `izgara.png` (her satır bir sipariş) yapar.

## Kurallar
- Sipariş vermek motoru (modal/) DEĞİŞTİRMEZ; "motor tek oturumdan" kuralı sipariş için geçerli değil. Ama aynı anda çok
  büyük sipariş verme (GPU sırası paylaşılıyor; Modal bütçesi aylık 30 $). Kıyafet hattı GPU kullanmaz.
- Adaylara **gerçekten bak** (Read ile izgara.png). Kültür/tarz yanlışsa tarifi düzeltip bir tur daha sipariş et (en fazla 2 tur).
- Oyuna koyarken kullanıcıya PR açtırma; kendi oyun reposunun ana dalına doğrudan işle (kullanıcı tercihi).
