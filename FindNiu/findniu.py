# -*- coding: utf-8 -*-
"""
findniu.py —— 「找猫」谜题自动求解与标注

用法:
    python findniu.py <图片路径> [--output 输出路径] [--annotate] [--explain]

原理:
    1. 自动定位棋盘: 用颜色饱和度掩码 + 连通域, 找出最大的彩色方块区域 = 棋盘,
       再按行列投影得到格子数 N (N x N)。
    2. 逐格采样颜色(剔除白色 X 覆盖), 聚类成调色板, 得到每个格子的颜色标签。
    3. 求解: 先按「基本规则 + 进阶技巧」做 sound 的演绎推理(带优先级, 循环到收敛),
       再用回溯搜索求所有满足约束的解; 在所有解中恒为猫的格子 = 猫,
       恒为空的格子 = 空位 (本类谜题通常唯一解)。
    4. 在原图上叠加猫标记(绿色圆+“猫”)与空位标记(灰色 ×), 输出标注图。

约束(规则):
    - 每种颜色有且仅有一只猫
    - 每行每列有且仅有一只猫
    - 猫的上下左右及对角(8 邻)都不能有猫
"""

import sys
import os
import numpy as np
from PIL import Image, ImageDraw

# ---------- 1. 棋盘定位 ----------

def _mask(a):
    mx = np.max(a, axis=2)
    mn = np.min(a, axis=2)
    return (mx - mn) > 40

def _blocks(v, thr):
    idx = v > thr
    out = []
    i, n = 0, len(v)
    while i < n:
        if idx[i]:
            j = i
            while j < n and idx[j]:
                j += 1
            out.append((i, j))
            i = j
        else:
            i += 1
    return out

def detect_grid(a):
    """返回 (n, x0, x1, y0, y1): n x n 棋盘在像素 bbox (x0..x1, y0..y1)。"""
    mask = _mask(a)
    try:
        from scipy import ndimage
        dil = ndimage.binary_dilation(mask, structure=np.ones((9, 9)))
        lab, nlab = ndimage.label(dil)
        if nlab == 0:
            raise ValueError("未检测到彩色方块")
        # 取原始 mask 像素数最多的连通域
        best, bestcnt = 0, -1
        for lbl in range(1, nlab + 1):
            cnt = int((mask & (lab == lbl)).sum())
            if cnt > bestcnt:
                bestcnt, best = cnt, lbl
        comp_mask = (lab == best)
        cells = mask & comp_mask
    except Exception:
        # 无 scipy 时回退: 取所有饱和像素的包围盒
        cells = mask
    ys, xs = np.nonzero(cells)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    # 列数 / 行数: 在棋盘带内做投影数方块周期
    rowband = cells[y0:y1 + 1, x0:x1 + 1]
    rp = rowband.sum(axis=1)
    rb = _blocks(rp, rp.max() * 0.25)
    n = len(rb)
    if n < 2:
        # 退化: 视为 1 行, 用列投影数 n
        cp = rowband.sum(axis=0)
        cb = _blocks(cp, cp.max() * 0.25)
        n = len(cb)
    return n, x0, x1, y0, y1

# ---------- 2. 取色 ----------

def extract_colors(a, n, x0, x1, y0, y1):
    """返回 n x n RGB 列表。"""
    cw = (x1 - x0) / n
    ch = (y1 - y0) / n
    grid = []
    for i in range(n):
        row = []
        for j in range(n):
            cx0 = x0 + j * cw
            cy0 = y0 + i * ch
            # 内部采样, 避开圆角/格隙/白色X
            m = 0.16
            px = a[int(cy0 + ch * m):int(cy0 + ch * (1 - m)),
                   int(cx0 + cw * m):int(cx0 + cw * (1 - m))]
            flat = px.reshape(-1, 3).astype(np.int32)
            smax = flat.max(axis=1)
            smin = flat.min(axis=1)
            # 去掉接近白色的 X 笔画
            white = (smin > 190) & ((smax - smin) < 50)
            f = flat[~white]
            if len(f) < 10:
                f = flat
            med = np.median(f, axis=0)
            row.append(tuple(int(v) for v in med))
        grid.append(row)
    return grid

def cluster_palette(grid):
    """把格子颜色聚类为调色板, 返回 (palette, id_grid)。"""
    flat = [c for row in grid for c in row]

    def dist(c1, c2):
        return max(abs(c1[i] - c2[i]) for i in range(3))

    palette = []
    for c in flat:
        for p in palette:
            if dist(c, p['mean']) < 28:
                p['n'] += 1
                p['mean'] = tuple(int(round((p['mean'][i] * (p['n'] - 1) + c[i]) / p['n'])) for i in range(3))
                break
        else:
            palette.append({'mean': c, 'n': 1})
    palette.sort(key=lambda p: -p['n'])
    # 有些近色(橙/黄, 紫/蓝)会被 28 合并; 若合并后种类过少, 用更紧阈值重聚
    if len(palette) < len(grid):
        palette = []
        for c in flat:
            for p in palette:
                if dist(c, p['mean']) < 16:
                    p['n'] += 1
                    p['mean'] = tuple(int(round((p['mean'][i] * (p['n'] - 1) + c[i]) / p['n'])) for i in range(3))
                    break
            else:
                palette.append({'mean': c, 'n': 1})
        palette.sort(key=lambda p: -p['n'])
    mean = [p['mean'] for p in palette]
    idgrid = [[min(range(len(mean)), key=lambda p: dist(c, mean[p])) for c in row] for row in grid]
    return mean, idgrid

# ---------- 3. 求解器 ----------

U, CAT, EMP = 0, 1, 2

def _neighbors(r, c, n):
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < n:
                yield nr, nc

def deduce(idgrid):
    """sound 的演绎推理: 返回 (state, steps)。state[i][j] in {U,CAT,EMP}。"""
    n = len(idgrid)
    state = [[U] * n for _ in range(n)]
    cells_of = {}
    for r in range(n):
        for c in range(n):
            cells_of.setdefault(idgrid[r][c], []).append((r, c))
    steps = []

    def set_cell(r, c, val, why):
        if state[r][c] == U:
            state[r][c] = val
            steps.append((r, c, val, why))

    changed = True
    while changed:
        changed = False
        # 行: 已有猫 -> 其余空; 唯一候选 -> 猫
        for r in range(n):
            unk = [(r, c) for c in range(n) if state[r][c] == U]
            cats = [c for c in range(n) if state[r][c] == CAT]
            if len(cats) == 1:
                for c in range(n):
                    if state[r][c] == U:
                        set_cell(r, c, EMP, '行已有猫'); changed = True
            elif len(cats) == 0 and len(unk) == 1:
                set_cell(unk[0][0], unk[0][1], CAT, '行唯一候选'); changed = True
        # 列
        for c in range(n):
            unk = [(r, c) for r in range(n) if state[r][c] == U]
            cats = [r for r in range(n) if state[r][c] == CAT]
            if len(cats) == 1:
                for r in range(n):
                    if state[r][c] == U:
                        set_cell(r, c, EMP, '列已有猫'); changed = True
            elif len(cats) == 0 and len(unk) == 1:
                set_cell(unk[0][0], unk[0][1], CAT, '列唯一候选'); changed = True
        # 颜色: 已有猫 -> 其余该色空; 唯一候选 -> 猫
        for col, cells in cells_of.items():
            unk = [rc for rc in cells if state[rc[0]][rc[1]] == U]
            cats = [rc for rc in cells if state[rc[0]][rc[1]] == CAT]
            if len(cats) == 1:
                for (r, c) in cells:
                    if state[r][c] == U:
                        set_cell(r, c, EMP, '该颜色已有猫'); changed = True
            elif len(cats) == 0 and len(unk) == 1:
                set_cell(unk[0][0], unk[0][1], CAT, '该颜色唯一候选'); changed = True
        # 猫 -> 8 邻空
        for r in range(n):
            for c in range(n):
                if state[r][c] == CAT:
                    for nr, nc in _neighbors(r, c, n):
                        if state[nr][nc] == U:
                            set_cell(nr, nc, EMP, '猫邻格为空'); changed = True
        # 进阶技巧3: 行/列的候选格全为同一颜色 -> 该颜色猫必在此行/列 -> 其它行/列该色格空
        for r in range(n):
            unk = [(r, c) for c in range(n) if state[r][c] == U]
            if state[r].count(CAT) == 0 and len(unk) >= 2:
                cs = {idgrid[r][c] for (rr, c) in unk}
                if len(cs) == 1:
                    x = cs.pop()
                    for (rr, cc) in cells_of[x]:
                        if rr != r and state[rr][cc] == U:
                            set_cell(rr, cc, EMP, '行候选全为%s' % x); changed = True
        for c in range(n):
            unk = [(r, c) for r in range(n) if state[r][c] == U]
            cats = [r for r in range(n) if state[r][c] == CAT]
            if len(cats) == 0 and len(unk) >= 2:
                cs = {idgrid[rr][cc] for (rr, cc) in unk}
                if len(cs) == 1:
                    x = cs.pop()
                    for (rr, cc) in cells_of[x]:
                        if cc != c and state[rr][cc] == U:
                            set_cell(rr, cc, EMP, '列候选全为%s' % x); changed = True
        # 进阶技巧2: 某颜色候选只在一行/列 -> 该行/列其它颜色格空
        for col, cells in cells_of.items():
            unk = [rc for rc in cells if state[rc[0]][rc[1]] == U]
            if not unk:
                continue
            rows = {rc[0] for rc in unk}
            cols = {rc[1] for rc in unk}
            if len(rows) == 1 and len(cols) > 1:
                r = rows.pop()
                for c in range(n):
                    if state[r][c] == U and idgrid[r][c] != col:
                        set_cell(r, c, EMP, '色%s只在该行' % col); changed = True
            if len(cols) == 1 and len(rows) > 1:
                c = cols.pop()
                for r in range(n):
                    if state[r][c] == U and idgrid[r][c] != col:
                        set_cell(r, c, EMP, '色%s只在该列' % col); changed = True
    return state, steps

def all_solutions(idgrid):
    """回溯求所有满足约束的解, 返回 list[set[(r,c)]]。"""
    n = len(idgrid)
    cells_of = {}
    for r in range(n):
        for c in range(n):
            cells_of.setdefault(idgrid[r][c], []).append((r, c))
    order = sorted(cells_of, key=lambda k: len(cells_of[k]))
    sols = []
    chosen = []

    def bt(i, used_r, used_c):
        if i == len(order):
            sols.append(set(chosen))
            return
        for (r, c) in cells_of[order[i]]:
            if r in used_r or c in used_c:
                continue
            if any(abs(r - rr) <= 1 and abs(c - cc) <= 1 for (rr, cc) in chosen):
                continue
            chosen.append((r, c))
            bt(i + 1, used_r | {r}, used_c | {c})
            chosen.pop()

    bt(0, set(), set())
    return sols

def solve(idgrid):
    state, steps = deduce(idgrid)
    sols = all_solutions(idgrid)
    n = len(idgrid)
    cat_in_all = [[False] * n for _ in range(n)]
    emp_in_all = [[False] * n for _ in range(n)]
    for r in range(n):
        for c in range(n):
            cats = sum(1 for s in sols if (r, c) in s)
            if cats == len(sols):
                cat_in_all[r][c] = True
            if cats == 0:
                emp_in_all[r][c] = True
    return {'solutions': sols, 'state': state, 'cat_in_all': cat_in_all,
            'emp_in_all': emp_in_all, 'steps': steps}

# ---------- 4. 标注 ----------

def _load_cat():
    """加载与脚本同目录的 cat.png 猫猫头像 (RGBA)。"""
    d = os.path.dirname(os.path.abspath(__file__))
    return Image.open(os.path.join(d, "cat.png")).convert("RGBA")

def _paste_cat(img, cat, cx, cy, cw, ch):
    size = int(min(cw, ch) * 0.9)
    c = cat.copy()
    c.thumbnail((size, size), Image.LANCZOS)
    img.paste(c, (int(cx - c.width / 2), int(cy - c.height / 2)), c)

def overlay(img, n, x0, x1, y0, y1, cat_in_all, emp_in_all, cat_img=None):
    img = img.convert("RGB")
    drw = ImageDraw.Draw(img)
    cw = (x1 - x0) / n
    ch = (y1 - y0) / n
    if cat_img is None:
        cat_img = _load_cat()
    for i in range(n):
        for j in range(n):
            cx = x0 + (j + 0.5) * cw
            cy = y0 + (i + 0.5) * ch
            if cat_in_all[i][j]:
                _paste_cat(img, cat_img, cx, cy, cw, ch)
            elif emp_in_all[i][j]:
                s = min(cw, ch) * 0.22
                drw.line([cx - s, cy - s, cx + s, cy + s], fill=(90, 90, 90), width=6)
                drw.line([cx - s, cy + s, cx + s, cy - s], fill=(90, 90, 90), width=6)
    return img

# ---------- main ----------

def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description="找猫谜题求解与标注")
    ap.add_argument("image")
    ap.add_argument("--output", default=None, help="标注图保存路径")
    ap.add_argument("--explain", action="store_true", help="打印推理步骤")
    args = ap.parse_args(argv)

    img = Image.open(args.image).convert("RGB")
    a = np.asarray(img).astype(np.int32)
    n, x0, x1, y0, y1 = detect_grid(a)
    print("检测到棋盘: %d x %d, 像素区域 x[%d,%d] y[%d,%d]" % (n, n, x0, x1, y0, y1))

    rgb = extract_colors(a, n, x0, x1, y0, y1)
    # 逐列(观察 color grid 与颜色)
    palette, idgrid = cluster_palette(rgb)
    print("调色板颜色数: %d" % len(palette))
    print("颜色标签网格:")
    for row in idgrid:
        print("  " + " ".join(str(x) for x in row))

    res = solve(idgrid)
    sols = res['solutions']
    print("满足条件的解的数量: %d" % len(sols))
    for s in sols:
        print("  解(行,列 0基):", sorted(s))
    cats = [(r, c) for r in range(n) for c in range(n) if res['cat_in_all'][r][c]]
    print("确定猫的位置:", cats)

    if args.explain:
        print("\n=== 演绎推理步骤(按优先级) ===")
        for (r, c, val, why) in res['steps']:
            kind = "猫" if val == CAT else "空"
            print("  (%d,%d) -> %s  原因: %s" % (r + 1, c + 1, kind, why))

    out = overlay(img, n, x0, x1, y0, y1, res['cat_in_all'], res['emp_in_all'])
    out_path = args.output or os.path.join(os.path.dirname(os.path.abspath(args.image)) or ".", "output")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    if out_path.endswith(".png") or out_path.endswith(".jpg"):
        out.save(out_path)
    else:
        out_path = os.path.join(out_path, os.path.splitext(os.path.basename(args.image))[0] + "_标注.png")
        out.save(out_path)
    print("\n标注图已保存: %s" % out_path)
    return out_path

if __name__ == "__main__":
    main(sys.argv[1:])
