import bpy
import math
import os
import sys
from mathutils import Vector

OUT = os.path.expanduser("~/workspace/house-model/renders")
os.makedirs(OUT, exist_ok=True)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

COLL = {}
for cname in ("ROOF",):
    c = bpy.data.collections.new(cname)
    bpy.context.scene.collection.children.link(c)
    COLL[cname] = c

def tag(obj, cname):
    for coll in list(obj.users_collection):
        coll.objects.unlink(obj)
    COLL[cname].objects.link(obj)

# ---------- materials ----------
def mat(name, color, rough=0.85, metal=0.0, emit=None, estr=2.0, alpha=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if alpha is not None:
        bsdf.inputs["Alpha"].default_value = alpha
    if emit is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = estr
    return m

WHITE  = mat("WallWhite",  (0.94, 0.93, 0.90), 0.9)
MARBLE = mat("MarbleFloor",(0.88, 0.86, 0.82), 0.22)
STONE  = mat("DeckStone",  (0.72, 0.69, 0.64), 0.7)
DARK   = mat("FrameDark",  (0.07, 0.07, 0.08), 0.45, 0.6)
GLASS  = mat("Glass",      (0.62, 0.74, 0.82), 0.05, 0.0, alpha=0.16)
GLASS2 = mat("GlassBand",  (0.16, 0.24, 0.34), 0.03, 0.0, alpha=0.62)
WOOD   = mat("SlatWood",   (0.48, 0.30, 0.16), 0.6)
WOODD  = mat("WoodDark",   (0.30, 0.18, 0.09), 0.55)
WATER  = mat("PoolWater",  (0.0, 0.05, 0.12), 0.5, 0.0, emit=(0.0, 0.16, 0.38), estr=3.2)
POOLIN = mat("PoolInner",  (0.03, 0.16, 0.26), 0.4)
LAWN   = mat("LawnDusk",   (0.10, 0.20, 0.08), 1.0)
SOFA   = mat("SofaCream",  (0.85, 0.82, 0.76), 0.95)
SOFA2  = mat("SofaAccent", (0.55, 0.42, 0.30), 0.95)
RUG    = mat("RugLight",   (0.78, 0.74, 0.68), 1.0)
CAB    = mat("CabinetTaupe",(0.52, 0.46, 0.40), 0.6)
COUNT  = mat("CounterStone",(0.90, 0.88, 0.85), 0.25)
STEEL  = mat("Steel",      (0.72, 0.74, 0.76), 0.3, 0.8)
BLACK  = mat("BlackGloss", (0.03, 0.03, 0.04), 0.25, 0.2)
CERAM  = mat("Ceramic",    (0.95, 0.96, 0.97), 0.25)
WARM   = mat("WarmLight",  (1.0, 0.80, 0.50), 0.5, 0.0, emit=(1.0, 0.72, 0.38), estr=3.2)
WARM2  = mat("CoveLight",  (1.0, 0.78, 0.48), 0.5, 0.0, emit=(1.0, 0.70, 0.36), estr=1.4)
LEAF   = mat("LeafDusk",   (0.08, 0.22, 0.07), 1.0)
LEAF2  = mat("LeafLight",  (0.14, 0.32, 0.11), 1.0)
TRUNK  = mat("Trunk",      (0.25, 0.16, 0.09), 1.0)
BEDW   = mat("Bedding",    (0.92, 0.90, 0.87), 0.95)
THROW  = mat("ThrowSage",  (0.42, 0.50, 0.38), 0.95)
BOOKB  = mat("BookBlue",   (0.14, 0.26, 0.50), 0.8)
BOOKR  = mat("BookRed",    (0.55, 0.16, 0.12), 0.8)

# ---------- helpers ----------
def box(name, cx, cy, cz, sx, sy, sz, material, rz=0.0, rx=0.0):
    bpy.ops.mesh.primitive_cube_add(location=(cx, cy, cz))
    o = bpy.context.active_object
    o.name = name
    o.dimensions = (sx, sy, sz)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_euler = (rx, 0.0, rz)
    if material:
        o.data.materials.append(material)
    return o

def cyl(name, cx, cy, cz, r, h, material, verts=20, rz=0.0, rx=0.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, vertices=verts, location=(cx, cy, cz))
    o = bpy.context.active_object
    o.name = name
    o.rotation_euler = (rx, 0.0, rz)
    if material:
        o.data.materials.append(material)
    return o

def sph(name, cx, cy, cz, r, material, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=(cx, cy, cz))
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    for p in o.data.polygons:
        p.use_smooth = True
    if material:
        o.data.materials.append(material)
    return o

def tree(x, y, s=1.0):
    cyl("TreeTrunk", x, y, 0.9 * s, 0.10 * s, 1.8 * s, TRUNK)
    blobs = [(0, 0, 2.75, 1.30), (0.65, 0.25, 2.25, 0.90), (-0.60, -0.25, 2.35, 0.95),
             (0.25, -0.55, 2.05, 0.75), (-0.30, 0.55, 2.15, 0.80), (0.05, 0.05, 3.30, 0.85)]
    for i, (ox, oy, oz, r) in enumerate(blobs):
        c = sph("TreeCanopy", x + ox * s, y + oy * s, oz * s, r * s, LEAF if i % 2 else LEAF2)
        c.scale = (1, 1, 0.88)

def plant(name, x, y, z, s=1.0):
    bpy.ops.mesh.primitive_cone_add(radius1=0.11 * s, radius2=0.16 * s, depth=0.34 * s,
                                    vertices=16, location=(x, y, z + 0.17 * s))
    pot = bpy.context.active_object; pot.name = name + "_pot"; pot.data.materials.append(CERAM)
    cyl(name + "_stem", x, y, z + 0.48 * s, 0.022 * s, 0.30 * s, TRUNK, 8)
    for i, (ox, oy, oz, r) in enumerate([(0, 0, 0.78, 0.21), (0.13, 0.05, 0.64, 0.15), (-0.12, -0.04, 0.66, 0.14)]):
        leaf = sph(name + "_leaf", x + ox * s, y + oy * s, z + oz * s, r * s, LEAF2 if i else LEAF)
        leaf.scale = (1, 1, 1.15)

F = 0.21  # interior floor top

# ---------- site ----------
box("Lawn", 0, 2, -0.05, 70, 50, 0.10, LAWN)
box("Deck", 0, -1.5, 0.09, 30, 19, 0.18, STONE)
# pool: basin + water + coping
box("PoolBasin", 0, -6.0, 0.02, 15.0, 5.2, 0.30, POOLIN)
box("PoolWater", 0, -6.0, 0.145, 14.6, 4.8, 0.03, WATER)
box("PoolCopingF", 0, -3.32, 0.20, 15.4, 0.35, 0.06, COUNT)
box("PoolCopingB", 0, -8.68, 0.20, 15.4, 0.35, 0.06, COUNT)
for sx in (-1, 1):
    box("PoolCopingS", sx * 7.68, -6.0, 0.20, 0.35, 5.7, 0.06, COUNT)
for i in range(3):
    box(f"PoolLight{i}", -4.5 + i * 4.5, -3.48, 0.22, 0.30, 0.03, 0.10, WARM)
# stepping stones on lawn
for i in range(4):
    box(f"StepStone{i}", -11.5, -6.5 + i * 2.6, 0.03, 1.6, 1.1, 0.06, STONE)

# ---------- main pavilion ----------
# footprint x -8..8, y -2..7 ; front glass at y=-2
box("Plinth", 0, 2.5, 0.10, 17.0, 10.0, 0.20, STONE)
box("FloorSlab", 0, 2.5, 0.18, 16.0, 9.0, 0.06, MARBLE)
# back wall + side walls
box("BackWall", 0, 6.91, 1.96, 16.0, 0.18, 3.5, WHITE)
box("LeftWall", -7.91, 2.5, 1.96, 0.18, 9.0, 3.5, WHITE)
box("RightWallLow", 7.91, 5.9, 1.96, 0.18, 2.2, 3.5, WHITE)
# right side glass (front part of right wall)
box("RightGlass", 7.95, 0.6, 1.95, 0.06, 3.4, 3.3, GLASS)
box("RightGlassRail", 7.95, 0.6, 3.66, 0.10, 3.5, 0.10, DARK)
box("RightGlassPost1", 7.95, -0.4, 1.95, 0.09, 0.09, 3.4, DARK)
box("RightGlassPost2", 7.95, 1.6, 1.95, 0.09, 0.09, 3.4, DARK)
# front glass wall: panels + mullions
box("FrontGlass", 0, -2.0, 1.95, 15.8, 0.06, 3.3, GLASS)
box("FrontRailTop", 0, -2.0, 3.66, 16.0, 0.12, 0.12, DARK)
box("FrontRailBot", 0, -2.0, 0.28, 16.0, 0.12, 0.14, DARK)
for i, mx in enumerate((-5.27, -2.63, 0.0, 2.63, 5.27)):
    box(f"FrontMullion{i}", mx, -2.0, 1.95, 0.09, 0.10, 3.4, DARK)
box("DoorHandle", 0.35, -2.10, 1.25, 0.04, 0.05, 0.7, STEEL)
# slot windows in back wall
for i, wx in enumerate((-5.5, -1.5, 4.5)):
    box(f"BackSlot{i}", wx, 6.90, 2.5, 1.8, 0.10, 0.7, GLASS)
    box(f"BackSlotF{i}", wx, 6.90, 2.5, 1.95, 0.14, 0.85, DARK)
# roof slab (main)
tag(box("RoofMain", 0, 2.5, 3.83, 17.2, 10.2, 0.26, WHITE), "ROOF")
tag(box("RoofEdgeGlow", 0, -2.50, 3.64, 17.2, 0.05, 0.04, WARM2), "ROOF")
# wood slat ceiling over living zone
for i in range(26):
    tag(box(f"Slat{i}", -7.4 + i * 0.34, 0.9, 3.66, 0.13, 6.4, 0.05, WOOD), "ROOF")
# recessed warm spots in slats
for i, lx in enumerate((-5.5, -2.5, 0.5)):
    tag(box(f"SlatLight{i}", lx, 0.9, 3.62, 0.5, 0.5, 0.03, WARM), "ROOF")

# ---------- upper end block (over kitchen end, x 3.8..8) ----------
box("MezzSlabA", 5.9, 5.3, 3.50, 4.2, 3.4, 0.14, MARBLE)
box("MezzSlabB", 7.45, 0.8, 3.50, 1.1, 5.6, 0.14, MARBLE)
box("UpperBackWall", 5.9, 6.91, 5.32, 4.2, 0.18, 2.9, WHITE)
box("UpperRightWall", 7.91, 2.5, 5.32, 0.18, 9.0, 2.9, WHITE)
box("UpperFrontSill", 5.9, -1.91, 4.08, 4.2, 0.18, 0.42, WHITE)
box("UpperFrontHead", 5.9, -1.91, 6.56, 4.2, 0.18, 0.42, WHITE)
box("UpperWestWall", 3.82, 5.3, 5.32, 0.14, 3.4, 2.9, WHITE)
box("UpperWestWin", 3.81, 5.3, 5.5, 0.10, 1.4, 0.8, GLASS2)
box("UpperWestFront", 3.82, 0.8, 5.32, 0.14, 5.6, 2.9, WHITE)
box("UpperWestFrontWin", 3.81, 0.8, 5.5, 0.10, 1.8, 0.9, GLASS2)
box("UpperFrontGlass", 5.9, -1.91, 5.32, 4.2, 0.06, 2.05, GLASS2)
for mx in (4.9, 5.9, 6.9):
    box("UpperFrontMull", mx, -1.91, 5.32, 0.09, 0.24, 2.05, DARK)
box("UpperWin", 7.90, 3.4, 5.3, 0.10, 1.6, 0.8, GLASS)
tag(box("RoofUpper", 5.9, 2.5, 6.90, 4.9, 9.7, 0.24, WHITE), "ROOF")
# glass railing around the stair well (upper level)
box("MezzRailGlass", 5.4, 3.58, 4.15, 3.0, 0.04, 0.85, GLASS)
box("MezzRailTop", 5.4, 3.58, 4.60, 3.0, 0.07, 0.05, DARK)
box("MezzRailGlass2", 6.88, 2.5, 4.15, 0.04, 2.1, 0.85, GLASS)
box("MezzRailTop2", 6.88, 2.5, 4.60, 0.07, 2.1, 0.05, DARK)
box("MezzRailGlass3", 6.88, -1.0, 4.15, 0.04, 2.0, 0.85, GLASS)
box("MezzRailTop3", 6.88, -1.0, 4.60, 0.07, 2.0, 0.05, DARK)

print("PART1 OK")

# ---------- spiral staircase ----------
SCX, SCY = 5.35, 0.8
cyl("StairPole", SCX, SCY, F + 1.68, 0.09, 3.36, DARK, 18)
NSTEPS = 13
RISE = 3.36 / NSTEPS
pts = []
for i in range(NSTEPS):
    a = math.radians(288 - i * 24)
    cx = SCX + 0.78 * math.cos(a)
    cy = SCY + 0.78 * math.sin(a)
    cz = F + (i + 1) * RISE - 0.025
    box(f"StairStep{i}", cx, cy, cz, 1.5, 0.38, 0.05, WHITE, rz=a)
    ox = SCX + 1.48 * math.cos(a)
    oy = SCY + 1.48 * math.sin(a)
    cyl(f"StairBal{i}", ox, oy, cz + 0.45, 0.016, 0.9, DARK, 8)
    pts.append(Vector((ox, oy, cz + 0.92)))
# handrail as a beveled curve through the baluster tops
curve = bpy.data.curves.new("HandrailCurve", 'CURVE')
curve.dimensions = '3D'
curve.bevel_depth = 0.028
curve.bevel_resolution = 3
spl = curve.splines.new('BEZIER')
spl.bezier_points.add(len(pts) - 1)
for bp, co in zip(spl.bezier_points, pts):
    bp.co = co
    bp.handle_left_type = 'AUTO'
    bp.handle_right_type = 'AUTO'
rail = bpy.data.objects.new("Handrail", curve)
bpy.context.collection.objects.link(rail)
rail.data.materials.append(WOODD)

# ---------- living zone ----------
box("Rug", -4.6, 0.9, F + 0.012, 4.4, 3.2, 0.025, RUG)
box("SofaBase", -4.3, 0.9, F + 0.30, 1.05, 2.9, 0.42, SOFA)
box("SofaBack", -3.72, 0.9, F + 0.62, 0.26, 2.9, 0.95, SOFA)
for sgn in (-1, 1):
    box(f"SofaArm{sgn}", -4.3, 0.9 + sgn * 1.36, F + 0.52, 1.05, 0.24, 0.62, SOFA)
    box(f"SofaCush{sgn}", -4.38, 0.9 + sgn * 0.68, F + 0.56, 0.85, 1.15, 0.13, SOFA)
box("SofaThrowPillow", -3.95, 0.05, F + 0.72, 0.16, 0.36, 0.36, SOFA2, rx=0.2)
box("CoffeeTable", -5.6, 0.9, F + 0.38, 1.15, 1.5, 0.05, WOODD)
for sx in (-1, 1):
    for sy in (-1, 1):
        cyl("CoffeeLeg", -5.6 + sx * 0.48, 0.9 + sy * 0.65, F + 0.18, 0.025, 0.36, DARK, 10)
box("CoffeeBook", -5.7, 0.75, F + 0.43, 0.32, 0.24, 0.035, BOOKB)
box("CoffeeBook2", -5.68, 0.76, F + 0.465, 0.27, 0.20, 0.03, BOOKR, rz=0.3)
for sgn in (-1, 1):
    box(f"AccentChair{sgn}", -6.6, 0.9 + sgn * 1.85, F + 0.28, 0.85, 0.8, 0.4, SOFA2)
    box(f"AccentBack{sgn}", -6.95, 0.9 + sgn * 1.85, F + 0.60, 0.22, 0.8, 0.85, SOFA2)
# media wall on left: console + big screen + linear fireplace
box("MediaConsole", -7.55, 0.9, F + 0.26, 0.45, 3.4, 0.5, WOODD)
box("BigScreen", -7.80, 0.9, F + 1.75, 0.06, 2.6, 1.45, BLACK)
box("Fireplace", -7.78, 0.9, F + 0.55, 0.10, 1.8, 0.32, BLACK)
box("FireGlow", -7.72, 0.9, F + 0.55, 0.03, 1.6, 0.16, WARM)
plant("PlantMedia", -7.3, 3.3, F, 1.1)
plant("PlantGlass", -6.9, -1.2, F, 0.9)
plant("PlantDining", 2.9, 6.3, F, 1.0)

# ---------- dining zone ----------
box("DiningTable", 0.6, 5.3, F + 0.74, 2.4, 1.15, 0.06, WOODD)
for sx in (-1, 1):
    for sy in (-1, 1):
        box("DiningLeg", 0.6 + sx * 1.05, 5.3 + sy * 0.45, F + 0.36, 0.07, 0.07, 0.72, DARK)
def chair(name, x, y, z, rz=0.0):
    def P(ox, oy):
        c, s = math.cos(rz), math.sin(rz)
        return x + ox * c - oy * s, y + ox * s + oy * c
    for ox, oy in [(-0.19, -0.18), (0.19, -0.18), (-0.19, 0.18), (0.19, 0.18)]:
        px, py = P(ox, oy)
        cyl(name + "_leg", px, py, z + 0.225, 0.02, 0.45, DARK, 8)
    box(name + "_seat", x, y, z + 0.47, 0.46, 0.44, 0.05, WOODD, rz=rz)
    bx, by = P(0, -0.205)
    box(name + "_back", x + 0, y + 0, z + 0.80, 0.46, 0.05, 0.66, SOFA, rz=rz) if False else None
    box(name + "_backr", bx, by, z + 0.80, 0.46, 0.05, 0.66, WOODD, rz=rz)
for i, cx in enumerate((-0.25, 0.6, 1.45)):
    chair(f"DChairA{i}", cx, 4.55, F, rz=0.0)
    chair(f"DChairB{i}", cx, 6.05, F, rz=math.pi)
chair("DChairL", -0.75, 5.3, F, rz=math.pi / 2)
chair("DChairR", 1.95, 5.3, F, rz=-math.pi / 2)
cyl("DiningPendantStem", 0.6, 5.3, 3.35, 0.015, 0.5, DARK, 8)
sph("DiningPendant", 0.6, 5.3, 3.02, 0.19, WARM, scale=(1, 1, 0.7))

# ---------- kitchen (under mezzanine) ----------
box("KCounterRun", 5.9, 6.55, F + 0.45, 3.9, 0.62, 0.9, CAB)
box("KCounterTop", 5.9, 6.52, F + 0.93, 4.0, 0.68, 0.05, COUNT)
for ux in (4.6, 5.9, 7.2):
    box(f"KUpper{ux}", ux, 6.68, F + 2.20, 0.95, 0.34, 0.8, CAB)
box("KUnderGlow", 5.9, 6.48, F + 1.78, 3.6, 0.03, 0.03, WARM)
box("Stove", 5.2, 6.55, F + 0.90, 0.78, 0.55, 0.05, BLACK)
for i, (bx, by) in enumerate([(5.02, 6.44), (5.38, 6.44), (5.02, 6.64), (5.38, 6.64)]):
    cyl(f"KBurner{i}", bx, by, F + 0.935, 0.09, 0.015, STEEL, 16)
box("SinkBasin", 6.7, 6.52, F + 0.90, 0.7, 0.42, 0.10, STEEL)
cyl("FaucetPost", 6.7, 6.76, F + 1.12, 0.025, 0.36, STEEL, 10)
box("FaucetArm", 6.7, 6.64, F + 1.28, 0.05, 0.26, 0.045, STEEL)
box("Fridge", 7.55, 5.6, F + 0.95, 0.8, 0.75, 1.9, STEEL)
box("Island", 5.5, 4.35, F + 0.44, 2.3, 1.0, 0.88, CAB)
box("IslandTop", 5.5, 4.35, F + 0.905, 2.45, 1.15, 0.05, COUNT)
box("IslandGlow", 5.5, 3.76, F + 0.78, 2.3, 0.02, 0.03, WARM)
for i, sx in enumerate((4.85, 5.5, 6.15)):
    cyl(f"StoolSeat{i}", sx, 3.55, F + 0.66, 0.19, 0.05, WOODD, 18)
    cyl(f"StoolPole{i}", sx, 3.55, F + 0.33, 0.025, 0.62, DARK, 10)
    cyl(f"StoolBase{i}", sx, 3.55, F + 0.02, 0.15, 0.03, DARK, 18)
for px in (5.0, 6.0):
    cyl(f"KPendantStem{px}", px, 4.35, 3.30, 0.012, 0.45, DARK, 8)
    bpy.ops.mesh.primitive_cone_add(radius1=0.15, radius2=0.05, depth=0.17, location=(px, 4.35, 3.02))
    pd = bpy.context.active_object; pd.name = "KPendant"; pd.data.materials.append(WARM)

# ---------- ground bedroom (back-left, behind partition) ----------
box("BedPartition1", -3.2, 5.15, 1.96, 0.12, 3.5, 3.5, WHITE)
box("BedPartition2", -5.9, 3.42, 1.96, 3.8, 0.12, 3.5, WHITE)
box("BedPartition2b", -3.55, 3.42, 1.96, 0.55, 0.12, 3.5, WHITE)
box("BedFrame", -5.9, 5.3, F + 0.20, 1.9, 2.2, 0.30, WOODD)
box("BedMatt", -5.9, 5.3, F + 0.46, 1.8, 2.1, 0.22, BEDW)
box("BedHead", -5.9, 6.82, F + 0.60, 1.9, 0.09, 1.05, WOODD)
for sgn in (-1, 1):
    box(f"BedPillow{sgn}", -5.9 + sgn * 0.45, 6.35, F + 0.63, 0.65, 0.42, 0.13, BEDW)
    box(f"Nightstand{sgn}", -5.9 + sgn * 1.25, 6.55, F + 0.25, 0.5, 0.45, 0.5, WOODD)
    cyl(f"NightLamp{sgn}", -5.9 + sgn * 1.25, 6.55, F + 0.62, 0.02, 0.24, DARK, 8)
    sph(f"NightShade{sgn}", -5.9 + sgn * 1.25, 6.55, F + 0.78, 0.11, WARM, scale=(1, 1, 0.8))
box("BedThrow", -5.9, 4.55, F + 0.585, 1.84, 0.9, 0.06, THROW)
box("Wardrobe", -4.05, 6.60, F + 1.05, 1.5, 0.5, 2.1, CAB)
box("BedRug", -5.9, 4.6, F + 0.012, 2.6, 1.6, 0.025, RUG)
# powder room under mezzanine (x 7.0..7.9, y 3.9..5.3)
box("PowderWall", 7.0, 4.6, 1.96, 0.10, 0.9, 3.5, WHITE)
box("PowderWall2", 7.45, 5.32, 1.96, 0.95, 0.10, 3.5, WHITE)
cyl("PowderBowl", 7.5, 4.35, F + 0.28, 0.19, 0.4, CERAM, 16)
box("PowderTank", 7.5, 4.02, F + 0.62, 0.44, 0.15, 0.5, CERAM)
box("PowderSeat", 7.5, 4.38, F + 0.50, 0.42, 0.5, 0.05, CERAM)
cyl("PowderSink", 7.45, 5.05, F + 0.82, 0.20, 0.09, CERAM, 16)
cyl("PowderSinkPost", 7.45, 5.05, F + 0.40, 0.06, 0.78, CERAM, 10)

# ---------- upper suite ----------
UZ = 3.57
box("UP_BedFrame", 5.9, 4.9, UZ + 0.20, 1.9, 2.2, 0.30, WOODD)
box("UP_BedMatt", 5.9, 4.9, UZ + 0.46, 1.8, 2.1, 0.22, BEDW)
box("UP_BedHead", 5.9, 6.12, UZ + 0.60, 1.9, 0.09, 1.05, WOODD)
for sgn in (-1, 1):
    box(f"UP_Pillow{sgn}", 5.9 + sgn * 0.45, 5.65, UZ + 0.63, 0.65, 0.42, 0.13, BEDW)
    box(f"UP_Night{sgn}", 5.9 + sgn * 1.25, 5.85, UZ + 0.25, 0.5, 0.45, 0.5, WOODD)
    sph(f"UP_Shade{sgn}", 5.9 + sgn * 1.25, 5.85, UZ + 0.66, 0.11, WARM, scale=(1, 1, 0.8))
box("UP_Throw", 5.9, 4.15, UZ + 0.585, 1.84, 0.9, 0.06, THROW)
box("UP_Desk", 7.42, 2.0, UZ + 0.37, 0.85, 1.5, 0.05, WOODD)
box("UP_Monitor", 7.55, 2.0, UZ + 0.75, 0.05, 0.62, 0.40, BLACK)
chair("UP_DeskChair", 7.0, 2.0, UZ, rz=-math.pi / 2)
box("UP_Dresser", 4.35, 6.62, UZ + 0.45, 1.4, 0.45, 0.9, CAB)
plant("UP_Plant", 4.15, 3.85, UZ, 0.9)
box("UP_Rug", 5.9, 4.2, UZ + 0.012, 2.6, 1.7, 0.025, RUG)

# ---------- trees outside ----------
tree(-12.5, -4.0, 1.2)
tree(12.0, 3.0, 1.35)
tree(-13.0, 8.0, 1.0)
tree(13.5, -5.5, 1.0)

# ---------- lights + world ----------
world = bpy.data.worlds['World']
world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs[0].default_value = (0.05, 0.08, 0.15, 1.0)
bg.inputs[1].default_value = 0.55

bpy.ops.object.light_add(type='SUN', location=(6, -12, 14))
sun = bpy.context.active_object
sun.data.energy = 0.7
sun.data.color = (0.65, 0.75, 1.0)
sun.data.angle = 0.4
sun.rotation_euler = (math.radians(52), math.radians(10), math.radians(-30))

def point(name, x, y, z, energy, color, dist=14):
    bpy.ops.object.light_add(type='POINT', location=(x, y, z))
    l = bpy.context.active_object
    l.name = name
    l.data.energy = energy
    l.data.color = color
    l.data.shadow_soft_size = 0.6
    return l

point("LightLiving", -3.6, 0.9, 3.0, 55, (1.0, 0.74, 0.42))
point("LightDining", 0.6, 5.3, 3.0, 40, (1.0, 0.76, 0.46))
point("LightKitchen", 5.6, 5.2, 3.0, 50, (1.0, 0.76, 0.46))
point("LightBed", -5.9, 5.2, 2.8, 30, (1.0, 0.78, 0.50))
point("LightUpper", 5.9, 5.0, 6.3, 40, (1.0, 0.76, 0.46))
point("LightPool", 0, -6.0, 1.4, 35, (0.35, 0.62, 1.0), dist=10)

# ---------- render setup ----------
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 64
scene.cycles.use_denoising = True
scene.render.resolution_x = 1500
scene.render.resolution_y = 1150
scene.view_settings.view_transform = 'Filmic'
scene.view_settings.look = 'Medium High Contrast'
scene.view_settings.exposure = 0.35

bpy.ops.wm.save_as_mainfile(filepath=os.path.expanduser("~/workspace/house-model/house.blend"))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=os.path.expanduser("~/workspace/house-model/house.glb"), export_format='GLB')

def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

bpy.ops.object.camera_add()
cam = bpy.context.active_object
scene.camera = cam

VIEWS = [
    ("house-hero",    (38, (-13.5, -14.5, 3.4), (1.5, 2.0, 1.4)), False),
    ("house-front",   (42, (0.0, -16.5, 2.4), (0.0, 1.5, 1.5)), False),
    ("house-interior",(36, (-7.6, -1.9, 2.05), (5.5, 4.6, 1.0)), False),
    ("house-back",    (36, (0.0, 25.0, 6.0), (0.0, 3.0, 1.2)), False),
    ("house-dollhouse",(40, (11.0, -12.5, 12.5), (0.0, 2.0, 0.2)), True),
]
ONLY = []
if "--" in sys.argv:
    ONLY = sys.argv[sys.argv.index("--") + 1:]
for name, (lens, pos, tgt), hide_roof in VIEWS:
    if ONLY and name not in ONLY:
        continue
    COLL["ROOF"].hide_render = hide_roof
    cam.data.lens = lens
    cam.location = pos
    look_at(cam, tgt)
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)
print("DONE")
