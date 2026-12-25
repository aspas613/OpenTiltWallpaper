"""A small procedural test scene. All cameras see the same balloon mesh."""
import json
import cv2
import numpy as np
from PIL import Image


def sky():
    y, x = np.mgrid[0:1448, 0:1086]
    rng = np.random.default_rng(81)
    stops = [[15, 20, 62], [77, 68, 141], [230, 133, 147], [255, 198, 137]]
    rgb = np.stack([np.interp(y, [0, 450, 865, 1160], ch)
                    for ch in zip(*stops)], axis=-1)
    r = np.hypot(x-725, y-365)
    rgb += np.exp(-r[:, :, None]/140)*[91, 46, 20]
    rgb = np.clip(rgb, 0, 255).astype('uint8')
    for u, v in rng.integers([0, 0], [1086, 790], (470, 2)):
        cv2.circle(rgb, (int(u), int(v)), 1+(u % 9 == 0).item(), (255, 219, 188), -1, cv2.LINE_AA)
    cv2.circle(rgb, (725, 365), 87, (255, 234, 193), -1, cv2.LINE_AA)
    for i, color in enumerate([(165, 97, 140), (105, 70, 123), (54, 48, 92), (24, 28, 61)]):
        u = np.arange(1086)
        v = 943+112*i+63*np.sin(u/142+i*4)+np.interp(u, u[::47], rng.normal(0, 24, len(u[::47])))
        pts = np.vstack([np.c_[u, v], [1086, 1448], [0, 1448]])
        cv2.fillPoly(rgb, [pts.astype('int32')], color, cv2.LINE_AA)
    return Image.fromarray(rgb)


def balloon(x, y):
    # Orthographic camera looking at a surface of revolution. Front is +z.
    yaw, pitch = .22*x, .145*y
    a, b, c, d = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    rotation = np.array([[a, 0, b], [b*d, c, -a*d], [-b*c, d, a*c]])
    canvas = np.zeros((2508, 1254, 4), 'uint8')
    profiles = [(0, -357), (118, -332), (208, -253), (249, -142),
                (244, -54), (213, 44), (137, 182), (75, 261), (60, 291)]
    def ring(radius, height):
        angle = np.arange(20)*np.pi/10
        return np.c_[radius*np.sin(angle), np.full(20, height), radius*np.cos(angle)] @ rotation.T
    rings = np.array([ring(*p) for p in profiles])
    def screen(p):
        return p[..., :2]+[314, 552]
    def poly(p, color):
        cv2.fillConvexPoly(canvas, np.rint(2*screen(p)).astype('int32'), (*color, 255), cv2.LINE_AA)
    basket = np.array([[-52, 413, 0], [52, 413, 0], [43, 482, 0], [-43, 482, 0]]) @ rotation.T
    for side in [-1, 1]:
        for z in [-25, 25]:
            start, end = screen(np.array([[side*53, 278, z], [side*40, 425, z]]) @ rotation.T)
            cv2.line(canvas, tuple((2*start).astype(int)), tuple((2*end).astype(int)),
                     (61, 37, 57, 255), 8, cv2.LINE_AA)
    poly(basket, (83, 43, 56))
    poly(np.array([[-55, 407, 0], [55, 407, 0], [55, 430, 0], [-55, 430, 0]]) @ rotation.T,
         (249, 159, 81))
    colors = [(255, 192, 77), (232, 66, 62), (255, 236, 173), (23, 167, 164)]
    faces = []
    for j, (top, bottom) in enumerate(zip(rings, rings[1:])):
        for i in range(20):
            k = (i+1) % 20
            p = np.array([top[i], top[k], bottom[k], bottom[i]])
            n = np.cross(p[1]-p[0], p[3]-p[0]) if j else np.cross(p[2]-p[0], p[3]-p[0])
            n /= np.linalg.norm(n)
            if n[2] <= 0:
                continue
            light = .75+.32*np.dot(n, [.67, -.5, .55])
            base = colors[i % 4] if j not in (0, 7) else (92, 43, 65)
            faces.append((p[:, 2].mean(), p, np.clip(np.array(base)*light, 0, 255).astype(int).tolist()))
    for _, p, color in sorted(faces, key=lambda f: f[0]):
        poly(p, color)
    landmarks = np.vstack([rings[0, 0], rings[1:, [16, 18, 0, 2, 4]].reshape(-1, 3), basket])
    return Image.fromarray(canvas).resize((627, 1254), Image.Resampling.LANCZOS), screen(landmarks).round(2).tolist()


def generate(folder, cameras):
    folder.mkdir(parents=True, exist_ok=True)
    sky().save(folder/'background.png')
    points = {}
    for name, (x, y) in cameras.items():
        image, points[name] = balloon(x, y)
        image.save(folder/(name+'.png'))
    (folder/'points.json').write_text(json.dumps(points, indent=2))
