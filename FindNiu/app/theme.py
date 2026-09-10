# -*- coding: utf-8 -*-
"""theme.py —— 界面配色与样式表（QSS）"""

# 主色板
BG       = "#EEF0F8"   # 窗口底色
CARD     = "#FFFFFF"   # 卡片
CARD_2   = "#F6F7FC"   # 次级卡片
INK      = "#23263A"   # 正文
MUTED    = "#8A90A8"   # 次要文字
LINE     = "#E3E6F2"   # 描边
ACCENT   = "#6C5CE7"   # 主强调（紫，贴合游戏标题）
ACCENT_2 = "#8B7CF0"
GREEN    = "#2FB37A"   # 猫
GRAY     = "#9AA0B5"   # 空
RED      = "#E5484D"   # 警示
BLUE     = "#3B82F6"
AMBER    = "#E8A317"

STATUS_COLORS = {
    "已求解": GREEN,
    "已识别": BLUE,
    "解析中": AMBER,
    "未检出": RED,
    "非图片": "#B0483F",
    "无解":   RED,
    "重复":   "#8A90A8",
}

QSS = f"""
* {{ font-family: "Microsoft YaHei", "Segoe UI", sans-serif; color: {INK}; }}
QWidget {{ background: {BG}; }}

#Root {{ background: {BG}; }}

/* 顶栏 */
#Header {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
            stop:0 {ACCENT}, stop:1 {ACCENT_2}); border-radius: 16px; }}
#Title {{ color: white; font-size: 21px; font-weight: 700; background: transparent; }}
#Subtitle {{ color: #E7E3FF; font-size: 12.5px; background: transparent; }}

/* 三栏容器与面板 */
QFrame#Shell {{ background: transparent; }}
QFrame#Panel {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; }}
#PanelHead {{
    font-size: 13.5px; font-weight: 800; color: {ACCENT};
    background: {CARD_2}; border: 1px solid {LINE};
    border-radius: 10px; padding: 7px 0;
}}
#EmptyHint {{ font-size: 12.5px; color: {MUTED}; background: transparent; }}
#AnsBig {{ font-size: 14px; font-weight: 700; color: {INK}; background: transparent; }}

/* 卡片 */
QFrame#Card {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 16px; }}
QFrame#Inner {{ background: {CARD_2}; border: 1px solid {LINE}; border-radius: 12px; }}

/* 上传/拖入区 */
#Drop {{
    background: {CARD_2};
    border: 2px dashed {ACCENT_2};
    border-radius: 16px;
}}
#Drop[active="true"] {{ background: #EDEAFE; border-color: {ACCENT}; }}
#DropBig {{ font-size: 16.5px; font-weight: 700; color: {ACCENT}; background: transparent; }}
#DropHint {{ font-size: 12.5px; color: {MUTED}; background: transparent; }}
#DropFmt {{ font-size: 11px; color: {MUTED}; background: transparent; }}

/* 预览 */
#Preview {{ background: {CARD_2}; border: 1px solid {LINE}; border-radius: 14px; }}

/* 步骤说明条 */
#StepBadge {{
    color: white; font-size: 11px; font-weight: 700;
    border-radius: 8px; padding: 3px 10px;
}}
#StepText {{ font-size: 14px; color: {INK}; background: transparent; }}
#StepCounter {{ font-size: 12px; color: {MUTED}; background: transparent; }}

/* 答案卡 */
#AnsHead {{ font-size: 14.5px; font-weight: 700; color: {ACCENT}; background: transparent; }}
#AnsBody {{ font-size: 13px; color: {INK}; background: transparent; }}

/* 标题小字 */
#SectionTitle {{ font-size: 13px; font-weight: 700; color: {INK}; background: transparent; }}

/* 按钮 */
QPushButton {{
    background: {CARD}; border: 1px solid {LINE}; border-radius: 10px;
    padding: 8px 14px; font-size: 13px; font-weight: 600; color: {INK};
}}
QPushButton:hover {{ border-color: {ACCENT_2}; color: {ACCENT}; }}
QPushButton:pressed {{ background: {CARD_2}; }}
QPushButton:disabled {{ color: {MUTED}; background: {CARD_2}; }}
QPushButton#Primary {{ background: {ACCENT}; border: none; color: white; }}
QPushButton#Primary:hover {{ background: {ACCENT_2}; }}
QPushButton#Ghost {{ background: transparent; border: 1px solid {LINE}; color: {MUTED}; }}

/* 历史行 */
QFrame#HistoryRow {{ background: {CARD}; border: 1px solid {LINE}; border-radius: 12px; }}
QFrame#HistoryRow:hover {{ border-color: {ACCENT_2}; }}
QFrame#HistoryRow[selected="true"] {{ border: 2px solid {ACCENT}; }}
#HName {{ font-size: 12px; font-weight: 600; color: {INK}; background: transparent; }}
#HMeta {{ font-size: 10.5px; color: {MUTED}; background: transparent; }}
#HThumb {{ background: {CARD_2}; border-radius: 8px; }}

/* 滚动区 */
QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {LINE}; border-radius: 4px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: {ACCENT_2}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}

/* 状态栏 */
#StatusBar {{ background: {CARD}; border-top: 1px solid {LINE}; }}
#StatusText {{ font-size: 12px; color: {MUTED}; background: transparent; }}
#StatusBrand {{ font-size: 11.5px; font-weight: 700; color: {ACCENT}; background: transparent; }}
#StatusClock {{ font-size: 11.5px; color: {MUTED}; background: transparent; }}
"""
