# -*- coding: utf-8 -*-
"""
Panda Crash Bugs
================
熊猫撞虫子 —— 竹子赛道上俯冲撞碎上爬的虫子。

运行方式：
    脚本运行   python PandaCrashBugs.py
    打包运行   PyInstaller 打包后双击 exe（资源路径自动适配，见 BASE_DIR）

相对初版（PandaCrashBugs_Handwritten.py）的改动：
1.  虫子按「列」生成（matrix 为 rows_max x 6 的 0/1 矩阵）：每波随机激活若干车道，
    每条车道从底部连续填 1 构成紧凑竖排；单列最大个数 1→6、竖排间距 170→105px
    随分数变化（始终 > 虫高 100，不重叠），分数越高竖排越高、越密，开局稀疏。
2.  速度按分数分档且更平缓：起步 1.5px/帧(≈7.8s 最慢)，前半程每档只 +0.5，
    逐步升到 8px/帧(≈1.5s 最快)；支持小数速度（虫子用浮点坐标）。
    开局生成更稀疏（同屏上限随分数逐步放开）。
3.  计分由「时间累计」改为「击杀一只虫子 +5」。
4.  虫子被击败后播放「掉落」动画：带重力加速地下落并掉出屏幕，不再原地消失；
    尸体无碰撞，熊猫碰到下落的虫子不会被撞死。
5.  虫子上爬时轻微左右摆动（仅视觉效果，不影响碰撞车道判定）。
6.  熊猫上下/俯冲改用 pygame.key.get_pressed() 连续读取，修复「按字母键后熊猫卡死」；
    攻击键由 M 改为 F（数字键 5 保留）。
7.  熊猫被撞下落时跳过碰撞检测（隔离），让熊猫正常下落、虫子正常向上。
8.  全部图片预加载并 convert_alpha，消除运行时 IO 卡顿与左右图错位。
9.  熊猫左右朝向由所在车道确定性决定：130/430/730 朝左，240/540/840 朝右。
10. 新增统一风格的界面（状态机）：开始菜单（开始/历史/规则/退出 + 程序化 logo）、
    游戏结束（重新开始/历史/规则/主菜单 + 失败图）、历史 TOP10、游戏规则。
11. 熊猫上下移动时手脚摆动：素材只有静态图，故把手臂/腿从原图切出，
    绕肩部/髋部枢轴小幅反向摆动（爬行步态），预渲染 16 帧循环播放；
    停止移动后补完当前摆动周期再回到静止姿态。
"""

import os
import sys
import math
import pygame
import random

# ---------- 资源路径（同时支持脚本运行与 PyInstaller 打包运行） ----------
# 打包后只读资源被解到 sys._MEIPASS；存档则写在 exe 旁边才能持久保存。
if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
    DATA_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    DATA_DIR = BASE_DIR


def asset(rel):
    """只读资源（image/、music/）的绝对路径。"""
    return os.path.join(BASE_DIR, rel)


def save_path(name):
    """存档（history.txt、records.txt）路径，打包后与 exe 同目录。"""
    return os.path.join(DATA_DIR, name)


pygame.init()

# 关键：停止文本输入，避免中文输入法（IME）弹出候选框并抢走键盘焦点。
# 否则按字母键（如 W/F）后游戏窗口会失去焦点，之后所有按键都失效。
if hasattr(pygame.key, "stop_text_input"):
    pygame.key.stop_text_input()

# ---------- 屏幕 ----------
screen = pygame.display.set_mode((1000, 600))
pygame.display.set_caption("Panda Crash Bugs")
clock = pygame.time.Clock()


def _disable_ime_for_window():
    """Windows 下把输入法（IME）从游戏窗口上摘除。
    否则处于中文输入状态时按字母键会弹候选框，并把文字打到屏幕别处/别的程序，
    同时抢走游戏窗口焦点导致按键失效。其它平台直接跳过。"""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = pygame.display.get_wm_info().get("window")
        if hwnd:
            ctypes.windll.imm32.ImmAssociateContext(ctypes.c_void_p(hwnd), None)
    except Exception:
        pass


_disable_ime_for_window()

# ---------- 音效 ----------
pygame.mixer.init()
pygame.mixer.music.load(asset("music/bg.mp3"))
pygame.mixer.music.set_volume(0.2)
pygame.mixer.music.play(-1)
sound_kill = pygame.mixer.Sound(asset("music/money.mp3"))
sound_ud = pygame.mixer.Sound(asset("music/updown.mp3"))
sound_lr = pygame.mixer.Sound(asset("music/leftright.mp3"))
sound_kill.set_volume(0.9)
sound_ud.set_volume(0.9)
sound_lr.set_volume(0.9)

# ---------- 图片预加载（避免运行时 IO 与重复缩放） ----------
def load_scaled(path, size):
    return pygame.transform.scale(
        pygame.image.load(asset(path)).convert_alpha(), size)

PANDA_SIZE = (150, 150)
BUG_SIZE = (100, 100)

IMG_PANDA_FALL = load_scaled("image/pandafall.png", PANDA_SIZE)

BUG_IMG_BANK = {
    ("red", "left"):   load_scaled("image/redbugleft.png", BUG_SIZE),
    ("red", "right"):  load_scaled("image/redbugright.png", BUG_SIZE),
    ("green", "left"): load_scaled("image/greenbugleft.png", BUG_SIZE),
    ("green", "right"):load_scaled("image/greenbugright.png", BUG_SIZE),
    ("blue", "left"):  load_scaled("image/bluebugleft.png", BUG_SIZE),
    ("blue", "right"): load_scaled("image/bluebugright.png", BUG_SIZE),
}

background = pygame.image.load(asset("image/bgp.jpg")).convert()

# ---------- 熊猫手脚摆动动画（程序化，素材只有静态图） ----------
# 把手臂与腿从原图里切出来，上下移动时绕肩部/髋部枢轴小幅反向摆动，
# 预渲染成一个周期的帧序列循环播放。手臂与躯干在原图里是连成一体的黑块，
# 故在躯干上保留 ov 宽的重叠条：旋转时接缝被黑块盖住，不会露出背景。
try:
    import numpy as np
except ImportError:          # 没有 numpy 就退化为静态图（不摆动）
    np = None

PANDA_ANIM_N = 16            # 一个完整摆动周期的帧数
ARM_AMP = 10.0               # 手臂摆幅（度）
LEG_AMP = 9.0                # 腿摆幅（度）

# arm: side=手臂伸向哪侧；cut=手臂与躯干的分界 x；ov=躯干保留的重叠宽度；
#      ym=枢轴 y（肩部）。leg: 腿的包围盒 + 枢轴（髋部，取靠近身体的一端）。
LIMB_CFG = {
    "right": {
        "arm": dict(side="left",  cut=400, y0=400, y1=600, ym=500, ov=16, r=300),
        "leg": dict(x0=40, x1=470, y0=620, y1=799, px=425, py=720, r=400),
    },
    "left": {
        "arm": dict(side="right", cut=700, y0=400, y1=620, ym=515, ov=16, r=300),
        "leg": dict(x0=600, x1=1026, y0=620, y1=799, px=655, py=725, r=400),
    },
}


def _surface_rgba(rgb, alpha):
    """(h,w,3) + (h,w) -> pygame Surface。"""
    h, w = alpha.shape
    arr = np.dstack([rgb, alpha[..., None]]).astype(np.uint8)
    return pygame.image.frombuffer(
        np.ascontiguousarray(arr).tobytes(), (w, h), "RGBA").convert_alpha()


def _limb_sprite(rgb, alpha, mask, pivot, r):
    """裁出以 pivot 为中心的 (2r x 2r) 精灵，只保留 mask 处的像素。"""
    h, w = alpha.shape
    n = 2 * r
    out = np.zeros((n, n, 4), np.uint8)
    x0, y0 = pivot[0] - r, pivot[1] - r
    sx0, sx1 = max(0, x0), min(w, x0 + n)
    sy0, sy1 = max(0, y0), min(h, y0 + n)
    sub = np.dstack([rgb[sy0:sy1, sx0:sx1], alpha[sy0:sy1, sx0:sx1, None]])
    m = mask[sy0:sy1, sx0:sx1]
    dst = np.zeros_like(sub)
    dst[m] = sub[m]
    out[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0] = dst
    return pygame.image.frombuffer(
        np.ascontiguousarray(out).tobytes(), (n, n), "RGBA").convert_alpha()


def _build_panda_frames(path, cfg, size):
    """返回 size 大小的 PANDA_ANIM_N 帧；帧 0 为静止姿态。"""
    src = pygame.image.load(asset(path)).convert_alpha()
    # surfarray 的轴序是 (w,h)；转成 (h,w) 后与下面的 frombuffer 布局一致
    rgb = pygame.surfarray.array3d(src).transpose(1, 0, 2)
    alpha = pygame.surfarray.array_alpha(src).transpose(1, 0)
    h, w = alpha.shape
    dark = (alpha > 128) & (rgb.mean(axis=2) < 150)   # 含抗锯齿灰边
    xs = np.arange(w)[None, :]
    ys = np.arange(h)[:, None]

    arm = cfg["arm"]
    if arm["side"] == "left":
        arm_mask = dark & (xs < arm["cut"])
        keep = xs >= arm["cut"] - arm["ov"]
        arm_pivot = (arm["cut"] - arm["ov"], arm["ym"])
    else:
        arm_mask = dark & (xs > arm["cut"])
        keep = xs <= arm["cut"] + arm["ov"]
        arm_pivot = (arm["cut"] + arm["ov"], arm["ym"])
    arm_mask &= (ys >= arm["y0"]) & (ys < arm["y1"])

    leg = cfg["leg"]
    leg_mask = (dark & (xs >= leg["x0"]) & (xs < leg["x1"])
                & (ys >= leg["y0"]) & (ys < leg["y1"]))
    leg_pivot = (leg["px"], leg["py"])

    # 躯干 = 全部不透明像素，只挖掉肢体（手臂保留重叠条）
    body_alpha = np.where((arm_mask & ~keep) | leg_mask, 0, alpha)
    body = _surface_rgba(rgb, body_alpha)
    arm_s = _limb_sprite(rgb, alpha, arm_mask, arm_pivot, arm["r"])
    leg_s = _limb_sprite(rgb, alpha, leg_mask, leg_pivot, leg["r"])

    frames = []
    for i in range(PANDA_ANIM_N):
        th = math.tau * i / PANDA_ANIM_N
        frame = body.copy()
        for spr, piv, ang in ((arm_s, arm_pivot, ARM_AMP * math.sin(th)),
                              (leg_s, leg_pivot, -LEG_AMP * math.sin(th))):
            rot = pygame.transform.rotate(spr, ang)
            frame.blit(rot, rot.get_rect(center=piv))
        frames.append(pygame.transform.smoothscale(frame, size))
    return frames


if np is not None:
    PANDA_FRAMES = {
        "right": _build_panda_frames("image/pandaright.png", LIMB_CFG["right"], PANDA_SIZE),
        "left":  _build_panda_frames("image/pandaleft.png",  LIMB_CFG["left"],  PANDA_SIZE),
    }
else:
    PANDA_ANIM_N = 1
    PANDA_FRAMES = {
        "right": [load_scaled("image/pandaright.png", PANDA_SIZE)],
        "left":  [load_scaled("image/pandaleft.png", PANDA_SIZE)],
    }

IMG_PANDA_LEFT = PANDA_FRAMES["left"][0]
IMG_PANDA_RIGHT = PANDA_FRAMES["right"][0]

# ---------- 历史最高分 ----------
try:
    with open(save_path("history.txt"), encoding="utf-8") as f:
        bestScore = int(f.read().strip() or 0)
except (FileNotFoundError, ValueError):
    bestScore = 0
    with open(save_path("history.txt"), "w", encoding="utf-8") as f:
        f.write("0")

# ---------- 车道（6 条） ----------
LANES = [130, 240, 430, 540, 730, 840]
LEFT_LANES = {130, 430, 730}    # 朝左的车道
RIGHT_LANES = {240, 540, 840}   # 朝右的车道

def panda_facing_for(x):
    """由车道决定熊猫朝向，杜绝状态错乱。"""
    return "left" if x in LEFT_LANES else "right"

def pick_bug_image(lane_x):
    color = random.choice(["red", "green", "blue"])
    direction = "left" if lane_x in LEFT_LANES else "right"
    return BUG_IMG_BANK[(color, direction)]

# ---------- 速度档（px/帧 @60fps） ----------
# 距离约 700px：起步 1.5px/帧≈7.8s，逐步升到 8px/帧≈1.5s 封顶。
# 起始更慢、前半程每档只 +0.5，增量不突兀，分级更平缓。
SPEED_TABLE = [
    (0,   1.5),
    (50,  2.0),
    (125, 2.5),
    (200, 3.0),
    (275, 3.5),
    (350, 4.0),
    (425, 5.0),
    (500, 6.0),
    (575, 7.0),
    (650, 8.0),
]

def bug_speed(score):
    spd = SPEED_TABLE[0][1]
    for threshold, s in SPEED_TABLE:
        if score >= threshold:
            spd = s
    return spd

# ---------- 熊猫 ----------
# 换道攻击宽限帧数（隐藏机制，不写进游戏规则）：
# 刚从一根竹子换到相邻竹子的这几帧内，即使碰到虫子也不会立即失败，
# 此时立刻按攻击键即可撞碎虫子化险为夷；宽限结束后仍接触才判死。
GRACE_FRAMES = 15

class Panda:
    def __init__(self, screen):
        self.screen = screen
        self.facing = "right"
        self.anim_t = 0           # 摆动动画计时（帧）
        self.anim_running = False
        self.image = PANDA_FRAMES["right"][0]
        self.rect = self.image.get_rect()
        self.rect.centerx = 540
        self.rect.centery = 60
        self.strength = 0
        self.act_fall = False
        self.grace = 0            # 换道攻击宽限剩余帧数
        self.speed_y = 5      # 上下移动速度
        self.speed_crash = 7  # 俯冲速度
        self.speed_fall = 6   # 坠落速度

    def move_left(self):
        idx = LANES.index(self.rect.centerx) if self.rect.centerx in LANES else -1
        if idx > 0:
            self.rect.centerx = LANES[idx - 1]
            self.facing = panda_facing_for(self.rect.centerx)
            self.grace = GRACE_FRAMES   # 换道，进入攻击宽限

    def move_right(self):
        idx = LANES.index(self.rect.centerx) if self.rect.centerx in LANES else -1
        if 0 <= idx < len(LANES) - 1:
            self.rect.centerx = LANES[idx + 1]
            self.facing = panda_facing_for(self.rect.centerx)
            self.grace = GRACE_FRAMES   # 换道，进入攻击宽限

    def move_up(self):
        if self.rect.centery > 0:
            self.rect.centery = max(0, self.rect.centery - self.speed_y)

    def move_down(self):
        if self.rect.centery < 600:
            self.rect.centery = min(600, self.rect.centery + self.speed_y)

    def crash_down(self):
        if self.rect.centery < 600:
            self.rect.centery = min(600, self.rect.centery + self.speed_crash)

    def fall(self):
        if self.act_fall:
            self.rect.centery += self.speed_fall

    def update_anim(self, moving):
        """上下移动时播放手脚摆动；停下后补完当前摆动周期再回静止姿态。"""
        if self.act_fall:
            self.image = IMG_PANDA_FALL
            return
        if moving:
            self.anim_running = True
        if self.anim_running:
            self.anim_t += 1
            if not moving and self.anim_t % PANDA_ANIM_N == 0:
                self.anim_running = False
        self.image = PANDA_FRAMES[self.facing][self.anim_t % PANDA_ANIM_N]

    def draw(self):
        self.screen.blit(self.image, self.rect)

# ---------- 虫子 ----------
class Bug:
    __slots__ = ("screen", "lane_x", "image", "rect", "speed",
                 "strength", "state", "sway_phase", "sway_speed",
                 "sway_amp", "fall_speed", "y")

    def __init__(self, screen, lane_x, start_y, speed):
        self.screen = screen
        self.lane_x = lane_x          # 稳定车道，碰撞判定用它
        self.image = pick_bug_image(lane_x)
        self.rect = self.image.get_rect()
        self.rect.centerx = lane_x
        self.y = float(start_y)       # 浮点纵坐标，支持小数速度
        self.rect.centery = int(self.y)
        self.speed = speed
        self.strength = 1
        self.state = "alive"          # alive / corpse
        # 摆动参数：随机相位与幅度，避免整列同步摆动
        self.sway_phase = random.uniform(0, math.tau)
        self.sway_speed = random.uniform(0.10, 0.16)   # 每帧相位步进
        self.sway_amp = random.uniform(2.5, 4.0)       # 轻微幅度(px)
        self.fall_speed = 0.0

    def move(self):
        if self.state == "alive":
            self.y -= self.speed
            self.rect.centery = int(self.y)
            # 上爬时轻微左右摆动（只改显示坐标，不动 lane_x，故不影响碰撞）
            self.sway_phase += self.sway_speed
            self.rect.centerx = self.lane_x + int(self.sway_amp * math.sin(self.sway_phase))
        else:
            # 尸体：带重力加速地下落，掉出屏幕后由 obsolete 清除
            self.fall_speed = min(self.fall_speed + 0.4, 18)
            self.y += self.fall_speed
            self.rect.centery = int(self.y)
            # 下落时也轻轻摆动，像被打落
            self.sway_phase += self.sway_speed
            self.rect.centerx = self.lane_x + int(self.sway_amp * 0.6 * math.sin(self.sway_phase))

    def kill(self):
        if self.state == "alive":
            self.state = "corpse"
            self.fall_speed = 2.0      # 初始下落速度

    def obsolete(self):
        if self.state == "corpse":
            return self.rect.centery > 660    # 掉出底部
        return self.rect.centery < -80        # 爬出顶部

    def draw(self):
        self.screen.blit(self.image, self.rect)

# ---------- 矩阵生成一波虫子 ----------
def column_params(score):
    """按分数返回 (rows_max 单列最大个数, lane_max 每波最多车道数, spacing 竖排中心距)。
    spacing 始终 > 虫高 100，保证不重叠；随分数减小，竖排越来越密。"""
    if score < 50:
        return 1, 2, 170
    elif score < 150:
        return 2, 2, 150
    elif score < 300:
        return 3, 3, 130
    elif score < 500:
        return 4, 4, 115
    else:
        return 6, 5, 105


def make_wave(score, speed):
    """返回 (bug列表, matrix)。
    按列生成：每波随机激活 1~lane_max 条车道，每条车道从底部连续填 1，
    列高 1~rows_max，构成紧凑的竖排（matrix 为 rows_max x 6 的 0/1 矩阵）。"""
    rows_max, lane_max, spacing = column_params(score)

    order = random.sample(range(6), 6)                 # 打乱车道
    active = order[:random.randint(1, lane_max)]       # 本波激活 1~lane_max 条
    cols = [[0] * rows_max for _ in range(6)]
    for c in active:
        h = random.randint(1, rows_max)                # 该列高度
        for r in range(h):                             # 从底部连续填 1
            cols[c][r] = 1

    matrix = [[cols[c][r] for c in range(6)] for r in range(rows_max)]

    bugs = []
    for c in range(6):
        for r in range(rows_max):
            if cols[c][r]:
                bugs.append(Bug(screen, LANES[c], 700 + r * spacing, speed))
    return bugs, matrix

# ---------- 同屏上限 ----------
MAX_BUGS = 30   # 同屏虫子绝对上限（单波最多 lane_max x rows_max = 5x6），防卡顿

def max_on_screen(score):
    """同屏虫子数随分数逐步放开，开局更稀疏。"""
    if score < 50:
        return 4
    if score < 150:
        return 7
    if score < 300:
        return 14
    if score < 500:
        return 22
    return MAX_BUGS


# ================= 界面（开始 / 结束 / 历史 / 规则） =================
# 统一配色（竹绿 + 米白 + 点缀金/红）
GREEN_DARK = (18, 46, 22)
GREEN = (46, 125, 50)
GREEN_LIGHT = (102, 187, 106)
CREAM = (247, 243, 230)
WHITE = (255, 255, 255)
INK = (30, 40, 32)
RED = (211, 47, 47)
GOLD = (255, 213, 79)

# 中文字体（自动匹配系统可用的中文字体，避免中文变方块）
_CN_FONT_PATH = None
def _find_cn_font():
    global _CN_FONT_PATH
    if _CN_FONT_PATH is None:
        for name in ("microsoftyahei", "msyh", "simhei", "simsun",
                     "kaiti", "dengxian", "fangsong", "notosanscjk"):
            p = pygame.font.match_font(name)
            if p:
                _CN_FONT_PATH = p
                break
        if _CN_FONT_PATH is None:
            _CN_FONT_PATH = ""
    return _CN_FONT_PATH

def cfont(size, bold=False):
    path = _find_cn_font()
    f = pygame.font.Font(path, size) if path else pygame.font.SysFont(None, size)
    f.set_bold(bold)
    return f


# 记录（TOP10）与最高分
def load_records():
    try:
        with open(save_path("records.txt"), encoding="utf-8") as f:
            recs = [int(x) for x in f.read().split() if x.strip().lstrip("-").isdigit()]
        return sorted(recs, reverse=True)[:10]
    except FileNotFoundError:
        return []

def save_record(score):
    recs = load_records()
    recs.append(int(score))
    recs = sorted(recs, reverse=True)[:10]
    with open(save_path("records.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(map(str, recs)))

def after_game(score):
    """一局结束：写入 TOP10，并更新历史最高分。"""
    global bestScore
    save_record(score)
    if int(score) > bestScore:
        bestScore = int(score)
        with open(save_path("history.txt"), "w", encoding="utf-8") as f:
            f.write(str(bestScore))


# 菜单/结束共用背景（竹林图 + 暗化；加载失败则绿色渐变），保证风格统一
def _make_menu_bg():
    try:
        bg = pygame.transform.scale(
            pygame.image.load(asset("image/竹林背景.jpg")).convert(), (1000, 600))
    except Exception:
        bg = pygame.Surface((1000, 600))
        top, bottom = (36, 92, 44), (12, 45, 16)
        for i in range(600):
            t = i / 600.0
            col = tuple(int(top[j] + (bottom[j] - top[j]) * t) for j in range(3))
            pygame.draw.line(bg, col, (0, i), (1000, i))
    dark = pygame.Surface((1000, 600), pygame.SRCALPHA)
    dark.fill((0, 28, 0, 115))
    bg.blit(dark, (0, 0))
    return bg

MENU_BG = _make_menu_bg()


class Button:
    """圆角按钮：悬停高亮 + 阴影，统一风格。"""
    def __init__(self, text, center, size=(240, 58), font_size=30):
        self.text = text
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center
        self.font = cfont(font_size, bold=True)

    def draw(self, surf, mouse_pos):
        hover = self.rect.collidepoint(mouse_pos)
        body = GREEN_LIGHT if hover else GREEN
        pygame.draw.rect(surf, (8, 24, 10), self.rect.move(0, 5), border_radius=14)  # 阴影
        pygame.draw.rect(surf, body, self.rect, border_radius=14)                     # 主体
        pygame.draw.rect(surf, GREEN_DARK, self.rect, width=3, border_radius=14)      # 描边
        txt = self.font.render(self.text, True, INK if hover else WHITE)
        surf.blit(txt, txt.get_rect(center=self.rect.center))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1
                and self.rect.collidepoint(event.pos))


def draw_logo(surf, cx, cy):
    """开始界面 logo：熊猫 + 瓢虫 + 标题（程序化组合现有素材，不用生成图片）。"""
    panda = pygame.transform.scale(IMG_PANDA_RIGHT, (120, 120))
    surf.blit(panda, panda.get_rect(center=(cx - 330, cy + 6)))
    surf.blit(BUG_IMG_BANK[("red", "left")], BUG_IMG_BANK[("red", "left")].get_rect(center=(cx + 300, cy - 14)))
    surf.blit(BUG_IMG_BANK[("green", "right")], BUG_IMG_BANK[("green", "right")].get_rect(center=(cx + 388, cy + 42)))
    f_big = cfont(84, bold=True)
    title = "熊猫撞虫子"
    sh = f_big.render(title, True, (0, 0, 0))
    main = f_big.render(title, True, CREAM)
    surf.blit(sh, sh.get_rect(center=(cx + 4, cy - 8 + 4)))
    surf.blit(main, main.get_rect(center=(cx, cy - 8)))
    sub = cfont(30, bold=True).render("P A N D A   C R A S H   B U G S", True, GOLD)
    surf.blit(sub, sub.get_rect(center=(cx, cy + 78)))


def draw_gameover_art(surf, cx, cy):
    """结束界面：坠落的熊猫 + 两只小虫 + '游戏结束'。"""
    fall = pygame.transform.scale(IMG_PANDA_FALL, (140, 140))
    surf.blit(fall, fall.get_rect(center=(cx, cy)))
    surf.blit(BUG_IMG_BANK[("blue", "left")], BUG_IMG_BANK[("blue", "left")].get_rect(center=(cx - 170, cy + 24)))
    surf.blit(BUG_IMG_BANK[("red", "right")], BUG_IMG_BANK[("red", "right")].get_rect(center=(cx + 170, cy + 24)))
    f = cfont(58, bold=True)
    sh = f.render("游戏结束", True, (0, 0, 0))
    main = f.render("游戏结束", True, RED)
    surf.blit(sh, sh.get_rect(center=(cx + 3, cy + 122 + 3)))
    surf.blit(main, main.get_rect(center=(cx, cy + 122)))


def draw_panel(surf, rect):
    pygame.draw.rect(surf, (16, 40, 20), rect, border_radius=20)
    pygame.draw.rect(surf, GREEN_LIGHT, rect, width=3, border_radius=20)


# ================= 各界面 =================
def play_game():
    """运行一局，返回得分。"""
    score = 0
    panda = Panda(screen)
    bugs, _ = make_wave(score, bug_speed(score))
    f_score = cfont(30, bold=True)
    f_spd = cfont(20)
    while True:
        clock.tick(60)
        screen.blit(background, (0, 0))

        for event in pygame.event.get():
            if event.type == pygame.QUIT or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_q
            ):
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_a, pygame.K_LEFT, pygame.K_4, pygame.K_KP4):
                    if not panda.act_fall:
                        panda.move_left()
                        sound_lr.play()
                elif event.key in (pygame.K_d, pygame.K_RIGHT, pygame.K_6, pygame.K_KP6):
                    if not panda.act_fall:
                        panda.move_right()
                        sound_lr.play()

        keys = pygame.key.get_pressed()
        up_held = (keys[pygame.K_w] or keys[pygame.K_l]
                   or keys[pygame.K_UP] or keys[pygame.K_2] or keys[pygame.K_KP2])
        down_held = (keys[pygame.K_s] or keys[pygame.K_DOWN]
                     or keys[pygame.K_8] or keys[pygame.K_KP8])
        crash_held = (keys[pygame.K_f] or keys[pygame.K_5]
                      or keys[pygame.K_KP5])   # 攻击键 F / 5 / 小键盘5

        if not panda.act_fall:
            if up_held:
                panda.move_up()
            if down_held:
                panda.move_down()
            if crash_held:
                panda.crash_down()
                panda.strength = 2
            else:
                panda.strength = 0
            if panda.grace > 0:
                panda.grace -= 1
        else:
            panda.fall()

        # 上下/俯冲移动时手脚摆动
        panda.update_anim(up_held or down_held or crash_held)

        spd = bug_speed(score)
        for b in bugs:
            b.speed = spd
            b.move()
        bugs = [b for b in bugs if not b.obsolete()]

        if bugs:
            lowest_y = max(b.rect.centery for b in bugs)
            if lowest_y < 560 and len(bugs) < max_on_screen(score):
                new_bugs, _ = make_wave(score, spd)
                bugs.extend(new_bugs)
        else:
            bugs, _ = make_wave(score, spd)

        if not panda.act_fall:
            for b in bugs:
                if b.state != "alive":
                    continue
                if panda.rect.centerx != b.lane_x:
                    continue
                if panda.rect.top < b.rect.bottom and panda.rect.bottom > b.rect.top:
                    if panda.strength > b.strength:
                        b.kill()
                        score += 5
                        sound_kill.play()
                    else:
                        # 换道宽限（隐藏机制）：刚换道的几帧内碰到虫子不立即判死，
                        # 给玩家反应时间立刻按攻击键（strength 变 2）撞碎虫子化险为夷；
                        # 宽限结束后仍接触才判死。
                        if panda.grace <= 0:
                            panda.act_fall = True
                            panda.image = IMG_PANDA_FALL
                            break

        if panda.rect.centery >= 650:
            return score

        for b in bugs:
            b.draw()
        panda.draw()

        screen.blit(f_score.render("SCORE:" + str(int(score)), True, "#c0392b"), (820, 20))
        screen.blit(f_spd.render("SPD:" + f"{spd:.1f}", True, "#27ae60"), (820, 55))
        pygame.display.flip()


def run_menu():
    btn_start = Button("开始游戏", (500, 350), size=(300, 76), font_size=40)
    btn_hist = Button("历史记录", (250, 480), size=(210, 56))
    btn_rules = Button("游戏规则", (500, 480), size=(210, 56))
    btn_quit = Button("退出游戏", (750, 480), size=(210, 56))
    hint = cfont(20).render("点击按钮开始 · 回车快速开始 · Q 退出", True, CREAM)
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    return "quit"
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return "play"
            if btn_start.clicked(event):
                return "play"
            if btn_hist.clicked(event):
                return "history"
            if btn_rules.clicked(event):
                return "rules"
            if btn_quit.clicked(event):
                return "quit"
        screen.blit(MENU_BG, (0, 0))
        draw_logo(screen, 500, 150)
        btn_start.draw(screen, mouse)
        btn_hist.draw(screen, mouse)
        btn_rules.draw(screen, mouse)
        btn_quit.draw(screen, mouse)
        screen.blit(hint, hint.get_rect(center=(500, 578)))
        pygame.display.flip()
        clock.tick(60)


def run_gameover(score):
    btn_restart = Button("重新开始", (500, 405), size=(300, 76), font_size=40)
    btn_hist = Button("历史记录", (250, 515), size=(210, 56))
    btn_rules = Button("游戏规则", (500, 515), size=(210, 56))
    btn_menu = Button("主菜单", (750, 515), size=(210, 56))
    f_sc = cfont(32, bold=True)
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return "quit"
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    return "quit"
                if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                    return "restart"
            if btn_restart.clicked(event):
                return "restart"
            if btn_hist.clicked(event):
                return "history"
            if btn_rules.clicked(event):
                return "rules"
            if btn_menu.clicked(event):
                return "menu"
        screen.blit(MENU_BG, (0, 0))
        draw_gameover_art(screen, 500, 105)
        t1 = f_sc.render("本局得分   " + str(int(score)), True, CREAM)
        t2 = f_sc.render("历史最高   " + str(bestScore), True, GOLD)
        screen.blit(t1, t1.get_rect(center=(500, 290)))
        screen.blit(t2, t2.get_rect(center=(500, 330)))
        btn_restart.draw(screen, mouse)
        btn_hist.draw(screen, mouse)
        btn_rules.draw(screen, mouse)
        btn_menu.draw(screen, mouse)
        pygame.display.flip()
        clock.tick(60)


def run_history():
    back = Button("返  回", (500, 540), size=(220, 56))
    recs = load_records()
    title = cfont(44, bold=True).render("历史记录 TOP 10", True, CREAM)
    f_line = cfont(28)
    f_line_b = cfont(28, bold=True)
    panel = pygame.Rect(0, 0, 560, 420)
    panel.center = (500, 285)
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_q
            ):
                return
            if back.clicked(event):
                return
        screen.blit(MENU_BG, (0, 0))
        draw_panel(screen, panel)
        screen.blit(title, title.get_rect(center=(500, 125)))
        if not recs:
            t = cfont(28).render("暂无记录，快来开一局吧！", True, CREAM)
            screen.blit(t, t.get_rect(center=(500, 300)))
        else:
            for i, r in enumerate(recs):
                first = (i == 0)
                txt = ("%2d.  %d 分" % (i + 1, r)) + ("   最高分" if first else "")
                img = (f_line_b if first else f_line).render(txt, True, GOLD if first else CREAM)
                screen.blit(img, img.get_rect(center=(500, 180 + i * 34)))
        back.draw(screen, mouse)
        pygame.display.flip()
        clock.tick(60)


def run_rules():
    back = Button("返  回", (500, 545), size=(220, 56))
    title = cfont(44, bold=True).render("游戏规则", True, CREAM)
    f_line = cfont(25)
    rules = [
        "目标：控制熊猫向下俯冲，撞碎从底部爬上来的虫子。",
        "",
        "左右换道：A / D  或  ← / →  或  数字键 4 / 6（含小键盘）",
        "上下移动：W / S  或  ↑ / ↓  或  数字键 2 / 8（含小键盘）",
        "俯冲击杀：按住 F 或 数字键 5（含小键盘）向下猛冲",
        "计分：撞碎 1 只虫子 +5 分",
        "失败：未俯冲时碰到虫子会被撞落，游戏结束",
        "难度：分数越高，虫子越快、竖排越高越密",
        "退出：Q        提示：请切换到英文输入法游玩",
    ]
    panel = pygame.Rect(0, 0, 720, 450)
    panel.center = (500, 285)
    while True:
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN and event.key in (
                pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE, pygame.K_q
            ):
                return
            if back.clicked(event):
                return
        screen.blit(MENU_BG, (0, 0))
        draw_panel(screen, panel)
        screen.blit(title, title.get_rect(center=(500, 110)))
        for i, line in enumerate(rules):
            img = f_line.render(line, True, CREAM)
            screen.blit(img, img.get_rect(midleft=(panel.left + 60, 170 + i * 40)))
        back.draw(screen, mouse)
        pygame.display.flip()
        clock.tick(60)


# ================= 状态机主控 =================
def main():
    state = "menu"
    origin = "menu"
    last_score = 0
    while True:
        if state == "menu":
            action = run_menu()
            if action == "play":
                state = "play"
            elif action in ("history", "rules"):
                origin, state = "menu", action
            else:
                state = "quit"
        elif state == "play":
            last_score = play_game()
            after_game(last_score)
            state = "gameover"
        elif state == "gameover":
            action = run_gameover(last_score)
            if action == "restart":
                state = "play"
            elif action == "menu":
                state = "menu"
            elif action in ("history", "rules"):
                origin, state = "gameover", action
            else:
                state = "quit"
        elif state == "history":
            run_history()
            state = origin
        elif state == "rules":
            run_rules()
            state = origin
        else:  # quit
            pygame.quit()
            sys.exit()


if __name__ == "__main__":
    main()
