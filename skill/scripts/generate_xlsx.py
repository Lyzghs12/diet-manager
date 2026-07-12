"""
饮食管家 — XLSX 报告生成器

用途：将饮食分析/规划结果输出为格式化的 Excel (.xlsx) 文件。
保存位置：D:\\hermes\\output\\diet-reports\\

依赖：openpyxl (内置)
"""

import os
import json
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import (
    Font, PatternFill, Alignment, Border, Side, numbers
)
from openpyxl.utils import get_column_letter

# ── 样式常量 ──
DARK_BG = PatternFill(start_color="1F2937", end_color="1F2937", fill_type="solid")
ACCENT_FILL = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
GREEN_FILL = PatternFill(start_color="10B981", end_color="10B981", fill_type="solid")
RED_FILL = PatternFill(start_color="EF4444", end_color="EF4444", fill_type="solid")
YELLOW_FILL = PatternFill(start_color="F59E0B", end_color="F59E0B", fill_type="solid")
LIGHT_FILL = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")
WHITE_FILL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

HEADER_FONT = Font(name="微软雅黑", size=11, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="微软雅黑", size=14, bold=True, color="1F2937")
SECTION_FONT = Font(name="微软雅黑", size=12, bold=True, color="1F2937")
BODY_FONT = Font(name="微软雅黑", size=10, color="374151")
BOLD_FONT = Font(name="微软雅黑", size=10, bold=True, color="374151")
CAL_FONT = Font(name="微软雅黑", size=10, color="3B82F6", bold=True)

THIN_BORDER = Border(
    left=Side(style="thin", color="D1D5DB"),
    right=Side(style="thin", color="D1D5DB"),
    top=Side(style="thin", color="D1D5DB"),
    bottom=Side(style="thin", color="D1D5DB"),
)

CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)

OUTPUT_DIR = r"D:\hermes\output\diet-reports"


def _ensure_output_dir():
    os.makedirs(OUTPUT_DIR, exist_ok=True)


def _style_header_row(ws, row, max_col, fill=ACCENT_FILL):
    """设置表头行样式。"""
    for col in range(1, max_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = HEADER_FONT
        cell.fill = fill
        cell.alignment = CENTER
        cell.border = THIN_BORDER


def _style_data_cell(cell, bold=False, color=None):
    cell.font = BOLD_FONT if bold else BODY_FONT
    if color:
        cell.font = Font(name="微软雅黑", size=10, color=color, bold=bold)
    cell.alignment = CENTER
    cell.border = THIN_BORDER


def _auto_width(ws, min_width=10, max_width=40):
    for col_cells in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col_cells[0].column)
        for cell in col_cells:
            if cell.value:
                # 中文字符算2个宽度
                val = str(cell.value)
                length = sum(2 if ord(c) > 127 else 1 for c in val)
                max_len = max(max_len, length)
        width = min(max(max_len + 2, min_width), max_width)
        ws.column_dimensions[col_letter].width = width


# ==================== 报告类型 ====================

def generate_daily_plan(data: dict) -> str:
    """
    生成本日饮食建议报告。
    data 结构:
    {
        "title": "今日饮食建议",
        "date": "2026-01-15",
        "profile": {"height":..., "weight":..., ...},  # 可选
        "targets": {"calories": 1800, "protein": 120, "carbs": 200, "fat": 50},
        "meals": [
            {"meal": "早餐", "time": "7:30", "items": ["牛奶250ml+燕麦40g+鸡蛋1个"],
             "calories": 330, "protein": 18},
            ...
        ],
        "snacks": [{"name": "苹果", "calories": 100, "protein": 0.4}, ...],
        "shopping_list": ["鸡蛋1打", "鸡胸肉500g", ...],  # 可选
        "tips": ["多喝水", "晚餐少油", ...],
        "trend_note": ""  # 可选，基于历史趋势的提醒
    }
    返回生成的 xlsx 文件绝对路径。
    """
    _ensure_output_dir()
    wb = Workbook()

    # ── Sheet 1: 主报告 ──
    ws = wb.active
    ws.title = "饮食建议"
    ws.sheet_properties.tabColor = "3B82F6"

    # 标题行
    ws.merge_cells("A1:F1")
    title_cell = ws.cell(row=1, column=1, value=data.get("title", "今日饮食建议"))
    title_cell.font = TITLE_FONT
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    # 日期
    ws.merge_cells("A2:F2")
    date_cell = ws.cell(row=2, column=1,
                        value=f"📅 {data.get('date', datetime.now().strftime('%Y-%m-%d'))}")
    date_cell.font = BODY_FONT
    date_cell.alignment = CENTER

    # ── 热量目标 ──
    row = 4
    ws.merge_cells(f"A{row}:F{row}")
    ws.cell(row=row, column=1, value="🎯 热量 & 营养目标").font = SECTION_FONT

    targets = data.get("targets", {})
    row = 5
    t_headers = ["指标", "目标值"]
    for col_i, h in enumerate(t_headers, 1):
        ws.cell(row=row, column=col_i, value=h)
    _style_header_row(ws, row, 2, DARK_BG)

    t_data = [
        ("每日总热量", f"{targets.get('calories', 0):.0f} kcal"),
        ("蛋白质", f"{targets.get('protein', 0):.0f} g"),
        ("碳水化合物", f"{targets.get('carbs', 0):.0f} g"),
        ("脂肪", f"{targets.get('fat', 0):.0f} g"),
    ]
    for i, (k, v) in enumerate(t_data):
        r = row + 1 + i
        ws.cell(row=r, column=1, value=k)
        ws.cell(row=r, column=2, value=v)
        _style_data_cell(ws.cell(row=r, column=1), bold=True)
        _style_data_cell(ws.cell(row=r, column=2), color="3B82F6")
        if i % 2 == 0:
            for c in range(1, 3):
                ws.cell(row=r, column=c).fill = LIGHT_FILL

    # ── 分餐计划 ──
    row = 11
    ws.merge_cells(f"A{row}:F{row}")
    ws.cell(row=row, column=1, value="🍽️ 分餐计划").font = SECTION_FONT

    row += 1
    meal_headers = ["餐次", "建议时间", "食物内容", "热量(kcal)", "蛋白质(g)", "备注"]
    for col_i, h in enumerate(meal_headers, 1):
        ws.cell(row=row, column=col_i, value=h)
    _style_header_row(ws, row, 6)

    meals = data.get("meals", [])
    for i, meal in enumerate(meals):
        r = row + 1 + i
        ws.cell(row=r, column=1, value=meal.get("meal", ""))
        ws.cell(row=r, column=2, value=meal.get("time", ""))
        ws.cell(row=r, column=3, value="\n".join(meal.get("items", [])))
        ws.cell(row=r, column=4, value=meal.get("calories", ""))
        ws.cell(row=r, column=5, value=meal.get("protein", ""))
        ws.cell(row=r, column=6, value=meal.get("note", ""))
        for c in range(1, 7):
            _style_data_cell(ws.cell(row=r, column=c))
            if c == 3:
                ws.cell(row=r, column=c).alignment = LEFT
        if i % 2 == 0:
            for c in range(1, 7):
                ws.cell(row=r, column=c).fill = LIGHT_FILL
        ws.row_dimensions[r].height = max(20, len(meal.get("items", [])) * 16)

    # ── 加餐 ──
    snacks = data.get("snacks", [])
    if snacks:
        snack_start = row + 1 + len(meals) + 1
        ws.merge_cells(f"A{snack_start}:F{snack_start}")
        ws.cell(row=snack_start, column=1, value="🥜 加餐建议").font = SECTION_FONT
        s_row = snack_start + 1
        for ci, h in enumerate(["食物", "热量(kcal)", "蛋白质(g)"], 1):
            ws.cell(row=s_row, column=ci, value=h)
        _style_header_row(ws, s_row, 3)
        for i, snack in enumerate(snacks):
            r = s_row + 1 + i
            ws.cell(row=r, column=1, value=snack.get("name", ""))
            ws.cell(row=r, column=2, value=snack.get("calories", ""))
            ws.cell(row=r, column=3, value=snack.get("protein", ""))
            for c in range(1, 4):
                _style_data_cell(ws.cell(row=r, column=c))

    # ── 趋势提醒 ──
    trend_note = data.get("trend_note", "")
    if trend_note:
        trend_row = row + 1 + len(meals) + (len(snacks) + 3 if snacks else 3)
        ws.merge_cells(f"A{trend_row}:F{trend_row}")
        cell = ws.cell(row=trend_row, column=1, value=f"📊 历史趋势提醒：{trend_note}")
        cell.font = Font(name="微软雅黑", size=10, color="F59E0B", bold=True)
        cell.alignment = LEFT

    # ── 小提示 ──
    tips = data.get("tips", [])
    if tips:
        tip_row = trend_row + 2 if trend_note else row + 1 + len(meals) + (len(snacks) + 3 if snacks else 3)
        ws.merge_cells(f"A{tip_row}:F{tip_row}")
        ws.cell(row=tip_row, column=1, value="💡 小提示").font = SECTION_FONT
        for i, tip in enumerate(tips):
            r = tip_row + 1 + i
            ws.merge_cells(f"A{r}:F{r}")
            ws.cell(row=r, column=1, value=f"• {tip}").font = BODY_FONT
            ws.cell(row=r, column=1).alignment = LEFT

    # ── 购物清单 ──
    shopping = data.get("shopping_list", [])
    if shopping:
        shop_row = tip_row + 1 + len(tips) + 2
        ws.merge_cells(f"A{shop_row}:F{shop_row}")
        ws.cell(row=shop_row, column=1, value="🛒 购物清单").font = SECTION_FONT
        for i, item in enumerate(shopping):
            r = shop_row + 1 + i
            ws.merge_cells(f"A{r}:F{r}")
            ws.cell(row=r, column=1, value=f"□ {item}").font = BODY_FONT
            ws.cell(row=r, column=1).alignment = LEFT

    _auto_width(ws)
    ws.column_dimensions["C"].width = 45
    ws.column_dimensions["F"].width = 25

    # ── Sheet 2: 热量占比饼图数据 ──
    ws2 = wb.create_sheet("营养占比")
    ws2.cell(row=1, column=1, value="营养素").font = BOLD_FONT
    ws2.cell(row=1, column=2, value="克数").font = BOLD_FONT
    ws2.cell(row=1, column=3, value="每克热量").font = BOLD_FONT
    ws2.cell(row=1, column=4, value="热量(kcal)").font = BOLD_FONT
    ws2.cell(row=1, column=5, value="占比(%)").font = BOLD_FONT
    _style_header_row(ws2, 1, 5, DARK_BG)

    # 计算宏量营养素热量占比
    p = targets.get("protein", 0) * 4
    c = targets.get("carbs", 0) * 4
    f = targets.get("fat", 0) * 9
    total = p + c + f or 1

    macro_data = [
        ("蛋白质", targets.get("protein", 0), 4, p, p / total * 100),
        ("碳水化合物", targets.get("carbs", 0), 4, c, c / total * 100),
        ("脂肪", targets.get("fat", 0), 9, f, f / total * 100),
    ]
    for i, (name, grams, per_g, cal, pct) in enumerate(macro_data):
        r = 2 + i
        ws2.cell(row=r, column=1, value=name)
        ws2.cell(row=r, column=2, value=grams)
        ws2.cell(row=r, column=3, value=per_g)
        ws2.cell(row=r, column=4, value=cal)
        ws2.cell(row=r, column=5, value=f"{pct:.1f}")
        for c in range(1, 6):
            _style_data_cell(ws2.cell(row=r, column=c))

    ws2.cell(row=5, column=1, value=f"总热量: {total:.0f} kcal").font = BOLD_FONT

    _auto_width(ws2)

    # 保存
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"diet_plan_{ts}.xlsx"
    filepath = os.path.join(OUTPUT_DIR, filename)
    wb.save(filepath)
    return filepath


def generate_analysis_report(data: dict) -> str:
    """
    生成今日饮食分析报告（场景 B）。
    data 结构:
    {
        "title": "今日饮食分析",
        "date": "2026-01-15",
        "profile": {...},
        "targets": {...},
        "meals": [{"meal": "早餐", "items": [...], "calories": 330, "protein": 18, "carbs": 40, "fat": 10}, ...],
        "totals": {"calories": 1500, "protein": 80, "carbs": 180, "fat": 50},
        "differences": {"calories": -300, "protein": -40, "carbs": -20, "fat": 0},
        "highlights": ["蛋白质吃了鸡胸和鸡蛋，不错"],
        "improvements": ["蔬菜摄入不足，建议晚餐加一份青菜"],
        "next_day_plan": "明日参考菜单...",
        "trend_note": ""
    }
    """
    _ensure_output_dir()
    wb = Workbook()
    ws = wb.active
    ws.title = "饮食分析"
    ws.sheet_properties.tabColor = "10B981"

    # 标题
    ws.merge_cells("A1:G1")
    c = ws.cell(row=1, column=1, value=data.get("title", "今日饮食分析"))
    c.font = TITLE_FONT
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    ws.merge_cells("A2:G2")
    ws.cell(row=2, column=1,
            value=f"📅 {data.get('date', datetime.now().strftime('%Y-%m-%d'))}").font = BODY_FONT
    ws.cell(row=2, column=1).alignment = CENTER

    # ── 摄入汇总表 ──
    row = 4
    ws.merge_cells(f"A{row}:G{row}")
    ws.cell(row=row, column=1, value="🍽️ 摄入汇总").font = SECTION_FONT

    row += 1
    headers = ["餐次", "食物内容", "热量(kcal)", "蛋白质(g)", "碳水(g)", "脂肪(g)", "评价"]
    for ci, h in enumerate(headers, 1):
        ws.cell(row=row, column=ci, value=h)
    _style_header_row(ws, row, 7)

    meals = data.get("meals", [])
    for i, meal in enumerate(meals):
        r = row + 1 + i
        ws.cell(row=r, column=1, value=meal.get("meal", ""))
        ws.cell(row=r, column=2, value="\n".join(meal.get("items", [])))
        ws.cell(row=r, column=3, value=meal.get("calories", ""))
        ws.cell(row=r, column=4, value=meal.get("protein", ""))
        ws.cell(row=r, column=5, value=meal.get("carbs", ""))
        ws.cell(row=r, column=6, value=meal.get("fat", ""))
        ws.cell(row=r, column=7, value=meal.get("note", ""))
        for c in range(1, 8):
            _style_data_cell(ws.cell(row=r, column=c))
            if c == 2:
                ws.cell(row=r, column=c).alignment = LEFT
        if i % 2 == 0:
            for c in range(1, 8):
                ws.cell(row=r, column=c).fill = LIGHT_FILL
        ws.row_dimensions[r].height = max(20, len(meal.get("items", [])) * 16)

    # ── 总量对比 ──
    total_row = row + 1 + len(meals) + 1
    ws.merge_cells(f"A{total_row}:G{total_row}")
    ws.cell(row=total_row, column=1, value="📊 总量对比").font = SECTION_FONT

    tr = total_row + 1
    comp_headers = ["指标", "实际摄入", "目标值", "差值", "达成率", "状态", "建议"]
    for ci, h in enumerate(comp_headers, 1):
        ws.cell(row=tr, column=ci, value=h)
    _style_header_row(ws, tr, 7, DARK_BG)

    totals = data.get("totals", {})
    targets = data.get("targets", {})
    diffs = data.get("differences", {})

    comp_data = [
        ("总热量", totals.get("calories"), targets.get("calories"),
         diffs.get("calories"), "kcal"),
        ("蛋白质", totals.get("protein"), targets.get("protein"),
         diffs.get("protein"), "g"),
        ("碳水", totals.get("carbs"), targets.get("carbs"),
         diffs.get("carbs"), "g"),
        ("脂肪", totals.get("fat"), targets.get("fat"),
         diffs.get("fat"), "g"),
    ]

    for i, (name, actual, target, diff, unit) in enumerate(comp_data):
        r = tr + 1 + i
        ws.cell(row=r, column=1, value=name)
        _style_data_cell(ws.cell(row=r, column=1), bold=True)

        actual_val = actual if actual is not None else 0
        target_val = target if target else 0
        diff_val = diff if diff is not None else 0

        ws.cell(row=r, column=2, value=f"{actual_val:.0f}{unit}")
        ws.cell(row=r, column=3, value=f"{target_val:.0f}{unit}" if target_val else "无目标")

        # 差值
        diff_text = f"{diff_val:+.0f}{unit}"
        ws.cell(row=r, column=4, value=diff_text)
        diff_color = "10B981" if abs(diff_val) < target_val * 0.1 else \
                     "F59E0B" if abs(diff_val) < target_val * 0.2 else "EF4444"
        _style_data_cell(ws.cell(row=r, column=4), color=diff_color)

        # 达成率
        if target_val:
            rate = (actual_val / target_val) * 100
            ws.cell(row=r, column=5, value=f"{rate:.0f}%")
            if 90 <= rate <= 110:
                status = "✅ 良好"
                status_color = "10B981"
            elif 75 <= rate <= 125:
                status = "⚠️ 可接受"
                status_color = "F59E0B"
            else:
                status = "❌ 偏差大"
                status_color = "EF4444"
            ws.cell(row=r, column=6, value=status)
            _style_data_cell(ws.cell(row=r, column=6), color=status_color)
        else:
            ws.cell(row=r, column=5, value="-")
            ws.cell(row=r, column=6, value="-")

        # 建议
        ws.cell(row=r, column=7, value=_get_diff_suggestion(name, diff_val))

        for c in range(1, 8):
            _style_data_cell(ws.cell(row=r, column=c))
            ws.cell(row=r, column=c).alignment = CENTER if c <= 6 else LEFT
        if i % 2 == 0:
            for c in range(1, 8):
                ws.cell(row=r, column=c).fill = LIGHT_FILL

    # ── 亮点与改进 ──
    hl_row = tr + 1 + len(comp_data) + 1
    highlights = data.get("highlights", [])
    improvements = data.get("improvements", [])

    if highlights:
        ws.merge_cells(f"A{hl_row}:G{hl_row}")
        ws.cell(row=hl_row, column=1, value="✅ 亮点").font = SECTION_FONT
        ws.cell(row=hl_row, column=1).fill = PatternFill(start_color="ECFDF5",
                                                          end_color="ECFDF5", fill_type="solid")
        for i, h in enumerate(highlights):
            r = hl_row + 1 + i
            ws.merge_cells(f"A{r}:G{r}")
            ws.cell(row=r, column=1, value=f"  ✓ {h}").font = Font(name="微软雅黑", size=10, color="10B981")
            ws.cell(row=r, column=1).alignment = LEFT

    if improvements:
        imp_row = hl_row + (len(highlights) or 0) + 1
        ws.merge_cells(f"A{imp_row}:G{imp_row}")
        ws.cell(row=imp_row, column=1, value="⚠️ 待改进").font = SECTION_FONT
        ws.cell(row=imp_row, column=1).fill = PatternFill(start_color="FEF3C7",
                                                           end_color="FEF3C7", fill_type="solid")
        for i, imp in enumerate(improvements):
            r = imp_row + 1 + i
            ws.merge_cells(f"A{r}:G{r}")
            ws.cell(row=r, column=1, value=f"  ➜ {imp}").font = Font(name="微软雅黑", size=10, color="F59E0B")
            ws.cell(row=r, column=1).alignment = LEFT

    # ── 趋势提醒 & 次日建议 ──
    trend_note = data.get("trend_note", "")
    if trend_note:
        trend_row = imp_row + (len(improvements) or 0) + 2
        ws.merge_cells(f"A{trend_row}:G{trend_row}")
        ws.cell(row=trend_row, column=1,
                value=f"📊 趋势分析：{trend_note}").font = Font(name="微软雅黑", size=10, color="3B82F6", bold=True)
        ws.cell(row=trend_row, column=1).alignment = LEFT

    next_plan = data.get("next_day_plan", "")
    if next_plan:
        plan_row = trend_row + 2 if trend_note else imp_row + (len(improvements) or 0) + 2
        ws.merge_cells(f"A{plan_row}:G{plan_row}")
        ws.cell(row=plan_row, column=1, value="📋 次日改进建议").font = SECTION_FONT
        pr = plan_row + 1
        ws.merge_cells(f"A{pr}:G{pr}")
        ws.cell(row=pr, column=1, value=next_plan).font = BODY_FONT
        ws.cell(row=pr, column=1).alignment = LEFT
        ws.row_dimensions[pr].height = max(20, next_plan.count("\n") * 16 + 20)

    _auto_width(ws)
    ws.column_dimensions["B"].width = 40
    ws.column_dimensions["G"].width = 30

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(OUTPUT_DIR, f"diet_analysis_{ts}.xlsx")
    wb.save(filepath)
    return filepath


def generate_weekly_plan(data: dict) -> str:
    """
    生成周饮食计划报告。
    data 结构:
    {
        "title": "一周饮食计划",
        "date_range": "2026-01-15 ~ 2026-01-21",
        "profile": {...},
        "targets": {...},
        "days": [
            {
                "date": "周一 1/15",
                "meals": [{"meal": "早餐", "items": [...], "calories": 330, "protein": 18}, ...],
                "total_calories": 1600,
                "total_protein": 100
            }, ...
        ],
        "shopping_list": [...],
        "tips": [...]
    }
    """
    _ensure_output_dir()
    wb = Workbook()
    ws = wb.active
    ws.title = "周计划"
    ws.sheet_properties.tabColor = "8B5CF6"

    ws.merge_cells("A1:H1")
    c = ws.cell(row=1, column=1, value=data.get("title", "一周饮食计划"))
    c.font = TITLE_FONT
    c.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 35

    ws.merge_cells("A2:H2")
    ws.cell(row=2, column=1,
            value=f"📅 {data.get('date_range', '')}").font = BODY_FONT
    ws.cell(row=2, column=1).alignment = CENTER

    # 目标概要
    row = 4
    ws.merge_cells(f"A{row}:H{row}")
    ws.cell(row=row, column=1, value="🎯 每日目标").font = SECTION_FONT

    targets = data.get("targets", {})
    row = 5
    goal_headers = ["总热量", "蛋白质", "碳水", "脂肪"]
    goal_vals = [
        f"{targets.get('calories', 0):.0f} kcal",
        f"{targets.get('protein', 0):.0f} g",
        f"{targets.get('carbs', 0):.0f} g",
        f"{targets.get('fat', 0):.0f} g",
    ]
    for ci, h in enumerate(goal_headers, 1):
        ws.cell(row=row, column=ci * 2 - 1, value=h)
        _style_data_cell(ws.cell(row=row, column=ci * 2 - 1), bold=True)
        ws.cell(row=row, column=ci * 2 - 1).fill = DARK_BG
        ws.cell(row=row, column=ci * 2 - 1).font = HEADER_FONT
        ws.cell(row=row, column=ci * 2, value=goal_vals[ci - 1])
        _style_data_cell(ws.cell(row=row, column=ci * 2), color="3B82F6")

    # 每日计划
    row = 7
    days = data.get("days", [])
    for day_idx, day in enumerate(days):
        if row > 7:
            row += 1  # 天与天之间空一行

        ws.merge_cells(f"A{row}:H{row}")
        day_cell = ws.cell(row=row, column=1,
                           value=f"📌 {day.get('date', f'Day {day_idx+1}')}")
        day_cell.font = Font(name="微软雅黑", size=11, bold=True, color="1F2937")
        day_cell.fill = PatternFill(start_color="E0E7FF", end_color="E0E7FF",
                                    fill_type="solid")
        ws.row_dimensions[row].height = 25

        row += 1
        m_headers = ["餐次", "食物内容", "热量(kcal)", "蛋白质(g)", "碳水(g)", "脂肪(g)"]
        for ci, h in enumerate(m_headers, 1):
            ws.cell(row=row, column=ci, value=h)
        _style_header_row(ws, row, 6)

        meals = day.get("meals", [])
        for mi, meal in enumerate(meals):
            r = row + 1 + mi
            ws.cell(row=r, column=1, value=meal.get("meal", ""))
            ws.cell(row=r, column=2, value="\n".join(meal.get("items", [])))
            ws.cell(row=r, column=3, value=meal.get("calories", ""))
            ws.cell(row=r, column=4, value=meal.get("protein", ""))
            ws.cell(row=r, column=5, value=meal.get("carbs", ""))
            ws.cell(row=r, column=6, value=meal.get("fat", ""))
            for c in range(1, 7):
                _style_data_cell(ws.cell(row=r, column=c))
                if c == 2:
                    ws.cell(row=r, column=c).alignment = LEFT
            if mi % 2 == 0:
                for c in range(1, 7):
                    ws.cell(row=r, column=c).fill = LIGHT_FILL
            ws.row_dimensions[r].height = max(20, len(meal.get("items", [])) * 16)

        # 日合计
        total_cal = day.get("total_calories", 0)
        total_pro = day.get("total_protein", 0)
        sum_row = row + 1 + len(meals)
        ws.merge_cells(f"A{sum_row}:B{sum_row}")
        ws.cell(row=sum_row, column=1, value="本日合计").font = BOLD_FONT
        for c in range(1, 7):
            ws.cell(row=sum_row, column=c).border = THIN_BORDER
            ws.cell(row=sum_row, column=c).fill = PatternFill(
                start_color="DBEAFE", end_color="DBEAFE", fill_type="solid")
        ws.cell(row=sum_row, column=3, value=total_cal)
        ws.cell(row=sum_row, column=4, value=total_pro)

        row = sum_row + 1

    # 购物清单
    shopping = data.get("shopping_list", [])
    if shopping:
        row += 1
        ws.merge_cells(f"A{row}:H{row}")
        ws.cell(row=row, column=1, value="🛒 购物清单").font = SECTION_FONT
        for i, item in enumerate(shopping):
            r = row + 1 + i
            ws.merge_cells(f"A{r}:H{r}")
            ws.cell(row=r, column=1, value=f"□ {item}").font = BODY_FONT

    _auto_width(ws)
    ws.column_dimensions["B"].width = 42

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(OUTPUT_DIR, f"weekly_plan_{ts}.xlsx")
    wb.save(filepath)
    return filepath


def _get_diff_suggestion(name: str, diff: float) -> str:
    """根据差值生成简短建议。"""
    if name == "总热量":
        if diff < -200:
            return "热量偏低，建议增加主食或加餐"
        elif diff > 200:
            return "热量偏高，建议减少油脂和精制碳水"
        return "热量控制良好"
    elif name == "蛋白质":
        if diff < -20:
            return "蛋白质不足，加鸡蛋/鸡胸/蛋白粉"
        elif diff > 20:
            return "蛋白质充足，继续保持"
        return "蛋白质合理"
    elif name == "碳水":
        if diff < -30:
            return "碳水偏低，可增加杂粮/薯类"
        elif diff > 30:
            return "碳水偏高，减少精制主食"
        return "碳水适中"
    elif name == "脂肪":
        if diff < -10:
            return "脂肪偏低，可加少量坚果/牛油果"
        elif diff > 10:
            return "脂肪偏高，注意控油和烹饪方式"
        return "脂肪适中"
    return ""
