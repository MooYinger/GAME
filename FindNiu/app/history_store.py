# -*- coding: utf-8 -*-
"""history_store.py —— 输出保存（永不覆盖）与去重索引

- 结果图统一存到 app/outputs/，文件名带原图名 + 时间戳，绝不覆盖已有文件。
- 按图片内容 sha256 去重：同一张题重复载入时可直接复用上次结果。
- 历史元数据持久化到 app/history.json，重启后仍在侧栏可见。
"""
import hashlib
import json
import os
import time

from PIL import Image

import paths

_HERE = paths.DATA_DIR                       # 源码=app/；打包=exe 同级「数据」文件夹
OUTPUT_DIR = os.path.join(_HERE, "outputs")
THUMB_DIR = os.path.join(OUTPUT_DIR, "thumbs")
CACHE_DIR = os.path.join(OUTPUT_DIR, ".cache")
_INDEX_PATH = os.path.join(_HERE, "history.json")


def image_hash(raw):
    return hashlib.sha256(raw).hexdigest()


def make_unique_path(stem, ext="png"):
    """生成一个不与现有文件冲突的绝对输出路径（永不覆盖）。"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    stem = "".join(ch for ch in stem if ch not in '\\/:*?"<>|').strip() or "findniu"
    ts = time.strftime("%Y%m%d-%H%M%S")
    base = "findniu_%s_%s" % (stem[:40], ts)
    path = os.path.join(OUTPUT_DIR, base + "." + ext)
    k = 2
    while os.path.exists(path):
        path = os.path.join(OUTPUT_DIR, "%s_%d.%s" % (base, k, ext))
        k += 1
    return path


class HistoryStore:
    def __init__(self):
        self.records = {}          # hash -> record dict
        self.order = []            # 载入顺序（最新在前）
        self._load()

    def _load(self):
        try:
            with open(_INDEX_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            for rec in data.get("records", []):
                if rec.get("out_path") and not os.path.exists(rec["out_path"]):
                    rec["out_path"] = None
                self.records[rec["hash"]] = rec
                self.order.append(rec["hash"])
        except Exception:
            pass

    def save(self):
        try:
            os.makedirs(_HERE, exist_ok=True)
            with open(_INDEX_PATH, "w", encoding="utf-8") as f:
                json.dump({"records": [self.records[h] for h in self.order]},
                          f, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def get(self, h):
        return self.records.get(h)

    def upsert(self, h, **fields):
        rec = self.records.get(h, {"hash": h})
        rec.update(fields)
        self.records[h] = rec
        if h in self.order:
            self.order.remove(h)
        self.order.insert(0, h)          # 最新置顶
        self.save()
        return rec

    def recent(self, limit=None):
        return [self.records[h] for h in self.order
                if h in self.records][:limit]


def make_thumbnail(src_path, out_path, box=(120, 150)):
    """生成缩略图到 out_path（放 app/outputs/thumbs/），返回绝对路径或 None。"""
    try:
        d = os.path.join(OUTPUT_DIR, "thumbs")
        os.makedirs(d, exist_ok=True)
        im = Image.open(src_path).convert("RGB")
        im.thumbnail(box, Image.LANCZOS)
        p = os.path.join(d, os.path.splitext(os.path.basename(out_path))[0] + "_thumb.png")
        im.save(p)
        return p
    except Exception:
        return None
