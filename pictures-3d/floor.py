"""The contract as a floor with trapdoors: python floor.py <folder with page.png, page.json, young.ttf> <out.png> <w> <h> <samples> [wide|tall|end|shut]"""
import sys, json, os; from studio import *
R, OUT, W, H, N = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); MODE = sys.argv[6] if len(sys.argv) > 6 else 'wide'
ICE, HOT, INK = '#cfe0f2', '#f02808', '#1a0f18'; U = 100.; PW, PH = 20., 30.     # 100 page pixels to a unit
P = json.load(open(f'{R}/page.json')); SAY = {33: 'One month', 13: '180 days', 26: 'All theirs', 21: '75%', 23: 'Only them', 12: '2 more years'}
reset(); ambient('#dcE9f8', .72 if MODE != 'end' else .85)
X = lambda px: px / U - PW / 2; Y = lambda py: PH - py / U      # page bottom at y=0, nearest the camera
def hole(i): r = P[i]; g = 9; return X(r['x'] - g), X(r['x'] + r['w'] + g), Y(r['y'] + r['h'] + g), Y(r['y'] - g)
def paper(name, back=None):   # printed paper that fades into the haze with distance
    m = mat(name, '#ffffff', .75); nt = m.node_tree; b = nt.nodes['Principled BSDF']; im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.abspath(f'{R}/page.png')); im.interpolation = 'Cubic'; nt.links.new(im.outputs[0], b.inputs['Base Color']); out = nt.nodes['Material Output']
    cam = nt.nodes.new('ShaderNodeCameraData'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 17; mr.inputs[2].default_value = 40; mr.inputs[4].default_value = .93; mr.interpolation_type = 'SMOOTHSTEP'; em = nt.nodes.new('ShaderNodeEmission'); em.inputs[0].default_value = rgb(ICE); em.inputs[1].default_value = 1.0; mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(cam.outputs['View Distance'], mr.inputs[0]); nt.links.new(mr.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); return m
page = paper('page'); edge = mat('edge', '#f3f7fc', .7); hot = mat('hot', HOT, .55); glow = mat('glow', '#ff4a1c', .5, emit=1.5); ink = mat('ink', INK, .5)
def sheet(xs, ys, skip, z=0., t=.16):
    v, f, uv = [], [], []
    for a, b in zip(xs, xs[1:]):
        for c, d in zip(ys, ys[1:]):
            mx, my = (a + b) / 2, (c + d) / 2
            if any(h[0] < mx < h[1] and h[2] < my < h[3] for h in skip): continue
            k = len(v); v += [(a, c, z), (b, c, z), (b, d, z), (a, d, z)]; f.append((k, k + 1, k + 2, k + 3)); uv += [((x + PW / 2) / PW, y / PH) for x, y in ((a, c), (b, c), (b, d), (a, d))]
    d = bpy.data.meshes.new('s'); d.from_pydata(v, [], f); l = d.uv_layers.new(); [setattr(l.data[i], 'uv', u) for i, u in enumerate(uv)]; o = bpy.data.objects.new('s', d); bpy.context.collection.objects.link(o); d.materials.append(page); return o
OPEN = {'wide': [33, 13, 26, 21, 12], 'tall': [33, 26, 21], 'end': [], 'shut': []}[MODE]; HO = [hole(i) for i in OPEN]
xs = sorted({-PW / 2, PW / 2, *[h[0] for h in HO], *[h[1] for h in HO]}); ys = sorted({0., PH, *[h[2] for h in HO], *[h[3] for h in HO]}); sheet(xs, ys, HO)
for x0, x1, y0, y1 in ((-10, 10, -.02, 0), (-10.02, -10, 0, 30), (10, 10.02, 0, 30)): box(((x0 + x1) / 2, (y0 + y1) / 2, -.45), (x1 - x0, y1 - y0, .9), edge, 0)
font = bpy.data.fonts.load(os.path.abspath(f'{R}/young.ttf')); ANG = {33: 74, 13: 82, 26: 70, 21: 78, 12: 66}
for i, (x0, x1, y0, y1) in zip(OPEN, HO):
    w, d = x1 - x0, y1 - y0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; dep = 4.2
    for loc, size in (((x0 - .05, cy, -dep / 2 - .02), (.1, d, dep)), ((x1 + .05, cy, -dep / 2 - .02), (.1, d, dep)), ((cx, y1 + .05, -dep / 2 - .02), (w, .1, dep)), ((cx, y0 - .05, -dep / 2 - .02), (w, .1, dep))): box(loc, size, hot, 0)
    box((cx, cy, -dep), (w, d, .1), glow, 0); area((cx, cy, -1.2), (cx, cy + .3, 5), w * .8, 95 * w * d / 16, '#ff5a20', sy=d * .8, spread=150)
    for k in range(5): box((cx - w * .30, y1 - .12, -.5 - k * .55), (1.1, .12, .1), ink, .02)
    for s in (-.55, .55): box((cx - w * .30 + s, y1 - .12, -1.7), (.1, .12, 3.2), ink, .02)
    piv = bpy.data.objects.new('piv', None); bpy.context.collection.objects.link(piv); piv.location = (cx, y1, .02)
    top = sheet([x0 + .05, x1 - .05], [y0 + .05, y1 - .05], []); top.parent = piv; top.location = (-cx, -y1, .02); slab = box((0, 0, 0), (w - .1, d - .1, .13), hot, .02); slab.parent = piv; slab.location = (0, -d / 2, -.055)
    c = bpy.data.curves.new('say', 'FONT'); c.body = SAY[i]; c.font = font; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.size = min(d * .86, w / len(SAY[i]) * 1.72); c.extrude = .012; c.space_character = .96; o = bpy.data.objects.new('say', c); bpy.context.collection.objects.link(o); c.materials.append(mat('say', '#ffffff', .5, emit=.9)); o.parent = piv; o.location = (0, -d / 2 + .02, -.135); o.rotation_euler = (math.radians(180), 0, 0); piv.rotation_euler[0] = -math.radians(ANG[i])
def pawn(loc, k, m): return [lathe([(0, 0), (.52, 0), (.56, .05), (.55, .16), (.46, .22), (.47, .3), (.36, .4), (.24, .62), (.18, .92), (.17, 1.12), (.31, 1.18), (.32, 1.25), (.17, 1.31), (.15, 1.36)], m, loc), ball((loc[0], loc[1], loc[2] + 1.62 * 1), .32, m)]
def big(loc, k, m):
    for o in pawn((0, 0, 0), 1, m): o.scale = [a * k for a in o.scale]; o.location = (loc[0] + o.location.x * k, loc[1] + o.location.y * k, loc[2] + o.location.z * k)
gloss = mat('gloss', '#150b14', .12, coat=1.)
if MODE == 'wide': big((-1.0, 5.55, .02), 1.5, gloss); camera((1.2, -7.4, 5.9), (.9, 9.2, .2), 29, shift=(0, .085))
if MODE == 'tall': big((-1.35, 8.0, .02), 1.75, gloss); camera((3.1, -6.6, 9.6), (3.1, 9.6, -.4), 33, shift=(0, .09))
if MODE == 'end': big((0, 9.2, .02), 1.7, gloss); big((2.6, 10.6, .02), 1.7, mat('white', '#f7f3f2', .16, coat=1.)); camera((-3.6, -4.2, 4.4), (.9, 10.6, 1.0), 34, shift=(0, .05))
sun((56, 0, -48), 2.5, '#fff6ee', 1.2); area((-9, -6, 10), (0, 9, 0), 8, 350, '#e9f2ff')
render(os.path.abspath(OUT), W, H, N, bounces=8, transparent=True)
import subprocess; subprocess.run([os.environ.get('PY', 'python3'), '-c', '''
import sys; from PIL import Image; import numpy as np
im = Image.open(sys.argv[1]).convert('RGBA'); w, h = im.size; a, b = np.array([232., 241., 251.]), np.array([196., 217., 240.]); t = (np.linspace(0, 1, h) ** 1.3)[:, None]; g = np.repeat((a * (1 - t) + b * t)[:, None, :], w, 1) + np.random.default_rng(1).normal(0, .8, (h, w, 1))
bg = Image.fromarray(np.clip(g, 0, 255).astype('uint8')).convert('RGBA'); bg.alpha_composite(im); bg.convert('RGB').save(sys.argv[1])''', os.path.abspath(OUT)], check=True)
