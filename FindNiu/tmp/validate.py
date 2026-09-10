# -*- coding: utf-8 -*-
# 校验每条演绎规则：逐步对照暴力解，找出第一条不sound的推理
N=7
grid=[
 "GGGGGGG",
 "OOGGGGG",
 "OYYGGGG",
 "YYYGGBB",
 "PPYYLLB",
 "PPKKLBB",
 "PPPKLBB",
]
true_cats={(1,0),(6,3),(4,4),(2,2),(3,6),(5,1),(0,5)}  # 唯一解
U,C,E=0,1,2
state=[[U]*N for _ in range(N)]
cells_of={}
for r in range(N):
    for c in range(N):
        cells_of.setdefault(grid[r][c],[]).append((r,c))
def neighbors(r,c):
    for dr in(-1,0,1):
        for dc in(-1,0,1):
            if dr==0 and dc==0: continue
            nr,nc=r+dr,c+dc
            if 0<=nr<N and 0<=nc<N: yield nr,nc

bad=[]
def set_cell(r,c,val,who):
    global state
    # validate
    is_cat = (r,c) in true_cats
    if val==C and not is_cat:
        bad.append((who,(r,c),'cat wrongly deduced'))
    if val==E and is_cat:
        bad.append((who,(r,c),'cat wrongly emptied'))
    state[r][c]=val
    return (r,c,val,who)

def propagate():
    changed=True
    while changed:
        changed=False
        for r in range(N):
            unk=[(r,c) for c in range(N) if state[r][c]==U]
            cats=[(r,c) for c in range(N) if state[r][c]==C]
            if len(cats)==1:
                for c in range(N):
                    if state[r][c]==U: set_cell(r,c,E,'row-has-cat'); changed=True
            if len(cats)==0 and len(unk)==1:
                set_cell(unk[0][0],unk[0][1],C,'row-single'); changed=True
        for c in range(N):
            unk=[(r,c) for r in range(N) if state[r][c]==U]
            cats=[(r,c) for r in range(N) if state[r][c]==C]
            if len(cats)==1:
                for r in range(N):
                    if state[r][c]==U: set_cell(r,c,E,'col-has-cat'); changed=True
            if len(cats)==0 and len(unk)==1:
                set_cell(unk[0][0],unk[0][1],C,'col-single'); changed=True
        for col,cells in cells_of.items():
            unk=[rc for rc in cells if state[rc[0]][rc[1]]==U]
            cats=[rc for rc in cells if state[rc[0]][rc[1]]==C]
            if len(cats)==1:
                for (r,c) in cells:
                    if state[r][c]==U: set_cell(r,c,E,'color-has-cat'); changed=True
            if len(cats)==0 and len(unk)==1:
                set_cell(unk[0][0],unk[0][1],C,'color-single'); changed=True
        for r in range(N):
            for c in range(N):
                if state[r][c]==C:
                    for nr,nc in neighbors(r,c):
                        if state[nr][nc]==U: set_cell(nr,nc,E,'neighbor'); changed=True
        for r in range(N):
            unk=[(r,c) for c in range(N) if state[r][c]==U]
            cats=[(r,c) for c in range(N) if state[r][c]==C]
            if len(cats)==0 and len(unk)>=2:
                cols={grid[r][c] for (rr,c) in unk}
                if len(cols)==1:
                    x=cols.pop()
                    for (rr,cc) in cells_of[x]:
                        if rr!=r and state[rr][cc]==U: set_cell(rr,cc,E,f'P5-row-cand-all-{x}'); changed=True
        for c in range(N):
            unk=[(r,c) for r in range(N) if state[r][c]==U]
            cats=[(r,c) for r in range(N) if state[r][c]==C]
            if len(cats)==0 and len(unk)>=2:
                cols={grid[rr][cc] for (rr,cc) in unk}
                if len(cols)==1:
                    x=cols.pop()
                    for (rr,cc) in cells_of[x]:
                        if cc!=c and state[rr][cc]==U: set_cell(rr,cc,E,f'P5-col-cand-all-{x}'); changed=True
        for col,cells in cells_of.items():
            unk=[rc for rc in cells if state[rc[0]][rc[1]]==U]
            if len(unk)==0: continue
            rows=set(rc[0] for rc in unk); cl=set(rc[1] for rc in unk)
            if len(rows)==1 and len(cl)>1:
                r=rows.pop()
                for c in range(N):
                    if state[r][c]==U and grid[r][c]!=col: set_cell(r,c,E,f'P6-row-color-{col}-only'); changed=True
            if len(cl)==1 and len(rows)>1:
                c=cl.pop()
                for r in range(N):
                    if state[r][c]==U and grid[r][c]!=col: set_cell(r,c,E,f'P6-col-color-{col}-only'); changed=True

propagate()
cats=sorted([(r,c) for r in range(N) for c in range(N) if state[r][c]==C])
print("cats:", cats)
print("sound check: %s" % ("OK" if set(cats)==true_cats else "MISMATCH"))
print("UNSOUND steps found:", len(bad))
for b in bad[:20]: print("  ", b)
