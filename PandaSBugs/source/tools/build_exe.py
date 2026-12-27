# -*- coding: utf-8 -*-
"""把源码版打包成免安装的 Windows exe（输出到 exe/）。

为什么不在当前环境直接打包：
  Anaconda 自带的 numpy 依赖 MKL，PyInstaller 会连带把 ~400MB 的 mkl_*.dll
  打进包里（实测 481MB）。PyPI 版 numpy 用 OpenBLAS，整个包只有 ~79MB。
  所以这里先建一个干净的 venv（只装 PyPI 包）再打包。

用法：  python source/tools/build_exe.py
产物：  exe/onedir/PandaCrashBugs/PandaCrashBugs.exe   文件夹版，启动快
        exe/onefile/PandaCrashBugs.exe                单文件版，便于分发
        两者都无需目标电脑安装任何环境，资源（image/、music/）已打进包里。
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)                       # source/
ROOT = os.path.dirname(SRC)                       # 项目根
VENV = os.path.join(ROOT, "build", "venv")
PY = os.path.join(VENV, "Scripts", "python.exe")

PKGS = ["pygame", "numpy", "pyinstaller"]

# 打包时排除用不到的重型库，避免无谓膨胀
EXCLUDES = ["tkinter", "matplotlib", "scipy", "pandas", "PIL", "setuptools"]


def run(cmd, **kw):
    print(">", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def ensure_venv():
    if not os.path.exists(PY):
        print("创建干净打包环境:", VENV)
        run([sys.executable, "-m", "venv", VENV])
        run([PY, "-m", "pip", "install", "--quiet", "--upgrade", "pip"])
        run([PY, "-m", "pip", "install", "--quiet"] + PKGS)
    return PY


def build(py, mode, dist):
    """mode: 'onedir' 或 'onefile'"""
    cmd = [
        py, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--windowed",                       # 游戏不需要控制台窗口
        "--name", "PandaCrashBugs",
        "--add-data", os.path.join(SRC, "image") + ";image",
        "--add-data", os.path.join(SRC, "music") + ";music",
        "--distpath", os.path.join(ROOT, "exe", dist),
        "--workpath", os.path.join(ROOT, "build", mode + "-work"),
        "--specpath", os.path.join(ROOT, "build"),
    ]
    if mode == "onefile":
        cmd.append("--onefile")
    for m in EXCLUDES:
        cmd += ["--exclude-module", m]
    cmd.append("PandaCrashBugs.py")
    run(cmd, cwd=SRC)


def main():
    py = ensure_venv()
    for mode, dist in (("onedir", "onedir"), ("onefile", "onefile")):
        print("\n=== 打包 %s ===" % mode)
        build(py, mode, dist)

    print("\n完成：")
    print("  exe/onedir/PandaCrashBugs/PandaCrashBugs.exe   （整个文件夹一起拷走）")
    print("  exe/onefile/PandaCrashBugs.exe                 （单文件，直接拷走）")


if __name__ == "__main__":
    main()
