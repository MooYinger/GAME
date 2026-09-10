# -*- coding: utf-8 -*-
"""main.py —— FindNiu 找猫求解器 · 图形界面（三栏：答案区 | 解题区 | 上传区）

运行：  pythonw main.py   （或双击 run.bat）
交互：  拖入 / Ctrl+V 粘贴 / 点击选择 / 输入路径 → 自动检测棋盘求解；
        三栏同时呈现，过程每按空格或点「下一步」推进一步；输出永不覆盖。
"""
import io
import os
import sys
import time

from PIL import Image

from PySide6.QtCore import Qt, QTimer, QBuffer, QIODevice, Signal
from PySide6.QtGui import (QPixmap, QImage, QFont, QAction, QKeySequence)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QLineEdit,
    QFrame, QHBoxLayout, QVBoxLayout, QSizePolicy, QScrollArea,
    QProgressBar, QMessageBox, QFileDialog)

import engine as E
import theme as T
import paths
from history_store import HistoryStore, image_hash, make_unique_path, CACHE_DIR, THUMB_DIR


# ---------- PIL <-> Qt ----------

def pil_to_pixmap(pil):
    im = pil.convert("RGBA")
    data = im.tobytes("raw", "RGBA")
    qimg = QImage(data, im.width, im.height, QImage.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())


def fit_pixmap(pix, size):
    if pix.isNull() or size.width() <= 1 or size.height() <= 1:
        return pix
    return pix.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


# ---------- 上传 / 拖入区 ----------

class DropZone(QFrame):
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("Drop")
        self.setProperty("active", "false")
        self.setAcceptDrops(True)
        self.setMinimumHeight(150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setAlignment(Qt.AlignCenter)
        self.big = QLabel("🐾\n拖入关卡截图\n或点击选择")
        self.big.setObjectName("DropBig")
        self.big.setAlignment(Qt.AlignCenter)
        self.hint = QLabel("Ctrl+V 粘贴 · 支持路径输入")
        self.hint.setObjectName("DropHint")
        self.hint.setAlignment(Qt.AlignCenter)
        self.fmt = QLabel("PNG · JPG · BMP · WEBP · GIF · TIFF")
        self.fmt.setObjectName("DropFmt")
        self.fmt.setAlignment(Qt.AlignCenter)
        for w in (self.big, self.hint, self.fmt):
            lay.addWidget(w)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()

    def set_active(self, on):
        self.setProperty("active", "true" if on else "false")
        self.style().unpolish(self)
        self.style().polish(self)


# ---------- 历史行 ----------

class HistoryRow(QFrame):
    activated = Signal(str)

    def __init__(self, rec, parent=None):
        super().__init__(parent)
        self.hash = rec["hash"]
        self.setObjectName("HistoryRow")
        self.setCursor(Qt.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 8, 10, 8)
        lay.setSpacing(9)

        self.thumb = QLabel()
        self.thumb.setObjectName("HThumb")
        self.thumb.setFixedSize(40, 50)
        self.thumb.setAlignment(Qt.AlignCenter)
        tp = rec.get("thumb")
        if tp and os.path.exists(tp):
            self.thumb.setPixmap(QPixmap(tp).scaled(
                40, 50, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.thumb.setText("🖼")
        lay.addWidget(self.thumb)

        col = QVBoxLayout()
        col.setSpacing(3)
        name = QLabel(rec.get("name") or "未命名")
        name.setObjectName("HName")
        name.setMinimumWidth(0)
        meta = QLabel(self._meta(rec))
        meta.setObjectName("HMeta")
        chip = QLabel(rec.get("status", ""))
        color = T.STATUS_COLORS.get(rec.get("status"), T.MUTED)
        chip.setStyleSheet(
            "background: %s; color: white; font-size: 10px; font-weight: 700;"
            "border-radius: 7px; padding: 2px 7px;" % color)
        chip.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        row2 = QHBoxLayout()
        row2.setContentsMargins(0, 0, 0, 0)
        row2.addWidget(chip)
        row2.addStretch(1)
        col.addWidget(name)
        col.addWidget(meta)
        col.addLayout(row2)
        col.addStretch(1)
        lay.addLayout(col, 1)

    @staticmethod
    def _meta(rec):
        bits = []
        if rec.get("n"):
            bits.append("%d×%d" % (rec["n"], rec["n"]))
        if rec.get("cats") is not None:
            bits.append("%d猫" % len(rec["cats"]))
        bits.append(time.strftime("%m-%d %H:%M",
                    time.localtime(rec.get("ts") or time.time())))
        return " · ".join(bits)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.activated.emit(self.hash)


class HistoryRail(QScrollArea):
    activated = Signal(str)

    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.widget = QWidget()
        self.vbox = QVBoxLayout(self.widget)
        self.vbox.setContentsMargins(2, 2, 6, 2)
        self.vbox.setSpacing(8)
        self.vbox.addStretch(1)
        self.setWidget(self.widget)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.reload()

    def reload(self):
        while self.vbox.count() > 1:
            it = self.vbox.takeAt(0)
            w = it.widget()
            if w:
                w.deleteLater()
        for rec in self.store.recent():
            row = HistoryRow(rec)
            row.activated.connect(self.activated.emit)
            self.vbox.insertWidget(self.vbox.count() - 1, row)

    def mark_selected(self, h):
        for i in range(self.vbox.count()):
            w = self.vbox.itemAt(i).widget()
            if isinstance(w, HistoryRow):
                w.setProperty("selected", "true" if w.hash == h else "false")
                w.style().unpolish(w)
                w.style().polish(w)


# ---------- 主窗 ----------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FindNiu · 找猫谜题求解器")
        self.resize(1320, 820)
        self.setMinimumSize(1160, 720)
        self.setAcceptDrops(True)

        self.store = HistoryStore()
        self.data = None
        self.tl = None
        self.idx = 0
        self.cur_hash = None
        self._out_path = None
        self._auto = False
        self._busy = False

        self._build_ui()
        self._build_shortcuts()
        self._set_controls_enabled(False)

        self.auto_timer = QTimer(self, interval=650)
        self.auto_timer.timeout.connect(self._auto_tick)
        self.clock_timer = QTimer(self, interval=20000)
        self.clock_timer.timeout.connect(self._refresh_status_clock)
        self.clock_timer.start()
        self._refresh_status_clock()

    # ---------- 面板工厂 ----------
    def _panel(self, title):
        frame = QFrame()
        frame.setObjectName("Panel")
        v = QVBoxLayout(frame)
        v.setContentsMargins(16, 16, 16, 16)
        v.setSpacing(12)
        head = QLabel(title)
        head.setObjectName("PanelHead")
        head.setAlignment(Qt.AlignCenter)
        v.addWidget(head)
        return frame, v

    # ---------- UI ----------
    def _build_ui(self):
        root = QWidget()
        root.setObjectName("Root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(16, 14, 16, 0)
        outer.setSpacing(10)

        # 极窄顶栏（品牌 + 提示）
        topbar = QHBoxLayout()
        brand = QLabel("🐱 FindNiu · 找猫谜题求解器")
        brand.setStyleSheet("font-size:15px;font-weight:800;color:%s;" % T.ACCENT)
        tip = QLabel("三栏同时呈现 · 拖入/粘贴/Ctrl+V · 空格下一步 · 输出永不覆盖")
        tip.setStyleSheet("font-size:12px;color:%s;" % T.MUTED)
        topbar.addWidget(brand)
        topbar.addStretch(1)
        topbar.addWidget(tip)
        outer.addLayout(topbar)

        # 三栏外壳
        shell = QFrame()
        shell.setObjectName("Shell")
        body = QHBoxLayout(shell)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(14)
        outer.addWidget(shell, 1)

        # ===== 答案区 =====
        ap, av = self._panel("🎯  答 案 区")
        self.ans_status = QLabel("载入题面后显示答案")
        self.ans_status.setObjectName("EmptyHint")
        self.ans_status.setAlignment(Qt.AlignCenter)
        self.ans_status.setMinimumHeight(46)
        self.ans_status.setWordWrap(True)
        av.addWidget(self.ans_status)

        self.ans_detail = QLabel("")
        self.ans_detail.setObjectName("AnsBig")
        self.ans_detail.setWordWrap(True)
        self.ans_detail.setAlignment(Qt.AlignCenter)
        av.addWidget(self.ans_detail)

        self.ans_cats = QLabel("")
        self.ans_cats.setObjectName("StepText")
        self.ans_cats.setWordWrap(True)
        self.ans_cats.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        av.addWidget(self.ans_cats)

        self.ans_thumb = QLabel()
        self.ans_thumb.setObjectName("Inner")
        self.ans_thumb.setAlignment(Qt.AlignCenter)
        self.ans_thumb.setMinimumHeight(160)
        self.ans_thumb.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        av.addWidget(self.ans_thumb, 1)

        self.btn_result = QPushButton("📂 打开结果图")
        self.btn_result.setEnabled(False)
        self.btn_result.setFocusPolicy(Qt.NoFocus)
        self.btn_result.clicked.connect(self.open_result)
        av.addWidget(self.btn_result)
        body.addWidget(ap, 10)

        # ===== 解题区 =====
        sp, sv = self._panel("🧩  解 题 区")
        self.preview = QLabel("等待题面…")
        self.preview.setObjectName("Preview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.preview.setMinimumSize(240, 300)
        sv.addWidget(self.preview, 1)

        badge_row = QHBoxLayout()
        self.step_badge = QLabel("就绪")
        self.step_badge.setObjectName("StepBadge")
        self.step_counter = QLabel("")
        self.step_counter.setObjectName("StepCounter")
        badge_row.addWidget(self.step_badge)
        badge_row.addStretch(1)
        badge_row.addWidget(self.step_counter)
        sv.addLayout(badge_row)

        self.step_text = QLabel("在右侧「上传区」拖入或粘贴一张找猫关卡截图开始。")
        self.step_text.setObjectName("StepText")
        self.step_text.setWordWrap(True)
        self.step_text.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.step_text.setMinimumHeight(52)
        sv.addWidget(self.step_text)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(6)
        self.progress.setStyleSheet(
            "QProgressBar{background:%s;border:none;border-radius:3px;}"
            "QProgressBar::chunk{background:%s;border-radius:3px;}" % (T.LINE, T.ACCENT))
        sv.addWidget(self.progress)

        nav = QHBoxLayout()
        nav.setSpacing(8)
        self.btn_prev = QPushButton("◀ 上一步")
        self.btn_prev.clicked.connect(self.prev_step)
        self.btn_next = QPushButton("下一步 ▶")
        self.btn_next.setObjectName("Primary")
        self.btn_next.clicked.connect(self.next_step)
        self.btn_auto = QPushButton("▶ 自动")
        self.btn_auto.setCheckable(True)
        self.btn_auto.toggled.connect(self.toggle_auto)
        for b in (self.btn_prev, self.btn_next, self.btn_auto):
            b.setFocusPolicy(Qt.NoFocus)
        nav.addWidget(self.btn_prev)
        nav.addWidget(self.btn_next, 1)
        nav.addWidget(self.btn_auto)
        sv.addLayout(nav)
        body.addWidget(sp, 13)

        # ===== 上传区 =====
        up, uv = self._panel("⬆  上 传 区")
        self.drop = DropZone()
        self.drop.clicked.connect(self.choose_file)
        uv.addWidget(self.drop, 3)

        pathbar = QHBoxLayout()
        pathbar.setSpacing(8)
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("粘贴图片路径后回车")
        self.path_edit.returnPressed.connect(self.load_from_path)
        open_btn = QPushButton("选择")
        open_btn.setObjectName("Ghost")
        open_btn.setFocusPolicy(Qt.NoFocus)
        open_btn.clicked.connect(self.choose_file)
        pathbar.addWidget(self.path_edit, 1)
        pathbar.addWidget(open_btn)
        uv.addLayout(pathbar)

        hist_head = QLabel("历史 · 永不覆盖")
        hist_head.setObjectName("SectionTitle")
        uv.addWidget(hist_head)
        self.rail = HistoryRail(self.store)
        self.rail.activated.connect(self.load_history)
        self.rail.setMinimumHeight(120)
        uv.addWidget(self.rail, 4)

        open_out = QPushButton("打开输出文件夹")
        open_out.setObjectName("Ghost")
        open_out.setFocusPolicy(Qt.NoFocus)
        open_out.clicked.connect(self.open_output_dir)
        uv.addWidget(open_out)
        body.addWidget(up, 11)

        # 状态栏
        bar = QFrame()
        bar.setObjectName("StatusBar")
        bar.setFixedHeight(34)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(18, 0, 18, 0)
        bb = QLabel("FindNiu")
        bb.setObjectName("StatusBrand")
        self.status = QLabel("就绪 · 拖入或粘贴图片开始 · 空格下一步 · 输出永不覆盖")
        self.status.setObjectName("StatusText")
        self.clock = QLabel("")
        self.clock.setObjectName("StatusClock")
        bl.addWidget(bb)
        bl.addSpacing(10)
        bl.addWidget(self.status, 1)
        bl.addWidget(self.clock)
        outer.addWidget(bar)

    def _build_shortcuts(self):
        sc_paste = QAction(self)
        sc_paste.setShortcut(QKeySequence("Ctrl+V"))
        sc_paste.triggered.connect(self.paste_clipboard)
        self.addAction(sc_paste)
        sc_open = QAction(self)
        sc_open.setShortcut(QKeySequence("Ctrl+O"))
        sc_open.triggered.connect(self.choose_file)
        self.addAction(sc_open)

    def _set_controls_enabled(self, on):
        for b in (self.btn_prev, self.btn_next, self.btn_auto):
            b.setEnabled(on)

    # ---------- 输入 ----------
    def choose_file(self):
        exts = " ".join("*." + x for x in sorted(E.IMAGE_EXTS))
        path, _ = QFileDialog.getOpenFileName(
            self, "选择关卡截图", "", "图片 (%s);;所有文件 (*.*)" % exts)
        if path:
            self._try_load_file(path)

    def load_from_path(self):
        p = self.path_edit.text().strip().strip('"')
        if not p:
            return
        if not os.path.isfile(p):
            self._set_status("路径不存在：%s" % p, T.RED)
            return
        self._try_load_file(p)

    def _try_load_file(self, path):
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        if ext and ext not in E.IMAGE_EXTS:
            self._reject_non_image(os.path.basename(path))
            return
        try:
            with open(path, "rb") as f:
                raw = f.read()
        except Exception as e:
            self._set_status("读取失败：%s" % e, T.RED)
            return
        self.submit(raw, os.path.basename(path))

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            self.drop.set_active(True)
            e.acceptProposedAction()

    def dragLeaveEvent(self, e):
        self.drop.set_active(False)

    def dropEvent(self, e):
        self.drop.set_active(False)
        for url in e.mimeData().urls():
            if url.isLocalFile():
                self._try_load_file(url.toLocalFile())
                return
        self._set_status("无法读取拖入的内容", T.RED)

    def paste_clipboard(self):
        mime = QApplication.clipboard().mimeData()
        if mime.hasImage():
            qimg = QApplication.clipboard().image()
            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            qimg.save(buf, "PNG")
            self.submit(bytes(buf.data()), "粘贴图片.png")
        elif mime.hasUrls():
            for u in mime.urls():
                if u.isLocalFile():
                    self._try_load_file(u.toLocalFile())
                    return
            self._set_status("剪贴板中的文件无法读取", T.RED)
        else:
            self._set_status("剪贴板中没有图片（试试 Ctrl+C 复制一张截图）", T.AMBER)

    # ---------- 处理核心 ----------
    def submit(self, raw, name):
        if self._busy:
            return
        self._busy = True
        try:
            self._submit(raw, name)
        finally:
            self._busy = False

    def _submit(self, raw, name):
        h = image_hash(raw)
        if not E.sniff_image(raw):
            self._reject_non_image(name, h)
            return
        prev = self.store.get(h)
        if prev and prev.get("status") == "已求解" and prev.get("out_path") \
                and os.path.exists(prev["out_path"]):
            self._set_status("检测到重复题面 · 复用上次结果", T.MUTED)
            self.load_history(h)
            return
        self._set_status("正在识别棋盘…", T.AMBER)
        try:
            data = E.analyze(raw)
        except E.FindNiuError as err:
            status = {"not_image": "非图片", "detect": "未检出",
                      "solve": "无解"}.get(err.code, "未检出")
            self.store.upsert(h, name=name, status=status, ts=time.time())
            self.rail.reload()
            self._set_status(err.msg, T.RED)
            QMessageBox.warning(self, "无法求解", err.msg)
            return
        except Exception as err:
            self.store.upsert(h, name=name, status="未检出", ts=time.time())
            self.rail.reload()
            self._set_status("处理出错：%s" % err, T.RED)
            return

        tl = E.build_timeline(data)
        out_path = make_unique_path(os.path.splitext(name)[0])
        E.final_overlay(data).save(out_path)
        os.makedirs(CACHE_DIR, exist_ok=True)
        cache = os.path.join(CACHE_DIR, h + ".png")
        if not os.path.exists(cache):
            with open(cache, "wb") as f:
                f.write(raw)
        thumb = self._make_thumb(data["img"], h)
        self.store.upsert(
            h, name=name, status="已求解", n=data["n"], cats=data["cats"],
            out_path=out_path, thumb=thumb, ts=time.time(), raw=cache)
        self.rail.reload()
        self._display(data, tl, h)
        self._set_status("已求解：%d×%d · %d 只猫 · 结果已存 %s" % (
            data["n"], data["n"], len(data["cats"]), os.path.basename(out_path)),
            T.GREEN)

    def _reject_non_image(self, name, h=None):
        self._set_status("仅支持图片类型（PNG/JPG/BMP/WEBP/GIF/TIFF）", T.RED)
        key = h or image_hash(("nonimg:" + name).encode())
        self.store.upsert(key, name=name, status="非图片", ts=time.time())
        self.rail.reload()

    def _make_thumb(self, img, h):
        os.makedirs(THUMB_DIR, exist_ok=True)
        p = os.path.join(THUMB_DIR, h + "_thumb.png")
        try:
            t = img.copy()
            t.thumbnail((92, 120), Image.LANCZOS)
            t.save(p)
            return p
        except Exception:
            return None

    def load_history(self, h):
        rec = self.store.get(h)
        if not rec:
            return
        self.rail.mark_selected(h)
        raw_path = rec.get("raw")
        raw = None
        if raw_path and os.path.exists(raw_path):
            with open(raw_path, "rb") as f:
                raw = f.read()
        if raw and E.sniff_image(raw):
            try:
                data = E.analyze(raw)
                self._display(data, E.build_timeline(data), h)
                return
            except Exception:
                pass
        out = rec.get("out_path")
        if out and os.path.exists(out):
            try:
                im = Image.open(out)
                self._show_only_image(pil_to_pixmap(im), rec)
                return
            except Exception:
                pass
        self._set_status("该历史记录缺少原图，无法重放", T.AMBER)

    def _show_only_image(self, pix, rec):
        self.data = None
        self.tl = None
        self._out_path = rec.get("out_path")
        self.preview.setPixmap(fit_pixmap(pix, self.preview.size()))
        self.step_badge.setText("结果图")
        self.step_badge.setStyleSheet(
            "background:%s;color:white;border-radius:8px;padding:3px 10px;" % T.ACCENT)
        self.step_counter.setText("")
        self.step_text.setText("%s · 已保存结果图（缺原图，不能逐步重放）" %
                               (rec.get("name") or ""))
        self.progress.setValue(100)
        self._set_controls_enabled(False)
        self._fill_answer(rec.get("n"), rec.get("cats"), None, rec.get("out_path"),
                          pix)
        self.btn_result.setEnabled(True)

    # ---------- 展示与分步 ----------
    def _fill_answer(self, n, cats, n_sol, out_path, final_pil):
        if cats is None:
            cats = []
        cats_str = "  ".join("(%d,%d)" % (r + 1, c + 1) for (r, c) in sorted(cats))
        if n:
            uniq = "解唯一" if (n_sol is None or n_sol == 1) else "%d 解·恒定" % n_sol
            detail = "%d×%d 棋盘 · 共 %d 只猫 · %s" % (n, n, len(cats), uniq)
        else:
            detail = "共 %d 只猫" % len(cats)
        self.ans_status.setText("🎯 最终答案")
        self.ans_status.setStyleSheet(
            "font-size:15px;font-weight:800;color:%s;background:transparent;" % T.ACCENT)
        self.ans_detail.setText(detail)
        self.ans_cats.setText("猫位(行,列)：" + (cats_str or "—"))
        if final_pil is not None:
            pm = pil_to_pixmap(final_pil)
            self._final_pm = pm
            self.ans_thumb.setPixmap(fit_pixmap(pm, self.ans_thumb.size()))
        self._out_path = out_path

    def _display(self, data, tl, h):
        self.data = data
        self.tl = tl
        self.idx = 0
        self.cur_hash = h
        self.rail.mark_selected(h)
        self._set_controls_enabled(True)
        self._fill_answer(data["n"], data["cats"], data["n_solutions"],
                          (self.store.get(h) or {}).get("out_path"),
                          E.final_overlay(data))
        self.btn_result.setEnabled(True)
        self._render_step()

    def _render_step(self):
        if not self.tl:
            return
        idx = self.idx
        img = E.render(self.data, self.tl, idx)
        self.preview.setPixmap(fit_pixmap(pil_to_pixmap(img), self.preview.size()))
        e = self.tl[idx]
        kind = e["kind"]
        color = {"detect": T.BLUE, "cat": T.GREEN, "empty": T.GRAY,
                 "answer": T.ACCENT}.get(kind, T.ACCENT)
        label = {"detect": "① 识别", "cat": "猫", "empty": "空",
                 "answer": "答案"}.get(kind, "步骤")
        self.step_badge.setText(label)
        self.step_badge.setStyleSheet(
            "background:%s;color:white;font-size:11px;font-weight:700;"
            "border-radius:8px;padding:3px 10px;" % color)
        self.step_counter.setText("步骤 %d / %d" % (idx + 1, len(self.tl)))
        self.step_text.setText(e["text"])
        self.progress.setValue(int(idx / max(1, len(self.tl) - 1) * 100))
        at_end = idx >= len(self.tl) - 1
        self.btn_next.setText("完成 ✓" if at_end else "下一步 ▶")
        if at_end and self._auto:
            self.btn_auto.setChecked(False)

    def next_step(self):
        if self.tl and self.idx < len(self.tl) - 1:
            self.idx += 1
            self._render_step()

    def prev_step(self):
        if self.tl and self.idx > 0:
            self.idx -= 1
            self._render_step()

    def toggle_auto(self, on):
        self._auto = on
        self.btn_auto.setText("⏸ 暂停" if on else "▶ 自动")
        if on:
            if self.idx >= len(self.tl) - 1:
                self.idx = 0
            self.auto_timer.start()
        else:
            self.auto_timer.stop()

    def _auto_tick(self):
        if not self.tl:
            self.auto_timer.stop()
            return
        if self.idx >= len(self.tl) - 1:
            self.btn_auto.setChecked(False)
            return
        self.next_step()

    # ---------- 杂项 ----------
    def open_result(self):
        p = self._out_path
        if p and os.path.exists(p):
            self._open_path(p)
        else:
            self._set_status("结果图不可用", T.RED)

    def open_output_dir(self):
        from history_store import OUTPUT_DIR
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        self._open_path(OUTPUT_DIR)

    @staticmethod
    def _open_path(p):
        try:
            if sys.platform.startswith("win"):
                os.startfile(p)
            else:
                import subprocess
                subprocess.Popen(["xdg-open", p])
        except Exception:
            pass

    def _set_status(self, text, color=T.MUTED):
        self.status.setText(text)
        self.status.setStyleSheet("color: %s;background:transparent;" % color)

    def _refresh_status_clock(self):
        self.clock.setText(time.strftime("%H:%M"))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.tl is not None:
            self._render_step()
        elif getattr(self, "_final_pm", None):
            self.ans_thumb.setPixmap(fit_pixmap(self._final_pm, self.ans_thumb.size()))

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Space, Qt.Key_Right):
            self.next_step()
        elif k == Qt.Key_Left:
            self.prev_step()
        elif k == Qt.Key_Home and self.tl:
            self.idx = 0
            self._render_step()
        elif k == Qt.Key_End and self.tl:
            self.idx = len(self.tl) - 1
            self._render_step()
        else:
            super().keyPressEvent(e)


def _selftest():
    """无界面自检：求解内置样例，验证打包后所有依赖与内核资源可用。"""
    lines = []
    def log(s):
        lines.append(str(s)); print(s)
    sample = paths.kernel_file("第15关.jpg") or paths.kernel_file("sample.jpg")
    log("FROZEN=%s  APP_DIR=%s" % (paths.FROZEN, paths.APP_DIR))
    log("DATA_DIR=%s" % paths.DATA_DIR)
    log("findniu=%s  cat.png=%s" % (
        paths.kernel_file("findniu.py"), paths.kernel_file("cat.png")))
    log("sample=%s" % sample)
    log("HAVE_SCIPY=%s" % E.HAVE_SCIPY)
    if getattr(E, "SCIPY_ERR", None):
        log("SCIPY_ERR=%s" % E.SCIPY_ERR)
    rc = 1
    try:
        if not sample:
            raise FileNotFoundError("缺少样例图片")
        data = E.analyze(sample)
        tl = E.build_timeline(data)
        out = make_unique_path("selftest")
        E.final_overlay(data).save(out)
        log("SELFTEST_OK: %dx%d  %d 只猫  %d 解  步骤%d  结果->%s" % (
            data["n"], data["n"], len(data["cats"]), data["n_solutions"],
            len(tl), out))
        os.remove(out)
        rc = 0
    except Exception as e:
        log("SELFTEST_FAIL: %r" % e)
    try:
        paths.ensure_data()
        with open(os.path.join(paths.DATA_DIR, "selftest.log"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    except Exception:
        pass
    return rc


def main():
    if "--selftest" in sys.argv:
        sys.exit(_selftest())
    paths.ensure_data()
    app = QApplication(sys.argv)
    app.setApplicationName("FindNiu")
    app.setFont(QFont("Microsoft YaHei", 10))
    app.setStyleSheet(T.QSS)
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
