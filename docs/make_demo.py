"""生成用于截图的程序化示例模型（环面纽结），输出 docs/demo_knot.obj"""
import os
import numpy as np

R, r, p, q = 2.0, 0.32, 2, 3
Nu, Nv = 240, 48

def center(t):
    return np.array([(R + np.cos(q * t)) * np.cos(p * t),
                     (R + np.cos(q * t)) * np.sin(p * t),
                     np.sin(q * t)])

verts, faces = [], []
for i in range(Nu):
    t = 2 * np.pi * i / Nu
    c = center(t)
    T = center(t + 1e-4) - c
    T /= np.linalg.norm(T)
    up = np.array([0.0, 0.0, 1.0])
    if abs(T @ up) > 0.95:
        up = np.array([1.0, 0.0, 0.0])
    N = np.cross(T, up); N /= np.linalg.norm(N)
    B = np.cross(T, N)
    for j in range(Nv):
        a = 2 * np.pi * j / Nv
        verts.append(c + r * (np.cos(a) * N + np.sin(a) * B))

for i in range(Nu):
    for j in range(Nv):
        a = i * Nv + j
        b = i * Nv + (j + 1) % Nv
        c = ((i + 1) % Nu) * Nv + (j + 1) % Nv
        d = ((i + 1) % Nu) * Nv + j
        faces += [(a, b, c), (a, c, d)]

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_knot.obj")
with open(out, "w", encoding="utf-8") as f:
    f.write("o TorusKnot\n")
    for v in verts:
        f.write("v %.6f %.6f %.6f\n" % tuple(v))
    for a, b, c in faces:
        f.write("f %d %d %d\n" % (a + 1, b + 1, c + 1))
print("wrote", out, len(verts), "verts", len(faces), "faces")
