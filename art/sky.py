"""Paint the sky plate. Run with Python, NumPy, OpenCV and Pillow."""

from pathlib import Path

import cv2
import numpy as np
from PIL import Image


W, H = 2400, 1500
DEST = Path(__file__).resolve().parents[1] / "assets" / "sky.webp"
cv2.setNumThreads(2)


def colors(v, stops, ramp):
    return np.stack([np.interp(v, stops, channel).astype("f")
                     for channel in zip(*ramp)], axis=-1)


def noise(rng, shape, pitch, stretch=1):
    h, w = shape
    coarse = rng.standard_normal((round(h / pitch) + 2,
                                  round(w / (pitch * stretch)) + 2), "f")
    return cv2.resize(coarse, (w, h), interpolation=cv2.INTER_CUBIC)


def blur(field, radius):
    if radius <= 6:
        return cv2.GaussianBlur(field, (0, 0), radius)
    h, w = field.shape[:2]
    scale = 4 / radius
    small = cv2.resize(field, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return cv2.resize(blur(small, 4), (w, h), interpolation=cv2.INTER_CUBIC)


def atmosphere():
    y = np.arange(H, dtype="f")[:, None] / H
    x = np.arange(W, dtype="f")[None, :] / W
    vertical = colors(
        y, [0, .18, .34, .47, .55, .61, .66, .715, .80, 1],
        [(75, 162, 231), (96, 179, 238), (120, 196, 245),
         (149, 212, 249), (177, 225, 249), (214, 231, 245),
         (246, 221, 225), (255, 199, 179), (255, 190, 171), (214, 168, 204)])
    sky = np.broadcast_to(vertical, (H, W, 3)).copy()
    glare = .42 * np.exp(-((x + .08) / .48) ** 2 - ((y + .04) / .68) ** 2)
    glare += .46 * np.exp(-((x + .036) / .21) ** 2 - ((y + .06) / .31) ** 2)
    glare += .24 * np.exp(-((x - .12) / .44) ** 2 - ((y - .65) / .21) ** 2)
    for i, c in enumerate((255, 251, 237)):
        sky[:, :, i] += (c - sky[:, :, i]) * glare

    rng = np.random.default_rng(171)
    for cx, cy, rx, ry, slope in [
        (20, 440, 385, 33, .23), (2280, 295, 375, 42, -.26),
        (472, 876, 260, 17, .07), (1825, 822, 240, 16, -.09),
    ]:
        l, r = max(0, cx - 2 * rx), min(W, cx + 2 * rx)
        t, b = cy - 6 * ry, cy + 6 * ry
        section = sky[t:b, l:r]
        shape = section.shape[:2]
        u = (np.arange(l, r, dtype="f")[None, :] - cx) / rx
        v = (np.arange(t, b, dtype="f")[:, None] - cy - u * slope * rx) / ry
        v += .46 * noise(rng, shape, 2 * ry, 3) + .13 * noise(rng, shape, .6 * ry, 4)
        v += .74 * u * u
        brush = .7 * noise(rng, shape, ry, 4) + .35 * noise(rng, shape, ry * .3, 6)
        brush += .16 * noise(rng, shape, ry * .12, 3)
        veil = np.exp(-u * u * 1.6 - v * v) * np.clip(.9 + brush, 0, 2)
        veil += .41 * np.exp(-u * u * 1.2 - (v * 3.5 + 2.4) ** 2)
        veil += .29 * np.exp(-u * u * 1.8 - (v * 6 + 7.4) ** 2)
        section += (np.array((255, 250, 240), "f") - section) * (.28 * veil[:, :, None])
    return sky


def billows(rng, crowns, size):
    spheres = []
    for x, top, rx, ry in crowns:
        z = rng.uniform(-.36, .36) * size
        rz = rng.uniform(.72, .98) * (.28 * rx + .72 * ry)
        root = (x, top + ry, z, rx, ry, rz)
        spheres.append(root)
        spheres.append((x, top + 1.88 * ry, z + .6 * rz, 1.58 * rx, 1.14 * ry, rz))
        for i in range(11):
            a = (i + rng.uniform(-.34, .34)) * np.pi / 3.5
            edge = i < 7
            d = rng.uniform(.70, .93) if edge else rng.uniform(.18, .72)
            k = rng.uniform(.22, .54) if edge else rng.uniform(.30, .58)
            px = x + d * rx * np.cos(a)
            py = top + ry + d * ry * np.sin(a)
            pz = z - rz * rng.uniform(.1, .5) if edge else z - rz * rng.uniform(.60, .92)
            sx = k * rx
            sy = k * ry * rng.uniform(.75, 1.2)
            sz = k * rz
            spheres.append((px, py, pz, sx, sy, sz))
            for _ in range(rng.integers(2, 5)):
                a2 = a + rng.uniform(-1.6, 1.6)
                k2 = rng.uniform(.23, .50)
                spheres.append((px + .84 * sx * np.cos(a2), py + .84 * sy * np.sin(a2),
                                pz - sz * rng.uniform(.2, .76), sx * k2, sy * k2, sz * k2))
    return spheres


def stamps(spheres, size, step, bounds):
    """Cache the separable distance terms for each ellipsoid's footprint."""
    t, h, w = bounds
    for sphere in spheres:
        x, y, z, rx, ry, rz = map(float, sphere)
        k = .5 * min(1., max(.28, min(rx, ry, rz) / size))
        margin = np.sqrt(1 + .16 / k)
        y -= t
        l, r = max(0, int((x - rx * margin) / step)), min(w, int((x + rx * margin) / step) + 1)
        a, b = max(0, int((y - ry * margin) / step)), min(h, int((y + ry * margin) / step) + 1)
        if l < r and a < b:
            dx = ((np.arange(l, r, dtype="f") * step - x) / rx) ** 2
            dy = ((np.arange(a, b, dtype="f") * step - y) / ry) ** 2
            yield np.s_[a:b, l:r], k * (1 - dx - dy[:, None]), k / rz**2, z, rz * margin


def volume_noise(rng, shape, scale, dz):
    bands = []
    for p, power in ((.34, .031), (.155, .014), (.068, .005)):
        pitch = scale * p
        bands.append([pitch, power, dz / p, 0, noise(rng, shape, pitch), noise(rng, shape, pitch)])
    while True:
        result = np.zeros(shape, "f")
        for band in bands:
            pitch, power, stride, phase, front, back = band
            if phase >= 1:
                phase -= 1
                front, back = back, noise(rng, shape, pitch)
            phase_mix = phase * phase * (3 - 2 * phase)
            result += cv2.addWeighted(front, power * (1 - phase_mix), back, power * phase_mix, 0)
            band[3:] = phase + stride, front, back
        yield result


def light_volume(rng, spheres, size, step, bounds):
    """March front to back, carrying sunlight from the previous slice."""
    _, h, w = bounds
    shape = (h, w)
    footprints = list(stamps(spheres, size, step, bounds))
    field = np.empty(shape, "f")
    sunlight = np.ones(shape, "f")
    opacity, light, depth = [np.zeros(shape, "f") for _ in range(3)]
    dz = .028 * size
    warp = np.array([[1, 0, dz * 1.58 / step], [0, 1, dz * 2.3 / step]], "f")
    turbulence = volume_noise(rng, shape, size / step, dz / size)
    near = min(z - half for _, _, _, z, half in footprints)
    far = max(z + half for _, _, _, z, half in footprints)
    for z in np.arange(near, far, dz).tolist():
        field.fill(-.16)
        for loc, cap, k, center, half in footprints:
            if abs(z - center) < half:
                np.maximum(field[loc], cap - k * (z - center) ** 2, out=field[loc])
        field += next(turbulence)
        field += .01
        field *= 14
        np.clip(field, 0, 1, out=field)
        field *= field
        field *= .35

        visible = (1 - opacity) * field
        opacity += visible
        light += visible * sunlight * (1 - 1.36 * field)
        depth += visible * np.float32(z / size)
        transmittance = 1 - field
        sunlight *= transmittance * transmittance * transmittance
        # The leftmost billow continues outside the frame and still casts shade.
        sunlight = cv2.warpAffine(cv2.blur(sunlight, (5, 5)), warp, (w, h),
                                  borderMode=cv2.BORDER_REPLICATE)
    return opacity, light, depth


STOPS = [-.16, 0, .10, .20, .30, .40, .50, .60, .70, .85, 1]
NEAR = np.array([(119, 149, 207), (139, 164, 217), (156, 176, 229), (185, 190, 232),
                 (213, 197, 226), (241, 204, 213), (255, 217, 200),
                 (255, 232, 207), (255, 247, 226), (255, 254, 244), (255, 255, 251)])
FAR = np.array([(196, 167, 211), (204, 171, 208), (227, 188, 213), (245, 201, 207),
                (255, 212, 199), (255, 219, 195), (255, 228, 200),
                (255, 237, 212), (255, 242, 221), (255, 249, 233), (255, 254, 244)])


def paint(sky, crowns, size, distance, seed):
    rng = np.random.default_rng(seed)
    spheres = billows(rng, crowns, size)
    top = max(0, int(min(y - 1.35 * ry for x, y, z, rx, ry, rz in spheres)))
    bottom = min(H, int(max(y + 1.3 * ry for x, y, z, rx, ry, rz in spheres)))
    step = max(1.25, size / 90)
    scale = size / step
    bounds = top, int((bottom - top) / step) + 1, int(W / step) + 1
    alpha, light, depth = light_volume(rng, spheres, size, step, bounds)

    depth = blur(depth, scale * .028) / (blur(alpha, scale * .028) + .001)
    dx = cv2.Sobel(depth, cv2.CV_32F, 1, 0, scale=scale / 8)
    dy = cv2.Sobel(depth, cv2.CV_32F, 0, 1, scale=scale / 8)
    fill = (.4 - .49 * dx - .82 * dy) / np.sqrt(1 + dx**2 + dy**2)
    soft = blur(light, .21 * scale) / (blur(alpha, .21 * scale) + .001)
    cover = blur(alpha, .26 * scale)
    relief = blur(depth * alpha, .26 * scale) / (cover + .001) - depth
    relief = np.clip(relief * 4, -1, 1)
    height = (top + step * np.arange(bounds[1], dtype="f")[:, None]) / H
    value = .64 * light / (alpha + .001) + .13 * soft + .18 * fill + .096
    value += .055 * relief + .11 * (1 - cover)
    value -= .095 * (1 - distance) * np.clip((height - .79) / .21, 0, 1)
    value = blur(value, .8)
    value += .29 * (value - blur(value, .047 * scale))

    shape = (bottom - top, W)
    x = np.broadcast_to(np.arange(W, dtype="f"), shape).copy()
    y = np.broadcast_to(np.arange(shape[0], dtype="f")[:, None], shape).copy()
    for grid in [x, y]:
        for pitch, strength in [(.26, .026), (.108, .012), (.038, .005), (.015, .002)]:
            grid += noise(rng, shape, max(size * pitch, 2)) * (size * strength)
        grid /= step
    alpha = cv2.remap(alpha, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    value = cv2.remap(value, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    value += .011 * noise(rng, shape, max(3, size * .037), 1.4)
    value += .005 * noise(rng, shape, max(2, size * .013))
    cloud = colors(value, STOPS, NEAR * (1 - distance) + FAR * distance)
    part = sky[top:bottom]
    glow = blur(alpha * np.maximum(value - .35, 0), size * .18)
    part += (np.array((255, 244, 218), "f") - part) * (.28 * glow[:, :, None])
    part += (cloud - part) * ((1 - .32 * distance) * alpha[:, :, None])


def render():
    sky = atmosphere()
    rng = np.random.default_rng(504)
    horizon = [(x, 1095 + 21 * np.sin(x / 147) - 120 * (x / 1200 - 1)**2,
                rng.uniform(65, 123), rng.uniform(20, 56)) for x in range(0, 2490, 78)]
    paint(sky, horizon, 53, 1, 31)
    paint(sky, [
        (-50, 820, 265, 155), (252, 935, 174, 115), (422, 920, 120, 110),
        (632, 1015, 180, 84), (805, 1065, 95, 60), (980, 1090, 130, 50),
        (1230, 1140, 195, 82), (1540, 1040, 144, 88), (1700, 980, 126, 130),
        (1860, 960, 146, 120), (2110, 870, 220, 175), (2350, 734, 180, 145)
    ], 115, .68, 273)
    paint(sky, [
        (-80, 825, 250, 225), (140, 935, 220, 177), (325, 1018, 154, 92),
        (456, 1040, 133, 130), (650, 1105, 206, 154), (830, 1130, 176, 128),
        (1060, 1165, 204, 121), (1290, 1145, 187, 110), (1450, 1115, 185, 135),
        (1620, 1154, 205, 153), (1870, 1065, 210, 188), (2040, 985, 200, 195),
        (2220, 890, 217, 153), (2440, 774, 243, 217)
    ], 170, .36, 937)
    paint(sky, [
        (-80, 990, 330, 340), (180, 1090, 220, 200), (415, 1070, 260, 265),
        (650, 1235, 215, 175), (920, 1300, 215, 195), (1150, 1360, 250, 164),
        (1325, 1325, 225, 177), (1510, 1285, 200, 210), (1740, 1175, 310, 225),
        (2020, 1280, 264, 177), (2250, 1080, 260, 220), (2460, 1020, 310, 310)
    ], 235, 0, 152)
    sky += .64 * noise(rng, (H, W), 31, 3)[:, :, None]
    sky += .74 * rng.standard_normal((H, W, 1), "f")
    image = Image.fromarray(np.clip(sky + .5, 0, 255).astype("uint8"))
    DEST.parent.mkdir(exist_ok=True)
    image.save(DEST, quality=93, method=6)


if __name__ == "__main__":
    render()
