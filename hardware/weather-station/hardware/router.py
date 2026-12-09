"""Small grid autorouter for the Hive Node 1 carrier (2 layers, THT pads, A* with vias).

Not a general-purpose router: it routes one net at a time on a 0.25 mm grid,
keeps clearance by dilating the copper of all other nets, prefers horizontal
tracks on F.Cu and vertical tracks on B.Cu, and penalises bends and vias.
KiCad's DRC is the final judge of the result.
"""
import heapq
import math

import numpy as np
import pcbnew

G = 0.25            # grid pitch, mm
CLR = 0.25          # copper clearance, mm
MARGIN = 0.2        # rasterisation safety margin, mm
EDGE = 0.5          # copper-to-board-edge clearance, mm
VIA_D, VIA_DRILL = 0.6, 0.3
VIA_COST, TURN_COST, WRONG_WAY = 12.0, 0.6, 0.35
WIDTH = {"power": 0.8, "gnd": 0.6, "signal": 0.3}
MM = pcbnew.FromMM


class Router:
    def __init__(self, board, ox, oy, bw, bh, power_nets):
        self.board, self.ox, self.oy = board, ox, oy
        self.nx, self.ny = int(round(bw / G)) + 1, int(round(bh / G)) + 1
        self.power = set(power_nets)
        self.copper = {}          # net -> bool[2, ny, nx]
        self.pads = {}            # net -> list of (cx, cy, mask[ny, nx])
        xs = ox + np.arange(self.nx) * G
        ys = oy + np.arange(self.ny) * G
        self.X, self.Y = np.meshgrid(xs, ys)
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                name = pad.GetNetname()
                m = self._pad_mask(pad)
                cop = self.copper.setdefault(name or f"__nonet{id(pad)}", np.zeros((2, self.ny, self.nx), bool))
                cop[0] |= m
                cop[1] |= m
                if name:
                    p = pad.GetPosition()
                    self.pads.setdefault(name, []).append((pcbnew.ToMM(p.x), pcbnew.ToMM(p.y), m))
        self.edge = np.zeros((self.ny, self.nx), bool)
        self.tracks, self.vias, self.failed = [], [], []

    # ---------- rasterisation ----------
    def _pad_mask(self, pad):
        p = pad.GetPosition()
        cx, cy = pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
        try:                                       # KiCad 10 pads are per-layer
            s, shape = pad.GetSize(pcbnew.F_Cu), pad.GetShape(pcbnew.F_Cu)
        except TypeError:
            s, shape = pad.GetSize(), pad.GetShape()
        sx, sy = pcbnew.ToMM(s.x) / 2, pcbnew.ToMM(s.y) / 2
        a = -math.radians(pad.GetOrientationDegrees())
        u = (self.X - cx) * math.cos(a) - (self.Y - cy) * math.sin(a)
        v = (self.X - cx) * math.sin(a) + (self.Y - cy) * math.cos(a)
        if shape == pcbnew.PAD_SHAPE_CIRCLE:
            return u * u + v * v <= sx * sx
        if shape == pcbnew.PAD_SHAPE_OVAL:
            r = min(sx, sy)
            du, dv = max(sx - r, 0), max(sy - r, 0)
            qu, qv = np.maximum(np.abs(u) - du, 0), np.maximum(np.abs(v) - dv, 0)
            return qu * qu + qv * qv <= r * r
        return (np.abs(u) <= sx) & (np.abs(v) <= sy)

    def _seg_mask(self, x1, y1, x2, y2, r):
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy or 1e-9
        t = np.clip(((self.X - x1) * dx + (self.Y - y1) * dy) / L2, 0, 1)
        px, py = x1 + t * dx - self.X, y1 + t * dy - self.Y
        return px * px + py * py <= r * r

    @staticmethod
    def _dilate(mask, r_mm):
        r = r_mm / G
        R = int(math.ceil(r))
        out = mask.copy()
        ny, nx = mask.shape
        for dj in range(-R, R + 1):
            for di in range(-R, R + 1):
                if dj * dj + di * di > r * r or (di == 0 and dj == 0):
                    continue
                src = mask[max(0, -dj):ny - max(0, dj), max(0, -di):nx - max(0, di)]
                out[max(0, dj):ny - max(0, -dj), max(0, di):nx - max(0, -di)] |= src
        return out

    # ---------- routing ----------
    def kind(self, net):
        return "gnd" if net == "GND" else ("power" if net in self.power else "signal")

    def route_all(self, first=()):
        nets = [n for n, p in self.pads.items() if len(p) > 1]
        for net in first:                       # nets that failed in an earlier attempt go first
            self.route_net(net)
        nets = [n for n in nets if n not in first]

        def span(n):
            xs = [p[0] for p in self.pads[n]]
            ys = [p[1] for p in self.pads[n]]
            return (max(xs) - min(xs)) + (max(ys) - min(ys))
        order = sorted([n for n in nets if self.kind(n) == "power"], key=span) + \
            sorted([n for n in nets if self.kind(n) == "signal"], key=span) + [n for n in nets if n == "GND"]
        for net in order:
            self.route_net(net)
        return self.failed

    def route_net(self, net):
        hw = WIDTH[self.kind(net)] / 2
        foreign = np.zeros((2, self.ny, self.nx), bool)
        for n, c in self.copper.items():
            if n != net:
                foreign |= c
        edge = np.ones((self.ny, self.nx), bool)
        k = int(math.ceil((EDGE + hw + MARGIN) / G))
        edge[k:-k, k:-k] = False
        blocked = np.stack([self._dilate(foreign[l], CLR + hw + MARGIN) | edge for l in (0, 1)])
        via_bad = self._dilate(foreign[0] | foreign[1], CLR + VIA_D / 2 + MARGIN) | edge
        pads = self.pads[net]
        cx = sum(p[0] for p in pads) / len(pads)
        cy = sum(p[1] for p in pads) / len(pads)
        pads = sorted(pads, key=lambda p: (p[0] - cx) ** 2 + (p[1] - cy) ** 2)
        tree = np.stack([pads[0][2], pads[0][2]])
        todo = pads[1:]
        while todo:
            # nearest remaining pad to the tree
            ty, tx = np.nonzero(tree[0] | tree[1])
            tgt = min(todo, key=lambda p: np.min((self.ox + tx * G - p[0]) ** 2 + (self.oy + ty * G - p[1]) ** 2))
            todo.remove(tgt)
            path = self.astar(tree, tgt, blocked, via_bad)
            if path is None:
                self.failed.append(net)
                continue
            self.commit(net, path, hw, tree)
            tree[0] |= tgt[2]
            tree[1] |= tgt[2]

    def astar(self, tree, tgt, blocked, via_bad):
        ny, nx = self.ny, self.nx
        N = 2 * ny * nx
        gcost = np.full(N, np.inf)
        parent = np.full(N, -1, np.int64)
        pdir = np.full(N, -1, np.int8)
        target = np.stack([tgt[2], tgt[2]]).ravel()
        ti, tj = (tgt[0] - self.ox) / G, (tgt[1] - self.oy) / G
        blk = blocked.ravel().copy()
        blk[target] = False                       # entering the target pad is always allowed
        src = np.flatnonzero(tree.ravel())
        heap = []
        for s in src:
            gcost[s] = 0
            l, r = divmod(s, ny * nx)
            j, i = divmod(r, nx)
            heapq.heappush(heap, (math.hypot(i - ti, j - tj), s))
        moves = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                 (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
        vb = via_bad.ravel()
        tree_flat = tree.ravel()
        expanded = 0
        while heap:
            f, cur = heapq.heappop(heap)
            if target[cur] and not tree_flat[cur]:
                return self._unwind(cur, parent)
            expanded += 1
            if expanded > 400000:
                return None
            l, r = divmod(cur, ny * nx)
            j, i = divmod(r, nx)
            g0 = gcost[cur]
            for d, (di, dj, c) in enumerate(moves):
                ii, jj = i + di, j + dj
                if not (0 <= ii < nx and 0 <= jj < ny):
                    continue
                nb = l * ny * nx + jj * nx + ii
                if blk[nb] and not tree_flat[nb]:
                    continue
                cost = c
                if (l == 0 and dj != 0 and di == 0) or (l == 1 and di != 0 and dj == 0):
                    cost *= 1 + WRONG_WAY
                if pdir[cur] >= 0 and pdir[cur] != d:
                    cost += TURN_COST
                ng = g0 + cost
                if ng < gcost[nb]:
                    gcost[nb], parent[nb], pdir[nb] = ng, cur, d
                    heapq.heappush(heap, (ng + math.hypot(ii - ti, jj - tj), nb))
            # via to the other layer
            if not vb[r]:
                nb = (1 - l) * ny * nx + r
                ng = g0 + VIA_COST
                if ng < gcost[nb] and (not blk[nb] or tree_flat[nb]):
                    gcost[nb], parent[nb], pdir[nb] = ng, cur, -1
                    heapq.heappush(heap, (ng + math.hypot(i - ti, j - tj), nb))
        return None

    def _unwind(self, cur, parent):
        ny, nx = self.ny, self.nx
        path = []
        while cur >= 0:
            l, r = divmod(int(cur), ny * nx)
            j, i = divmod(r, nx)
            path.append((l, i, j))
            cur = parent[cur]
        return path[::-1]

    def commit(self, net, path, hw, tree):
        cop = self.copper.setdefault(net, np.zeros((2, self.ny, self.nx), bool))
        pts = [(l, self.ox + i * G, self.oy + j * G) for l, i, j in path]
        # split into layer runs, record vias at layer changes
        run = [pts[0]]
        for prev, p in zip(pts, pts[1:]):
            if p[0] != prev[0]:
                self._emit_run(net, run, hw, cop, tree)
                self.vias.append((net, p[1], p[2]))
                vm = self._seg_mask(p[1], p[2], p[1], p[2], VIA_D / 2)
                cop[0] |= vm
                cop[1] |= vm
                tree[0] |= vm
                tree[1] |= vm
                run = [p]
            else:
                run.append(p)
        self._emit_run(net, run, hw, cop, tree)

    def _emit_run(self, net, run, hw, cop, tree):
        if len(run) < 2:
            return
        l = run[0][0]
        # merge collinear steps into straight segments
        verts = [run[0]]
        for k in range(1, len(run) - 1):
            a, b, c = verts[-1], run[k], run[k + 1]
            d1 = (round((b[1] - a[1]) / G), round((b[2] - a[2]) / G))
            d2 = (round((c[1] - b[1]) / G), round((c[2] - b[2]) / G))
            n1, n2 = math.hypot(*d1) or 1, math.hypot(*d2) or 1
            if abs(d1[0] / n1 - d2[0] / n2) > 1e-6 or abs(d1[1] / n1 - d2[1] / n2) > 1e-6:
                verts.append(b)
        verts.append(run[-1])
        for a, b in zip(verts, verts[1:]):
            self.tracks.append((net, l, a[1], a[2], b[1], b[2], hw * 2))
            m = self._seg_mask(a[1], a[2], b[1], b[2], hw)
            cop[l] |= m
            tree[l] |= m

    # ---------- write to the board ----------
    def apply(self):
        b = self.board
        for net, l, x1, y1, x2, y2, w in self.tracks:
            t = pcbnew.PCB_TRACK(b)
            t.SetStart(pcbnew.VECTOR2I(MM(x1), MM(y1)))
            t.SetEnd(pcbnew.VECTOR2I(MM(x2), MM(y2)))
            t.SetWidth(MM(w))
            t.SetLayer(pcbnew.F_Cu if l == 0 else pcbnew.B_Cu)
            t.SetNet(b.FindNet(net))
            b.Add(t)
        for net, x, y in dict.fromkeys(self.vias):       # same-net vias can repeat at one spot
            v = pcbnew.PCB_VIA(b)
            v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            v.SetDrill(MM(VIA_DRILL))
            try:
                v.SetWidth(MM(VIA_D))
            except TypeError:
                v.SetWidth(pcbnew.F_Cu, MM(VIA_D))
            v.SetNet(b.FindNet(net))
            b.Add(v)
