# -*- coding: utf-8 -*-
# 推理引擎验证：实现规则文档中的基本规则 + 进阶技巧，带优先级循环，能否独立收敛到唯一解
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
U,C,E=0,1,2  # unknown, cat, empty
state=[[U]*N for _ in range(N)]
color_of=lambda r,c: grid[r][c]
cells_of={}
for r in range(N):
    for c in range(N):
        cells_of.setdefault(grid[r][c],[]).append((r,c))

def neighbors(r,c):
    for dr in(-1,0,1):
        for dc in(-1,0,1):
            if dr==0 and dc==0: continue
            nr,nc=r+dr,c+dc
            if 0<=nr<N and 0<=nc<N:
                yield nr,nc

steps=[]
def log(msg):
    steps.append(msg)

def propagate():
    changed=True
    while changed:
        changed=False
        # P2/P4 row/col single-candidate & cat->rest empty
        for r in range(N):
            unk=[(r,c) for c in range(N) if state[r][c]==U]
            cats=[(r,c) for c in range(N) if state[r][c]==C]
            if len(cats)==1:
                for c in range(N):
                    if state[r][c]==U:
                        state[r][c]=E; changed=True; log(f"行{r+1}已有猫 -> 其余({r+1},{c+1})空")
            elif len(cats)>1:
                raise Exception(f"行{r+1}两只猫")
            if len(cats)==0 and len(unk)==1:
                state[unk[0][0]][unk[0][1]]=C; changed=True; log(f"行{r+1}唯一候选->猫")
        for c in range(N):
            unk=[(r,c) for r in range(N) if state[r][c]==U]
            cats=[(r,c) for r in range(N) if state[r][c]==C]
            if len(cats)==1:
                for r in range(N):
                    if state[r][c]==U:
                        state[r][c]=E; changed=True; log(f"列{c+1}已有猫 -> 其余({r+1},{c+1})空")
            elif len(cats)>1:
                raise Exception(f"列{c+1}两只猫")
            if len(cats)==0 and len(unk)==1:
                state[unk[0][0]][unk[0][1]]=C; changed=True; log(f"列{c+1}唯一候选->猫")
        # P1 color single-candidate & cat->others empty
        for col,cells in cells_of.items():
            unk=[(r,c) for (r,c) in cells if state[r][c]==U]
            cats=[(r,c) for (r,c) in cells if state[r][c]==C]
            if len(cats)==1:
                for (r,c) in cells:
                    if state[r][c]==U:
                        state[r][c]=E; changed=True; log(f"颜色{col}已有猫 -> ({r+1},{c+1})空")
            elif len(cats)>1:
                raise Exception(f"颜色{col}两只猫")
            if len(cats)==0 and len(unk)==1:
                state[unk[0][0]][unk[0][1]]=C; changed=True; log(f"颜色{col}唯一候选->猫")
        # P3 cat -> neighbors empty
        for r in range(N):
            for c in range(N):
                if state[r][c]==C:
                    for nr,nc in neighbors(r,c):
                        if state[nr][nc]==U:
                            state[nr][nc]=E; changed=True; log(f"({r+1},{c+1})猫 -> 邻格({nr+1},{nc+1})空")
        # P5 技巧3: 行/列剩余候选全为同一颜色 -> 该颜色猫在此行/列 -> 其余该颜色格空
        for r in range(N):
            unk=[(r,c) for c in range(N) if state[r][c]==U]
            cats=[(r,c) for c in range(N) if state[r][c]==C]
            if len(cats)==0 and len(unk)>=2:
                cols=set(grid[r][c] for (rr,c) in unk for rr in [r])
                cols={grid[r][c] for (rr,c) in unk}
                if len(cols)==1:
                    x=cols.pop()
                    for (rr,cc) in cells_of[x]:
                        if rr!=r and state[rr][cc]==U:
                            state[rr][cc]=E; changed=True; log(f"行{r+1}候选全为{x} -> 该颜色在其他行({rr+1},{cc+1})空")
        for c in range(N):
            unk=[(r,c) for r in range(N) if state[r][c]==U]
            cats=[(r,c) for r in range(N) if state[r][c]==C]
            if len(cats)==0 and len(unk)>=2:
                cols={grid[r][c] for (rr,cc) in unk}
                if len(cols)==1:
                    x=cols.pop()
                    for (rr,cc) in cells_of[x]:
                        if cc!=c and state[rr][cc]==U:
                            state[rr][cc]=E; changed=True; log(f"列{c+1}候选全为{x} -> 该颜色在其他列({rr+1},{cc+1})空")
        # P6 技巧2: 某颜色所有候选只在一行/列 -> 该行/列非此颜色格空
        for col,cells in cells_of.items():
            unk=[(rc) for rc in cells if state[rc[0]][rc[1]]==U]
            if len(unk)==0: continue
            rows=set(rc[0] for rc in unk); cl=set(rc[1] for rc in unk)
            if len(rows)==1 and len(cl)>1:
                r=rows.pop()
                for c in range(N):
                    if state[r][c]==U and grid[r][c]!=col:
                        state[r][c]=E; changed=True; log(f"颜色{col}只在行{r+1} -> 行{r+1}其他色({r+1},{c+1})空")
            if len(cl)==1 and len(rows)>1:
                c=cl.pop()
                for r in range(N):
                    if state[r][c]==U and grid[r][c]!=col:
                        state[r][c]=E; changed=True; log(f"颜色{col}只在列{c+1} -> 列{c+1}其他色({r+1},{c+1})空")

propagate()
print("==== 演绎结果 ====")
for r in range(N):
    print(' '.join({U:'?',C:'猫',E:'空'}[state[r][c]] for c in range(N)))
print("cats:", sorted([(r,c) for r in range(N) for c in range(N) if state[r][c]==C]))
print("未定格数:", sum(1 for r in range(N) for c in range(N) if state[r][c]==U))
print("\n=== 推理步骤(前若干) ===")
for s in steps[:40]:
    print(" ", s)
