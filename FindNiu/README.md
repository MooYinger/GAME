# FindNiu · 找猫谜题求解器
B站小游戏“数独爱消消”本地代码解题[Bilibili mini-game 'Sudoku Love Eliminate' local code solving]
「找猫」关卡截图 → 自动识别棋盘 → 求解 → **答案 + 分步推理过程**同屏呈现。

项目分两个文件夹：

- **`app/`** —— 图形界面**源码**（在本机 Python 环境运行），含本地依赖清单 `依赖.txt`；
- **`exe/`** —— **打包好的可移植程序**，别人**只下载 `exe/` 这一个文件夹**就能在另一台 Windows 电脑直接双击运行，无需装 Python。

其余（`findniu.py` 求解内核、`cat.png`、示例图、`规则.md`、`应用大体样子.pptx`）保持不变。

> 本目录是 [GAME](../README.md) 仓库下的一个项目；仓库根的 `.gitignore` 已排除 `__pycache__/`、PyInstaller 中间产物与 `exe/数据/`（运行时自动生成的结果图/缓存/历史），克隆后照常工作。

---

## 一、快速开始

### 方式 A：直接用打包好的程序（`exe/`，推荐）

```
exe/FindNiu.exe        ← 双击运行
```

- 把 **整个 `exe/` 文件夹**（含 `_internal/`）拷到任意 64 位 Windows 机器即可，**不要只拷 exe**。
- 首次运行会在 `exe/` 内自动建 `数据/` 存放结果图与历史；换机/移动不影响。
- 目标机要求：Windows 10/11 x64。一般无需额外运行库（PySide6 自带）；
  若个别精简系统报缺 `VCRUNTIME140.dll`，装一下 *Visual C++ 2015-2022 运行库* 即可。

### 方式 B：源码运行（`app/`，需 Python 3.x）

```bash
cd app
pip install -r 依赖.txt        # PySide6 numpy Pillow scipy
pythonw main.py                # 或双击 run.bat；python main.py 可看控制台
```

### 自检（无界面，验证依赖与内核是否就绪）

```bash
"exe/FindNiu.exe" --selftest          # 打包版
cd app && python main.py --selftest   # 源码版
```
成功打印/写入 `数据/selftest.log`：`SELFTEST_OK: 7x7 7 只猫 1 解 …`。

---

## 二、怎么用（界面）

界面为**三栏同时呈现**（按 `应用大体样子.pptx` 的分屏）：

| 左：**答案区** | 中：**解题区** | 右：**上传区** |
|---|---|---|
| 载入即给出最终答案：棋盘规格、猫数、解是否唯一、全部猫位坐标、标注结果图 | 棋盘预览按时间线逐步渲染 + 当前步说明 + 进度条 + 上一步/下一步/自动 | 拖入/选择/路径输入 + 「历史」列表（每次载入都留档，可点重放） |

- **输入（只接受图片）**：把截图**拖入**窗口任意处 · 截图后 **Ctrl+V** · 点上传区**选文件** · 或在输入框**粘贴路径回车**。
- **分步**：每点一次「下一步」或按一下**空格**推进一步（←/→ 前后，`End` 跳到答案，▶ 自动播放）。
- 支持 `PNG · JPG · BMP · WEBP · GIF · TIFF`。

---

## 三、文件结构

```
FindNiu/
├─ README.md            本文件
├─ 规则.md              找猫游戏规则 + 本次需求原文
├─ 应用大体样子.pptx    界面布局参考（三栏分屏）
├─ 第15关.jpg           示例关卡截图（真实题面）
├─ findniu.py           ★求解内核（检测棋盘→取色→演绎+回溯求解→标注）
├─ cat.png              标注时贴到猫格上的猫头像
├─ output/              早期命令行跑出的标注图（历史遗留，可删）
├─ tmp/                 开发期脚本/图片（可删）
│
├─ app/                 ★源码：本地图形界面 + 打包脚本
│  ├─ main.py           PySide6 界面：三栏、输入、分步演示、历史、状态栏、--selftest
│  ├─ engine.py         封装内核：加载/降采样→analyze→build_timeline→render/final_overlay
│  ├─ paths.py          兼容「源码运行」与「打包运行」的路径解析
│  ├─ history_store.py  输出唯一命名（永不覆盖）+ sha256 去重 + history.json 索引
│  ├─ theme.py          配色与 QSS 样式
│  ├─ build.py          PyInstaller 一键打包（onedir + 窗口模式），产物搬到 ../exe
│  ├─ 依赖.txt          本地运行依赖清单（PySide6/numpy/Pillow/scipy）
│  ├─ run.bat           源码方式启动（pythonw main.py）
│  ├─ app.ico           由 cat.png 生成的程序图标
│  └─ README.md         app 目录说明
│
└─ exe/                 ★可移植产物：拷贝此文件夹即可在别的电脑直接运行
   ├─ FindNiu.exe       运行入口（双击）
   ├─ _internal/        依赖与资源（Python 运行时、Qt、numpy、scipy、随包的 findniu.py / cat.png / 第15关.jpg）
   └─ 数据/             运行时自动创建：outputs/（结果图·永不覆盖）、.cache/（原图缓存）、history.json
```

> 说明：`app/` 与 `exe/` 相互独立——别人只需 `exe/`；要改代码/重新打包才需要 `app/`。

---

## 四、各文件内容要点

- **`findniu.py`（内核，算法未改动）**：`detect_grid` 用颜色饱和度掩码+连通域定位 N×N 棋盘并投影数格；`extract_colors`/`cluster_palette` 逐格采样（自动剔除白色 X）并聚类调色板；`deduce` 按「基本规则+进阶技巧」做带优先级循环演绎并记录每步；`all_solutions` 回溯求所有满足约束的解，恒有猫=猫、恒无猫=空；`overlay` 贴猫头、画 × 出标注图。
- **`engine.py`**：把内核 `steps` + 唯一解锁定猫位 + 识别步串成**时间线**，提供 `render()`（逐步累积+高亮当前格）与 `final_overlay()`。对「检测不到/无解」抛 `FindNiuError` 供界面提示。**顶层强制 `import scipy.ndimage`** 保证打包后连通域检测可用。
- **`paths.py`**：区分源码/冻结态定位 `findniu.py`、`cat.png`；可写数据目录在打包态落到 exe 同级 `数据/`。
- **`history_store.py`**：结果名 `findniu_<原名>_<时间戳>.png`，冲突自动加序号，**绝不覆盖**；按图片 sha256 去重；历史元数据存 `history.json`。
- **`build.py`**：生成 `app.ico` → 调 PyInstaller（onedir/windowed，排除多余 Qt 绑定与无关大依赖）→ 把产物移动到 `../exe`。

---

## 五、防蠢与保护

| 情形 | 处理 |
|---|---|
| 非图片文件 | 按魔数 + 扩展名拒绝，提示「仅支持图片类型」 |
| 检测不到棋盘 / 尺寸异常 | 明确提示重传，不产出结果 |
| 无满足规则的解 | 提示「暂不支持该题面」 |
| 重复题面 | sha256 去重，直接复用上次结果 |
| 超大图 | 等比降采样，避免卡顿 |
| 输出 | **永不覆盖**（唯一命名 + 冲突加序号），集中在 `数据/outputs` |

---

## 六、重新打包（更新 `exe/`）

在 `app/` 下（需已装 PyInstaller，见 `依赖.txt` 末尾注释）：

```bash
cd app
pip install pyinstaller
python build.py            # 产物自动覆盖到 ../exe
```

> Anaconda 等装了多个 Qt 绑定/重型库的环境，`build.py` 已内置 `--exclude-module` 名单处理；
> 若新增依赖，按需调整其中 `EXCLUDES` / `HIDDEN`。

---

## 说明

PPT 与部分示例图是「找出数字」题材，但 `findniu.py` 与 `规则.md` 的真实内核是**找猫**谜题，
故本程序按**找猫**求解器实现，仅借用 PPT 的三栏版式与审美；求解内核原样复用。
