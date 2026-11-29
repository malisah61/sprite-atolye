"""Kıyafet hattı (Blender, ekransız, motor/Modal KULLANMAZ): tek ortak gövde (Quaternius UAL, CC0) → kıyafet
renkleri + saç/sakal + şapka + eldeki alet → 8 yön × 8 animasyonlu sprite sayfası.
Bütün NPC'ler aynı gövdeden, aynı tarzda çıkar; yeni karakter = kiyafet sözlüğüne bir satır.

Kullanım:
  blender -b --python siparis/kiyafet_hatti.py -- cikis_klasoru ad kiyafet.json [--quick]

kiyafet.json (Sea of Puzzle karakter.gd PALETLER ile aynı anahtarlar; renkler sRGB 0-1 ya da "#rrggbb"):
  {"ten", "sac", "gomlek", "yelek", "pantolon", "sapka", "sapka_tur": uckose|bandana|kaptan|fes|migfer|yok,
   "sakal": bool, "alet": kilic|tahta_kilic|kupa|cekic|durbun|kure|kese|mizrak|yok, "etek": bool, "cocuk": bool,
   "bot": renk (isteğe bağlı)}
Kamera: Komando'nunkinden alçak (35°) ve yakın; çizgi film için Freestyle dış hat.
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

# kamera: oyunun kasabası önden-yukarıdan bakıyor → alçak açı, karakter kareyi doldursun
A.ELEVATION = float(K.get("_aci", 35.0))
A.ORTHO = float(K.get("_ortho", 2.6))
A.SAMPLES = 16 if not QUICK else 6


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

# çizgi film görünümü: daha parlak ışık + ince koyu dış hat
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.25
for ob in sc.objects:
    if ob.type == "LIGHT":
        ob.data.energy = 4.0
sc.render.use_freestyle = True
sc.render.line_thickness_mode = "ABSOLUTE"
sc.render.line_thickness = 1.1
vl = sc.view_layers[0]
vl.use_freestyle = True
ls = vl.freestyle_settings.linesets[0] if vl.freestyle_settings.linesets else vl.freestyle_settings.linesets.new("hat")
ls.linestyle.color = (0.08, 0.05, 0.04)
ls.select_by_visibility = True
ls.select_silhouette = True
ls.select_border = True
ls.select_crease = False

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

# ---------------------------------------------------------------- aksesuarlar
B = U.BONE


def nokta(kemik, uc=False):
    pb = rig.pose.bones[B[kemik]]
    return rig.matrix_world @ (pb.tail if uc else pb.head)


hp = nokta("head")
sp = nokta("spine")
hb = nokta("hips")
hr = nokta("hand_r", True)
top_z = hp.z + 0.20


def tak(ob, kemik, loc, rot=(0, 0, 0)):
    A.attach(ob, rig, B[kemik], loc, rot)


m_sac = A.mat("k_sac", renk(K.get("sac"), (0.25, 0.15, 0.08)), 0.7)
m_sapka = A.mat("k_sapka", renk(K.get("sapka"), (0.1, 0.1, 0.1)), 0.6)
celik = A.mat("k_celik", (0.82, 0.82, 0.88), 0.25)
altin = A.mat("k_altin", (0.9, 0.7, 0.18), 0.35)
tahta = A.mat("k_tahta", (0.45, 0.28, 0.12), 0.6)

# saç (başın arkası ve üstü) ve sakal
tak(A.sphere("sac", 0.125, m_sac, (1.0, 1.0, 0.85), 12, 8), "head", (hp.x, hp.y + 0.03, top_z - 0.07))
if K.get("sakal"):
    tak(A.sphere("sakal", 0.085, m_sac, (1.15, 0.7, 0.9), 10, 6), "head", (hp.x, hp.y - 0.08, hp.z + 0.04))

tur = K.get("sapka_tur", "yok")
if tur == "uckose":
    tak(A.cyl("tricorn_tac", 0.11, 0.13, 0.09, m_sapka, 12), "head", (hp.x, hp.y, top_z))
    tak(A.cyl("tricorn_kenar", 0.24, 0.24, 0.03, m_sapka, 3), "head", (hp.x, hp.y, top_z - 0.05))
    tak(A.cyl("tricorn_serit", 0.245, 0.245, 0.012, altin, 3), "head", (hp.x, hp.y, top_z - 0.035))
elif tur == "bandana":
    tak(A.sphere("bandana", 0.135, m_sapka, (1.0, 1.05, 0.5), 12, 6), "head", (hp.x, hp.y, top_z - 0.03))
    tak(A.box("bandana_kuyruk", (0.06, 0.04, 0.14), m_sapka), "head", (hp.x, hp.y + 0.13, top_z - 0.09))
elif tur == "kaptan":
    tak(A.cyl("kaptan_sapka", 0.135, 0.13, 0.09, m_sapka, 14), "head", (hp.x, hp.y, top_z))
    tak(A.box("kaptan_siper", (0.18, 0.1, 0.02), A.mat("k_siper", (0.05, 0.05, 0.06), 0.3)), "head",
        (hp.x, hp.y - 0.12, top_z - 0.05))
    tak(A.cyl("kaptan_serit", 0.137, 0.137, 0.02, altin, 14), "head", (hp.x, hp.y, top_z - 0.03))
elif tur == "fes":
    tak(A.cyl("fes", 0.09, 0.1, 0.14, A.mat("k_fes", (0.75, 0.1, 0.1), 0.7), 12), "head", (hp.x, hp.y, top_z + 0.02))
    tak(A.box("fes_puskul", (0.015, 0.015, 0.09), A.mat("k_puskul", (0.05, 0.05, 0.05), 0.7)), "head",
        (hp.x + 0.08, hp.y, top_z - 0.02))
elif tur == "migfer":
    tak(A.sphere("migfer", 0.15, m_sapka, (1.0, 1.05, 0.75), 12, 8), "head", (hp.x, hp.y + 0.01, top_z - 0.02))
    tak(A.cyl("migfer_kenar", 0.17, 0.165, 0.04, m_sapka, 12), "head", (hp.x, hp.y + 0.015, top_z - 0.09))
    tak(A.box("migfer_sorguc", (0.03, 0.16, 0.08), A.mat("k_sorguc", (0.8, 0.1, 0.1), 0.8)), "head",
        (hp.x, hp.y, top_z + 0.07))

if K.get("etek"):
    tak(A.cyl("etek", 0.17, 0.27, 0.45, mats["pantolon"], 14), "hips", (hb.x, hb.y, hb.z - 0.2))
tak(A.cyl("kemer", 0.165, 0.165, 0.05, A.mat("k_kemer", (0.25, 0.15, 0.07), 0.5), 14), "hips",
    (hb.x, hb.y, hb.z + 0.08))

alet = K.get("alet", "yok")
if alet in ("kilic", "tahta_kilic"):
    ag = celik if alet == "kilic" else tahta
    boy = 0.55 if alet == "kilic" else 0.4
    tak(A.box("kilic_ag", (0.02, 0.07, boy), ag), "hand_r", (hr.x, hr.y, hr.z - 0.04 - boy / 2), (0, math.radians(8), 0))
    tak(A.box("kilic_siper", (0.10, 0.10, 0.03), altin if alet == "kilic" else tahta), "hand_r", (hr.x, hr.y, hr.z - 0.04))
elif alet == "kupa":
    tak(A.cyl("kupa", 0.05, 0.05, 0.11, tahta, 10), "hand_r", (hr.x, hr.y - 0.03, hr.z - 0.06))
    tak(A.cyl("kopuk", 0.052, 0.045, 0.025, A.mat("k_kopuk", (0.97, 0.95, 0.85), 0.9), 10), "hand_r",
        (hr.x, hr.y - 0.03, hr.z + 0.005))
elif alet == "cekic":
    tak(A.box("cekic_sap", (0.03, 0.03, 0.30), tahta), "hand_r", (hr.x, hr.y, hr.z - 0.15))
    tak(A.box("cekic_bas", (0.12, 0.05, 0.05), A.mat("k_demir", (0.3, 0.3, 0.32), 0.3)), "hand_r", (hr.x, hr.y, hr.z - 0.30))
elif alet == "durbun":
    tak(A.cyl("durbun", 0.03, 0.04, 0.3, altin, 10), "hand_r", (hr.x, hr.y - 0.1, hr.z - 0.04), (math.radians(90), 0, 0))
elif alet == "kure":
    km = A.mat("k_kure", (0.55, 0.85, 1.0), 0.05)
    em = km.node_tree.nodes["Principled BSDF"]
    em.inputs["Emission Color"].default_value = (0.4, 0.8, 1.0, 1)
    em.inputs["Emission Strength"].default_value = 1.5
    tak(A.sphere("kure", 0.07, km, (1, 1, 1), 12, 8), "hand_r", (hr.x, hr.y - 0.04, hr.z - 0.02))
elif alet == "kese":
    tak(A.sphere("kese", 0.06, A.mat("k_kese", (0.55, 0.38, 0.18), 0.8), (1, 1, 1.2), 10, 6), "hips",
        (hb.x + 0.18, hb.y - 0.02, hb.z - 0.02))
    tak(A.sphere("kese_altin", 0.025, altin, (1, 1, 1), 8, 5), "hips", (hb.x + 0.18, hb.y - 0.02, hb.z + 0.05))
elif alet == "mizrak":
    tak(A.cyl("mizrak_sap", 0.018, 0.018, 1.5, tahta, 6), "hand_r", (hr.x, hr.y, hr.z + 0.2))
    tak(A.cyl("mizrak_uc", 0.04, 0.0, 0.16, celik, 6), "hand_r", (hr.x, hr.y, hr.z + 1.03))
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
          "kaynak": "Sprite Atölye kıyafet hattı (UAL gövde + kıyafet)"}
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
