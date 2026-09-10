# -*- coding: utf-8 -*-
"""engine.py —— 找猫求解内核封装

负责：图片加载/降采样、调用同目录上一级的 findniu.py 内核做「检测棋盘→取色→
求解→分步演绎」，并把结果整理成 UI 可用的「时间线 + 分步渲染图」。
本模块不依赖 Qt，纯 PIL/numpy，便于单独测试。
"""
import io

import numpy as np
from PIL import Image, ImageDraw

# 顶层强制导入 scipy.ndimage：保证 PyInstaller 完整收集内核依赖，
# 并让 findniu.detect_grid 里的惰性 `from scipy import ndimage` 命中缓存、
# 不再走 except 回退分支（回退会给出错误棋盘 → 求解失败）。
try:
    import scipy.ndimage  # noqa: F401
    HAVE_SCIPY, SCIPY_ERR = True, None
except Exception as _e:
    HAVE_SCIPY, SCIPY_ERR = False, repr(_e)

import paths                                # 先导入：把内核候选目录加入 sys.path

import findniu as _fn                        # 复用原始算法内核（不改一行）

CAT, EMP = _fn.CAT, _fn.EMP

# 允许的位图图片格式（防蠢：只接受图片类型输入）
IMAGE_EXTS = {"png", "jpg", "jpeg", "bmp", "webp", "gif", "tif", "tiff"}
_MAGIC = [
    (b"\x89PNG\r\n\x1a\n", "png"),
    (b"\xff\xd8\xff", "jpeg"),
    (b"GIF8", "gif"),
    (b"BM", "bmp"),
]


class FindNiuError(Exception):
    """可预期的、面向用户的友好错误（未检出 / 非棋盘 / 无解 等）。"""
    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code      # 'not_image' | 'detect' | 'solve'
        self.msg = msg


# ---------- 图片加载与类型校验 ----------

def sniff_image(raw):
    """按魔数判断是否位图图片，返回格式名或 None。"""
    if not raw or len(raw) < 12:
        return None
    for sig, name in _MAGIC:
        if raw.startswith(sig):
            return name
    if raw[0:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "webp"
    if raw[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    return None


def load_image(src, max_dim=1400):
    """src 可为 bytes / 路径 / PIL.Image。返回 (PIL.RGB, scale)。过大则等比降采样。"""
    if isinstance(src, (bytes, bytearray)):
        img = Image.open(io.BytesIO(bytes(src)))
    elif isinstance(src, Image.Image):
        img = src
    elif isinstance(src, str):
        img = Image.open(src)
    else:
        raise FindNiuError("not_image", "无法读取的图片对象")
    img = img.convert("RGB")
    w, h = img.size
    scale = 1.0
    if max(w, h) > max_dim:
        scale = max_dim / max(w, h)
        img = img.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.LANCZOS)
    return img, scale


# ---------- 求解 ----------

_CAT_IMG = None
def cat_image():
    """加载猫头像（打包态从 bundle 目录、源码态从 FindNiu/ 找 cat.png），缓存一次。"""
    global _CAT_IMG
    if _CAT_IMG is None:
        _CAT_IMG = Image.open(paths.kernel_file("cat.png")).convert("RGBA")
    return _CAT_IMG


def analyze(src):
    """跑完整内核流程，返回结果 dict；失败抛 FindNiuError。"""
    if not HAVE_SCIPY:
        raise FindNiuError(
            "detect", "运行环境缺少 scipy.ndimage，无法可靠检测棋盘（请重装 scipy 或重新打包）")
    img, scale = load_image(src)
    a = np.asarray(img).astype(np.int32)

    try:
        n, x0, x1, y0, y1 = _fn.detect_grid(a)
    except Exception as e:
        raise FindNiuError("detect", "未能检测到彩色棋盘，请上传清晰的整张关卡截图") from e
    if n < 3 or (x1 - x0) < n * 6:
        raise FindNiuError("detect", "棋盘尺寸异常（检测到 %d 格），请重传完整关卡图" % n)

    rgb = _fn.extract_colors(a, n, x0, x1, y0, y1)
    palette, idgrid = _fn.cluster_palette(rgb)
    if len(palette) < 3:
        raise FindNiuError("detect", "识别到的颜色种类过少，判断这不是找猫棋盘")

    try:
        res = _fn.solve(idgrid)
    except Exception as e:
        raise FindNiuError("solve", "该棋盘无满足规则的解，可能识别有误或不是找猫题") from e

    sols = res["solutions"]
    if not sols:
        raise FindNiuError("solve", "未找到符合规则的解，暂不支持该题面")

    cats = [(r, c) for r in range(n) for c in range(n) if res["cat_in_all"][r][c]]
    emps = [(r, c) for r in range(n) for c in range(n) if res["emp_in_all"][r][c]]
    if not cats:
        raise FindNiuError("solve", "无法确定猫的位置，暂不支持该题面")

    return {
        "img": img, "n": n, "bbox": (x0, x1, y0, y1), "palette": palette,
        "idgrid": idgrid, "n_solutions": len(sols), "cats": cats, "emps": emps,
        "steps": res["steps"], "cat_in_all": res["cat_in_all"],
        "emp_in_all": res["emp_in_all"], "scale": scale,
    }


# ---------- 分步时间线 ----------

def build_timeline(data):
    """把「识别→逐步演绎→锁定猫→最终答案」串成一条时间线（list[dict]）。"""
    n = data["n"]
    tl = [{
        "kind": "detect", "mark": None,
        "title": "识别棋盘",
        "text": "检测到 %d×%d 棋盘，共 %d 种颜色" % (n, n, len(data["palette"])),
    }]
    catset = set()
    for (r, c, val, why) in data["steps"]:
        if val == CAT:
            catset.add((r, c))
        tl.append({
            "kind": "cat" if val == CAT else "empty", "mark": (r, c, val),
            "title": "标记为猫" if val == CAT else "标记为空",
            "text": "(%d,%d) %s · 依据：%s" % (r + 1, c + 1,
                     "猫" if val == CAT else "空", why),
        })
    for (r, c) in data["cats"]:
        if (r, c) not in catset:
            tl.append({
                "kind": "cat", "mark": (r, c, CAT),
                "title": "锁定猫位",
                "text": "(%d,%d) 由唯一解确定为猫" % (r + 1, c + 1),
            })
    if data["n_solutions"] == 1:
        atext = "最终答案：共 %d 只猫，解唯一。" % len(data["cats"])
    else:
        atext = "最终答案：共 %d 只猫（%d 个解，以下格在所有解中恒定）。" % (
            len(data["cats"]), data["n_solutions"])
    tl.append({"kind": "answer", "mark": None, "title": "最终答案", "text": atext})
    return tl


# ---------- 渲染 ----------

def _geom(bbox, n, r, c):
    x0, x1, y0, y1 = bbox
    cw = (x1 - x0) / n
    ch = (y1 - y0) / n
    return x0 + (c + 0.5) * cw, y0 + (r + 0.5) * ch, cw, ch


def _draw_marks(img, marks, bbox, n):
    d = ImageDraw.Draw(img)
    for (r, c, val) in marks:
        cx, cy, cw, ch = _geom(bbox, n, r, c)
        if val == CAT:
            size = int(min(cw, ch) * 0.86)
            cat = cat_image().copy()
            cat.thumbnail((size, size), Image.LANCZOS)
            img.paste(cat, (int(cx - cat.width / 2), int(cy - cat.height / 2)), cat)
        else:
            s = min(cw, ch) * 0.20
            lw = max(3, int(min(cw, ch) * 0.06))
            d.line([cx - s, cy - s, cx + s, cy + s], fill=(120, 126, 150), width=lw)
            d.line([cx - s, cy + s, cx + s, cy - s], fill=(120, 126, 150), width=lw)


def _ring(img, bbox, n, r, c, color=(108, 92, 231), width=None):
    d = ImageDraw.Draw(img)
    cx, cy, cw, ch = _geom(bbox, n, r, c)
    pad = 0.06
    x0, y0 = cx - cw / 2 + cw * pad, cy - ch / 2 + ch * pad
    x1, y1 = cx + cw / 2 - cw * pad, cy + ch / 2 - ch * pad
    w = width or max(3, int(min(cw, ch) * 0.07))
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(min(cw, ch) * 0.18),
                        outline=color, width=w)


_FINAL_CACHE = {}
def final_overlay(data):
    """最终答案标注图（复用内核 overlay），按 id 缓存。"""
    key = id(data)
    if key not in _FINAL_CACHE:
        _FINAL_CACHE[key] = _fn.overlay(
            data["img"].copy(), data["n"], *data["bbox"],
            data["cat_in_all"], data["emp_in_all"], cat_img=cat_image())
    return _FINAL_CACHE[key].copy()


def render(data, tl, idx):
    """渲染时间线第 idx 步的棋盘图，返回 PIL。"""
    if tl[idx]["kind"] == "answer":
        return final_overlay(data)
    img = data["img"].copy()
    marks = [tl[j]["mark"] for j in range(0, idx + 1) if tl[j].get("mark")]
    _draw_marks(img, marks, data["bbox"], data["n"])
    cur = tl[idx].get("mark")
    if cur:
        _ring(img, data["bbox"], data["n"], cur[0], cur[1])
    return img
