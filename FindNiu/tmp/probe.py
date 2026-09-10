from PIL import Image
import numpy as np

im = Image.open('第15关.jpg').convert('RGB')
a = np.asarray(im).astype(np.int32)
H, W, _ = a.shape

r, g, b = a[..., 0], a[..., 1], a[..., 2]
mx = np.max(a, axis=2)
mn = np.min(a, axis=2)
sat = (mx - mn)
# colored cells: saturated and not too dark; white X is low sat, excluded
mask = (sat > 40) & (mx > 90)

# column projection and row projection
colsum = mask.sum(axis=0)
rowsum = mask.sum(axis=1)

def blocks(v, thr):
    # return list of (start,end) contiguous runs where v>thr
    idx = v > thr
    out = []
    i = 0
    n = len(v)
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

cb = blocks(colsum, colsum.max() * 0.15)
rb = blocks(rowsum, rowsum.max() * 0.15)
print('col blocks:', len(cb), cb)
print('row blocks:', len(rb), rb)
