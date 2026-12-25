"""Compile RGBA views and matching landmarks into the Android GPU layout."""
import os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image, ImageOps
from scipy.interpolate import RBFInterpolator, PchipInterpolator
from scipy.ndimage import distance_transform_edt

ROOT = Path(__file__).resolve().parent
W, H = 627, 1254
YAW = [-1, -.48, 0, .38, .65, 1]
CAMERAS = {f'h{i}': (x, 0) for i, x in enumerate(YAW)}
CAMERAS.update({f'{tag}{i}': (i-1, y) for tag, y in [('down', -1), ('up', 1)] for i in range(3)})
PAIRS = dict(pair=('h1', 'h3'), mid=('h2', 'h4'), wide=('h0', 'h5'),
             pitch=('down1', 'up1'), high=('down0', 'down2'), low=('up0', 'up2'))


def points_from(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict) or set(data) != set(CAMERAS):
        raise ValueError('points.json needs exactly these keys: '+', '.join(CAMERAS))
    points = np.array([data[name] for name in CAMERAS], dtype=float)
    if points.ndim != 3 or points.shape[2] != 2 or not 4 <= points.shape[1] <= 512:
        raise ValueError('Use 4 to 512 corresponding [x,y] landmarks per view')
    if not np.isfinite(points).all() or (points < 0).any() or (points >= [W, H]).any():
        raise ValueError('Non-finite or out-of-frame landmark')
    for name, p in zip(CAMERAS, points):
        if len(np.unique(p, axis=0)) != len(p) or np.linalg.matrix_rank(p-p.mean(0)) < 2:
            raise ValueError(f'{name}: remove duplicate or collinear points')
    return points


def warp(target, sources, width):
    # All offsets use original drawing pixels. Weak border pins limit extrapolation.
    pins = np.array([(x, y) for x in (-32, W+32) for y in range(-32, H+64, 165)])
    control = np.vstack([target, pins])
    values = np.hstack([s-target for s in sources])
    values = np.pad(values, ((0, len(pins)), (0, 0)))
    smoothing = np.r_[np.full(len(target), 18.), np.full(len(pins), 1800.)]
    rbf = RBFInterpolator(control, values, smoothing=smoothing)
    grid = (np.indices((2*width, width))[::-1].reshape(2, -1).T+.5)*W/width
    result = rbf(grid).reshape(2*width, width, -1)
    if not np.isfinite(result).all() or np.abs(result).max() > H:
        raise ValueError('Unstable projection. Check point order and spacing.')
    return result


def fields(folder, points):
    horizontal = np.zeros((5, 6, 288, 144, 4), '<f2')
    pitch = np.zeros((2, 8, 2, 5, 192, 96, 4), '<f2')
    if points is not None:
        path = PchipInterpolator(YAW, points[:6], axis=0)
        for i in range(5):
            for k, x in enumerate(np.linspace(YAW[i], YAW[i+1], 6)):
                horizontal[i, k] = warp(path(x), points[i:i+2], 144)
        poles = points[6:].reshape(2, 3, -1, 2)
        edges = PchipInterpolator([-1, 0, 1], poles, axis=1)
        for half in range(2):
            for i, x in enumerate(np.linspace(half-1, half, 8)):
                base = path(x)
                down, up = edges(x)
                arc = PchipInterpolator([-1, 0, 1], [down, base, up], axis=0)
                for sign in range(2):
                    row = pitch[half, i, sign]
                    for j in range(1, 5):
                        target = arc((2*sign-1)*j/4)
                        offsets = warp(target, [base, *poles[sign, half:half+2]], 96)
                        row[j] = offsets[..., 2:]
                        if j in (2, 4):
                            row[0, ..., j-2:j] = offsets[..., :2]
    horizontal.tofile(folder/'match.bin')
    pitch.tofile(folder/'elev.bin')


def tile(path):
    with Image.open(path) as im:
        if im.size != (W, H) or 'A' not in im.getbands():
            raise ValueError(f'{path}: expected a {W}x{H} RGBA image')
        return im.convert('RGBA')


def unpack(image):
    data = np.asarray(image)
    mask = data[..., 3] >= 128
    if mask.all() or not mask.any():
        raise ValueError('Foreground needs both transparent and opaque regions')
    outside, indices = distance_transform_edt(~mask, return_indices=True)
    inside = distance_transform_edt(mask)
    distance = np.where(mask, inside-.5, .5-outside)
    alpha = data[..., 3]/255.
    distance = np.where((alpha > 0) & (alpha < 1), alpha-.5, distance)
    edge = np.clip(np.rint(128+3*distance), 0, 255).astype('uint8')
    return data[tuple(indices)][..., :3], edge


def compile_scene(args, out):
    if args.mode == 'demo':
        from demo import generate
        args.folder = ROOT/'build/demo'
        generate(args.folder, CAMERAS)
    multi = args.mode in ('multi', 'demo')
    points = points_from(args.folder/'points.json') if multi else None
    bg = args.folder/'background.png' if multi else args.background
    with Image.open(bg) as image:
        sky = ImageOps.fit(ImageOps.exif_transpose(image).convert('RGB'), (1086, 1448))
    sky.info.clear()
    sky.save(out/'avenue.png')
    if multi:
        views = {n: tile(args.folder/(n+'.png')) for n in CAMERAS}
    else:
        front = tile(args.foreground) if args.mode == 'layers' else Image.new('RGBA', (W, H))
        views = dict.fromkeys(CAMERAS, front)
        single = unpack(front) if args.mode == 'layers' else (np.zeros((H,W,3),'uint8'), np.zeros((H,W),'uint8'))
    with (out/'edge.bin').open('wb') as f:
        for page, names in PAIRS.items():
            parts = [unpack(views[name]) for name in names] if multi else [single, single]
            rgb, edges = zip(*parts)
            Image.fromarray(np.hstack(rgb)).save(out/(page+'.png'))
            np.hstack(edges).tofile(f)
    fields(out, points)
    thumb = ImageOps.fit(sky, (360, 800))
    front = views['h2'].resize((324, 648), Image.Resampling.LANCZOS)
    thumb.paste(front, (15, 152), front)
    thumb.save(out/'thumbnail.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='mode', required=True)
    sub.add_parser('demo', help='generate a reproducible example')
    sub.add_parser('photo', help='one flat image').add_argument('background', type=Path)
    layers = sub.add_parser('layers', help='background and transparent subject')
    layers.add_argument('background', type=Path)
    layers.add_argument('foreground', type=Path)
    sub.add_parser('multi', help='twelve RGBA views and points.json').add_argument('folder', type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(dir=ROOT) as temp:
        out = Path(temp)
        compile_scene(args, out)
        thumb = ROOT/'app/res/drawable-nodpi'
        thumb.mkdir(exist_ok=True)
        (out/'thumbnail.png').replace(thumb/'thumbnail.png')
        for file in out.iterdir():
            file.replace(ROOT/'app/assets'/file.name)
    print('Scene ready. Run bash build.sh')


if __name__ == '__main__':
    main()
