"""Original sky-mail mascot. Run with Blender -b -P art\\pilot.py -- <draft|fuzzy|hero|model|palette|heart|mail> <output>."""

import sys
from math import cos, pi, radians as rad, sin, sqrt
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

MODE, OUTPUT = sys.argv[sys.argv.index("--") + 1:]
MODEL = MODE == "model"
HIGH = MODE == "hero"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def color(s):
    def channel(value):
        c = int(value, 16) / 255
        return c / 12.92 if c < .04045 else ((c + .055) / 1.055) ** 2.4
    return (*(channel(s[i:i + 2]) for i in (0, 2, 4)), 1)


def material(name, hexcolor, rough=.4, metal=0, coat=0, velvet=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = color(hexcolor)
    tree = mat.node_tree
    shader = tree.nodes.get("Principled BSDF")
    inp = shader.inputs
    inp["Base Color"].default_value = mat.diffuse_color
    inp["Roughness"].default_value = rough
    inp["Metallic"].default_value = metal
    inp["Coat Weight"].default_value = coat
    inp["Coat Roughness"].default_value = .19
    if velvet and not MODEL:
        inp["Sheen Weight"].default_value = .2
        inp["Sheen Roughness"].default_value = .65
        inp["Sheen Tint"].default_value = color("ffe0bd")
        noise = tree.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 145
        noise.inputs["Detail"].default_value = 2
        bump = tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = .023
        bump.inputs["Strength"].default_value = .6
        tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        tree.links.new(bump.outputs["Normal"], inp["Normal"])
    return mat


red = material("Poppy enamel", "e61832", .26, .03, .47)
red_lip = material("Cherry trim", "b11029", .32, .13, .3)
milk = material("Vanilla paint", "fff2d3", .28, .015, .3)
gold = material("Brushed brass", "ffae38", .235, .58, .32)
light_gold = material("Honey gold", "ffc239", .24, .26, .34)
rubber = material("Soft black tires", "232337", .57)
navy = material("Midnight blades", "29324b", .28, .16, .3)
leather = material("Saddle leather", "682b20", .45)
chocolate = material("Cocoa binding", "401b19", .45)
glass = material("Sky lenses", "246791", .13, .56, .7)
glint = material("Reflected clouds", "fffaff", .17)
honey = material("Cinnamon plush", "e0964d" if not MODEL else "dd9251", .75, velvet=True)
cream = material("Buttercream plush", "ffe3b7", .85, velvet=True)
apricot = material("Velvet ear pads", "f79670", .78, velvet=True)
cheek = material("Blush", "fb745e", .76, velvet=True)
black = material("Bead eyes", "25141d", .17, .08, .35)
nose = material("Chocolate nose", "47201e", .33)
scarf = material("Raspberry silk", "df1032", .52, velvet=True)
berry = material("Silk folds", "b80a2f", .58, velvet=True)
rose = material("Valentine", "f62951", .28, .03, .35)
shell = material("Rose paper", "ffbdac", .56)
paper = material("Cream paper", "ffeed6", .54)


def place(obj, xyz, mat, rot, parent):
    obj.parent = parent
    obj.location = xyz
    obj.rotation_euler = tuple(map(rad, rot))
    if mat:
        obj.data.materials.append(mat)
    if obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
    return obj


def joint(name, pos, rot=(0, 0, 0), parent=None):
    obj = bpy.data.objects.new(name, None)
    scene.collection.objects.link(obj)
    return place(obj, pos, None, rot, parent)


def ball(parent, pos, size, mat, rot=(0, 0, 0), detail=32):
    size = (size,) * 3 if isinstance(size, (float, int)) else size
    n = detail if MODEL else max(32, detail * 2)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=n, ring_count=n // 2)
    obj = bpy.context.object
    obj.name = mat.name
    obj.data.transform(Matrix.Diagonal((*size, 1)))
    return place(obj, pos, mat, rot, parent)


def velvet(obj, length, density):
    if not HIGH and MODE != "fuzzy":
        return
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.particle_system_add()
    particles = obj.particle_systems[-1].settings
    particles.type = "HAIR"
    particles.count = density
    particles.hair_length = length
    particles.hair_step = 2
    particles.child_type = "INTERPOLATED"
    particles.rendered_child_count = 12
    particles.child_percent = 1
    particles.length_random = .42
    particles.child_size_random = .32
    particles.roughness_1 = .012
    particles.roughness_1_size = .18
    particles.roughness_2 = .012
    particles.roughness_endpoint = .007
    particles.radius_scale = .003
    particles.root_radius = .85
    particles.tip_radius = .12


def ring(parent, pos, radius, tube, mat, rot=(0, 0, 0), scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=tube,
                                    major_segments=44 if MODEL else 80, minor_segments=12 if MODEL else 24)
    obj = bpy.context.object
    obj.scale = scale
    return place(obj, pos, mat, rot, parent)


def wire(parent, points, depth, mat, close=False):
    data = bpy.data.curves.new("Piping", "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = depth
    data.bevel_resolution = 2 if MODEL else 4
    data.resolution_u = 6 if MODEL else 16
    data.use_fill_caps = True
    path = data.splines.new("BEZIER")
    path.bezier_points.add(len(points) - 1)
    path.use_cyclic_u = close
    for p, xyz in zip(path.bezier_points, points):
        p.co = xyz
        p.handle_left_type = p.handle_right_type = "AUTO"
    obj = bpy.data.objects.new("Piping", data)
    scene.collection.objects.link(obj)
    return place(obj, (0, 0, 0), mat, (0, 0, 0), parent)


def loft(parent, rows, mat, bands=None, smooth=2):
    """Skin closed sections; material bands stay continuous across the rounded surface."""
    n = len(rows[0])
    end = (len(rows) - 1) * n
    faces = []
    for root in range(0, end, n):
        for i in range(n):
            a, b = root + i, root + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    faces += [list(range(n)), list(range(end, end + n))]
    mesh = bpy.data.meshes.new(mat.name)
    mesh.from_pydata([v for row in rows for v in row], [], faces)
    obj = bpy.data.objects.new(mat.name, mesh)
    scene.collection.objects.link(obj)
    place(obj, (0, 0, 0), mat, (0, 0, 0), parent)
    for idx, (indices, other) in enumerate(bands or [], 1):
        mesh.materials.append(other)
        for i in indices:
            for f in mesh.polygons[i * n:(i + 1) * n]:
                f.material_index = idx
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mod = obj.modifiers.new("Soft silhouette", "SUBSURF")
        mod.levels = max(1, smooth - 1) if MODEL else smooth
        mod.render_levels = smooth
    return obj


def profile(parent, sections, mat, bands=None, axis="Y", n=24):
    rows = []
    for d, u, v, ru, rv in sections:
        row = []
        for i in range(n):
            t = 2 * pi * i / n
            a, b = u + ru * cos(t), v + rv * sin(t)
            row.append({"X": (d, a, b), "Y": (a, d, b), "Z": (a, b, d)}[axis])
        rows.append(row)
    return loft(parent, rows, mat, bands)


def heart(parent, pos, size, mat, rot=(0, 0, 0), depth=1):
    pivot = joint("Heart", pos, rot, parent)
    pivot.scale = (size, size * depth, size)
    half = [(0, .43), (.13, .68), (.34, .81), (.62, .815), (.87, .68),
            (1, .43), (1, .16), (.86, -.13), (.53, -.46), (.12, -.8), (0, -.9)]
    path = half + [(-x, z) for x, z in reversed(half[1:-1])]
    rows = []
    for r, y in [(.05, -.44), (.37, -.423), (.72, -.355), (.95, -.213), (1, 0),
                 (.95, .213), (.72, .355), (.37, .423), (.05, .44)]:
        row = []
        for i, (x, z) in enumerate(path):
            t = 2 * pi * i / len(path)
            blend = r * r
            x = x * blend + .96 * sin(t) * (1 - blend)
            z = z * blend + .8 * cos(t) * (1 - blend)
            row.append((r * x, y, r * z))
        rows.append(row)
    loft(pivot, rows, mat, smooth=3)


def airframe(plane):
    # The cowl, barrel and tail share a single tapered skin.
    sections = [(-2.1, .1, 0), (-2.1, .68, 0), (-2.08, .79, 0), (-2, .88, 0),
                (-1.85, .95, 0), (-1.67, 1.006, 0), (-1.45, 1.06, 0), (-1.38, 1.076, 0),
                (-1.32, 1.089, 0), (-.8, 1.155, 0), (-.2, 1.17, 0), (.65, 1.04, .02),
                (1.45, .78, .10), (2.4, .47, .2), (3.24, .28, .29),
                (3.74, .2, .32), (3.84, .11, .33), (3.84, .025, .33)]
    profile(plane, [(y, 0, z, r, r * .97) for y, r, z in sections], red,
            [([5], milk), ([7], gold)], n=44)
    ball(plane, (0, -2.095, 0), (.74, .094, .708), navy)
    ring(plane, (0, -2.1, 0), .697, .063, milk, (90, 0, 0))
    ring(plane, (0, -2.155, 0), .6, .026, gold, (90, 0, 0))
    for i in range(10):
        t = 2 * pi * i / 10
        ball(plane, (.51 * cos(t), -2.17, .51 * sin(t)), .048, light_gold, detail=12)
    # Cockpit coaming and seat.
    ring(plane, (0, .03, .873), .805, .112, leather, (-5, 0, 0), (1.045, 1.16, 1))
    ring(plane, (0, .03, .831), .82, .065, gold, (-5, 0, 0), (1.08, 1.19, 1))
    ball(plane, (0, .795, 1), (.82, .28, .53), chocolate)
    for s in [-1, 1]:
        wing = [(.3, .95, .20), (.86, .96, .195), (1.6, .912, .17), (2.6, .84, .15),
                (2.68, .835, .15), (2.82, .822, .145), (3.19, .79, .138),
                (3.57, .75, .126), (3.99, .62, .105), (4.18, .36, .084), (4.24, .11, .04)]
        profile(plane, [(s * x, -.72 + .09 * x, -.5 + .054 * x, w, h)
                        for x, w, h in wing], red, [([3, 5], milk)], "X")
        profile(plane, [(s * x, 3.11 + .088 * x, .33, w, h) for x, w, h in
                        [(.05, .74, .096), (.65, .65, .096), (.97, .58, .088),
                         (1.16, .53, .084), (1.56, .38, .07), (1.65, .05, .022)]],
                red, [([2], milk)], "X")
        for k in range(3):
            ball(plane, (s * 1.094, -1.15 + k * .235, .19), (.068, .071, .205),
                 red_lip, (-17, 0, 0), 16)
        heart(plane, (s * 1.112, -.009, .213), .38, milk, (-12, -8, s * 98), .43)
        wire(plane, [(s * .55, -.34, -.79), (s * .89, -1.15, -1.51)], .074, gold)
        wire(plane, [(s * .637, -1.48, -.58), (s * .89, -1.15, -1.51)], .081, red_lip)
        p = (s * .905, -1.15, -1.49)
        ring(plane, p, .278, .134, rubber, (0, 90, 0))
        ball(plane, p, (.14, .26, .26), milk, detail=24)
        ball(plane, (s * 1.036, -1.15, -1.49), (.083, .15, .15), gold, detail=20)
    profile(plane, [(z, 0, y, w, h) for z, y, w, h in
                    [(.26, 3, .125, .91), (.57, 3.04, .153, .78), (1.15, 3.2, .12, .645),
                     (1.55, 3.39, .095, .433), (1.67, 3.48, .08, .22), (1.68, 3.47, .026, .052)]],
            red, axis="Z")
    for s in [-1, 1]:
        heart(plane, (s * .114, 3.25, 1.066), .296, milk, (0, 10, s * 90), .35)
    prop = joint("Helix", (0, -2.415, 0), (0, -31, 0), plane)
    for s in [-1, 1]:
        blade = [(.11, .088), (.45, .153), (1.1, .246), (1.295, .246),
                 (1.55, .18), (1.615, .095), (1.64, .016)]
        profile(prop, [(s * z * 1.071, s * .069 * z, 0, w, w * .45) for z, w in blade],
                navy, [([3, 4, 5], light_gold)], "Z", 16)
    profile(prop, [(y, 0, 0, r, r) for y, r in [(.24, .31), (.11, .425), (.04, .45),
             (-.035, .45), (-.09, .433), (-.245, .36), (-.39, .214), (-.43, .043)]],
            red, [([1, 2], gold)], n=32)
    ball(prop, (0, -.422, 0), (.123, .052, .123), light_gold, detail=20)


def bear(plane):
    body = joint("Pilot", (0, .015, 0), (0, 0, 32), plane)
    ball(body, (0, 0, 1.125), (.79, .685, .87), honey)
    ring(body, (0, 0, 1.395), .692, .173, scarf, (2, -5, -1), (1.03, .95, 1.02))
    ring(body, (0, 0, 1.297), .724, .124, berry, (-3, 4, 3), (1, .952, 1.05))
    # Two wind-blown scarf tails.
    for idx in [0, 1]:
        path = [(.28, .11, 1.37), (1.27, .19, 1.37), (1.61, .78, 2.32),
                (2.21, 1.28, 3.32), (2.62, 1.35, 3.24), (3.12, 1.32, 2.98),
                (3.23, 1.294, 2.965), (3.33, 1.27, 2.969), (3.58, 1.21, 3.15)]
        rows = []
        for i, (x, y, z) in enumerate(path):
            if idx:
                x *= .925
                z -= .49 * min(1, i * .28)
                y -= .31
            h = (.165 if idx else .218) + (.115 if i in [1, 2] else .024) * sin(i)
            rows.append([(x + v * .082, y + u * .069 + v * .105 * cos(i), z + h * v)
                         for u, v in [(1, 1), (-1, 1), (-1, .84), (-1, -.84),
                                      (-1, -1), (1, -1), (1, -.84), (1, .84)]])
        loft(body, rows, berry if idx else scarf, [([5], milk)])
    ball(body, (.649, -.145, 1.34), (.262, .238, .245), scarf)
    # Paw on the cockpit edge and a wave towards the recipient.
    ball(body, (.723, -.32, 1.152), (.282, .427, .25), honey, (-20, 0, -10))
    velvet(ball(body, (.823, -.684, 1.011), (.345, .35, .31), honey), .036, 1100)
    ball(body, (-.824, -.29, 1.25), (.512, .309, .282), honey, (0, 28, 20))
    paw = joint("Wave", (-1.257, -.54, 1.576), (-15, -34, 12), body)
    velvet(ball(paw, (0, 0, 0), (.343, .237, .389), honey), .035, 1200)
    ball(paw, (0, -.215, -.04), (.15, .037, .123), apricot, detail=20)
    for i in (-1, 0, 1):
        ball(paw, (i * .149, -.197, .176 - abs(i) * .047), (.058, .033, .064), apricot, detail=16)
    face = joint("Teddy", (0, -.055, 2.421), (-6, 8, 5), body)
    velvet(ball(face, (0, 0, 0), (1.341, 1.151, 1.157), honey, detail=52), .053, 17000)
    for s in [-1, 1]:
        ear = joint("Ear", (s * 1.008, 0, .823), (-4, s * 10, s * 11), face)
        velvet(ball(ear, (0, 0, 0), (.455, .28, .471), honey), .048, 2400)
        velvet(ball(ear, (0, -.217, .014), (.281, .089, .285), apricot), .032, 780)
        ball(face, (s * .528, -1.075, -.067), (.145, .105, .164), black, (0, 0, s * 19))
        ball(face, (s * .528 - .038, -1.167 - s * .009, -.007), .034, glint, detail=12)
        ball(face, (s * .528 + .041, -1.174 + s * .013, -.108), .013, glint, detail=12)
        velvet(ball(face, (s * .803, -.892, -.279), (.206, .057, .112), cheek,
                    (12, 0, s * 34)), .018, 250)
    velvet(ball(face, (0, -1.113, -.324), (.502, .254, .359), cream, detail=40), .032, 2700)
    ball(face, (0, -1.352, -.215), (.17, .069, .104), nose)
    wire(face, [(0, -1.367, -.235), (0, -1.386, -.367)], .021, chocolate)
    for s in [-1, 1]:
        wire(face, [(0, -1.386, -.364), (s * .063, -1.377, -.42),
                    (s * .144, -1.364, -.422), (s * .204, -1.352, -.366)], .021, chocolate)
        ball(face, (s * .204, -1.352, -.366), .021, chocolate, detail=12)
    # Leather flying goggles with brass rings, enamel lenses and reflected streaks.
    ring(face, (0, 0, .51), 1.044, .112, leather, (-6, 0, 0), (1.177, 1, 1.31))
    for s in [-1, 1]:
        mount = joint("Aviators", (s * .49, -.795, .718), (-30, 0, s * 22), face)
        ball(mount, (0, 0, 0), (.492, .206, .465), chocolate)
        ring(mount, (0, -.139, 0), .406, .068, leather, (90, 0, 0))
        ring(mount, (0, -.205, 0), .354, .047, gold, (90, 0, 0))
        ring(mount, (0, -.21, 0), .308, .024, chocolate, (90, 0, 0))
        ball(mount, (0, -.2, 0), (.325, .114, .325), glass)
        if not MODEL:
            wire(mount, [(-.219, -.285, .048), (-.177, -.28, .148),
                         (-.08, -.283, .206)], .018, glint)
        ball(mount, (s * .451, -.037, 0), (.122, .139, .098), gold, detail=20)
    wire(face, [(-.167, -1.043, .683), (0, -1.103, .752), (.167, -1.043, .683)], .058, gold)


def envelope():
    root = joint("Air mail", (0, 0, 0), (0, 0, 0))
    bpy.ops.mesh.primitive_cube_add()
    base = bpy.context.object
    base.data.transform(Matrix.Diagonal((1.475, .121, 1.04, 1)))
    place(base, (0, 0, 0), paper, (0, 0, 0), root)
    bevel = base.modifiers.new("Rounded corners", "BEVEL")
    bevel.width, bevel.segments, bevel.harden_normals = .111, 8, True
    base.modifiers.new("Fold", "WEIGHTED_NORMAL")
    wire(root, [(-1.354, -.128, -.912), (0, -.128, .177), (1.354, -.128, -.912)], .016, shell)
    points = [(-1.413, .939), (-1.335, 1.008), (1.335, 1.008), (1.413, .939), (.112, -.232), (-.112, -.232)]
    flap = loft(root, [[(x, y, z) for x, z in points] for y in [-.109, -.205]], paper, smooth=0)
    bevel = flap.modifiers.new("Fold", "BEVEL")
    bevel.width, bevel.segments, bevel.harden_normals = .042, 6, True
    flap.modifiers.new("Normals", "WEIGHTED_NORMAL")
    heart(root, (0, -.22, -.1), .512, rose, (0, 6, 0))


def light(name, pos, power, radius, tint, target):
    source = bpy.data.lights.new(name, "AREA")
    source.energy, source.shape, source.size = power, "DISK", radius
    source.color = color(tint)[:3]
    obj = bpy.data.objects.new(name, source)
    scene.collection.objects.link(obj)
    obj.location = pos
    obj.rotation_euler = (target - Vector(pos)).to_track_quat("-Z", "Y").to_euler()


def export_model():
    # Bake soft contact shadows into the vertices instead of tracing them on the phone.
    bpy.ops.object.select_all(action="DESELECT")
    for obj in scene.objects:
        if obj.type in {"MESH", "CURVE"}:
            obj.select_set(True)
            bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    parts = list(bpy.context.selected_objects)
    vertices, faces = [], []
    for part in parts:
        offset = len(vertices)
        vertices.extend(part.matrix_world @ v.co for v in part.data.vertices)
        faces.extend([i + offset for i in f.vertices] for f in part.data.polygons)
    tree = BVHTree.FromPolygons(vertices, faces)
    directions = []
    for i in range(64):
        z = (i + .5) / 32 - 1
        r, theta = sqrt(1 - z * z), i * 2.399963
        directions.append(Vector((r * cos(theta), r * sin(theta), z)))

    groups = {"Helix": [], "Wave": [], "Cloud Express": []}
    for part in parts:
        parent = part.parent
        while parent.name not in groups:
            parent = parent.parent
        groups[parent.name].append(part)
        shade = part.data.color_attributes.new(name="Shade", type="FLOAT_COLOR", domain="POINT")
        normals = part.matrix_world.to_3x3().inverted().transposed()
        for v in part.data.vertices:
            n = (normals @ v.normal).normalized()
            origin = part.matrix_world @ v.co + .006 * n
            occlusion = 0
            for ray in directions:
                weight = n.dot(ray)
                if weight > 0:
                    distance = tree.ray_cast(origin, ray, 1)[3]
                    if distance is not None:
                        occlusion += weight * (1 - distance)
            lightness = max(.22, 1 - .067 * occlusion)
            shade.data[v.index].color = (lightness, lightness ** 1.12, lightness ** 1.16, 1)
    for group in groups.values():
        bpy.ops.object.select_all(action="DESELECT")
        for part in group:
            part.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.join()
    bpy.ops.export_scene.gltf(filepath=str(Path(OUTPUT).resolve()), export_format="GLB",
                              export_apply=True, export_texcoords=False, export_animations=False,
                              export_vertex_color="ACTIVE", export_cameras=False, export_lights=False)


def render_palette(camera, target):
    # Sorted lit spheres are packed into a single strip for MeshMatcapMaterial.
    materials = set()
    for obj in scene.objects:
        if obj.type in {"MESH", "CURVE"}:
            materials.update(obj.data.materials)
            obj.hide_render = True
    camera.type, camera.ortho_scale = "ORTHO", 1.98
    sphere = ball(None, target, 1., red, detail=72)
    scene.render.resolution_x = scene.render.resolution_y = 160
    scene.cycles.samples = 8
    for i, mat in enumerate(sorted(materials, key=lambda m: m.name)):
        sphere.data.materials[0] = mat
        scene.render.filepath = str(Path(OUTPUT).resolve() / f"{i:02}.png")
        print("Palette", i, mat.name)
        bpy.ops.render.render(write_still=True)


def photograph(small=False):
    target = Vector((0, 0, 0 if small else 1))
    view = Vector((.788, -.72, .256)) if not small else Vector((.341, -1, .183))
    cam = bpy.data.cameras.new("Portrait")
    scene.camera = obj = bpy.data.objects.new("Portrait", cam)
    scene.collection.objects.link(obj)
    obj.location = target + view.normalized() * (7.5 if small else 16.5)
    obj.rotation_euler = (-view).to_track_quat("-Z", "Y").to_euler()
    obj.rotation_euler.rotate_axis("Z", rad(0 if not small else 2))
    cam.lens = 78 if small else 66
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = color("c9deff")
    bg.inputs[1].default_value = .66
    light("Sun", (-1.9, -5.4, 8.2), 1220, 5, "ffe0ba", target)
    light("Softbox", (5.5, -3, 4.1), 445, 4.5, "ffefe6", target)
    light("Edge", (1.7, 5, 5.5), 1500, 4, "ffdbbd", target)
    light("Cloud bounce", (1, -.5, -5.8), 260, 5, "ffcdc3", target)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 20 if HIGH else 8 if small else 4
    scene.cycles.max_bounces = 5
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 1800 if HIGH else (480 if small else 790)
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = .31 if small else -.33
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    if MODE == "palette":
        render_palette(cam, target)
        return
    scene.render.filepath = str(Path(OUTPUT).resolve())
    bpy.ops.render.render(write_still=True)


if MODE == "heart":
    heart(None, (0, 0, 0), 1.5, rose, (0, 0, 0), 1.27)
    photograph(True)
elif MODE == "mail":
    envelope()
    photograph(True)
else:
    airplane = joint("Cloud Express", (0, 0, 0), (2, 6, 0))
    airframe(airplane)
    bear(airplane)
    if MODEL:
        export_model()
    else:
        photograph()
