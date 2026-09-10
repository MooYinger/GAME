# -*- coding: utf-8 -*-
"""paths.py —— 兼容「源码运行」与「PyInstaller 打包运行」的路径解析

- APP_DIR : 本 app 目录（源码态）；打包态为 exe 同级目录（用于放置内核资源）。
- DATA_DIR: 可写数据根（outputs/、history.json 等）。源码态 = APP_DIR；
            打包态 = exe 同级的「数据」文件夹，避免写进只读的临时解包目录。
- KERNEL_DIR: 含 findniu.py / cat.png 的目录候选（按顺序探测）。
"""
import os
import sys

FROZEN = getattr(sys, "frozen", False)


def _exe_dir():
    return os.path.dirname(os.path.abspath(sys.executable))


def _meipass():
    return getattr(sys, "_MEIPASS", None)


if FROZEN:
    APP_DIR = _exe_dir()
    DATA_DIR = os.path.join(APP_DIR, "数据")
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))   # .../FindNiu/app
    DATA_DIR = APP_DIR

# findniu.py / cat.png 的候选目录：打包时随 exe 分发；源码时在上一级 FindNiu/
KERNEL_CANDIDATES = []
if FROZEN:
    mp = _meipass()
    if mp:
        KERNEL_CANDIDATES.append(mp)                 # 单文件解包目录
        KERNEL_CANDIDATES.append(os.path.join(mp, "kernel"))
    KERNEL_CANDIDATES.append(os.path.join(APP_DIR, "kernel"))
    KERNEL_CANDIDATES.append(APP_DIR)
else:
    KERNEL_CANDIDATES.append(os.path.dirname(APP_DIR))  # 源码：../FindNiu
    KERNEL_CANDIDATES.append(APP_DIR)

# 追加 sys.path 供 import findniu 使用
for _d in KERNEL_CANDIDATES:
    if _d and _d not in sys.path:
        sys.path.insert(0, _d)


def kernel_file(name):
    """返回内核资源（findniu.py / cat.png）的真实路径，找不到返回 None。"""
    for d in KERNEL_CANDIDATES:
        p = os.path.join(d, name)
        if d and os.path.exists(p):
            return p
    return None


def ensure_data():
    os.makedirs(DATA_DIR, exist_ok=True)
    return DATA_DIR
