"""Chibi hattı (Blender, ekransız, motor/Modal KULLANMAZ): KayKit karakterleri (CC0, Kay Lousberg) → giydir/boya →
8 yön × animasyon sprite sayfası. Puzzle Pirates gibi büyük başlı, tombul, çizgi film karakterleri.

Kullanım:
  blender -b --python siparis/chibi_hatti.py -- cikis_klasoru ad chibi.json [--quick]
  KAYKIT_DIR ortam değişkeni: KayKit depolarının klonlandığı klasör (siparis.yml indirir).

chibi.json (hepsi isteğe bağlı; ayrıntı SIPARIS.md):
  "tip": rogue|rogue_hooded|barbarian|knight|mage|iskelet_savasci|iskelet_buyucu|iskelet_haydut|iskelet_er
         (Türkçe: haydut, kukuletali, barbar, sovalye, buyucu)
  "parcalar": {"bas","govde","kollar","bacaklar","sapka","pelerin"}: her biri bir tip ya da "yok" → parça karıştırma
  "renk": {"ten","sac","ust","ust2","alt","bot","deri","metal"}: "#rrggbb" — palet hücreleri gölgesi korunarak boyanır
  "sapka_ek": uckose|kaptan|bandana|fes|yok, "sapka_renk", "sapka_ikinci" (kaptan şeridi / bandana puanı)
  "sakal": "#rrggbb" (yoksa sakalsız), "goz_bandi": true
  "sag_el" / "sol_el": kilic|buyuk_kilic|hancer|balta|buyuk_balta|arbalet|buyuk_arbalet|kupa|kalkan|kalkan_kare|
                       kalkan_rozet|kalkan_dikenli|kalkan_barbar|asa|degnek|kitap|acik_kitap|bomba|yok (ya da KayKit adı)
  "animasyonlar": ["idle","walk","run","attack",...] (Türkçe: bekle, yuru, kos, saldir, ...; ya da KayKit animasyon adı)
  "kare": 128 (kare px), "_aci": 40 (kamera), "_olcek": 3.4 (ortografik), "dis_hat": true, "golge": true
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
KK = os.environ.get("KAYKIT_DIR", "/opt/kaykit")
os.makedirs(OUT, exist_ok=True)

ADV = os.path.join(KK, "KayKit-Character-Pack-Adventures-1.0/addons/kaykit_character_pack_adventures/Characters/gltf")
SKL = os.path.join(KK, "KayKit-Character-Pack-Skeletons-1.0/addons/kaykit_character_pack_skeletons/Characters/gltf")
TIPLER = {
    "rogue": f"{ADV}/Rogue.glb", "rogue_hooded": f"{ADV}/Rogue_Hooded.glb", "barbarian": f"{ADV}/Barbarian.glb",
    "knight": f"{ADV}/Knight.glb", "mage": f"{ADV}/Mage.glb",
    "iskelet_savasci": f"{SKL}/Skeleton_Warrior.glb", "iskelet_buyucu": f"{SKL}/Skeleton_Mage.glb",
    "iskelet_haydut": f"{SKL}/Skeleton_Rogue.glb", "iskelet_er": f"{SKL}/Skeleton_Minion.glb",
}
TR_TIP = {"haydut": "rogue", "kukuletali": "rogue_hooded", "barbar": "barbarian", "sovalye": "knight", "şövalye": "knight",
          "buyucu": "mage", "büyücü": "mage", "iskelet": "iskelet_savasci"}

# eldeki eşyalar: Türkçe ad → (KayKit nesne adı, bulunduğu tip)
ESYA = {
    "kilic": ("1H_Sword", "knight"), "buyuk_kilic": ("2H_Sword", "knight"), "sol_kilic": ("1H_Sword_Offhand", "knight"),
    "hancer": ("Knife", "rogue"), "sol_hancer": ("Knife_Offhand", "rogue"), "bomba": ("Throwable", "rogue"),
    "arbalet": ("1H_Crossbow", "rogue"), "buyuk_arbalet": ("2H_Crossbow", "rogue"),
    "balta": ("1H_Axe", "barbarian"), "buyuk_balta": ("2H_Axe", "barbarian"), "sol_balta": ("1H_Axe_Offhand", "barbarian"),
    "kupa": ("Mug", "barbarian"), "kalkan_barbar": ("Barbarian_Round_Shield", "barbarian"),
    "kalkan": ("Round_Shield", "knight"), "kalkan_kare": ("Rectangle_Shield", "knight"),
    "kalkan_rozet": ("Badge_Shield", "knight"), "kalkan_dikenli": ("Spike_Shield", "knight"),
    "asa": ("2H_Staff", "mage"), "degnek": ("1H_Wand", "mage"), "kitap": ("Spellbook", "mage"),
    "acik_kitap": ("Spellbook_open", "mage"),
}
SOL_ELE = {"kalkan": "kalkan", "kalkan_kare": "kalkan_kare", "kalkan_rozet": "kalkan_rozet", "kalkan_dikenli": "kalkan_dikenli",
           "kalkan_barbar": "kalkan_barbar", "kitap": "kitap", "acik_kitap": "acik_kitap",
           "kilic": "sol_kilic", "hancer": "sol_hancer", "balta": "sol_balta"}

# animasyonlar: ad → (KayKit adı, kare, fps, döngü)
ANIM = {
    "idle": ("Idle", 6, 6, True), "walk": ("Walking_A", 8, 10, True), "run": ("Running_A", 8, 14, True),
    "attack": ("1H_Melee_Attack_Slice_Diagonal", 6, 14, False), "attack2": ("2H_Melee_Attack_Chop", 6, 12, False),
    "stab": ("1H_Melee_Attack_Stab", 6, 14, False), "shoot": ("1H_Ranged_Shoot", 6, 14, False),
    "cast": ("Spellcast_Shoot", 6, 12, False), "block": ("Blocking", 4, 6, True), "hit": ("Hit_A", 4, 12, False),
    "death": ("Death_A", 8, 10, False), "cheer": ("Cheer", 8, 10, True), "interact": ("Interact", 6, 10, False),
    "pickup": ("PickUp", 6, 10, False), "jump": ("Jump_Full_Short", 8, 14, False), "sit": ("Sit_Floor_Idle", 4, 4, True),
    "punch": ("Unarmed_Melee_Attack_Punch_A", 6, 14, False), "throw": ("Throw", 6, 14, False),
    "dodge": ("Dodge_Forward", 6, 14, False), "idle_bos": ("Unarmed_Idle", 6, 6, True), "lie": ("Lie_Idle", 4, 4, True),
}
TR_ANIM = {"bekle": "idle", "yuru": "walk", "kos": "run", "saldir": "attack", "ates": "shoot", "buyu": "cast",
           "hasar": "hit", "olum": "death", "sevinc": "cheer", "zipla": "jump", "otur": "sit", "yumruk": "punch",
           "firlat": "throw", "kalkan": "block", "al": "pickup", "etkilesim": "interact", "uzan": "lie"}

# palet rolleri: tip dokusu → rol → hücreler (satır, sütun); doku 8 sütun × 4 satır
ROL = {
    "rogue": {"ten": ["00"], "sac": ["01"], "ust": ["10"], "ust2": ["11", "21"], "alt": ["23"], "bot": ["17"],
              "deri": ["05", "06", "15", "16", "24", "25"], "metal": ["03", "04", "12", "13", "14"]},
    "barbarian": {"ten": ["00"], "sac": ["01"], "ust": ["10", "11", "22"], "ust2": ["07"], "alt": ["23"], "bot": ["17"],
                  "deri": ["05", "06", "15"], "metal": ["03", "12", "13", "20"]},
    "knight": {"ten": ["00"], "sac": ["01"], "ust": ["10", "22"], "ust2": ["10"], "alt": ["23"], "bot": ["17"],
               "deri": ["06", "15", "16"], "metal": ["03", "04", "07", "11", "12", "13", "20"]},
    "mage": {"ten": ["00", "27"], "sac": ["01"], "ust": ["10", "11"], "ust2": ["12", "21"], "alt": ["23"], "bot": ["17"],
             "deri": ["05", "06", "15"], "metal": ["03", "04", "13"]},
}

F = int(K.get("kare", 128))
ELEV = float(K.get("_aci", 35.0))
OLCEK = float(K.get("_olcek", 3.0))
YER = 0.2   # zemin noktası karenin altından bu oranda yukarıda


def tip_ad(t):
    t = (t or "").lower()
    return TR_TIP.get(t, t)


def renk(v):
    if isinstance(v, str):
        v = v.lstrip("#")
        return tuple(int(v[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return tuple(v)


def lin(c):
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c) + (1.0,)


# ------------------------------------------------------------------ içe aktar
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
TIP = tip_ad(K.get("tip", "rogue"))
if TIP not in TIPLER:
    sys.exit(f"bilinmeyen tip: {TIP}")
P = {k: tip_ad(v) for k, v in (K.get("parcalar") or {}).items()}
if (K.get("sapka_ek") or "yok").lower() != "yok" and "sapka" not in P:
    P["sapka"] = "yok"   # ek şapka varsa tipin kendi şapkası/miğferi çıkar


def ice_al(tip):
    once = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=TIPLER[tip])
    yeni = [o for o in bpy.data.objects if o not in once]
    rig = [o for o in yeni if o.type == "ARMATURE"][0]
    return rig, yeni


def kategori(ad):
    a = ad.lower()
    for k, ekler in (("bas", ("_head", "_eyes", "_jaw")), ("govde", ("_body",)), ("kollar", ("_armleft", "_armright")),
                     ("bacaklar", ("_legleft", "_legright")), ("sapka", ("_hat", "_helmet")), ("pelerin", ("_cape", "_cloak"))):
        if any(e in a for e in ekler):
            return k
    return None


RIG, ana = ice_al(TIP)
ana_aksiyon = {a.name for a in bpy.data.actions}
print("  tip:", TIP, "aksiyon:", len(ana_aksiyon), sorted(ana_aksiyon)[:6], flush=True)

# ana tipin parçaları ve eşyaları
nesne = {o.name: o for o in ana if o.type == "MESH"}
for o in list(nesne.values()):
    k = kategori(o.name)
    if k and P.get(k, TIP) != TIP:
        bpy.data.objects.remove(o, do_unlink=True)   # başka tipten gelecek ya da "yok"
    elif not k:
        bpy.data.objects.remove(o, do_unlink=True)   # eşyalar sonra seçilerek eklenir


def tas(o, kaynak_rig):
    """Başka tipten parça/eşyayı ana iskelete bağla (iskeletler aynı: kemik adları ve dinlenme pozu ortak)."""
    if o.parent_type == "BONE":
        pb, mpi, mb = o.parent_bone, o.matrix_parent_inverse.copy(), o.matrix_basis.copy()
        o.parent = RIG
        o.parent_type = "BONE"
        o.parent_bone = pb
        o.matrix_parent_inverse = mpi
        o.matrix_basis = mb
    else:
        mw = o.matrix_world.copy()
        o.parent = RIG
        o.matrix_world = mw
    for m in o.modifiers:
        if m.type == "ARMATURE":
            m.object = RIG


# gereken diğer tipler: parçalar + eşyalar
istek = {}   # tip → [(nesne adı ya da kategori)]
for k, t in P.items():
    if t not in ("yok", TIP) and t in TIPLER:
        istek.setdefault(t, []).append(("kat", k))
sag = (K.get("sag_el") or "yok").lower()
sol = (K.get("sol_el") or "yok").lower()
if sol in SOL_ELE:
    sol = SOL_ELE[sol]
for el in (sag, sol):
    if el == "yok":
        continue
    ad_t = ESYA.get(el)
    if not ad_t:   # KayKit adı doğrudan
        ad_t = next(((el2, t) for el2, t in ESYA.values() if el2.lower() == el), None)
    if ad_t:
        istek.setdefault(ad_t[1], []).append(("ad", ad_t[0]))
    else:
        print("  UYARI: bilinmeyen eşya", el)

for t, isler in istek.items():
    r2, yeni = ice_al(t)
    al = []
    for o in yeni:
        if o.type != "MESH":
            continue
        k = kategori(o.name)
        if any((tur == "kat" and k == v) or (tur == "ad" and o.name.split(".")[0] == v) for tur, v in isler):
            al.append(o)
    for o in al:
        tas(o, r2)
    for o in yeni:
        if o not in al:
            bpy.data.objects.remove(o, do_unlink=True)
    print(f"  {t}: {[o.name for o in al]}", flush=True)
for a in list(bpy.data.actions):
    if a.name not in ana_aksiyon:
        bpy.data.actions.remove(a)
print("  kalan aksiyon:", len(bpy.data.actions), flush=True)

# ------------------------------------------------------------------ boyama (palet hücreleri, gölge korunur)
R = {k: renk(v) for k, v in (K.get("renk") or {}).items()}
boyanan = set()
for mat in bpy.data.materials:
    if not mat.use_nodes:
        continue
    for n in mat.node_tree.nodes:
        if n.type != "TEX_IMAGE" or not n.image or n.image.name in boyanan:
            continue
        img = n.image
        tip = next((t for t in ROL if t in img.name.lower()), None)
        boyanan.add(img.name)
        if not tip or not R:
            continue
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(h, w, 4)          # alttan üste
        cw, ch = w // 8, h // 4
        for rol, hucreler in ROL[tip].items():
            if rol not in R:
                continue
            hedef = np.array(R[rol], dtype=np.float32)
            for hc in hucreler:
                r, c = int(hc[0]), int(hc[1])
                y0 = (3 - r) * ch
                blok = px[y0:y0 + ch, c * cw:(c + 1) * cw, :3]
                lum = blok @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
                ort = max(float(lum.mean()), 1e-3)
                blok[:] = np.clip(hedef[None, None, :] * (lum / ort)[..., None], 0, 1)
        img.pixels.foreach_set(px.ravel())
        img.update()
        print(f"  boyandı: {img.name} ({tip}) {sorted(R)}", flush=True)


# ------------------------------------------------------------------ çizgi film malzemesi (toon + ortam dolgusu)
def toon_agac(mat, renk_kaynak):
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    toon = nt.nodes.new("ShaderNodeBsdfToon")
    toon.component = "DIFFUSE"
    toon.inputs["Size"].default_value = 0.6
    toon.inputs["Smooth"].default_value = 0.05
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = 0.55
    add = nt.nodes.new("ShaderNodeAddShader")
    renk_kaynak(toon.inputs["Color"], em.inputs["Color"])
    nt.links.new(toon.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    out.is_active_output = True


for mat in list(bpy.data.materials):
    if not mat.use_nodes:
        continue
    nt = mat.node_tree
    tex = next((n for n in nt.nodes if n.type == "TEX_IMAGE"), None)
    tex_ad = tex.name if tex else None
    for n in list(nt.nodes):
        if n.name != tex_ad and n.type not in ("UVMAP", "MAPPING", "TEX_COORD"):
            nt.nodes.remove(n)
    tex = nt.nodes.get(tex_ad) if tex_ad else None
    if tex:
        toon_agac(mat, lambda a, b: (nt.links.new(tex.outputs["Color"], a), nt.links.new(tex.outputs["Color"], b)))


def duz_mat(ad, c):
    m = bpy.data.materials.new(ad)
    m.use_nodes = True
    for n in list(m.node_tree.nodes):
        m.node_tree.nodes.remove(n)
    cl = lin(renk(c))

    def bagla(a, b):
        a.default_value = cl
        b.default_value = cl
    toon_agac(m, bagla)
    return m


# ------------------------------------------------------------------ baş ölçüsü (dinlenme pozu) ve ek aksesuarlar
RIG.data.pose_position = "REST"
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()


def dunya_noktalari(o):
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [o.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    return pts


bas_o = [o for o in RIG.children if o.type == "MESH" and kategori(o.name) == "bas" and "_head" in o.name.lower()]
if bas_o:
    pts = dunya_noktalari(bas_o[0])
    xs, ys, zs = [p.x for p in pts], [p.y for p in pts], [p.z for p in pts]
    BX, BY = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    BW, BD = max(xs) - min(xs), max(ys) - min(ys)
    BUST, BALT, BON = max(zs), min(zs), min(ys)
else:
    BX, BY, BW, BD, BUST, BALT, BON = 0, 0, 1.1, 1.0, 2.2, 1.2, -0.5
BH = BUST - BALT
print(f"  baş: x={BX:.2f} y={BY:.2f} gen={BW:.2f} der={BD:.2f} üst={BUST:.2f} alt={BALT:.2f}", flush=True)


def kemige(ob, kemik="head"):
    bpy.context.view_layer.update()
    mw = ob.matrix_world.copy()
    ob.parent = RIG
    ob.parent_type = "BONE"
    ob.parent_bone = kemik
    bpy.context.view_layer.update()
    ob.matrix_world = mw


def yumusak(ob, bevel=0.0):
    for p in ob.data.polygons:
        p.use_smooth = True
    if bevel:
        m = ob.modifiers.new("bevel", "BEVEL")
        m.width = bevel
        m.segments = 2


def yarim_kure(ad, r, merkez, olcek, segment=24):
    """Üst yarım küre (alt kenarı merkezde): şapka tepesi, bandana — yüzü kapatmaz."""
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=merkez, segments=segment, ring_count=segment // 2)
    o = bpy.context.object
    o.name = ad
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context="VERTS")
    bm.to_mesh(o.data)
    bm.free()
    o.scale = olcek
    m = o.modifiers.new("kalinlik", "SOLIDIFY")
    m.thickness = r * 0.06
    yumusak(o)
    return o


def ekle(ob, mat):
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    kemige(ob)
    return ob


def ucgen_kenar(r, kal, z, mat, ad):
    bpy.ops.mesh.primitive_cylinder_add(vertices=3, radius=r, depth=kal, location=(BX, BY, z))
    o = bpy.context.object
    v0 = o.data.vertices[0].co
    o.rotation_euler = (0, 0, -math.pi / 2 - math.atan2(v0.y, v0.x))   # bir köşe öne (-Y, yüz tarafı)
    o.name = ad
    o.scale = (1.0, 0.92, 1.0)
    yumusak(o, r * 0.18)
    return ekle(o, mat)


sapka_ek = (K.get("sapka_ek") or "yok").lower()
if sapka_ek != "yok":
    m1 = duz_mat("sapka", K.get("sapka_renk", "#2a2a33"))
    m2 = duz_mat("sapka2", K.get("sapka_ikinci", "#e0b84a"))
    KAS = BALT + BH * 0.64      # kaş üstü: şapka/bandana kenarı burada biter, yüz açık kalır
    if sapka_ek in ("uckose", "kaptan"):
        buyuk = 1.12 if sapka_ek == "kaptan" else 1.0
        z0 = BALT + BH * 0.72
        tepe = yarim_kure("sapka_tepe", BW * 0.46, (BX, BY, z0), (1.0, BD / BW, (BUST + BH * 0.12 - z0) / (BW * 0.46)))
        ekle(tepe, m1)
        ucgen_kenar(BW * 0.66 * buyuk, BH * 0.07, z0, m1, "sapka_kenar")
        if sapka_ek == "kaptan":
            ucgen_kenar(BW * 0.69 * buyuk, BH * 0.035, z0 - BH * 0.02, m2, "sapka_serit")
    elif sapka_ek == "bandana":
        b = yarim_kure("bandana", BW * 0.515, (BX, BY, KAS), (1.0, BD / BW * 1.0, (BUST + BH * 0.01 - KAS) / (BW * 0.515)))
        ekle(b, m1)
        for i, (dx, dz, s_) in enumerate(((0.0, 0.0, 0.13), (0.08, -0.12, 0.09), (-0.07, -0.16, 0.08))):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=BW * s_, location=(BX + BW * dx, BY + BD * 0.53, KAS + BH * (0.06 + dz)),
                                                 segments=12, ring_count=8)
            d = bpy.context.object
            d.name = f"bandana_dugum{i}"
            yumusak(d)
            ekle(d, m1)
        if K.get("sapka_ikinci"):   # puantiye
            for i in range(12):
                a = i / 12 * 2 * math.pi
                bpy.ops.mesh.primitive_uv_sphere_add(radius=BW * 0.055, segments=8, ring_count=6,
                                                     location=(BX + math.cos(a) * BW * 0.47, BY + math.sin(a) * BD * 0.48,
                                                               KAS + BH * (0.10 + 0.10 * (i % 2))))
                d = bpy.context.object
                d.name = f"puan{i}"
                d.scale = (0.8, 0.8, 0.45)
                ekle(d, m2)
    elif sapka_ek == "fes":
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=BW * 0.30, radius2=BW * 0.25, depth=BH * 0.40,
                                        location=(BX, BY, BUST + BH * 0.12))
        f = bpy.context.object
        f.name = "fes"
        yumusak(f, 0.02)
        ekle(f, m1)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=BW * 0.07, location=(BX + BW * 0.22, BY, BUST + BH * 0.05), segments=10, ring_count=6)
        ekle(bpy.context.object, m2)

if K.get("sakal"):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, location=(BX, BON + BD * 0.10, BALT + BH * 0.13), segments=20, ring_count=10)
    s = bpy.context.object
    s.name = "sakal"
    s.scale = (BW * 0.30, BD * 0.14, BH * 0.17)
    yumusak(s)
    ekle(s, duz_mat("sakal", K["sakal"]))

if K.get("goz_bandi"):
    mb = duz_mat("bant", "#141414")
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.018, location=(BX, BY, BALT + BH * 0.52),
                                     rotation=(0, math.radians(-12), 0))
    t = bpy.context.object
    t.name = "bant"
    t.scale = (BW * 0.475, BD * 0.475, 1.0)
    ekle(t, mb)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=BW * 0.11, location=(BX + BW * 0.19, BON + 0.01, BALT + BH * 0.45),
                                         segments=12, ring_count=8)
    g = bpy.context.object
    g.name = "goz_bandi"
    g.scale = (1, 0.35, 0.85)
    ekle(g, mb)

RIG.data.pose_position = "POSE"

# ------------------------------------------------------------------ sahne: kamera, ışık, render
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 10 if QUICK else 16
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 2
sc.render.film_transparent = True
sc.render.resolution_x = sc.render.resolution_y = F * 2
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
dunya = bpy.data.worlds.new("dunya")
dunya.use_nodes = True
dunya.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.05, 0.06, 1)
dunya.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.3
sc.world = dunya
gunes = bpy.data.objects.new("gunes", bpy.data.lights.new("gunes", "SUN"))
gunes.data.energy = 2.6
gunes.data.angle = math.radians(8)
gunes.rotation_euler = (math.radians(48), 0, math.radians(-38))
sc.collection.objects.link(gunes)

e = math.radians(ELEV)
zt = (0.5 - YER) * OLCEK / math.cos(e)
hedef = Vector((0, 0, zt))
cam = bpy.data.objects.new("kamera", bpy.data.cameras.new("kamera"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = OLCEK
cam.location = hedef + 20 * Vector((0, -math.cos(e), math.sin(e)))
cam.rotation_euler = (math.pi / 2 - e, 0, 0)
sc.collection.objects.link(cam)
sc.camera = cam
bpy.context.view_layer.update()
pv = world_to_camera_view(sc, cam, Vector((0, 0, 0)))
PIVOT = [round(pv.x * F, 1), round((1 - pv.y) * F, 1)]


def aksiyon(ad):
    for a in bpy.data.actions:
        n = a.name.split(".")[0]
        if n == ad or n.endswith("|" + ad) or n == f"{ad}_{RIG.name.split('.')[0]}" or n == ad + "_Rig":
            return a
    return None


istenen = K.get("animasyonlar") or (["idle", "walk", "death"] if QUICK else ["idle", "walk", "run", "attack", "hit", "death"])
if QUICK:
    istenen = [a for a in istenen if TR_ANIM.get(a, a) in ("idle", "walk", "death")] or ["idle", "walk", "death"]
anims = []
for a in istenen:
    a = TR_ANIM.get(a, a)
    kk, n, fps, dongu = ANIM.get(a, (a, 8, 10, False))
    act = aksiyon(kk)
    if not act:
        print("  UYARI: animasyon yok:", a, kk)
        continue
    anims.append((a, act, min(8, n), fps, dongu))
print("  animasyonlar:", [a[0] for a in anims], flush=True)

DIRS = 8
SPR, SLOT = 2, 8
n_slot = len(anims) * DIRS
rows = (n_slot + SPR - 1) // SPR
sayfa = np.zeros((rows * F, SPR * SLOT * F, 4), dtype=np.float32)   # üstten alta
tmp = os.path.join(tempfile.mkdtemp(), "k.png")
DIS_HAT = K.get("dis_hat", True)
GOLGE = K.get("golge", True)
HAT_RENK = np.array([0.10, 0.07, 0.06], dtype=np.float32)

yy, xx = np.mgrid[0:F, 0:F]
golge_a = np.clip(1 - (((xx - PIVOT[0]) / (F * 0.17)) ** 2 + ((yy - PIVOT[1]) / (F * 0.06)) ** 2), 0, 1) * 0.32


def kare_al():
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(tmp, check_existing=False)
    px = np.array(img.pixels[:], dtype=np.float32).reshape(F * 2, F * 2, 4)[::-1]
    bpy.data.images.remove(img)
    # 2x → 1x (alfa ağırlıklı ortalama)
    p = px.reshape(F, 2, F, 2, 4)
    a = p[..., 3].mean(axis=(1, 3))
    rgb = (p[..., :3] * p[..., 3:4]).sum(axis=(1, 3)) / np.maximum(p[..., 3].sum(axis=(1, 3)), 1e-6)[..., None]
    k = np.concatenate([rgb, a[..., None]], axis=-1)
    if DIS_HAT:
        m = k[..., 3] > 0.45
        g = m.copy()
        g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
        kenar = g & ~m
        k[kenar, :3] = HAT_RENK
        k[kenar, 3] = 1.0
        yarim = (k[..., 3] > 0.02) & (k[..., 3] < 0.45) & ~kenar   # yumuşak kenarı koyulaştır
        k[yarim, :3] = HAT_RENK
    if GOLGE:
        a2 = k[..., 3:4]
        out = np.zeros_like(k)
        out[..., 3] = golge_a
        al = a2[..., 0] + golge_a * (1 - a2[..., 0])
        out[..., :3] = k[..., :3] * a2 / np.maximum(al, 1e-6)[..., None]
        out[..., 3] = al
        k = out
    return k


layout = {"frame": F, "cols": SPR * SLOT, "slot": SLOT, "slots_per_row": SPR, "directions": DIRS, "filter": "linear",
          "display_px": int(F * 1.25), "anims": {}, "pivot": PIVOT,
          "kaynak": "Sprite Atölye chibi hattı — KayKit (CC0, Kay Lousberg) karakterleri",
          "tip": TIP, "parcalar": P}
RIG.animation_data_create()
RIG.rotation_mode = "XYZ"
TABAN = RIG.matrix_world.copy()
from mathutils import Matrix  # noqa: E402
for ai, (ad, act, n, fps, dongu) in enumerate(anims):
    RIG.animation_data.action = act
    s0, s1 = act.frame_range
    slot = ai * DIRS
    layout["anims"][ad] = {"slot": slot, "frames": n, "fps": fps, "loop": dongu}
    for d in range(DIRS):
        RIG.matrix_world = Matrix.Rotation(math.radians(90 - 45 * d), 4, "Z") @ TABAN
        r, c0 = (slot + d) // SPR, ((slot + d) % SPR) * SLOT
        for i in range(n):
            t = s0 + (s1 - s0) * (i / n if dongu else (i / max(1, n - 1)))
            sc.frame_set(int(t), subframe=t - int(t))
            sayfa[r * F:(r + 1) * F, (c0 + i) * F:(c0 + i + 1) * F] = kare_al()
    print(f"  {AD}: {ad} tamam", flush=True)

# büyük tanıtım görseli: güneydoğu, bekleme
RIG.animation_data.action = anims[0][1] if anims else None
RIG.matrix_world = Matrix.Rotation(math.radians(90 - 45 * 2 + 20), 4, "Z") @ TABAN
sc.frame_set(int(anims[0][1].frame_range[0]) if anims else 1)
sc.render.resolution_x = sc.render.resolution_y = 512
sc.render.filepath = os.path.join(OUT, "gorsel.png")
bpy.ops.render.render(write_still=True)

h, w = sayfa.shape[:2]
oi = bpy.data.images.new(AD + "_sheet", w, h, alpha=True)
oi.pixels.foreach_set(sayfa[::-1].ravel())
png = os.path.join(OUT, f"{AD}_sprite_sheet.png")
oi.filepath_raw = png
oi.file_format = "PNG"
oi.save()
with open(os.path.join(OUT, f"{AD}_sprite_sheet.json"), "w") as f:
    json.dump(layout, f, ensure_ascii=False, indent=1)
print("YAZILDI", png, flush=True)
