# GAME

个人小游戏 / 趣味项目合集。每个项目占据一个一级子目录，各自独立可运行，互不依赖。

## 项目索引

| 目录 | 项目 | 说明 | 运行方式 |
|---|---|---|---|
| [`FindNiu/`](FindNiu/) | 找猫谜题求解器 | B 站小游戏「数独爱消消」的本地解题工具：关卡截图 → 识别棋盘 → 求解 → 答案 + 分步推理同屏呈现 | 双击 `FindNiu/exe/FindNiu.exe`，或按 [`FindNiu/README.md`](FindNiu/README.md) 用源码运行 |
| [`PandaSBugs/`](PandaSBugs/) | 熊猫坐虫子 · Panda Crash Bugs | 童年手机小游戏复刻：操控熊猫在竹子上换道、俯冲击杀虫子得分，含 Python 源码版、网页版、免安装 exe 版（onedir + onefile） | 双击 `PandaSBugs/web/PandaCrashBugs.html` 用浏览器直接玩，或双击 `PandaSBugs/exe/onefile/PandaCrashBugs.exe`，详见 [`PandaSBugs/README.md`](PandaSBugs/README.md) |

## 约定

- 新增项目 → 新建一级子目录，内含自己的 `README.md`（说明用途、依赖、运行方式），并在上表登记一行。
- 打包成品随仓库发布（如 `FindNiu/exe/`），克隆后即可直接运行；编译中间产物与运行时数据由 [`.gitignore`](.gitignore) 排除。
