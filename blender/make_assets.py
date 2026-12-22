"""Elf Union asset generator for Blender.

Builds the toy-style companions, outfits and seasonal backgrounds from simple
shapes and renders them as PNG/JPG files for the web app.

Run inside Blender:   Scripting tab -> Open this file -> Run Script
Or from a terminal:   blender --background --python blender/make_assets.py
Output folder:        elf_union/static/assets/ (next to this repo's elf_union package)

Everything is made from primitives, so you can tweak colours and sizes at the
top of each builder and re-run. Every companion and outfit is rendered with the
SAME camera, so outfit layers line up exactly on top of the companion layer.
"""

import math
import os
import sys

import bpy
from mathutils import Vector

# ---------------------------------------------------------------- settings
HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
REPO = os.path.abspath(os.path.join(HERE, ".."))
OUT = os.environ.get("ELF_ASSET_OUT", os.path.join(REPO, "elf_union", "static", "assets"))
SIZE = int(os.environ.get("ELF_ASSET_SIZE", "768"))      # companion and outfit PNGs are SIZE x SIZE
BG_W, BG_H = 1600, 1000                                   # background JPGs
SAMPLES = int(os.environ.get("ELF_ASSET_SAMPLES", "32"))  # higher = smoother, slower
ONLY = os.environ.get("ELF_ASSET_ONLY", "")              # e.g. "penguin" or "backgrounds" to render part

MOODS = ["cosy", "yawning", "grumpy"]
OUTFITS = ["santa-hat", "elf-hat", "antlers", "beanie", "ugly-sweater", "hoodie",
           "starter-scarf-red", "starter-scarf-green", "starter-scarf-navy",
           "candy-cane-scarf", "golden-bell"]
BACKGROUNDS = ["cosy-room", "winter-workshop", "snowy-night", "snow-globe", "northern-lights"]


# ---------------------------------------------------------------- helpers
def hexcol(h, a=1.0):
    """Turn '#rrggbb' into a linear RGBA tuple Blender expects."""
    h = h.lstrip("#")
    srgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (*lin, a)


_mats = {}


def mat(name, color, rough=0.55, emit=0.0, sheen=0.0):
    """A soft plastic-toy material (cached by name)."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = hexcol(color)
    b.inputs["Roughness"].default_value = rough
    if emit:
        b.inputs["Emission Color"].default_value = hexcol(color)
        b.inputs["Emission Strength"].default_value = emit
    if sheen and "Sheen Weight" in b.inputs:
        b.inputs["Sheen Weight"].default_value = sheen
    _mats[name] = m
    return m


def smooth(obj, level=2):
    """Smooth shading + subdivision so shapes look soft and toy-like."""
    for p in obj.data.polygons:
        p.use_smooth = True
    if level:
        mod = obj.modifiers.new("sub", "SUBSURF")
        mod.levels = level
        mod.render_levels = level
    return obj


def sphere(name, loc, scale, material, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    return smooth(o, 1)


def cone(name, loc, r1, r2, depth, rot, material, verts=32):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(material)
    return smooth(o, 1)


def cyl(name, loc, r, depth, rot, material, verts=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(material)
    return smooth(o, 1)


def torus(name, loc, major, minor, rot, material, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot,
                                     major_segments=48, minor_segments=16)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    return smooth(o, 1)


def cube(name, loc, scale, rot, material, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new("bev", "BEVEL")
        mod.width = bevel
        mod.segments = 3
    return o


def collect(name):
    """Make (or reuse) a collection so each layer can be shown or hidden."""
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def move_new(objs, coll):
    for o in objs:
        for c in o.users_collection:
            c.objects.unlink(o)
        coll.objects.link(o)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()


# ---------------------------------------------------------------- scene + render
def setup_render(width, height, transparent):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = SAMPLES
    s.cycles.use_denoising = True
    s.render.resolution_x = width
    s.render.resolution_y = height
    s.render.resolution_percentage = 100
    s.render.film_transparent = transparent
    s.view_settings.view_transform = "Standard"
    s.view_settings.look = "None"
    if not s.world:
        s.world = bpy.data.worlds.new("World")
    s.world.use_nodes = True
    bg = s.world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = hexcol("#fff7ea")
    bg.inputs["Strength"].default_value = 0.6


def add_camera(loc, target, lens=50, ortho=None):
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = loc
    direction = Vector(target) - Vector(loc)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = cam
    return cam


def add_light(kind, loc, energy, size=1.0, color="#ffffff", rot=(0, 0, 0)):
    d = bpy.data.lights.new(kind, kind)
    d.energy = energy
    d.color = hexcol(color)[:3]
    if kind == "AREA":
        d.size = size
    if kind == "SUN":
        d.angle = math.radians(8)
    o = bpy.data.objects.new(kind, d)
    o.location = loc
    o.rotation_euler = rot
    bpy.context.scene.collection.objects.link(o)
    return o


def studio():
    """Same camera and lights for every companion and outfit layer."""
    add_camera((0, -6.2, 1.5), (0, 0, 1.45), lens=60)
    add_light("AREA", (-2.5, -3.5, 4), 650, size=4, color="#fff4e0")
    add_light("AREA", (3, -2, 2.5), 250, size=3, color="#e8f0ff")
    add_light("AREA", (0, 3, 3), 300, size=3)


def render_to(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = bpy.context.scene
    s.render.filepath = path
    s.render.image_settings.file_format = "JPEG" if path.endswith(".jpg") else "PNG"
    if path.endswith(".png"):
        s.render.image_settings.color_mode = "RGBA"
    else:
        s.render.image_settings.color_mode = "RGB"
        s.render.image_settings.quality = 88
    bpy.ops.render.render(write_still=True)
    print("rendered", os.path.relpath(path, OUT))


# ---------------------------------------------------------------- face parts
INK = "#16181d"


def face(head_c, head_r, mood, eye_dx=0.17, eye_z=0.06, cheek=True, brow_col=INK):
    """Eyes, cheeks and mood details on the front of a head at head_c with radius head_r."""
    hx, hy, hz = head_c
    front = hy - head_r * 0.86
    objs = []
    ink = mat("ink", INK, 0.3)
    shine = mat("shine", "#ffffff", 0.2)
    for side in (-1, 1):
        ex = hx + side * eye_dx
        ez = hz + eye_z
        squash = {"cosy": 1.0, "yawning": 0.28, "grumpy": 0.55}[mood]
        e = sphere(f"eye{side}", (ex, front, ez), (0.075, 0.05, 0.085 * squash), ink, seg=24)
        objs.append(e)
        if mood == "cosy":
            objs.append(sphere(f"shine{side}", (ex + 0.025, front - 0.045, ez + 0.03), (0.022, 0.012, 0.022), shine, seg=16))
        if mood == "grumpy":
            b = cube(f"brow{side}", (ex, front - 0.01, ez + 0.13), (0.085, 0.02, 0.018),
                     (0, math.radians(-22 * side), 0), mat("brow", brow_col, 0.4), bevel=0.01)
            objs.append(b)
        if cheek:
            objs.append(sphere(f"cheek{side}", (hx + side * (eye_dx + 0.11), front + 0.04, hz - 0.08),
                               (0.06, 0.02, 0.04), mat("cheek", "#ff9fb0", 0.6), seg=16))
    if mood == "yawning":
        objs.append(sphere("yawn", (hx, front - 0.02, hz - 0.17), (0.07, 0.03, 0.09), mat("mouth", "#5a1e2a", 0.5), seg=20))
    return objs


# ---------------------------------------------------------------- companions
# Each builder returns (objects, anchors). Anchors are points the outfits sit on:
#   head_top (hat), neck (scarf/bell), body (sweater/hoodie) with radii so outfits fit.

from functools import partial

COATS = {"otter":"#AC6749", "red-panda":"#EB713A", "bunny":"#FFF1DF",
         "penguin":"#273451", "reindeer":"#B87545", "polar-bear":"#E7F2FF"}
COATS.update({"cat":"#BFA7A2","panda":"#FFF9EA","frog":"#91C56C","koala":"#A0ABBB","duck":"#FFD35B","fox":"#DF6232","pig":"#F6A7A5"})
COMPANIONS = list(COATS)


def companion(species: str, mood: str) -> tuple:
    """Build a standing toy with shared wardrobe anchors and species details."""
    bpy.context.scene.view_settings.exposure = -1.05
    pieces = []
    coat = COATS[species]
    milk, ink = "#FFF0D8", "#39201D"
    panda = species == "red-panda"
    bird = species in ("penguin","duck")
    deer = species == "reindeer"

    def clay(label, pos, radii, color, tilt=0):
        obj = sphere(label, pos, radii, mat("clay"+color, color, .85))
        obj.rotation_euler.y = tilt
        pieces.append(obj)
        return obj

    clay("tummy",(0,0,.78),(.56,.42,.65),coat)
    clay("bib",(0,-.29,.76),(.39,.16,.49),milk)
    clay("head",(0,0,1.86),(.86,.61,.72),coat)
    if species == "fox":
        clay("brush",(.79,.18,.65),(.26,.23,.58),coat,.65)
        clay("tip",(1.07,.18,1.03),(.18,.175,.23),milk,.65)
    if species == "duck":
        clay("tuft",(.06,0,2.57),(.08,.08,.165),coat,.52)
    if species == "penguin":
        for s in (-1,1):
            clay("mask",(.21*s,-.425,1.8),(.39,.195,.48),milk)
    elif panda:
        for i in range(6):
            clay("tail",(.46+i*.13,.23,.46+.018*i*i),(.215,.21,.26),
                 coat if i%2 else "#A64026",.7)
    elif species == "otter":
        clay("tail",(-.69,.17,.39),(.53,.17,.16),coat,.17)
    for s in (-1,1):
        clay("foot",(.28*s,-.075,.205),(.219,.31,.177),"#FFAA37" if bird else coat)
        if species=="panda":
            pieces[-1].data.materials[0]=mat("boots","#342E3C")
        wave = panda and s < 0
        clay("paw",(.56*s,-.16,1.03 if wave else .87),(.16,.18,.33),coat,
             -.78 if wave else -.48*s)
        if species == "bunny":
            clay("ear",(.32*s,.025,2.69),(.21,.16,.51),coat,.19*s)
            clay("pink",(.32*s,-.065,2.69),(.137,.095,.397),"#FA9B97",.19*s)
        elif deer:
            clay("ear",(.72*s,0,2.23),(.18,.13,.31),coat,.94*s)
            clay("antler",(.42*s,.08,2.64),(.083,.09,.403),"#70422C",.19*s)
            clay("tine",(.567*s,.08,2.73),(.067,.08,.195),"#70422C",.88*s)
        elif species == "frog":
            clay("bump",(.43*s,0,2.39),(.27,.24,.29),coat)
            clay("freckle",(.51*s,-.47,1.84),(.04,.032,.034),"#508444")
        elif species in ("koala","panda"):
            fur = "#342E3C" if species=="panda" else coat
            clay("round",(.69*s,0,2.35),(.33,.2,.32),fur)
            if species=="koala":
                clay("inner",(.72*s,-.113,2.34),(.238,.107,.219),"#FFD3CE")
            else:
                clay("patch",(.282*s,-.536,1.87),(.187,.081,.213),fur,-s*.43)
        elif species in ("cat","fox","pig"):
            for col,y,w,h in [(coat,0,.285,.38),("#FFADA2",-.107,.174,.268)]:
                ear=clay("point",(.515*s,y,2.44),(w,.156,h),col,s*.31)
                for v in ear.data.vertices:
                    v.co.x *= 1-.64*v.co.z
            if species=="cat":
                for i in (-1,1):
                    clay("whisker",(.61*s,-.468,1.64+i*.058),(.14,.02,.014),ink,-s*i*.2)
        elif not bird:
            ear = clay("ear",(.56*s,0,2.4),(.227,.16,.305 if panda else .212),coat,-.42*s)
            if panda:
                for vertex in ear.data.vertices:
                    vertex.co.x *= 1 - .42 * vertex.co.z
            clay("inner ear",(.56*s,-.08,2.4),(.15,.099,.16),"#F49B87")
        if panda or deer:
            clay("brow",(.255*s,-.53,2.09),(.108,.052,.065),milk,.12*s)
            clay("cheek",(.52*s,-.399,1.66),(.196,.123,.195),milk,.4*s)
        if mood == "yawning":
            clay("closed",(.262*s,-.593,1.84),(.087,.023,.017),ink)
        else:
            clay("eye",(.262*s,-.593,1.86),(.079,.051,.093),ink)
            clay("spark",(.262*s-.021,-.641,1.895),(.019,.012,.019),"#FFFFFF")
            if mood == "grumpy":
                clay("frown",(.262*s,-.581,1.975),(.103,.03,.022),ink,-s*.39)
        blush=clay("blush",(.435*s,-.496,1.712),(.093,.032,.048),"#F68D83")
        blush.rotation_euler.z = .46*s
    if species=="pig":
        clay("snout",(0,-.604,1.69),(.19,.085,.129),"#EF777D")
        for side in (-1,1):
            clay("dot",(.065*side,-.69,1.69),(.021,.012,.041),"#994749")
    elif species=="koala":
        clay("koala nose",(0,-.619,1.737),(.109,.088,.157),"#433944")
    elif species=="duck":
        clay("bill",(0,-.62,1.687),(.201,.136,.083),"#F99120")
    elif species=="frog":
        for side in (-1,1):
            clay("grin",(.064*side,-.584,1.665),(.079,.017,.015),ink,-.28*side)
    elif not bird:
        clay("muzzle",(0,-.55,1.666),(.31 if species=="otter" else .211,.116,.17),milk)
    if species not in ("pig","koala","duck","frog"):
        clay("nose",(0,-.66 if not bird else -.615,1.735),
         (.112,.092,.076) if bird or deer else (.065,.036,.044),
         "#CB233A" if deer else "#FF982A" if bird else ink)
    if not bird and species not in ("pig","koala","frog"):
        if mood == "cosy":
            for s in (-1,1):
                clay("smile",(.031*s,-.666,1.628),(.044,.012,.012),ink,-.48*s)
        else:
            clay("mouth",(0,-.666,1.628),(.05,.016,.06 if mood=="yawning" else .013),ink)
    return pieces, dict(head_top=(0,0,2.58),head_r=.68,neck=(0,0,1.275),
                        neck_r=.534,body=(0,0,.78),body_r=(.56,.42,.65))


BUILDERS = {key: partial(companion,key) for key in COMPANIONS}
# ---------------------------------------------------------------- outfits
def build_outfit(kind, a):
    """Build one outfit around a companion's anchors. Returns its objects."""
    hx, hy, hz = a["head_top"]
    hz -= 0.14  # sit hats down onto the head so the brim wraps it
    r = a["head_r"]
    nx, ny, nz = a["neck"]
    nr = a["neck_r"]
    bx, by, bz = a["body"]
    br = a["body_r"]
    o = []
    if kind == "santa-hat":
        red, white = mat("h_red", "#c8102e", 0.55, sheen=0.5), mat("h_white", "#ffffff", 0.9, sheen=1)
        o.append(cone("santa", (hx, hy, hz + 0.28), r * 0.92, 0.04, 0.75, (math.radians(-12), math.radians(18), 0), red))
        o.append(torus("brim", (hx, hy, hz - 0.02), r * 0.92, 0.1, (math.radians(-6), 0, 0), white))
        o.append(sphere("pom", (hx + 0.24, hy + 0.12, hz + 0.62), (0.13, 0.13, 0.13), white))
    elif kind == "elf-hat":
        green, gold = mat("e_green", "#0f8a5f", 0.55, sheen=0.5), mat("e_gold", "#f2b705", 0.3)
        o.append(cone("elf", (hx, hy, hz + 0.36), r * 0.85, 0.02, 0.95, (math.radians(-8), math.radians(-28), 0), green))
        o.append(torus("elfbrim", (hx, hy, hz - 0.02), r * 0.88, 0.07, (math.radians(-6), 0, 0), mat("e_red", "#c8102e", 0.5)))
        o.append(sphere("bellhat", (hx - 0.36, hy + 0.08, hz + 0.76), (0.09, 0.09, 0.09), gold))
    elif kind == "antlers":
        horn, band = mat("a_horn", "#8a5a33", 0.5), mat("a_band", "#c8102e", 0.4)
        o.append(torus("band", (hx, hy, hz - 0.08), r * 0.95, 0.04, (0, math.radians(90), 0), band, scale=(1, 0.6, 1)))
        for side in (-1, 1):
            o.append(cyl(f"ab{side}", (hx + side * 0.3, hy, hz + 0.18), 0.045, 0.55, (0, math.radians(-22 * side), 0), horn))
            o.append(cyl(f"at{side}", (hx + side * 0.46, hy, hz + 0.32), 0.035, 0.26, (0, math.radians(-70 * side), 0), horn))
            o.append(sphere(f"bell{side}", (hx + side * 0.18, hy - 0.3, hz - 0.04), (0.05, 0.05, 0.05), mat("a_gold", "#f2b705", 0.3)))
    elif kind == "beanie":
        knit, pom = mat("b_knit", "#2563eb", 0.85, sheen=0.6), mat("b_pom", "#fbfbf7", 0.9, sheen=1)
        o.append(sphere("beanie", (hx, hy, hz - 0.02), (r * 1.02, r * 0.98, 0.42), knit))
        o.append(torus("cuff", (hx, hy, hz - 0.12), r * 0.98, 0.09, (math.radians(-4), 0, 0), knit))
        o.append(sphere("bpom", (hx, hy, hz + 0.42), (0.12, 0.12, 0.12), pom))
    elif kind in ("ugly-sweater", "hoodie"):
        col = "#c8102e" if kind == "ugly-sweater" else "#6b7280"
        cloth = mat(f"c_{kind}", col, 0.85, sheen=0.6)
        o.append(sphere(kind, (bx, by - 0.04, bz + 0.06), (br[0] * 1.06, br[1] * 1.12, br[2] * 1.18), cloth))
        o.append(torus(f"{kind}collar", (nx, ny, nz - 0.05), nr * 0.75, 0.08, (math.radians(-8), 0, 0), cloth))
        if kind == "ugly-sweater":
            white, green = mat("s_white", "#ffffff", 0.8), mat("s_green", "#0b6e4f", 0.8)
            for i in range(7):  # a row of snowflake dots and a green zigzag band
                ang = math.radians(-60 + i * 20)
                o.append(sphere(f"dot{i}", (bx + math.sin(ang) * br[0] * 1.02, by - math.cos(ang) * br[1] * 1.02, bz + 0.42),
                                (0.05, 0.03, 0.05), white, seg=12))
                o.append(sphere(f"zig{i}", (bx + math.sin(ang) * br[0] * 1.03, by - math.cos(ang) * br[1] * 1.15, bz + (0.12 if i % 2 else 0.22)),
                                (0.06, 0.03, 0.035), green, seg=12))
        else:
            o.append(cube("pocket", (bx, by - br[1] * 1.12, bz - 0.05), (0.28, 0.04, 0.1), (math.radians(8), 0, 0),
                          mat("c_pocket", "#4b5563", 0.85)))
    elif kind.startswith("starter-scarf") or kind == "candy-cane-scarf":
        colour = {"starter-scarf-red": "#c8102e", "starter-scarf-green": "#0f8a5f",
                  "starter-scarf-navy": "#1e3a8a", "candy-cane-scarf": "#ffffff"}[kind]
        cloth = mat(f"sc_{kind}", colour, 0.85, sheen=0.7)
        o.append(torus("wrap", (nx, ny, nz), nr * 0.92, 0.12, (math.radians(-6), 0, 0), cloth))
        o.append(cube("tail", (nx + 0.28, ny - nr * 0.9, nz - 0.32), (0.11, 0.04, 0.3), (math.radians(8), math.radians(-10), 0), cloth))
        if kind == "candy-cane-scarf":
            red = mat("cc_red", "#c8102e", 0.8)
            for i in range(10):
                ang = math.radians(-90 + i * 18)
                o.append(sphere(f"stripe{i}", (nx + math.sin(ang) * nr * 0.92, ny - math.cos(ang) * nr * 0.92 - 0.06, nz),
                                (0.05, 0.05, 0.12), red, seg=12))
    elif kind == "golden-bell":
        gold, ribbon = mat("g_gold", "#f2b705", 0.22), mat("g_ribbon", "#c8102e", 0.6)
        o.append(torus("collar", (nx, ny, nz), nr * 0.9, 0.05, (math.radians(-6), 0, 0), ribbon))
        o.append(sphere("bell", (nx, ny - nr * 0.95, nz - 0.14), (0.15, 0.15, 0.15), gold))
    return o


# ---------------------------------------------------------------- backgrounds
def bg_room(wall, floor, extras, brightness=1.0):
    add_camera((0, -9, 2.2), (0, 0, 2.0), lens=40)
    w = cube("wall", (0, 3, 3), (9, 0.1, 4), (0, 0, 0), mat("wall", wall, 0.9), bevel=0)
    f = cube("floor", (0, 0, -0.05), (9, 4, 0.05), (0, 0, 0), mat("floor", floor, 0.7), bevel=0)
    extras()
    add_light("AREA", (-3, -4, 6), 1500 * brightness, size=6, color="#fff1d6")
    add_light("AREA", (4, -3, 4), 500 * brightness, size=4)


def window(x, z, w, h, sky):
    frame = mat("frame", "#f3e7d3", 0.6)
    cube("win", (x, 2.88, z), (w, 0.05, h), (0, 0, 0), mat("sky" + sky, sky, 0.5, emit=0.35), bevel=0)
    cube("winT", (x, 2.84, z + h), (w + 0.08, 0.06, 0.08), (0, 0, 0), frame)
    cube("winB", (x, 2.84, z - h), (w + 0.08, 0.06, 0.08), (0, 0, 0), frame)
    cube("winL", (x - w, 2.84, z), (0.08, 0.06, h), (0, 0, 0), frame)
    cube("winR", (x + w, 2.84, z), (0.08, 0.06, h), (0, 0, 0), frame)
    cube("winM", (x, 2.84, z), (0.05, 0.06, h), (0, 0, 0), frame)


def scene_cosy_room():
    def extras():
        window(-3.2, 3.2, 1.3, 1.1, "#8cc4ef")
        cube("rug", (0, -0.6, 0.02), (2.6, 1.6, 0.02), (0, 0, 0), mat("rug", "#e8b4a0", 0.95), bevel=0.01)
        cube("shelf", (3.6, 2.6, 2.4), (1.2, 0.3, 0.06), (0, 0, 0), mat("wood", "#b7794a", 0.6))
        for i, c in enumerate(("#0f8a5f", "#f2b705", "#2563eb")):
            cube(f"book{i}", (3.1 + i * 0.3, 2.6, 2.75), (0.11, 0.25, 0.3), (0, 0, 0), mat(f"book{i}", c, 0.6))
        sphere("plant", (-4.4, 1.8, 0.9), (0.6, 0.6, 0.7), mat("leaf", "#4f9d69", 0.7))
        cyl("pot", (-4.4, 1.8, 0.3), 0.45, 0.6, (0, 0, 0), mat("pot", "#c2410c", 0.6))
    bg_room("#f6e7cf", "#d9b38c", extras, brightness=0.45)


def scene_winter_workshop():
    def extras():
        window(-3.2, 3.2, 1.3, 1.1, "#5f8fc0")
        for i in range(14):  # snow on the windowsill and falling outside
            sphere(f"flake{i}", (-4.3 + (i % 7) * 0.36, 2.83, 2.4 + (i // 7) * 1.2 + (i % 3) * 0.25), (0.05, 0.02, 0.05),
                   mat("flake", "#ffffff", 0.4, emit=1.5), seg=10)
        cube("bench", (2.3, 2.2, 0.9), (1.4, 0.6, 0.08), (0, 0, 0), mat("wood", "#9a5b2f", 0.6))
        for i, c in enumerate(("#c8102e", "#0f8a5f", "#f2b705")):  # presents
            cube(f"gift{i}", (1.4 + i * 0.75, 1.8, 0.3 + (i % 2) * 0.05), (0.3, 0.3, 0.3 + (i % 2) * 0.05), (0, 0, math.radians(10 * i)),
                 mat(f"gift{i}", c, 0.5))
        cone("tree", (4.5, 2.2, 1.6), 0.95, 0.0, 2.8, (0, 0, 0), mat("tree", "#166534", 0.7))
        sphere("star", (4.5, 2.2, 3.05), (0.16, 0.06, 0.16), mat("star", "#f2b705", 0.3, emit=3))
        for i in range(22):  # fairy lights along the top of the wall
            x = -5.5 + i * 0.52
            sphere(f"light{i}", (x, 2.8, 5.0 - 0.25 * math.sin(i * 0.9) ** 2), (0.07, 0.07, 0.09),
                   mat(f"fl{i % 4}", ("#ffcf4a", "#ff6b6b", "#7dd3fc", "#86efac")[i % 4], 0.3, emit=6), seg=12)
    bg_room("#7c4a2d", "#5a3420", extras)


def scene_outdoor(sky_top, ground, extras):
    add_camera((0, -10, 1.6), (0, 0, 2.2), lens=35)
    cube("sky", (0, 8, 6), (20, 0.1, 10), (0, 0, 0), mat("skyp", sky_top, 0.9, emit=1.0), bevel=0)
    cube("ground", (0, 0, -0.05), (20, 10, 0.05), (0, 0, 0), mat("ground", ground, 0.6), bevel=0)
    extras()


def scene_snowy_night():
    def extras():
        snow = mat("snowf", "#ffffff", 0.4, emit=2)
        for i in range(70):  # deterministic "random" flakes
            x = ((i * 37) % 100) / 100 * 16 - 8
            z = ((i * 61) % 100) / 100 * 7 + 0.4
            y = ((i * 13) % 10) / 10 * 4
            sphere(f"sf{i}", (x, y, z), (0.05, 0.05, 0.05), snow, seg=8)
        for i, (x, s) in enumerate(((-5, 2.2), (-3.4, 1.5), (4.2, 2.6), (6, 1.8))):
            cone(f"pine{i}", (x, 3, s / 2), s * 0.45, 0.0, s, (0, 0, 0), mat("pine", "#0f3d2e", 0.8))
            cone(f"cap{i}", (x, 2.98, s * 0.8), s * 0.18, 0.0, s * 0.35, (0, 0, 0), mat("snowcap", "#f8fafc", 0.6))
        sphere("moon", (4.5, 7.5, 6.5), (0.7, 0.1, 0.7), mat("moon", "#fff7d6", 0.4, emit=4))
        add_light("SUN", (0, 0, 10), 1.2, color="#c7d7ff", rot=(math.radians(40), 0, math.radians(20)))
    scene_outdoor("#1b2a52", "#e8eef8", extras)


def scene_snow_globe():
    add_camera((0, -9, 2.3), (0, 0, 2.2), lens=40)
    cube("backdrop", (0, 5, 4), (12, 0.1, 8), (0, 0, 0), mat("bd", "#2b1a4a", 0.9, emit=0.6), bevel=0)
    glass = bpy.data.materials.new("glass")
    glass.use_nodes = True
    b = glass.node_tree.nodes.get("Principled BSDF")
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.02
    b.inputs["Base Color"].default_value = hexcol("#eaf4ff")
    sphere("globe", (0, 0.5, 2.5), (2.6, 2.6, 2.6), glass, seg=64)
    cyl("base", (0, 0.5, 0.25), 2.0, 0.6, (0, 0, 0), mat("gbase", "#7a3e1d", 0.4))
    cyl("snowbed", (0, 0.5, 0.62), 1.9, 0.12, (0, 0, 0), mat("snowbed", "#ffffff", 0.6))
    snow = mat("gsnow", "#ffffff", 0.4, emit=1.5)
    for i in range(45):
        x = ((i * 37) % 100) / 100 * 3.8 - 1.9
        z = ((i * 53) % 100) / 100 * 3.2 + 1.0
        if x * x + (z - 2.5) ** 2 < 5.5:
            sphere(f"gs{i}", (x, 0.2, z), (0.05, 0.05, 0.05), snow, seg=8)
    for lt in (add_light("AREA", (-3, -5, 6), 1600, size=5, color="#fff1d6"),
               add_light("AREA", (4, -2, 3), 600, size=3, color="#c4b5fd")):
        lt.visible_glossy = False        # no harsh white light reflections on the glass
        lt.visible_transmission = False


def scene_northern_lights():
    def extras():
        for i, (c, x) in enumerate((("#34d399", -3), ("#a78bfa", 1.5), ("#22d3ee", 5))):
            bpy.ops.mesh.primitive_plane_add(size=1, location=(x, 6, 5.5), rotation=(math.radians(90), 0, math.radians(-10 + 10 * i)))
            p = bpy.context.active_object
            p.scale = (5, 3.2, 1)
            m = bpy.data.materials.new(f"aurora{i}")
            m.use_nodes = True
            nt = m.node_tree
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            em = nt.nodes.new("ShaderNodeEmission")
            tr = nt.nodes.new("ShaderNodeBsdfTransparent")
            mix = nt.nodes.new("ShaderNodeMixShader")
            grad = nt.nodes.new("ShaderNodeTexGradient")
            grad.gradient_type = "QUADRATIC_SPHERE"
            tc = nt.nodes.new("ShaderNodeTexCoord")
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (1.0, 2.2, 1)
            em.inputs["Color"].default_value = hexcol(c)
            em.inputs["Strength"].default_value = 3
            nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"])
            mp.inputs["Location"].default_value = (-0.5, -1.1, 0)
            nt.links.new(mp.outputs["Vector"], grad.inputs["Vector"])
            nt.links.new(grad.outputs["Fac"], mix.inputs["Fac"])
            nt.links.new(tr.outputs[0], mix.inputs[1])
            nt.links.new(em.outputs[0], mix.inputs[2])
            nt.links.new(mix.outputs[0], out.inputs["Surface"])
            if hasattr(m, "blend_method"):
                m.blend_method = "BLEND"
            p.data.materials.append(m)
        star = mat("starp", "#ffffff", 0.3, emit=5)
        for i in range(40):
            sphere(f"st{i}", (((i * 41) % 100) / 100 * 18 - 9, 7.6, ((i * 29) % 100) / 100 * 5 + 4), (0.03, 0.03, 0.03), star, seg=6)
        for i, (x, s) in enumerate(((-5.5, 2.4), (-4, 1.6), (4.6, 2.8), (6.4, 1.7))):
            cone(f"npine{i}", (x, 3, s / 2), s * 0.45, 0.0, s, (0, 0, 0), mat("npine", "#0b2a22", 0.8))
        add_light("SUN", (0, 0, 10), 0.6, color="#a7f3d0", rot=(math.radians(50), 0, math.radians(-20)))
    scene_outdoor("#0b1026", "#cfe3f0", extras)


SCENES = {"cosy-room": scene_cosy_room, "winter-workshop": scene_winter_workshop, "snowy-night": scene_snowy_night,
          "snow-globe": scene_snow_globe, "northern-lights": scene_northern_lights}


# ---------------------------------------------------------------- main
def project(point):
    """Where a 3D point lands in the companion image, as 0-1 fractions from the top-left."""
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    co = world_to_camera_view(s, s.camera, Vector(point))
    return round(co.x, 4), round(1 - co.y, 4)


def render_companions():
    import json
    anchors_out = {}
    for comp in COMPANIONS:
        if ONLY and ONLY != "companions" and comp not in ONLY.split(","):
            continue
        for mood in MOODS:
            reset_scene()
            setup_render(SIZE, SIZE, True)
            studio()
            objs, anchors = BUILDERS[comp](mood)
            render_to(os.path.join(OUT, "companions", comp, f"{mood}.png"))
        anchors_out[comp] = {k: project(v) for k, v in anchors.items() if k != "body_r" and isinstance(v, tuple) and len(v) == 3}
        # Outfit layers: the companion becomes an invisible "holdout" so outfit parts
        # hidden behind its head or body are cut out, and the layers line up exactly.
        for kind in OUTFITS:
            reset_scene()
            setup_render(SIZE, SIZE, True)
            studio()
            body, anchors = BUILDERS[comp]("cosy")
            for ob in body:
                ob.is_holdout = True
            build_outfit(kind, anchors)
            render_to(os.path.join(OUT, "outfits", kind, f"{comp}.png"))
    if anchors_out:
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, "anchors.json")
        existing = json.load(open(path)) if os.path.exists(path) else {}
        existing.update(anchors_out)
        json.dump(existing, open(path, "w"), indent=2)


def render_backgrounds():
    for name, fn in SCENES.items():
        if ONLY and ONLY not in (name, "backgrounds"):
            continue
        reset_scene()
        setup_render(BG_W, BG_H, False)
        fn()
        render_to(os.path.join(OUT, "backgrounds", f"{name}.jpg"))


if __name__ == "__main__":
    print("Elf Union assets ->", OUT)
    render_companions()
    render_backgrounds()
    print("done")
