# -*- coding: utf-8 -*-
"""build.py —— 一键打包成可移植 exe（PyInstaller onedir + 窗口模式）

用法：  python build.py
产物：  ../exe/  —— 整个 exe 文件夹拷到任意 Windows x64 机器，双击 FindNiu.exe 即可运行，
        目标机无需安装 Python。运行时数据写入 exe 同级的「数据」文件夹。
"""
import os
import shutil
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))     # .../FindNiu/app
ROOT = os.path.dirname(HERE)                            # .../FindNiu
DIST = os.path.join(HERE, "dist")                       # 打包临时输出
WORK = os.path.join(HERE, "build")
SPEC = os.path.join(HERE, "build")
OUT = os.path.join(ROOT, "exe")                         # 最终可移植产物目录
NAME = "FindNiu"


def make_icon():
    src = os.path.join(ROOT, "cat.png")
    ico = os.path.join(HERE, "app.ico")
    im = Image.open(src).convert("RGBA")
    im.thumbnail((256, 256), Image.LANCZOS)
    im.save(ico, sizes=[(16, 16), (32, 32), (48, 48), (64, 64),
                        (128, 128), (256, 256)])
    return ico


def main():
    import PyInstaller  # noqa: F401  确保已安装
    icon = make_icon()

    def d(name):        # --add-data 源路径
        return "%s%s%s" % (os.path.join(ROOT, name), os.pathsep, ".")

    # 只保留 PySide6；排除其它 Qt 绑定与未被使用的大型栈（含拖入的 torch），
    # 既修复“多 Qt 绑定”冲突，又瘦身产物。刻意保留 scipy 导入链所需模块。
    EXCLUDES = [
        "PyQt5", "PyQt6", "PySide2", "PySide6.QtChart",
        "tkinter", "_tkinter", "matplotlib",
        "IPython", "zmq", "pandas", "notebook",
        "torch", "torchvision", "torchaudio", "numba", "llvmlite",
        "sklearn", "seaborn", "statsmodels", "sympy", "dask",
        "distributed", "tensorflow", "tensorboard", "cv2", "open3d",
        "pytest",
    ]
    HIDDEN = ["scipy", "scipy.ndimage", "scipy.ndimage._ni_label",
              "scipy.ndimage._nd_image", "findniu"]
    ex, hid = [], []
    for m in EXCLUDES:
        ex += ["--exclude-module", m]
    for m in HIDDEN:
        hid += ["--hidden-import", m]

    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed", "--onedir",
        "--name", NAME,
        "--icon", icon,
        "--paths", ROOT,
        "--add-data", d("findniu.py"),
        "--add-data", d("cat.png"),
        "--add-data", d("第15关.jpg"),
        "--distpath", DIST,
        "--workpath", WORK,
        "--specpath", SPEC,
    ] + ex + hid + [os.path.join(HERE, "main.py")]
    print("$", " ".join(cmd))
    subprocess.run(cmd, check=True)

    # 把临时产物 app/dist/FindNiu 移动到最终目录 ../exe
    built = os.path.join(DIST, NAME)
    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    shutil.move(built, OUT)
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.rmtree(WORK, ignore_errors=True)
    print("\n打包完成：", os.path.join(OUT, NAME + ".exe"))


if __name__ == "__main__":
    main()
