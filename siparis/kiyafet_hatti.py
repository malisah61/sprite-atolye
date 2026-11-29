"""Kıyafet hattı (Blender, ekransız, motor/Modal KULLANMAZ): tek ortak gövde (Quaternius UAL, CC0) → kıyafet
renkleri + saç/sakal + şapka + eldeki alet → 8 yön × 8 animasyonlu sprite sayfası.
Bütün NPC'ler aynı gövdeden, aynı tarzda çıkar; yeni karakter = kiyafet sözlüğüne bir satır.

Kullanım:
  blender -b --python siparis/kiyafet_hatti.py -- cikis_klasoru ad kiyafet.json [--quick]

kiyafet.json (Sea of Puzzle karakter.gd PALETLER ile aynı anahtarlar; renkler sRGB 0-1 ya da "#rrggbb"):
  {"ten", "sac", "gomlek", "yelek", "pantolon", "sapka", "sapka_tur": uckose|bandana|kaptan|fes|migfer|yok,
   "sakal": bool, "alet": kilic|tahta_kilic|kupa|cekic|durbun|kure|kese|mizrak|yok, "etek": bool, "cocuk": bool,
   "bot": renk (isteğe bağlı)}
Görünüm: Puzzle Pirates gibi çizgi film (toon gölgeleme + dış hat, biraz büyük baş); kamera 40°.
"""
import json
import math
import os
import sys
import tempfile

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
AD = argv[1]
K = json.load(open(os.path.abspath(argv[2])))
QUICK = "--quick" in argv

ORTAK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "iskelet")
sys.path.insert(0, os.path.join(ORTAK, "tools", "blender"))
os.chdir(ORTAK)
import asker as A  # noqa: E402
import asker2 as U  # noqa: E402

# görünüm: Puzzle Pirates gibi çizgi film — düz renk bantlı gölgeleme (Toon BSDF + ortam dolgusu), ince koyu dış hat,
# biraz büyük baş. Kamera 30° (yüzler görünsün). kiyafet.json'da "_aci", "_ortho", "_bas" ile değişir.
A.ELEVATION = float(K.get("_aci", 30.0))
A.ORTHO = float(K.get("_ortho", 2.7))
A.SAMPLES = 16 if not QUICK else 8
BAS_OLCEK = float(K.get("_bas", 1.0))   # 1.0: normal oran (büyütme bu iskelette güvenilir değil)
ORTAM = 0.5   # gölgede kalan yüzün rengi = taban rengin %50'si (siyaha düşmesin)


def toon_mat(name, color, rough=0.8, isik=0.0):
    key = (name, tuple(color), isik)
    if key in A._materials:
        return A._materials[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    c = A.srgb(color)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    toon = nt.nodes.new("ShaderNodeBsdfToon")
    toon.component = "DIFFUSE"
    toon.inputs["Color"].default_value = c
    toon.inputs["Size"].default_value = 0.55
    toon.inputs["Smooth"].default_value = 0.06
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = c
    em.inputs["Strength"].default_value = ORTAM + isik
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(toon.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    A._materials[key] = m
    return m


A.mat = toon_mat

def renk(v, varsayilan=(0.5, 0.5, 0.5)):
    if v is None:
        return varsayilan
    if isinstance(v, str):
        v = v.lstrip("#")
        return tuple(int(v[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return tuple(float(x) for x in v[:3])


bpy.ops.wm.read_factory_settings(use_empty=True)
A._materials.clear()
A.setup_scene()
sc = bpy.context.scene
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.15
for ob in sc.objects:
    if ob.type == "LIGHT":
        ob.data.energy = 1.9
        ob.data.angle = math.radians(2)
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "ABSOLUTE"
sc.render.line_thickness = 1.5
fs = sc.view_layers[0].freestyle_settings
sc.view_layers[0].use_freestyle = True
hat = fs.linesets[0] if len(fs.linesets) else fs.linesets.new("hat")
hat.select_by_visibility = True
hat.select_silhouette = True
hat.select_border = False   # zemin düzleminin kenarı çizilmesin
hat.select_crease = False
if hat.linestyle is None:
    hat.linestyle = bpy.data.linestyles.new("cizgi")
hat.linestyle.color = (0.10, 0.06, 0.04)
hat.linestyle.thickness = 1.5

# ---------------------------------------------------------------- gövde
rig, body = U.load_ual()
rig.animation_data_create()
rig.animation_data.action = None
for pb in rig.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_quaternion = (1, 0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
if K.get("cocuk"):
    rig.parent.scale = (0.72, 0.72, 0.72)
bpy.context.view_layer.update()

mats = {
    "ten": A.mat("k_ten", renk(K.get("ten"), (0.9, 0.7, 0.55)), 0.6),
    "gomlek": A.mat("k_gomlek", renk(K.get("gomlek"), (0.9, 0.9, 0.9)), 0.85),
    "yelek": A.mat("k_yelek", renk(K.get("yelek"), (0.5, 0.2, 0.15)), 0.8),
    "pantolon": A.mat("k_pantolon", renk(K.get("pantolon"), (0.25, 0.25, 0.4)), 0.85),
    "bot": A.mat("k_bot", renk(K.get("bot"), (0.22, 0.14, 0.08)), 0.45),
}
SIRA = ["ten", "gomlek", "yelek", "pantolon", "bot"]
body.data.materials.clear()
for k in SIRA:
    body.data.materials.append(mats[k])
gad = {g.index: g.name for g in body.vertex_groups}


def bolge(kemik):
    b = kemik.lower()
    if "head" in b or "neck" in b or "hand" in b or "f_" in b or "thumb" in b:
        return "ten"
    if "foot" in b or "toe" in b:
        return "bot"
    if "shin" in b or "thigh" in b or "hips" in b:
        return "pantolon"
    if "arm" in b or "shoulder" in b:
        return "gomlek"
    return "yelek"


vb = []
for v in body.data.vertices:
    en, ew = "yelek", -1.0
    for g in v.groups:
        if g.weight > ew:
            ew, en = g.weight, bolge(gad.get(g.group, ""))
    vb.append(en)
for p in body.data.polygons:
    oy = {}
    for vi in p.vertices:
        oy[vb[vi]] = oy.get(vb[vi], 0) + 1
    p.material_index = SIRA.index(max(oy, key=oy.get))
    p.use_smooth = True

# ---------------------------------------------------------------- büyük baş (çizgi film oranı)
# Dinlenme pozundaki ağda baş köşeleri boyun noktası etrafında büyütülür; ağırlıkla karışır (boyun yumuşak geçer).
# İskelet bu ağı deforme ettiği için her hareket karesinde kendiliğinden geçerli olur.
if abs(BAS_OLCEK - 1.0) > 1e-3:
    bas_g = {i for i, n in gad.items() if "head" in n.lower()}
    pb = rig.pose.bones[U.BONE["head"]]
    boyun = body.matrix_world.inverted() @ (rig.matrix_world @ pb.bone.head_local)
    sayi = 0
    anahtarlar = list(body.data.shape_keys.key_blocks) if body.data.shape_keys else []
    for v in body.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in bas_g)
        if w > 0.0:
            f = 1.0 + (BAS_OLCEK - 1.0) * min(1.0, w)
            v.co = boyun + (v.co - boyun) * f
            for kb in anahtarlar:   # şekil anahtarı varsa render köşeleri oradan okur
                kb.data[v.index].co = boyun + (kb.data[v.index].co - boyun) * f
            sayi += 1
    print(f"  şekil anahtarı: {len(anahtarlar)}, ağ sayısı: {len([o for o in bpy.data.objects if o.type == 'MESH'])}", flush=True)
    body.data.update()
    bpy.context.view_layer.update()
    print(f"  baş büyütüldü: x{BAS_OLCEK} ({sayi} köşe)", flush=True)

# ---------------------------------------------------------------- aksesuarlar
B = U.BONE


def nokta(kemik, uc=False):
    pb = rig.pose.bones[B[kemik]]
    return rig.matrix_world @ (pb.tail if uc else pb.head)


hp = nokta("head")
sp = nokta("spine")
hb = nokta("hips")
hr = nokta("hand_r", True)
# başın gerçek ölçüleri: gövde ağında baş kemiğine ait köşelerden (şapka yüzü kapatmasın)
dg = bpy.context.evaluated_depsgraph_get()
be = body.evaluated_get(dg)
bas_kemik = {i for i, n in gad.items() if "head" in n.lower()}
bas_v = [be.matrix_world @ be.data.vertices[i].co for i, v in enumerate(body.data.vertices)
         if v.groups and max(v.groups, key=lambda g: g.weight).group in bas_kemik]
if bas_v:
    bas_ust = max(v.z for v in bas_v)
    bas_alt = min(v.z for v in bas_v)
    bas_r = max(max(v.x for v in bas_v) - min(v.x for v in bas_v), 0.16) / 2
    bas_on = min(v.y for v in bas_v)
else:
    bas_ust, bas_alt, bas_r, bas_on = hp.z + 0.22, hp.z, 0.1, hp.y - 0.1
bas_z = (bas_ust + hp.z) / 2         # başın merkezi: baş kemiğinin dibi (kafatası tabanı) ile tepe arası
bas_h = (bas_ust - hp.z) / 2         # başın dikey yarıçapı
print(f"  baş merkezi={bas_z:.2f} dikey yarıçap={bas_h:.2f} kemik dibi={hp.z:.2f}", flush=True)
pbh = rig.pose.bones[B["hand_r"]]
el_bas = rig.matrix_world @ pbh.head
EL = (hr - el_bas).normalized()      # dinlenme pozunda elin baktığı yön; eldeki eşya bu yönde uzanır
EL_ROT = EL.to_track_quat("Z", "Y").to_euler()


def elde(ob, uzaklik):
    """Eşyayı elin ucundan EL yönünde 'uzaklik' metre ileriye, eksenini EL'e hizalayarak bağla."""
    tak(ob, "hand_r", tuple(hr + EL * uzaklik), tuple(EL_ROT))
print(f"  baş: üst={bas_ust:.2f} alt={bas_alt:.2f} yarıçap={bas_r:.2f}", flush=True)
top_z = bas_ust


def tak(ob, kemik, loc, rot=(0, 0, 0)):
    A.attach(ob, rig, B[kemik], loc, rot)


m_sac = A.mat("k_sac", renk(K.get("sac"), (0.25, 0.15, 0.08)), 0.7)
m_sapka = A.mat("k_sapka", renk(K.get("sapka"), (0.1, 0.1, 0.1)), 0.6)
celik = A.mat("k_celik", (0.82, 0.82, 0.88), 0.25)
altin = A.mat("k_altin", (0.9, 0.7, 0.18), 0.35)
tahta = A.mat("k_tahta", (0.45, 0.28, 0.12), 0.6)

# yüz: çizgi film gözleri (beyaz + koyu göz bebeği) — mankenin yüzü boş
goz_beyaz = toon_mat("k_goz_beyaz", (0.97, 0.97, 0.95), isik=0.3)
goz_bebek = toon_mat("k_goz_bebek", (0.08, 0.06, 0.05))
for yan in (-1, 1):
    gx = hp.x + yan * bas_r * 0.36
    gz = bas_z + bas_h * 0.12
    tak(A.sphere("goz", bas_r * 0.2, goz_beyaz, (1.0, 0.5, 1.15), 10, 6), "head", (gx, bas_on + 0.012, gz))
    tak(A.sphere("bebek", bas_r * 0.11, goz_bebek, (1.0, 0.5, 1.1), 8, 5), "head", (gx, bas_on - 0.0, gz - bas_r * 0.02))

# saç (başın üstü ve arkası, yüz açık) ve sakal (çenede)
tak(A.sphere("sac", bas_r * 1.07, m_sac, (1.04, 1.0, bas_h / bas_r * 0.98), 14, 9), "head",
    (hp.x, hp.y + bas_r * 0.22, bas_z + bas_h * 0.18))
tak(A.sphere("ense", bas_r * 0.95, m_sac, (1.0, 0.75, 0.9), 12, 8), "head",
    (hp.x, hp.y + bas_r * 0.45, bas_z - bas_h * 0.3))
if K.get("sakal"):
    tak(A.sphere("sakal", bas_r * 0.6, m_sac, (1.25, 0.6, 0.85), 10, 6), "head", (hp.x, bas_on + 0.03, bas_z - bas_h * 0.62))

tur = K.get("sapka_tur", "yok")
if tur == "uckose":
    tak(A.cyl("tricorn_kenar", bas_r * 2.3, bas_r * 2.3, 0.025, m_sapka, 3), "head", (hp.x, hp.y, top_z - 0.01))
    tak(A.cyl("tricorn_serit", bas_r * 2.33, bas_r * 2.33, 0.01, altin, 3), "head", (hp.x, hp.y, top_z + 0.004))
    tak(A.cyl("tricorn_tac", bas_r * 0.95, bas_r * 1.1, 0.08, m_sapka, 12), "head", (hp.x, hp.y, top_z + 0.03))
elif tur == "bandana":
    tak(A.sphere("bandana", bas_r * 1.12, m_sapka, (1.0, 1.05, 0.55), 12, 6), "head", (hp.x, hp.y + 0.01, bas_ust - bas_r * 0.35))
    tak(A.box("bandana_kuyruk", (0.05, 0.03, 0.11), m_sapka), "head", (hp.x, hp.y + bas_r * 1.05, bas_ust - bas_r * 0.9))
elif tur == "kaptan":
    tak(A.cyl("kaptan_sapka", bas_r * 1.25, bas_r * 1.15, 0.08, m_sapka, 14), "head", (hp.x, hp.y, top_z + 0.01))
    tak(A.cyl("kaptan_serit", bas_r * 1.17, bas_r * 1.17, 0.018, altin, 14), "head", (hp.x, hp.y, top_z - 0.02))
    tak(A.box("kaptan_siper", (bas_r * 1.6, 0.08, 0.015), A.mat("k_siper", (0.05, 0.05, 0.06), 0.3)), "head",
        (hp.x, bas_on - 0.02, top_z - 0.03))
elif tur == "fes":
    tak(A.cyl("fes", bas_r * 0.8, bas_r * 0.95, 0.13, A.mat("k_fes", (0.75, 0.1, 0.1), 0.7), 12), "head",
        (hp.x, hp.y, top_z + 0.04))
    tak(A.box("fes_puskul", (0.012, 0.012, 0.08), A.mat("k_puskul", (0.05, 0.05, 0.05), 0.7)), "head",
        (hp.x + bas_r * 0.8, hp.y, top_z + 0.02))
elif tur == "migfer":
    tak(A.sphere("migfer", bas_r * 1.25, m_sapka, (1.0, 1.05, 0.8), 12, 8), "head", (hp.x, hp.y + 0.01, bas_ust - bas_r * 0.3))
    tak(A.cyl("migfer_kenar", bas_r * 1.4, bas_r * 1.35, 0.03, m_sapka, 12), "head", (hp.x, hp.y + 0.015, bas_ust - bas_r * 0.85))
    tak(A.box("migfer_sorguc", (0.025, bas_r * 1.6, 0.07), A.mat("k_sorguc", (0.8, 0.1, 0.1), 0.8)), "head",
        (hp.x, hp.y, bas_ust + bas_r * 0.55))

if K.get("etek"):
    # etek: belden dizin altına, hafif genişleyen (kalça kemiğine bağlı)
    tak(A.cyl("etek", 0.15, 0.21, 0.5, mats["pantolon"], 16), "hips", (hb.x, hb.y, hb.z - 0.17))
tak(A.cyl("kemer", 0.165, 0.165, 0.05, A.mat("k_kemer", (0.25, 0.15, 0.07), 0.5), 14), "hips",
    (hb.x, hb.y, hb.z + 0.08))

alet = K.get("alet", "yok")
if alet in ("kilic", "tahta_kilic"):
    ag = celik if alet == "kilic" else tahta
    boy = 0.55 if alet == "kilic" else 0.4
    elde(A.box("kilic_ag", (0.02, 0.06, boy), ag), 0.05 + boy / 2)
    elde(A.box("kilic_siper", (0.11, 0.05, 0.025), altin if alet == "kilic" else tahta), 0.04)
elif alet == "kupa":
    tak(A.cyl("kupa", 0.05, 0.05, 0.11, tahta, 10), "hand_r", tuple(hr + EL * 0.03))
    tak(A.cyl("kopuk", 0.052, 0.045, 0.025, A.mat("k_kopuk", (0.97, 0.95, 0.85), 0.9), 10), "hand_r",
        tuple(hr + EL * 0.03 + Vector((0, 0, 0.065))))
elif alet == "cekic":
    elde(A.box("cekic_sap", (0.03, 0.03, 0.30), tahta), 0.15)
    elde(A.box("cekic_bas", (0.13, 0.05, 0.05), A.mat("k_demir", (0.3, 0.3, 0.32), 0.3)), 0.30)
elif alet == "durbun":
    elde(A.cyl("durbun", 0.03, 0.04, 0.28, altin, 10), 0.06)
elif alet == "kure":
    tak(A.sphere("kure", 0.07, toon_mat("k_kure", (0.55, 0.85, 1.0), isik=0.9), (1, 1, 1), 12, 8), "hand_r",
        tuple(hr + EL * 0.06))
elif alet == "kese":
    tak(A.sphere("kese", 0.06, A.mat("k_kese", (0.55, 0.38, 0.18), 0.8), (1, 1, 1.2), 10, 6), "hips",
        (hb.x + 0.18, hb.y - 0.02, hb.z - 0.02))
    tak(A.sphere("kese_altin", 0.025, altin, (1, 1, 1), 8, 5), "hips", (hb.x + 0.18, hb.y - 0.02, hb.z + 0.05))
elif alet == "mizrak":
    # sırta çapraz asılı (Komando'daki tüfek gibi): her harekette düzgün durur
    tak(A.cyl("mizrak_sap", 0.018, 0.018, 1.6, tahta, 6), "spine", (sp.x + 0.05, sp.y + 0.15, sp.z + 0.1),
        (0, math.radians(24), 0))
    tak(A.cyl("mizrak_uc", 0.04, 0.0, 0.16, celik, 6), "spine",
        (sp.x + 0.05 + math.sin(math.radians(24)) * 0.88, sp.y + 0.15, sp.z + 0.1 + math.cos(math.radians(24)) * 0.88),
        (0, math.radians(24), 0))
print(f"  {AD}: şapka={tur} alet={alet} etek={bool(K.get('etek'))} çocuk={bool(K.get('cocuk'))}", flush=True)

# ---------------------------------------------------------------- render (komando_hatti ile aynı sayfa düzeni)
anims = U.ANIMS if not QUICK else [a for a in U.ANIMS if a[0] in ("idle", "walk", "death")]
n_slots = len(anims) * A.DIRS
rows = (n_slots + A.SLOTS_PER_ROW - 1) // A.SLOTS_PER_ROW
cols = A.SLOT * A.SLOTS_PER_ROW
F = A.FRAME
sheet = np.zeros((rows * F, cols * F, 4), dtype=np.float32)
tmp_png = os.path.join(tempfile.mkdtemp(), "f.png")
layout = {"frame": F, "cols": cols, "slot": A.SLOT, "slots_per_row": A.SLOTS_PER_ROW,
          "directions": A.DIRS, "filter": "linear", "display_px": 160, "anims": {},
          "kaynak": "Sprite Atölye kıyafet hattı (UAL gövde + kıyafet, çizgi film)"}
slot = 0
for anim, act_name, n, fps, loop in anims:
    act = bpy.data.actions[act_name]
    rig.animation_data.action = act
    f0, f1 = act.frame_range
    span = f1 - f0
    layout["anims"][anim] = {"slot": slot, "frames": n, "fps": fps, "loop": loop}
    for d in range(A.DIRS):
        theta = d * math.tau / A.DIRS
        rig.parent.rotation_euler = (0, 0, math.pi / 2 - theta + U.YAW_FIX)
        r = slot // A.SLOTS_PER_ROW
        c0 = (slot % A.SLOTS_PER_ROW) * A.SLOT
        for i in range(n):
            t = i / n if loop else i / max(1, n - 1)
            sc.frame_set(int(round(f0 + span * t)))
            bpy.context.view_layer.update()
            sc.render.filepath = tmp_png
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(tmp_png, check_existing=False)
            px = np.empty(F * F * 4, dtype=np.float32)
            img.pixels.foreach_get(px)
            bpy.data.images.remove(img)
            sheet[r * F:(r + 1) * F, (c0 + i) * F:(c0 + i + 1) * F] = px.reshape(F, F, 4)[::-1]
        slot += 1
    print(f"  {AD}: {anim} tamam", flush=True)
rig.animation_data.action = None
rig.parent.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
co = world_to_camera_view(sc, sc.camera, Vector((0, 0, 0)))
layout["pivot"] = [round(co.x * F, 1), round((1 - co.y) * F, 1)]
h, w = sheet.shape[:2]
out_img = bpy.data.images.new(AD + "_sheet", w, h, alpha=True)
out_img.pixels.foreach_set(sheet[::-1].ravel())
os.makedirs(OUT, exist_ok=True)
png = os.path.join(OUT, f"{AD}_sprite_sheet.png")
out_img.filepath_raw = png
out_img.file_format = "PNG"
out_img.save()
with open(os.path.join(OUT, f"{AD}_sprite_sheet.json"), "w") as f:
    json.dump(layout, f, indent=1)
print("YAZILDI", png, flush=True)
