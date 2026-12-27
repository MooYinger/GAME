# -*- coding: utf-8 -*-
"""把源码版素材导出成网页版可直接使用的资源（输出到 web/assets/）。

为什么需要这一步：
  源码版的熊猫手脚摆动是运行时用 numpy 逐像素切图、再旋转合成出来的。
  浏览器里从 file:// 加载图片会把 canvas 标记为「跨源污染」，getImageData
  会直接抛异常，所以网页版不在浏览器里做像素级切图，而是由这里把 16 帧
  摆动动画预渲染成雪碧图，网页端只负责贴图。

用法：  python source/tools/export_web_assets.py
"""
import os
import sys
import math

os.environ.setdefault("SDL_AUDIODRIVER", "dummy")   # 导出时不要出声

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)                 # source/
ROOT = os.path.dirname(SRC)                 # 项目根
OUT = os.path.join(ROOT, "web", "assets")

sys.path.insert(0, SRC)
import pygame                                # noqa: E402
from PIL import Image                        # noqa: E402

import PandaCrashBugs as game                # noqa: E402  导入即完成素材预加载

SCALE = 2                                    # 网页端 canvas 用 2 倍后备缓冲
FRAME = (game.PANDA_SIZE[0] * SCALE, game.PANDA_SIZE[1] * SCALE)   # 300x300
BUG = (game.BUG_SIZE[0] * SCALE, game.BUG_SIZE[1] * SCALE)         # 200x200
BG = (1000 * SCALE, 600 * SCALE)                                   # 2000x1200

N = game.PANDA_ANIM_N                        # 16 帧
COLS = 4
ROWS = (N + COLS - 1) // COLS


def save_frames_sheet(frames, name):
    """把 N 帧拼成 COLS x ROWS 的雪碧图。"""
    fw, fh = FRAME
    sheet = pygame.Surface((COLS * fw, ROWS * fh), pygame.SRCALPHA)
    for i, f in enumerate(frames):
        sheet.blit(f, ((i % COLS) * fw, (i // COLS) * fh))
    path = os.path.join(OUT, name)
    pygame.image.save(sheet, path)
    print("  %-22s %dx%d  %d 帧" % (name, sheet.get_width(), sheet.get_height(), N))


def save_scaled_png(src_rel, size, name):
    src = pygame.image.load(game.asset(src_rel)).convert_alpha()
    pygame.image.save(pygame.transform.smoothscale(src, size),
                      os.path.join(OUT, name))
    print("  %-22s %dx%d" % (name, size[0], size[1]))


def save_jpg(src_rel, size, name, quality=85):
    im = Image.open(game.asset(src_rel)).convert("RGB").resize(size, Image.LANCZOS)
    im.save(os.path.join(OUT, name), quality=quality, optimize=True)
    print("  %-22s %dx%d" % (name, size[0], size[1]))


def main():
    os.makedirs(OUT, exist_ok=True)
    print("导出到 %s" % OUT)

    # 熊猫摆动雪碧图（帧序与源码版一致：4 列一行，共 16 帧）
    for d in ("right", "left"):
        frames = game._build_panda_frames(
            "image/panda%s.png" % d, game.LIMB_CFG[d], FRAME)
        save_frames_sheet(frames, "panda_%s.png" % d)

    save_scaled_png("image/pandafall.png", FRAME, "panda_fall.png")

    for color in ("red", "green", "blue"):
        for side in ("left", "right"):
            save_scaled_png("image/%sbug%s.png" % (color, side), BUG,
                            "bug_%s_%s.png" % (color, side))

    save_jpg("image/bgp.jpg", BG, "bg.jpg")
    save_jpg("image/竹林背景.jpg", BG, "menu_bg.jpg")

    for m in ("bg.mp3", "money.mp3", "updown.mp3", "leftright.mp3"):
        data = open(game.asset("music/" + m), "rb").read()
        open(os.path.join(OUT, m), "wb").write(data)
        print("  %-22s %.1f MB" % (m, len(data) / 1048576))

    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print("完成，共 %.1f MB" % (total / 1048576))


if __name__ == "__main__":
    main()
