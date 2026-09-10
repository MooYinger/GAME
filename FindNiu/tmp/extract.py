from PIL import Image
import numpy as np
from collections import defaultdict

im = Image.open('第15关.jpg').convert('RGB')
a = np.asarray(im).astype(np.int32)

mx = np.max(a, axis=2); mn = np.min(a, axis=2)
mask = (mx - mn) > 40

def blocks(v, thr):
    idx = v > thr; out=[]; i=0; n=len(v)
    while i<n:
        if idx[i]:
            j=i
            while j<n and idx[j]: j+=1
            out.append((i,j)); i=j
        else: i+=1
    return out

rowsum = mask.sum(axis=1)
rb = blocks(rowsum, rowsum.max()*0.15)
grid_rows = [x for x in rb if x[0]>600 and x[1]<1500]
y0 = grid_rows[0][0]; y1 = grid_rows[-1][1]
band = mask[y0:y1, :]
colsum = band.sum(axis=0)
cb = blocks(colsum, colsum.max()*0.15)

# cell sampling
def cell_color(x0,x1,y0_,y1_):
    # interior margin to avoid gaps/rounded corners
    m = 12
    region = a[y0_+m:y1_-m, x0+m:x1-m].reshape(-1,3)
    reg_mx = region.max(axis=1); reg_mn = region.min(axis=1)
    keep = ((reg_mx - reg_mn) > 35) | (reg_mn <= 180)  # exclude near-white X
    region = region[keep]
    if len(region)==0:
        region = a[y0_+m:y1_-m, x0+m:x1-m].reshape(-1,3)
    return np.median(region, axis=0)

grid=[]
for (ry0, ry1) in grid_rows:
    row=[]
    for (cx0, cx1) in cb:
        c = cell_color(cx0,cx1,ry0,ry1)
        row.append(tuple(int(v) for v in c))
    grid.append(row)

# cluster colors
def dist(c1,c2): return max(abs(c1[i]-c2[i]) for i in range(3))
palette=[]
for row in grid:
    for c in row:
        found=False
        for p in palette:
            if dist(c,p['mean'])<45:
                p['n']+=1
                # update mean
                p['mean']=tuple(int(round((p['mean'][i]*p['n']+c[i])/(p['n']+1))) for i in range(3))
                found=True; break
        if not found:
            palette.append({'mean':c,'n':1})

palette.sort(key=lambda p:-p['n'])
print("Palette (mean RGB, count):")
for i,p in enumerate(palette):
    print(f"  {i}: {p['mean']}  n={p['n']}")

# map each cell to nearest palette index
idx = [[0]*7 for _ in range(7)]
for i,row in enumerate(grid):
    for j,c in enumerate(row):
        best=min(range(len(palette)), key=lambda p: dist(c, palette[p]['mean']))
        idx[i][j]=best
print("\nColor index grid:")
for i,row in enumerate(idx):
    print(' '.join(str(x) for x in row))
print("\nGrid RGB:")
for row in grid:
    print(row)
