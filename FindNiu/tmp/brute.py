# -*- coding: utf-8 -*-
# 独立验证：先暴力搜索得到唯一解
N=7
# color per cell: use distinct labels
# G green, O orange, Y yellow, L lime, P purple, B blue, K pink
grid=[
 "GGGGGGG",
 "OOGGGGG",
 "OYYGGGG",
 "YYYGGBB",
 "PPYYLLB",
 "PPKKLBB",
 "PPPKLBB",
]
cols={}
for r in range(N):
    for c in range(N):
        cols.setdefault(grid[r][c],[]).append((r,c))

# order colors by fewest cells (MRV)
order=sorted(cols, key=lambda k: len(cols[k]))
print("color cells:", {k:cols[k] for k in order})

def adjacent(a,b):
    return abs(a[0]-b[0])<=1 and abs(a[1]-b[1])<=1

solutions=[]
chosen=[]
def bt(i, used_r, used_c):
    if i==len(order):
        solutions.append(list(chosen)); return
    color=order[i]
    for cell in cols[color]:
        r,c=cell
        if r in used_r or c in used_c: continue
        if any(adjacent(cell, x[0]) for x in chosen): continue
        chosen.append((cell,color))
        bt(i+1, used_r|{r}, used_c|{c})
        chosen.pop()

bt(0,set(),set())
print("num solutions:", len(solutions))
for sol in solutions:
    print(sol)
