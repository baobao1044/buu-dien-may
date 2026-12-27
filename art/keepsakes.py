"""Render the transparent chapter art with Blender 5.2.

blender -b --factory-startup -t 3 --python art\\keepsakes.py -- [letter jar bouquet]
"""

import argparse
from math import cos, pi, radians, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector


OUTPUT = Path(__file__).resolve().parents[1] / "assets"


def linear(hex_color):
    def channel(byte):
        v = int(byte, 16) / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    return tuple(channel(hex_color[i:i+2]) for i in (0, 2, 4)) + (1,)


def paint(name, color, rough=.4, metal=0, coat=0, sheen=0, glow=0):
    mat = bpy.data.materials.new(name)
    bsdf = mat.node_tree.nodes["Principled BSDF"].inputs
    for key, value in {
        "Base Color": linear(color), "Roughness": rough, "Metallic": metal,
        "Coat Weight": coat, "Coat Roughness": .21, "Sheen Weight": sheen,
        "Emission Color": linear(color), "Emission Strength": glow,
    }.items():
        bsdf[key].default_value = value
    return mat


def palette():
    return {
        "red": paint("Cherry lacquer", "ec123a", .29, coat=.24),
        "rose": paint("Wild rose", "ff5379", .33, coat=.17),
        "pink": paint("Peony", "ff93b1", .32, coat=.15),
        "coral": paint("Strawberry", "fc393b", .32, coat=.17),
        "gold": paint("Honey gold", "ffb229", .26, metal=.43, coat=.12, glow=.1),
        "ivory": paint("Ivory", "fff5da", .52),
    }


def place(obj, parent, pos, angles):
    obj.parent = parent
    obj.location = pos
    obj.rotation_euler = tuple(map(radians, angles))
    bpy.context.scene.collection.objects.link(obj)
    return obj


def frame(name, parent=None, pos=(0, 0, 0), angles=(0, 0, 0)):
    return place(bpy.data.objects.new(name, None), parent, pos, angles)


def mesh(name, parent, mat, verts, faces, pos=(0, 0, 0), angles=(0, 0, 0)):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.materials.append(mat)
    data.polygons.foreach_set("use_smooth", [True] * len(data.polygons))
    return place(bpy.data.objects.new(name, data), parent, pos, angles)


def grid(name, parent, mat, cols, rows, point, *, loop=False, flip=False,
         pos=(0, 0, 0), angles=(0, 0, 0)):
    stride = cols if loop else cols + 1
    verts = [point(i / cols, j / rows) for j in range(rows + 1) for i in range(stride)]
    faces = []
    for j in range(rows):
        for i in range(cols):
            a, b = j * stride + i, j * stride + (i + 1) % stride
            face = (a, b, b + stride, a + stride)
            faces.append(face[::-1] if flip else face)
    return mesh(name, parent, mat, verts, faces, pos, angles)


def bevel(obj, width, segments=3):
    m = obj.modifiers.new("Rolled edges", "BEVEL")
    m.width = width
    m.segments = segments
    m.angle_limit = radians(68)
    m.use_clamp_overlap = False
    m.harden_normals = True
    obj.modifiers.new("Flat face normals", "WEIGHTED_NORMAL")


def sheet(obj, thickness):
    m = obj.modifiers.new("Thickness", "SOLIDIFY")
    m.thickness = thickness
    m.offset = 0
    bevel(obj, thickness * .45)
    return obj


def cubic(a, b, c, d, t):
    s = 1 - t
    return a * s**3 + b * (3 * s*s*t) + c * (3 * s*t*t) + d * t**3


def rounded(points, radius, steps=5):
    if not radius:
        return points
    result = []
    for i, p in enumerate(points):
        v = Vector(p)
        prev, nxt = Vector(points[i-1]) - v, Vector(points[(i+1) % len(points)]) - v
        r = radius[i] if isinstance(radius, list) else radius
        a = v + prev.normalized() * min(prev.length * .48, r)
        b = v + nxt.normalized() * min(nxt.length * .48, r)
        for j in range(steps + 1):
            t = j / steps
            result.append(a * (1-t)**2 + v * (2*t*(1-t)) + b * t*t)
    return result


def panel(name, parent, mat, points, y, depth, corner, roll):
    points = rounded(points, corner, 8)
    n = len(points)
    if sum(x * points[(i+1) % n][1] - z * points[(i+1) % n][0]
           for i, (x, z) in enumerate(points)) < 0:
        points = points[::-1]
    verts = [(x, y + offset, z) for offset in (-depth / 2, depth / 2) for x, z in points]
    faces = [tuple(range(n)), tuple(reversed(range(n, n*2)))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, i+n, j+n, j))
    obj = mesh(name, parent, mat, verts, faces)
    if roll:
        bevel(obj, roll)
    return obj


def rectangle(w, h):
    return [(-w, -h), (w, -h), (w, h), (-w, h)]


def cord(name, parent, mat, points, width, *, closed=False, weights=None):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = width
    data.bevel_resolution = 3
    data.use_fill_caps = True
    path = data.splines.new("POLY")
    path.use_cyclic_u = closed
    path.points.add(len(points)-1)
    for i, p in enumerate(points):
        path.points[i].co = (*p, 1)
        if weights:
            path.points[i].radius = weights[i]
    data.materials.append(mat)
    return place(bpy.data.objects.new(name, data), parent, (0, 0, 0), (0, 0, 0))


def oval(parent, mat, pos, scale, angles=(0, 0, 0), steps=24):
    def point(u, v):
        a, b = tau*u, pi*(v-.5)
        return sin(a)*cos(b), -cos(a)*cos(b), sin(b)

    obj = grid("Bead", parent, mat, steps, steps // 2, point, loop=True, pos=pos, angles=angles)
    obj.scale = (scale,) * 3 if isinstance(scale, (int, float)) else scale
    return obj


def heart(parent, mat, pos, width, angles=(0, 0, 0), depth=1):
    # Loft elliptical slices from lobe to lobe. Only the outline carries the
    # notch; the front stays round rather than pinching all the way down.
    def at_x(x, curve):
        lo, hi = 0, 1
        for _ in range(15):
            t = (lo + hi) / 2
            if cubic(*(p[0] for p in curve), t) < x:
                lo = t
            else:
                hi = t
        return cubic(*(p[1] for p in curve), t)

    count = 96 if width > 1.3 else 56
    slices = []
    for i in range(count+1):
        angle = pi * (i / count - .5)
        x, r = abs(sin(angle)), cos(angle)
        top = at_x(x, [(0, .47), (.10, .47), (.16, .84), (.49, .84)] if x < .49
                   else [(.49, .84), (.80, .84), (1, .62), (1, .31)])
        bottom = at_x(x, [(0, -.92), (.07, -.92), (.12, -.88), (.22, -.81)] if x < .22
                      else [(.22, -.81), (.64, -.49), (1, -.06), (1, .31)])
        slices.append((sin(angle), r, top, bottom))

    def point(u, v):
        x, r, top, bottom = slices[round(v * count)]
        t = -sin(tau*u)
        mid, half = -.035 + .345*x*x, r * (.91 - .05*x*x)
        delta = top - (mid + half) if t >= 0 else bottom - (mid - half)
        z = mid + half*t + delta * t*t
        return x, -.53 * r * cos(tau*u) * (1 + .14*t), z

    obj = grid("Heart", parent, mat, count, count, point, loop=True, pos=pos, angles=angles)
    obj.scale = (width/2, depth*width/2, width/2)
    return obj


def star(parent, mat, pos, radius, tilt=0, *, glint=True, turn=0):
    anchor = frame("Sparkle" if glint else "Star", parent, pos, (0, tilt, turn))
    arms = 4 if glint else 5
    contour = []
    for i in range(2*arms):
        a = pi * i / arms
        r = radius * ((.25 if glint else .54) if i % 2 else 1)
        contour.append((sin(a)*r*(.76 if glint else 1), cos(a)*r))
    contour = rounded(contour, [radius * (.12 if glint else .22), radius * .24] * arms)

    def point(u, v):
        x, z = contour[round(u * len(contour))]
        k = sin(pi*v)**.52
        return x*k, -radius*cos(pi*v)*(.24 if glint else .38), z*k

    return grid("Gold", anchor, mat, len(contour), 16, point, loop=True)


def dust(p, glints, beads=()):
    for x, z, r, tilt in glints:
        star(None, p["gold"], (x, -.35, z), r, tilt)
    for x, z, r in beads:
        oval(None, p["gold"], (x, -.32, z), r)


def lathe(name, parent, mat, profile):
    def point(u, v):
        r, z = profile[round(v*(len(profile)-1))]
        return sin(tau*u)*r, -cos(tau*u)*r, z

    obj = grid(name, parent, mat, 64, len(profile)-1, point, loop=True)
    obj.modifiers.new("Smooth profile", "SUBSURF").render_levels = 2
    return obj


def bow(parent, ribbon, pos, scale, angles, drop=0):
    anchor = frame("Silk bow", parent, pos, angles)
    anchor.scale = (scale,) * 3
    for side in (-1, 1):
        def loop(u, v):
            a, w = tau*u, 2*v - 1
            k = .5 - .5*cos(a)
            x = .115 + k*(.92 + side*.03) + w * (.018 + .085*k)
            y = (-.265 + .038*w*w)*sin(a) + .06*w + .022*sin(5*w)*(1-k)
            z = .035 + (.23 - side*.045)*k - .12*sin(a) + w*(.11 + .22*sqrt(k))
            return side*x, y, z

        def tail(u, v):
            w = 2*u - 1
            t = v - .14 * (1-abs(w)) * v**6
            x = cubic(.07, .44, .31, .68 + side*.10, t)
            y = .08 - .16*sin(2*pi*t) - .07*t - drop*(1 - (1-t)**2)
            z = cubic(-.04, -.23, -.73, -1 + side*.085, t)
            return side*(x + w*(.11 + .115*t)), y+.045*w*w-.05*w, z+.112*w

        sheet(grid("Gathered loop", anchor, ribbon, 48, 12, loop), .055)
        sheet(grid("Swallowtail", anchor, ribbon, 12, 32, tail), .05)
    knot = frame("Knot", anchor, (0, -.16, .033), (0, -6, 0))
    panel("Knot", knot, ribbon, rectangle(.215, .267), 0, .41, .127, .093)
    return anchor


def letter(p):
    envelope = frame("Love by air", angles=(-2, -11, 12))
    lining = paint("Rose lining", "ff9eac", .51)
    folded = paint("Bisque", "ffe5c8", .53)
    paper = paint("Blush cotton", "ffeed9", .53)
    ink = paint("Air blue", "2877c6", .43)
    red_ink = paint("Air red", "f33a46", .44)
    card = paint("Letterpress stock", "fffcf3", .5)

    panel("Open flap", envelope, paper,
          [(-2.45, -1.75), (2.45, -1.75), (2.45, 1.1), (0, 2.76), (-2.45, 1.1)],
          .35, .16, [.2, .2, .15, .37, .15], .055)
    panel("Inner lining", envelope, lining,
          [(-2.33, -1.6), (2.33, -1.6), (2.33, 1.02), (0, 2.60), (-2.33, 1.02)],
          .25, .06, [.13, .13, .15, .29, .15], .018)

    note = frame("Card", envelope, (0, .105, .48), (0, 6, 0))
    panel("Notecard", note, card, rectangle(1.93, 1.40), 0, .16, .20, .043)
    cord("Rose keyline", note, lining,
         [(x, -.08, z) for x, z in rounded(rectangle(1.80, 1.27), .15)], .016, closed=True)
    heart(envelope, p["red"], (0, -.42, 1.02), 3.04, (13, 4, -7), .85)

    for side in (-1, 1):
        fold = [(2.45, -1.75), (2.45, 1.12), (-.08, -.64), (-.08, -1.75)]
        panel("Folded side", envelope, paper if side < 0 else folded,
              [(side*x, z) for x, z in fold], -.595 + side*.015, .16,
              [.21, .215, .15, .1], .035)
        seam = [(2.24, -1.73), (2.44, -1.73), (2.44, 1.094), (2.24, .98)]
        panel("Fold", envelope, paper, [(side*x, z) for x, z in seam], -.14, .94, .14, .027)
        for i in range(6):
            z = -1.29 + i*.376
            mark = [(2.18, z), (2.35, z + .105), (2.35, z + .315), (2.18, z + .21)]
            panel("Airmail trim", envelope, red_ink if i % 2 else ink,
                  [(side*x, h) for x, h in mark], -.675 + side*.015, .014, .015, .004)
    panel("Front fold", envelope, p["ivory"],
          [(-2.45, -1.75), (2.45, -1.75), (2.45, -1.51), (0, -.225), (-2.45, -1.51)],
          -.77, .17, [.21, .21, .10, .32, .10], .055)
    for i in range(11):
        x = -2.17 + .397*i
        panel("Airmail trim", envelope, red_ink if i % 2 == 0 else ink,
              [(x, -1.65), (x+.22, -1.65), (x+.34, -1.49), (x+.12, -1.49)],
              -.855, .014, .015, .004)

    seal = frame("Seal", envelope, (0, -.924, -.48))
    wax = paint("Sealing wax", "d62040", .34, coat=.14)
    edge = paint("Wax relief", "fa3957", .30)
    outline = []
    for i in range(128):
        a = i*tau/128
        r = .433 + .012*sin(12*a) + .009*sin(7*a+1)
        outline.append((r*cos(a), r*sin(a)))
    panel("Wax", seal, wax, outline, 0, .16, 0, .058)
    cord("Embossing", seal, edge, [(.336*cos(a*tau/96), -.076, .336*sin(a*tau/96))
                                   for a in range(96)], .032, closed=True)
    heart(seal, p["gold"], (0, -.097, 0), .445, (0, 1, 0), .59)

    heart(None, p["rose"], (-2.27, -.15, 2.20), .74, (4, -19, 17))
    heart(None, p["coral"], (1.38, .15, 2.56), .55, (-1, 18, -21))
    dust(p, [(-2.58, 1.13, .27, 8), (-1.74, 2.59, .20, -11),
             (2.59, 1.63, .34, 10), (2.02, -1.97, .25, 7)],
         [(-2.68, 2.66, .068), (2.21, 2.09, .077), (2.52, -1.79, .055)])


def glass(name, edge):
    # The transparent lobe keeps the page's actual sky visible through the
    # bottle. An emissive tint avoids stochastic coverage on the alpha channel.
    mat = bpy.data.materials.new(name)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.remove(nodes["Principled BSDF"])
    angle = nodes.new("ShaderNodeLayerWeight")
    angle.inputs["Blend"].default_value = .5
    ramp = nodes.new("ShaderNodeValToRGB")
    tint = nodes.new("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    for value in (.20, .38, .58, .74, .89, .965):
        stops.new(value)
        tint.color_ramp.elements.new(value)
    for stop, fac in zip(stops, [edge, edge+.01, edge+.04, edge+.17, .55, .78, .91, .97]):
        stop.color = (fac,) * 3 + (1,)
    colors = ["f6fbff", "e5f7ff", "c7e9ff", "9bcfe9", "f9ffff", "bae7ff", "4c94bc", "337bb0"]
    for stop, color in zip(tint.color_ramp.elements, colors):
        stop.color = linear(color)
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = 1.35
    mix = nodes.new("ShaderNodeMixShader")
    links.new(angle.outputs["Facing"], ramp.inputs[0])
    links.new(angle.outputs["Facing"], tint.inputs[0])
    links.new(tint.outputs[0], emission.inputs["Color"])
    links.new(ramp.outputs[0], mix.inputs[0])
    links.new(nodes.new("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    links.new(emission.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], nodes["Material Output"].inputs["Surface"])
    return mat


def cork():
    mat = paint("Baked cork", "e7a663", .65)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 21
    noise.inputs["Detail"].default_value = 3
    noise.inputs["Roughness"].default_value = .69
    ramp = nodes.new("ShaderNodeValToRGB")
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = .25, linear("864523")
    stops[1].position, stops[1].color = .76, linear("ffd091")
    stops.new(.40).color = linear("c77c45")
    stops.new(.53).color = linear("eda966")
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = .25
    bump.inputs["Distance"].default_value = .04
    bsdf = nodes["Principled BSDF"]
    links.new(noise.outputs["Fac"], ramp.inputs[0])
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
    links.new(bump.outputs[0], bsdf.inputs["Normal"])
    return mat


def jar(p):
    base = frame("Bottle of love", angles=(-1, 10, -5))
    crystal, rim = glass("Sky crystal", .035), glass("Rolled glass", .22)
    body = [(.01, -2.08), (1.14, -2.08), (1.26, -2.07), (1.38, -2.035),
            (1.48, -1.94), (1.535, -1.76), (1.57, -1.15), (1.58, -.42),
            (1.56, .45), (1.51, .75), (1.43, .92), (1.27, 1.06), (1.04, 1.177),
            (.978, 1.257), (.978, 1.39), (.97, 1.58), (.96, 1.65), (.92, 1.66), (.87, 1.58)]
    mouth = [(.86, 1.41), (.97, 1.41), (1.075, 1.43), (1.11, 1.50), (1.11, 1.61),
             (1.07, 1.68), (.99, 1.70), (.92, 1.70), (.86, 1.68), (.86, 1.41)]
    foot = [(.03, -2.065), (1.20, -2.065), (1.32, -2.045), (1.43, -1.98),
            (1.47, -1.9), (1.40, -1.83), (1.29, -1.86), (.02, -1.92)]
    for name, mat, profile in [("Glass", crystal, body), ("Lip", rim, mouth), ("Foot", rim, foot)]:
        obj = lathe(name, base, mat, profile)
        obj.visible_shadow = obj.visible_diffuse = obj.visible_glossy = False
    lathe("Stopper", base, cork(),
          [(.01, 1.43), (.75, 1.43), (.83, 1.46), (.85, 1.58), (.92, 2.09),
           (.92, 2.16), (.88, 2.21), (.79, 2.22), (.01, 2.22)])

    for color, pos, width, angles in [
        ("rose", (-.15, .43, -1.26), 1.16, (0, 15, 20)),
        ("red", (-1.02, .18, -.88), .83, (14, -10, 21)),
        ("pink", (.74, .54, -.56), 1.13, (-13, 27, -8)),
        ("coral", (-.61, .51, -.01), .93, (4, 34, -7)),
        ("rose", (.17, .33, .47), .94, (12, 22, 10)),
        ("rose", (-.75, -.72, -1.37), .96, (11, -23, 16)),
        ("pink", (.64, -.75, -1.34), 1.13, (-8, 18, -19)),
        ("coral", (.97, -.51, -.59), .83, (20, -26, 25)),
        ("pink", (-.86, -.54, .27), 1.04, (9, -14, -12)),
        ("red", (.61, -.76, .23), 1.15, (1, 21, 17)),
        ("red", (-.30, -.98, -.49), 1.35, (4, -15, -9)),
    ]:
        heart(base, p[color], pos, width, angles)
    for pos, size, tilt, turn in [((.33, -1.24, .03), .36, -14, 6),
                                  ((-.16, -1.21, -1.34), .33, 14, -22),
                                  ((-1.07, -.79, -.56), .33, -9, -15),
                                  ((1.05, -.62, .72), .25, 25, 20)]:
        star(base, p["gold"], pos, size, tilt, glint=False, turn=turn)
    for pos, size in [((.48, -1.14, -.66), .116), ((-.26, -1.1, .16), .085),
                      ((-1.04, -.72, -1.05), .087), ((.99, -.82, -.13), .09)]:
        oval(base, p["gold"], pos, size)

    ribbon = paint("Raspberry satin", "ec1949", .3, sheen=.16)
    lathe("Neck ribbon", base, ribbon,
          [(.985, 1.16), (1.08, 1.16), (1.09, 1.20), (1.02, 1.31),
           (1.03, 1.41), (1.01, 1.43), (.94, 1.43)])
    bow_anchor = frame("Tie", base, angles=(0, 0, -13))
    oval(bow_anchor, ribbon, (0, -1.18, 1.26), (.165, .22, .13))
    knot = bow(bow_anchor, ribbon, (0, -1.34, 1.26), .83, (0, -6, 0), .69)
    heart(knot, p["gold"], (0, -.37, .035), .276, depth=.7)

    shine = paint("White gleam", "ffffff", .24, glow=.6)

    def gleam(azimuth, start, end, width):
        def point(u, v):
            z = start + (end-start)*v
            for (r0, z0), (r1, z1) in zip(body, body[1:]):
                if z0 <= z < z1:
                    r = r0 + (r1-r0)*(z-z0)/(z1-z0) + .015
                    break
            a = radians(azimuth + (2*u-1)*width*sin(pi*v)**.42)
            return r*sin(a), -r*cos(a), z

        obj = grid("Reflection", base, shine, 4, 28, point)
        obj.visible_shadow = False

    gleam(-57, -.06, .72, 3.6)
    gleam(-57, -.36, -.17, 3)
    gleam(68, -1.46, -.82, 2.2)
    for a, b, r, z, thickness in [(-36, 5, 1.465, -1.985, .026),
                                  (-36, 12, 1.096, 1.631, .024),
                                  (18, 43, 1.29, 1.057, .029)]:
        arc = [radians(a + (b-a)*i/32) for i in range(33)]
        line = cord("Glint", base, shine, [(r*sin(t), -r*cos(t), z) for t in arc],
                    thickness, weights=[sin(pi*i/32)**.56 for i in range(33)])
        line.visible_shadow = False

    heart(None, p["rose"], (-1.61, 0, 1.46), .62, (0, -22, 18))
    heart(None, p["red"], (2.02, 0, .55), .40, (-9, 13, -20))
    heart(None, p["pink"], (1.72, 0, -1.66), .48, (4, 25, 10))
    dust(p, [(-1.90, .64, .18, 12), (-2.05, -.88, .24, -8),
             (1.94, 1.82, .29, 7), (2.07, -1.08, .15, 4)],
         [(-1.13, 1.97, .06), (2.12, 1.19, .06), (-1.86, -.39, .053)])


def gradient(name, low, high):
    mat = paint(name, low, .39, sheen=.08)
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    split = nodes.new("ShaderNodeSeparateXYZ")
    colors = nodes.new("ShaderNodeValToRGB")
    colors.color_ramp.elements[0].color = linear(low)
    colors.color_ramp.elements[1].color = linear(high)
    links.new(nodes.new("ShaderNodeTexCoord").outputs["Generated"], split.inputs[0])
    links.new(split.outputs["Z"], colors.inputs[0])
    links.new(colors.outputs[0], nodes["Principled BSDF"].inputs["Base Color"])
    return mat


def tulip(parent, petal, pos, size, angles):
    nod, lean, spin = angles
    bloom = frame("Tulip", parent, pos, (nod, lean, 0))
    bloom.scale = (size,) * 3
    for layer in (0, 1, 2):
        for k in range(3):
            phase = radians(spin + 120*k + 60*layer)

            def petal_point(u, v):
                w = 2*u - 1
                t = v*(1 - .30*abs(w)**2.35)
                a = phase + w*(1.35 - .05*t) + .21*t
                r = cubic(.035, .615, .60, .282 - .05*layer, t) + .066*t**7
                r *= (1 - .203*layer) * (1 + .078*w + .022*cos(5*w+phase))
                h = (1.015, 1.11, 1.065)[layer] + .044*sin(phase)
                z = -.52 + h*cubic(0, .07, .71, 1, t)
                return r*sin(a), -r*cos(a), z

            sheet(grid("Petal", bloom, petal, 22, 18, petal_point), .039)
    oval(bloom, petal, (0, 0, .015), (.15, .15, .23))
    return Vector(pos) + bloom.rotation_euler.to_matrix() @ Vector((0, 0, -.42*size))


def stem(parent, mat, end, radius, index):
    x, y, _ = end
    foot = Vector((.19*x, .34*y, -3.08 + .11*sin(index*5)))
    waist = Vector((.11*x, .19*y, -1.49))
    start = Vector((.32*x, .32*y, -.61))
    neck = end - Vector((.15*x, -.14, .56))
    cord("Stem", parent, mat, [foot] + [cubic(waist, start, neck, end, i/22)
                                      for i in range(23)], radius)


def leaf(parent, mat, tip, width, twist):
    x, y, z = tip
    start = Vector((.08*x, .06*y, -1.34))
    middle = Vector((.23*x, .20*y, -.38))
    curve = Vector((.59*x, .75*y-.09, z*.48))

    def shape(u, v):
        w = 2*u - 1
        center = cubic(start, middle, curve, Vector(tip), v)
        breadth = .035 + width * sin(pi*v)**.84
        a = radians(twist * (v-.29))
        cross = Vector((cos(a), sin(a), -.22*x))
        ridge = Vector((-sin(a), cos(a), 0)) * (.30*abs(w)**.88)
        point = center + (cross*w + ridge)*breadth
        # Gather the blades inside the conical wrap until they clear its lip.
        radius = sqrt(point.x**2 + (point.y/.77)**2)
        limit = .40 + .66*(point.z+1.52)
        if radius > limit:
            factor = 1 - min(1, max(0, (1.35-point.z)/.42)) * (1 - limit/radius)
            point.x *= factor
            point.y *= factor
        return point

    sheet(grid("Leaf", parent, mat, 12, 26, shape), .04)


def wrapping(base, p):
    pink = paint("Blush wrap", "ffb0c2", .48)
    peach = paint("Peach wrap", "ffdfd3", .48)
    rose = paint("Rose tissue", "f98eaa", .49)

    def folded(name, mat, heights, layer):
        def point(u, v):
            angle = heights[0][0] + u*(heights[-1][0]-heights[0][0])
            top = heights[-1][1]
            for (a, z0), (b, z1) in zip(heights, heights[1:]):
                if angle <= b:
                    top = z0 + (z1-z0)*(angle-a)/(b-a)
                    break
            t = radians(angle)
            z = -1.52 + (top+1.52)*v
            r = .46 + .675*(z+1.52) + layer + .03*v*sin(6*t) + .03*v**5
            return r*sin(t), -.77*r*cos(t), z

        sheet(grid(name, base, mat, 80, 15, point), .049)
        cord("Cream edging", base, p["ivory"], [point(i/120, 1) for i in range(121)], .039)

    folded("Tissue paper", rose,
           [(69, .42), (104, 1.63), (127, 1.86), (177, 1.25),
            (230, 1.92), (254, 1.64), (292, .55)], -.05)
    folded("Left fold", pink,
           [(-140, .9), (-87, 1.22), (-64, .70), (-25, .19), (0, -.23), (30, -1.43)], 0)
    folded("Right fold", peach,
           [(-30, -1.43), (0, -.33), (31, .16), (62, .66), (88, 1.09), (134, .77)], .118)

    def wrap_end(u, v):
        a = tau*u + .22*v
        r = .52 + .32*v + (.025 + .036*v)*sin(8*a)
        z = -1.51 - (1.14 + .15*sin(3*a+.8) + .08*cos(6*a))*v
        return r*sin(a), -.85*r*cos(a), z

    sheet(grid("Paper ends", base, pink, 88, 14, wrap_end, loop=True), .048)
    cord("Cream edging", base, p["ivory"], [wrap_end(i/144, 1) for i in range(144)],
         .032, closed=True)
    silk = paint("Scarlet silk", "e91334", .29, coat=.12, sheen=.13)
    band = lathe("Tied ribbon", base, silk,
                 [(.49, -1.72), (.64, -1.72), (.645, -1.66), (.62, -1.53),
                  (.69, -1.38), (.72, -1.30), (.65, -1.29)])
    band.scale.y = .84
    bow(base, silk, (0, -.77, -1.50), 1.36, (13, 6, 0), .36)


def bouquet(p):
    base = frame("Spring post", angles=(-4, -13, 6))
    petals = [
        gradient("Poppy", "c20c2c", "ff434d"),
        gradient("Ballet", "ef4b79", "ffcada"),
        gradient("Peach blossom", "e12746", "ff8c76"),
        gradient("Peony", "e62665", "ff8dab"),
    ]
    green = gradient("Apple green", "156243", "9dd856")
    jade = gradient("Jade", "0b553f", "49b877")
    stems = paint("Tulip green", "459653", .42)
    for i, (color, pos, size, angles) in enumerate([
        (0, (0, .50, 2.55), 1.26, (9, 3, -17)),
        (1, (-1.10, .29, 2.20), 1.21, (12, -22, 18)),
        (2, (1.12, .29, 2.23), 1.19, (13, 20, -24)),
        (0, (-1.72, .04, 1.52), 1.14, (12, -35, -19)),
        (3, (1.78, -.12, 1.39), 1.18, (13, 35, 25)),
        (3, (-.63, -.73, 1.52), 1.25, (19, -13, 13)),
        (1, (.62, -.73, 1.49), 1.31, (17, 15, -11)),
        (0, (.025, -1.04, .61), 1.01, (19, -8, 19)),
    ]):
        end = tulip(base, petals[color], pos, size, angles)
        stem(base, stems, end, .092, i)

    for i, (tip, width, twist) in enumerate([
        ((-2.57, .61, 2.24), .54, 34), ((2.63, .50, 2.13), .56, -29),
        ((-1.87, .80, 2.92), .48, -32), ((1.74, .67, 2.95), .44, 69),
        ((-.66, .93, 3.2), .42, 39), ((.81, .94, 3.12), .44, -26),
        ((-2.16, .16, 1.16), .46, -49), ((2.3, -.17, 1.28), .54, 25),
        ((-1.36, -.64, 1.49), .51, -31), ((1.45, -.60, 1.51), .48, 29),
        ((-.76, -1.05, .94), .42, 23), ((.94, -1.02, .84), .49, -28),
        ((-.32, -.12, 2.29), .41, 8), ((.20, .04, 2.17), .50, -14),
    ]):
        leaf(base, (jade if i % 3 else green), tip, width, twist)

    for i, (pos, r) in enumerate([
        ((-1.34, -.92, 1.94), .21), ((1.43, -.96, 1.91), .185),
        ((-.91, -1.25, .85), .206), ((1.00, -1.25, .81), .215),
        ((.73, -1.29, .53), .133),
    ]):
        sprig = frame("Forget-me-not", base, pos, (-10, 53*i, 8))
        for k in range(5):
            a = k*tau/5
            oval(sprig, p["ivory"], (.63*r*sin(a), 0, .63*r*cos(a)),
                 (.376*r, .26*r, .535*r), (0, k*72, 0))
        oval(sprig, p["gold"], (0, -.17*r, 0), .36*r)
        cord("Sprig", base, stems, [(0, 0, -1.4), (.4*pos[0], -.5, -.39), pos], .036)
    wrapping(base, p)
    dust(p, [(-2.61, -.53, .31, -7), (2.55, 3.06, .26, 11), (2.61, -.96, .20, 7)],
         [(-2.35, -.98, .072), (2.77, 2.56, .08)])


def studio(size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 3
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = .022
    scene.cycles.adaptive_min_samples = min(8, samples)
    scene.cycles.use_denoising = True
    scene.cycles.denoising_use_gpu = False
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.cycles.transparent_max_bounces = 12
    scene.cycles.min_transparent_bounces = 8
    scene.cycles.sample_clamp_indirect = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.quality = 96
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    scene.view_settings.exposure = -.45
    scene.world = bpy.data.worlds.new("Open sky")
    bg = scene.world.node_tree.nodes["Background"].inputs
    bg["Color"].default_value = linear("d3e6ff")
    bg["Strength"].default_value = .60

    def light(name, pos, power, size, color):
        data = bpy.data.lights.new(name, "AREA")
        data.energy, data.size = power, size
        data.color = linear(color)[:3]
        data.shape = "DISK"
        obj = place(bpy.data.objects.new(name, data), None, pos, (0, 0, 0))
        obj.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()

    light("Daylight", (-4.5, -5.5, 7.2), 1075, 4.5, "fff0da")
    light("Sky fill", (4, -4, 2.4), 310, 5, "dbeaff")
    light("Sunlit rim", (3, 2, 5), 1120, 3, "fff0dc")
    light("Warm bounce", (-2, -2, -5), 165, 4, "ffc6ad")
    return scene


def compose(scene, pitch, fill=.91):
    angle = radians(pitch)
    up = Vector((0, sin(angle), cos(angle)))
    eye = Vector((0, -cos(angle), sin(angle)))
    bpy.context.view_layer.update()
    xmin, xmax, ymin, ymax = 1e3, -1e3, 1e3, -1e3
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        transform = obj.matrix_world
        for v in obj.data.vertices:
            pos = transform @ v.co
            x, y = pos.x, pos.dot(up)
            xmin, xmax, ymin, ymax = min(x, xmin), max(x, xmax), min(y, ymin), max(y, ymax)
    center = Vector(((xmin+xmax)/2, 0, 0)) + up * ((ymin+ymax)/2)
    data = bpy.data.cameras.new("Portrait")
    data.type = "ORTHO"
    data.ortho_scale = max(xmax-xmin, ymax-ymin) / fill
    scene.camera = place(bpy.data.objects.new("Camera", data), None,
                         center + eye*20, (90-pitch, 0, 0))


def main():
    designs = {"letter": (letter, 8), "jar": (jar, 11), "bouquet": (bouquet, 10)}
    args = argparse.ArgumentParser()
    args.add_argument("names", nargs="*")
    args.add_argument("--size", type=int, default=1056)
    args.add_argument("--samples", type=int, default=36)
    opt = args.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    OUTPUT.mkdir(exist_ok=True)
    for name in opt.names or designs:
        build, pitch = designs[name]
        scene = studio(opt.size, opt.samples)
        build(palette())
        compose(scene, pitch)
        scene.render.filepath = str(OUTPUT / f"{name}.webp")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
