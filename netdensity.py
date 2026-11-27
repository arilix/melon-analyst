"""Port Python dari NetDensityAnalyzer.swift + GrowingNeuralGas.swift (repo Melon-segmenter).

Tujuan: menjalankan ULANG tahap analisis net (setelah segmentasi) pada berkas
`-segmented.png` dengan polaritas yang dipilih, tanpa MobileSAM.

Dibuat mengikuti kode Swift selangkah demi selangkah, termasuk RNG SplitMix64
dan algoritma shuffle Swift, agar hasilnya bisa dibandingkan dengan angka aplikasi.
"""
import math
import numpy as np
from numba import njit
from PIL import Image
from scipy.ndimage import convolve1d
from scipy.spatial import cKDTree

M64 = (1 << 64) - 1


# ----------------------------------------------------------------- RNG (Swift)
class SplitMix64:
    def __init__(self, seed=0):
        self.state = 0x9E3779B97F4A7C15 if seed == 0 else seed

    def next(self):
        self.state = (self.state + 0x9E3779B97F4A7C15) & M64
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def below(self, n):
        """Int.random(in: 0..<n, using:) = Lemire (multipliedFullWidth)."""
        r = self.next()
        m = r * n
        low, high = m & M64, m >> 64
        if low < n:
            t = ((-n) & M64) % n
            while low < t:
                r = self.next()
                m = r * n
                low, high = m & M64, m >> 64
        return high

    def unit(self):
        """Double.random(in: 0..<1, using:)."""
        return (self.next() >> 11) * (2.0 ** -53)

    def shuffled(self, seq):
        """Array.shuffled(using:) (Swift 5): swap(cur, cur+random(0..<amount))."""
        a = list(seq)
        amount = len(a)
        cur = 0
        while amount > 1:
            r = self.below(amount)
            amount -= 1
            j = cur + r
            a[cur], a[j] = a[j], a[cur]
            cur += 1
        return a


# ----------------------------------------------------------------- konfigurasi
class Cfg:
    target_diameter = 700.0
    max_upscale = 4.0
    roi_erosion_fraction = 0.04
    small_blur_sigma = 1.0
    local_blur_fraction = 0.02
    threshold_offset = 8.0
    max_points = 6000
    seed = 0
    # GNGConfig
    max_nodes = 2000
    alpha = 0.5
    beta = 0.01
    error_decay = 0.5
    new_node_error_factor = 0.5
    starting_points = 10
    max_epochs = 60
    plateau_window = 5
    plateau_rel = 0.01
    insertion_quantile = 0.85
    max_insertions = 20
    prune_chance = 0.1
    stop_error = 1.5


# ----------------------------------------------------------------- citra
@njit(cache=True)
def _chamfer(mask, h, w):
    big = np.float32(1e6)
    diag = np.float32(1.4142135)
    dist = np.zeros((h, w), np.float32)
    for y in range(h):
        for x in range(w):
            dist[y, x] = big if mask[y, x] else np.float32(0)
    for y in range(h):
        for x in range(w):
            if not mask[y, x]:
                continue
            best = dist[y, x]
            if x > 0:
                best = min(best, dist[y, x - 1] + np.float32(1))
            if y > 0:
                best = min(best, dist[y - 1, x] + np.float32(1))
            if x > 0 and y > 0:
                best = min(best, dist[y - 1, x - 1] + diag)
            if x < w - 1 and y > 0:
                best = min(best, dist[y - 1, x + 1] + diag)
            dist[y, x] = best
    for y in range(h - 1, -1, -1):
        for x in range(w - 1, -1, -1):
            if not mask[y, x]:
                continue
            best = dist[y, x]
            if x < w - 1:
                best = min(best, dist[y, x + 1] + np.float32(1))
            if y < h - 1:
                best = min(best, dist[y + 1, x] + np.float32(1))
            if x < w - 1 and y < h - 1:
                best = min(best, dist[y + 1, x + 1] + diag)
            if x > 0 and y < h - 1:
                best = min(best, dist[y + 1, x - 1] + diag)
            dist[y, x] = best
    return dist


def _gauss_small(src, sigma):
    radius = max(1, int(round(sigma * 3)))
    k = np.exp(-(np.arange(-radius, radius + 1, dtype=np.float32) ** 2) / (2 * sigma * sigma)).astype(np.float32)
    k /= k.sum()
    t = convolve1d(src, k, axis=1, mode='nearest')
    return convolve1d(t, k, axis=0, mode='nearest').astype(np.float32)


def _box_once(src, radius):
    h, w = src.shape
    sat = np.zeros((h + 1, w + 1), np.float64)
    sat[1:, 1:] = np.cumsum(np.cumsum(src.astype(np.float64), axis=0), axis=1)
    ys = np.arange(h)
    xs = np.arange(w)
    y0 = np.maximum(0, ys - radius); y1 = np.minimum(h - 1, ys + radius)
    x0 = np.maximum(0, xs - radius); x1 = np.minimum(w - 1, xs + radius)
    s = (sat[y1 + 1][:, x1 + 1] - sat[y0][:, x1 + 1] - sat[y1 + 1][:, x0] + sat[y0][:, x0])
    area = ((y1 - y0 + 1)[:, None] * (x1 - x0 + 1)[None, :]).astype(np.float64)
    return (s / area).astype(np.float32)


def _gauss_approx(src, sigma, passes=3):
    radius = max(1, int(round(float(np.float32(sigma) * np.float32(1.7320508)))))
    r = src
    for _ in range(passes):
        r = _box_once(r, radius)
    return r


def _masked_blur(values, maskf, fn):
    num = fn(values * maskf)
    den = fn(maskf)
    out = np.zeros_like(values)
    ok = den > 1e-4
    out[ok] = num[ok] / den[ok]
    return out


def _rgb_to_lab_mean(rgb, sel):
    c = rgb[sel].astype(np.float64) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = lin[:, 0], lin[:, 1], lin[:, 2]
    x = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b
    d = 6.0 / 29.0

    def f(t):
        return np.where(t > d ** 3, np.cbrt(t), t / (3 * d * d) + 4.0 / 29.0)
    fx, fy, fz = f(x / 0.95047), f(y / 1.0), f(z / 1.08883)
    L, a, bb = 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)
    return float(L.mean()), float(a.mean()), float(bb.mean())


def prepare(path, cfg=Cfg):
    """Langkah 1-2: normalisasi skala, ROI. Dipakai bersama untuk kedua polaritas."""
    im = Image.open(path).convert('RGBA')
    a = np.asarray(im)
    alpha = a[..., 3]
    ys, xs = np.nonzero(alpha > 10)
    if len(xs) == 0:
        raise ValueError('mask kosong')
    area = len(xs)
    im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    d_orig = 2 * math.sqrt(area / math.pi)
    scale = min(cfg.target_diameter / d_orig, cfg.max_upscale)
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    # CoreGraphics menggambar ke konteks premultiplied
    pre = im.convert('RGBa').resize((nw, nh), Image.BICUBIC)
    arr = np.asarray(pre)  # premultiplied RGBA uint8
    d_eq = d_orig * scale
    h, w = nh, nw
    mask = arr[..., 3] > 10
    rgb = arr[..., :3].astype(np.float32)
    gray = (np.float32(0.299) * rgb[..., 0] + np.float32(0.587) * rgb[..., 1] + np.float32(0.114) * rgb[..., 2]).astype(np.float32)
    dist = _chamfer(mask, h, w)
    erosion = np.float32(cfg.roi_erosion_fraction * d_eq)
    roi = mask & (dist >= erosion)
    roi_area = int(roi.sum())
    if roi_area == 0:
        raise ValueError('roi kosong')
    maskf = mask.astype(np.float32)
    small = _masked_blur(gray, maskf, lambda v: _gauss_small(v, cfg.small_blur_sigma))
    local_sigma = np.float32(cfg.local_blur_fraction) * np.float32(d_eq)
    local = _masked_blur(small, maskf, lambda v: _gauss_approx(v, local_sigma))
    lab = _rgb_to_lab_mean(arr[..., :3], roi)
    return dict(w=w, h=h, mask=mask, roi=roi, roi_area=roi_area, small=small, local=local, gray=gray,
                d_eq=d_eq, lab=lab, rgba=arr)


# ----------------------------------------------------------------- GNG
def _prune_edges(pos, edges):
    adj = {}
    for a, b in edges:
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)

    def dist(i, j):
        return math.hypot(pos[i][0] - pos[j][0], pos[i][1] - pos[j][1])
    kept = []
    for a, b in edges:
        ab = dist(a, b)
        common = adj.get(a, set()) & adj.get(b, set())
        if any(max(dist(a, c), dist(b, c)) < ab for c in common):
            continue
        kept.append((a, b))
    return kept


def _remove_nodes(P, E, edges, pred_mask):
    """Hapus node dengan pred_mask True; kembalikan P,E,edges baru dan remap."""
    n = len(P)
    if not pred_mask.any():
        return P, E, edges, np.arange(n)
    remap = -np.ones(n, int)
    keep = ~pred_mask
    remap[keep] = np.arange(keep.sum())
    new_edges = set()
    for a, b in edges:
        if keep[a] and keep[b]:
            x, y = remap[a], remap[b]
            new_edges.add((min(x, y), max(x, y)))
    return P[keep], E[keep], new_edges, remap


def _add_new_nodes(P, E, edges, cfg):
    n = len(E)
    if n == 0:
        return P, E, edges
    se = np.sort(E)
    qi = min(n - 1, int(n * cfg.insertion_quantile))
    thr = se[qi]
    budget = min(cfg.max_insertions, int((E > thr).sum()))
    nbrs = [[] for _ in range(n)]
    for a, b in sorted(edges):
        nbrs[a].append(b)
        nbrs[b].append(a)
    P = [tuple(p) for p in P]
    E = list(E)
    for _ in range(budget):
        if len(P) >= cfg.max_nodes:
            break
        q1 = int(np.argmax(E))
        if not E[q1] > 0:
            break
        nb = nbrs[q1]
        if not nb:
            break
        q2 = nb[0]
        for c in nb[1:]:
            if E[c] > E[q2]:
                q2 = c
        if not E[q2] > 0:
            break
        newp = ((P[q1][0] + P[q2][0]) / 2, (P[q1][1] + P[q2][1]) / 2)
        q3 = len(P)
        P.append(newp)
        E[q1] *= cfg.new_node_error_factor
        E[q2] *= cfg.new_node_error_factor
        E.append((E[q1] + E[q2]) / 2)
        edges.discard((min(q1, q2), max(q1, q2)))
        edges.add((q1, q3)); edges.add((q2, q3))
        nbrs.append([])
        nbrs[q1] = [x for x in nbrs[q1] if x != q2] + [q3]
        nbrs[q2] = [x for x in nbrs[q2] if x != q1] + [q3]
        nbrs[q3] = [q1, q2]
    return np.array(P, float), np.array(E, float), edges


def gng_train(points, rng, cfg=Cfg):
    """points: (n,2) float. Mengembalikan (positions, edges, stopped_growing)."""
    n = len(points)
    if n < 4:
        return np.zeros((0, 2)), set(), False
    pair_count = max(1, min(cfg.starting_points, n // 4))
    # ---- inisialisasi terdistribusi
    perm = rng.shuffled(range(n))
    pool = points[perm]
    positions, edges = [], set()
    batch = max(1, len(pool) // pair_count)
    for _ in range(pair_count):
        if not len(pool) > batch + 2:
            break
        tail = max(0, len(pool) - batch)
        seed_idx = rng.below(len(pool) - tail) + tail
        seed = pool[seed_idx]
        d2 = ((pool - seed) ** 2).sum(axis=1)
        order = np.argsort(d2, kind='stable')
        if len(order) <= 2:
            break
        neighbor = pool[order[2]]
        ia = len(positions)
        positions += [tuple(seed), tuple(neighbor)]
        edges.add((ia, ia + 1))
        keep = np.sort(order[batch:])
        pool = pool[keep]
    if len(positions) < 2 and n >= 2:
        positions = [tuple(points[0]), tuple(points[1])]
        edges = {(0, 1)}
    P = np.array(positions, float)
    E = np.zeros(len(P))
    eps = 1e-4
    hist = []
    stopped = False
    for _ in range(cfg.max_epochs):
        if len(P) == 0:
            break
        m = len(P)
        tree = cKDTree(P)
        if m >= 2:
            d, idx = tree.query(points, k=2)
            s1, s2 = idx[:, 0], idx[:, 1]
            d1 = d[:, 0]
        else:
            d, idx = tree.query(points, k=1)
            s1, s2, d1 = idx, np.full(n, -1), d
        total_err = float(d1.sum())
        E += np.bincount(s1, weights=d1 * cfg.alpha, minlength=m)
        cnt = np.bincount(s1, minlength=m).astype(float)
        Sx = np.bincount(s1, weights=points[:, 0], minlength=m)
        Sy = np.bincount(s1, weights=points[:, 1], minlength=m)
        dW1x = cfg.alpha * (Sx - cnt * P[:, 0])
        dW1y = cfg.alpha * (Sy - cnt * P[:, 1])
        a1 = cnt
        dW2x = np.zeros(m); dW2y = np.zeros(m); a2 = np.zeros(m)
        if edges:
            ea = np.array(list(edges))
            src = np.concatenate([ea[:, 0], ea[:, 1]])
            dst = np.concatenate([ea[:, 1], ea[:, 0]])
            np.add.at(dW2x, dst, cfg.beta * (Sx[src] - cnt[src] * P[dst, 0]))
            np.add.at(dW2y, dst, cfg.beta * (Sy[src] - cnt[src] * P[dst, 1]))
            np.add.at(a2, dst, cnt[src])
        valid = s2 >= 0
        pairs = set(zip(np.minimum(s1[valid], s2[valid]).tolist(), np.maximum(s1[valid], s2[valid]).tolist()))
        P = P + np.stack([dW1x / (a1 + eps) + dW2x / (a2 + eps), dW1y / (a1 + eps) + dW2y / (a2 + eps)], axis=1)
        edges = {(a, b) for a, b in pairs}
        # hapus node terisolasi
        deg = np.zeros(m, int)
        for a, b in edges:
            deg[a] += 1; deg[b] += 1
        P, E, edges, remap = _remove_nodes(P, E, edges, deg == 0)
        E = E * cfg.error_decay
        if rng.unit() < cfg.prune_chance:
            act = np.zeros(len(P))
            for old, new in enumerate(remap):
                if new >= 0:
                    act[new] = a1[old]
            P, E, edges, _ = _remove_nodes(P, E, edges, act == 0)
        P, E, edges = _add_new_nodes(P, E, edges, cfg)
        mean_err = total_err / n
        if mean_err <= cfg.stop_error:
            stopped = True
            break
        hist.append(mean_err)
        if len(hist) >= cfg.plateau_window + 1:
            first, last = hist[-(cfg.plateau_window + 1)], hist[-1]
            if first <= 0 or (first - last) / first < cfg.plateau_rel:
                stopped = True
                break
    return P, edges, stopped


# ----------------------------------------------------------------- analisis
def analyze(prep, invert_polarity, cfg=Cfg, want_graph=False):
    """invert_polarity=True  -> 'light' di CSV (net lebih terang dari kulit)
       invert_polarity=False -> 'dark'."""
    w, h = prep['w'], prep['h']
    roi, small, local = prep['roi'], prep['small'], prep['local']
    off = np.float32(cfg.threshold_offset)
    if invert_polarity:
        data = roi & (small > local + off)
    else:
        data = roi & (small < local - off)
    flat = np.flatnonzero(data.ravel())
    if len(flat) == 0:
        raise ValueError('tekstur net tidak cukup')
    rng = SplitMix64(cfg.seed)
    sh = rng.shuffled(flat.tolist())[:cfg.max_points]
    sh = np.array(sh)
    pts = np.stack([sh % w, sh // w], axis=1).astype(float)
    if len(pts) < 2:
        raise ValueError('titik kurang')
    P, edges, stopped = gng_train(pts, rng, cfg)
    pe = _prune_edges(P, sorted(edges))
    deg = np.zeros(len(P), int)
    total = 0.0
    for a, b in pe:
        deg[a] += 1; deg[b] += 1
        total += math.hypot(P[a][0] - P[b][0], P[a][1] - P[b][1])
    roi_area = prep['roi_area']
    n_data = len(flat)
    out = dict(
        node_count=len(P), pruned_edge_count=len(pe), roi_area_px=roi_area,
        branch_density=int((deg >= 3).sum()) / roi_area * 1e4,
        length_density=total / roi_area * 1e3,
        data_fraction_of_roi=n_data / roi_area,
        stroke_width_px=(n_data / total) if total > 0 else 0.0,
        d_eq=prep['d_eq'], mean_l=prep['lab'][0], mean_a=prep['lab'][1], mean_b=prep['lab'][2],
        polaritas='light' if invert_polarity else 'dark', gng_berhenti=stopped)
    if want_graph:
        out['_graph'] = (P, pe, data)
    return out
