from PIL import Image
import numpy as np

im = Image.open('第15关.jpg').convert('RGB')
a = np.asarray(im).astype(np.int32)
H, W, _ = a.shape

mx = np.max(a, axis=2); mn = np.min(a, axis=2)
mask = (mx - mn) > 40

rowsum = mask.sum(axis=1)
def blocks(v, thr):
    idx = v > thr; out=[]; i=0; n=len(v)
    while i<n:
        if idx[i]:
            j=i
            while j<n and idx[j]: j+=1
            out.append((i,j)); i=j
        else: i+=1
    return out

rb = blocks(rowsum, rowsum.max()*0.15)
# keep grid rows: the 7 consecutive tall blocks around ~700-1400
grid_rows = [x for x in rb if x[0]>600 and x[1]<1500]
print('grid row bands:', grid_rows)

# vertical grid extent
y0 = grid_rows[0][0]; y1 = grid_rows[-1][1]
# column projection within grid band
band = mask[y0:y1, :]
colsum = band.sum(axis=0)
cb = blocks(colsum, colsum.max()*0.15)
print('col blocks in band:', cb)
