"""
饮食管家 — SQLite 持久化核心模块

用途：用户饮食记录、身体数据、分析历史的持久化存储。
位置：skill 目录下 system/diet_records.db
支持：每日记录、餐次明细、体重追踪、趋势分析
"""

import sqlite3
import os
from datetime import date, datetime, timedelta
from typing import Optional

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_DIR = os.path.join(SKILL_DIR, "system")
DB_PATH = os.path.join(DB_DIR, "diet_records.db")


def _get_db() -> sqlite3.Connection:
    """获取数据库连接（自动建库建表）"""
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    _ensure_schema(conn)
    return conn


def _ensure_schema(conn: sqlite3.Connection):
    """如果表不存在则创建"""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS user_profile (
            id          INTEGER PRIMARY KEY,
            height_cm   REAL,
            weight_kg   REAL,
            age         INTEGER,
            gender      TEXT,
            activity_level TEXT,
            goal        TEXT,
            budget_monthly REAL,
            allergies   TEXT,
            restrictions TEXT,
            bmr         REAL,
            tdee        REAL,
            target_calories REAL,
            target_protein  REAL,
            target_carbs    REAL,
            target_fat      REAL,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS diet_records (
            id              INTEGER PRIMARY KEY,
            record_date     DATE NOT NULL,
            total_calories  REAL,
            total_protein   REAL,
            total_carbs     REAL,
            total_fat       REAL,
            notes           TEXT,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(record_date)
        );

        CREATE TABLE IF NOT EXISTS meal_items (
            id          INTEGER PRIMARY KEY,
            record_id   INTEGER NOT NULL,
            meal_type   TEXT,
            food_name   TEXT NOT NULL,
            serving_size TEXT,
            calories    REAL,
            protein     REAL,
            carbs       REAL,
            fat         REAL,
            source      TEXT DEFAULT 'user_input',
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (record_id) REFERENCES diet_records(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS analysis_history (
            id              INTEGER PRIMARY KEY,
            record_id       INTEGER,
            analysis_type   TEXT,
            summary         TEXT,
            suggestions     TEXT,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (record_id) REFERENCES diet_records(id)
        );

        CREATE TABLE IF NOT EXISTS weight_records (
            id              INTEGER PRIMARY KEY,
            record_date     DATE NOT NULL,
            weight_kg       REAL NOT NULL,
            body_fat_percent REAL,
            notes           TEXT,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(record_date)
        );

        CREATE TABLE IF NOT EXISTS food_preferences (
            id          INTEGER PRIMARY KEY,
            pref_type   TEXT NOT NULL,
            food_name   TEXT NOT NULL,
            detail      TEXT,
            confidence  TEXT DEFAULT 'explicit',
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(pref_type, food_name)
        );

        CREATE INDEX IF NOT EXISTS idx_diet_records_date ON diet_records(record_date);
        CREATE INDEX IF NOT EXISTS idx_meal_items_record ON meal_items(record_id);
        CREATE INDEX IF NOT EXISTS idx_weight_date ON weight_records(record_date);
    """)
    conn.commit()


# ==================== 用户配置 ====================

def save_user_profile(
    height_cm: float = None, weight_kg: float = None, age: int = None,
    gender: str = None, activity_level: str = None, goal: str = None,
    budget_monthly: float = None, allergies: str = None,
    restrictions: str = None, bmr: float = None, tdee: float = None,
    target_calories: float = None, target_protein: float = None,
    target_carbs: float = None, target_fat: float = None
) -> dict:
    """保存/更新用户配置。返回当前完整配置字典。"""
    conn = _get_db()
    try:
        existing = conn.execute("SELECT * FROM user_profile WHERE id=1").fetchone()
        if existing:
            fields = {
                "height_cm": height_cm, "weight_kg": weight_kg, "age": age,
                "gender": gender, "activity_level": activity_level, "goal": goal,
                "budget_monthly": budget_monthly, "allergies": allergies,
                "restrictions": restrictions, "bmr": bmr, "tdee": tdee,
                "target_calories": target_calories, "target_protein": target_protein,
                "target_carbs": target_carbs, "target_fat": target_fat,
            }
            sets = []
            vals = []
            for k, v in fields.items():
                if v is not None:
                    sets.append(f"{k}=?")
                    vals.append(v)
            if sets:
                sets.append("updated_at=CURRENT_TIMESTAMP")
                conn.execute(
                    f"UPDATE user_profile SET {', '.join(sets)} WHERE id=1",
                    vals
                )
        else:
            conn.execute("""
                INSERT INTO user_profile (id, height_cm, weight_kg, age, gender,
                    activity_level, goal, budget_monthly, allergies, restrictions,
                    bmr, tdee, target_calories, target_protein, target_carbs, target_fat)
                VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (height_cm, weight_kg, age, gender, activity_level, goal,
                  budget_monthly, allergies, restrictions, bmr, tdee,
                  target_calories, target_protein, target_carbs, target_fat))
        conn.commit()
        return get_user_profile()
    finally:
        conn.close()


def get_user_profile() -> dict:
    """获取用户配置。无配置时返回空字典。"""
    conn = _get_db()
    try:
        row = conn.execute("SELECT * FROM user_profile WHERE id=1").fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


# ==================== 饮食记录 ====================

def save_diet_record(
    record_date: str = None, meal_items_data: list = None,
    total_calories: float = None, total_protein: float = None,
    total_carbs: float = None, total_fat: float = None,
    notes: str = None
) -> dict:
    """
    保存一日饮食记录。
    meal_items_data: [{"meal_type":"breakfast","food_name":"鸡蛋","serving_size":"1个","calories":72,"protein":6.5,"carbs":0.5,"fat":4.8}, ...]
    返回保存后的记录字典（含 id）。
    """
    if record_date is None:
        record_date = date.today().isoformat()
    conn = _get_db()
    try:
        cursor = conn.execute("""
            INSERT INTO diet_records (record_date, total_calories, total_protein,
                total_calories, total_fat, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(record_date) DO UPDATE SET
                total_calories=excluded.total_calories,
                total_protein=excluded.total_protein,
                total_carbs=excluded.total_carbs,
                total_fat=excluded.total_fat,
                notes=excluded.notes
        """, (record_date, total_calories, total_protein,
              total_carbs, total_fat, notes))
        record_id = cursor.lastrowid

        # 如果有明细数据，覆盖插入
        if meal_items_data:
            conn.execute("DELETE FROM meal_items WHERE record_id=?", (record_id,))
            for item in meal_items_data:
                conn.execute("""
                    INSERT INTO meal_items (record_id, meal_type, food_name,
                        serving_size, calories, protein, carbs, fat, source)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    record_id,
                    item.get("meal_type"),
                    item["food_name"],
                    item.get("serving_size"),
                    item.get("calories"),
                    item.get("protein"),
                    item.get("carbs"),
                    item.get("fat"),
                    item.get("source", "user_input"),
                ))
        conn.commit()
        return get_diet_record(record_date)
    finally:
        conn.close()


def get_diet_record(record_date: str = None) -> dict:
    """获取指定日期的完整饮食记录（含餐次明细）。"""
    if record_date is None:
        record_date = date.today().isoformat()
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT * FROM diet_records WHERE record_date=?", (record_date,)
        ).fetchone()
        if not row:
            return {}
        result = dict(row)
        items = conn.execute(
            "SELECT * FROM meal_items WHERE record_id=? ORDER BY meal_type, id",
            (row["id"],)
        ).fetchall()
        result["meal_items"] = [dict(i) for i in items]
        return result
    finally:
        conn.close()


def get_diet_records(days: int = 7, end_date: str = None) -> list:
    """获取最近 N 天的饮食记录列表。"""
    if end_date is None:
        end_date = date.today().isoformat()
    start = (date.fromisoformat(end_date) - timedelta(days=days - 1)).isoformat()
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM diet_records WHERE record_date BETWEEN ? AND ? ORDER BY record_date DESC",
            (start, end_date)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== 体重记录 ====================

def save_weight(record_date: str = None, weight_kg: float = None,
                body_fat_percent: float = None, notes: str = None) -> dict:
    """保存体重记录。"""
    if record_date is None:
        record_date = date.today().isoformat()
    conn = _get_db()
    try:
        conn.execute("""
            INSERT INTO weight_records (record_date, weight_kg, body_fat_percent, notes)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(record_date) DO UPDATE SET
                weight_kg=excluded.weight_kg,
                body_fat_percent=excluded.body_fat_percent,
                notes=excluded.notes
        """, (record_date, weight_kg, body_fat_percent, notes))
        conn.commit()
        return get_weight_record(record_date)
    finally:
        conn.close()


def get_weight_record(record_date: str = None) -> dict:
    if record_date is None:
        record_date = date.today().isoformat()
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT * FROM weight_records WHERE record_date=?", (record_date,)
        ).fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


def get_weight_history(days: int = 30) -> list:
    """获取最近 N 天体重历史。"""
    start = (date.today() - timedelta(days=days - 1)).isoformat()
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM weight_records WHERE record_date>=? ORDER BY record_date",
            (start,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== 分析记录 ====================

def save_analysis(record_id: int = None, analysis_type: str = "daily",
                  summary: str = None, suggestions: str = None) -> int:
    """保存分析结果，返回 id。"""
    conn = _get_db()
    try:
        cursor = conn.execute("""
            INSERT INTO analysis_history (record_id, analysis_type, summary, suggestions)
            VALUES (?, ?, ?, ?)
        """, (record_id, analysis_type, summary, suggestions))
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_recent_analyses(limit: int = 5) -> list:
    """获取最近的分析记录。"""
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM analysis_history ORDER BY created_at DESC LIMIT ?",
            (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ==================== 趋势分析 ====================

def get_weekly_trend() -> dict:
    """
    分析最近 7 天的饮食趋势。
    返回: {
        "avg_calories": float,
        "avg_protein": float,
        "avg_carbs": float,
        "avg_fat": float,
        "days_logged": int,
        "calorie_consistency": "稳定"|"波动大"|"偏少"|"偏多",
        "protein_adequacy": "充足"|"不足"|"良好",
        "recommendation": str
    }
    """
    records = get_diet_records(days=7)
    logged = [r for r in records if r.get("total_calories")]
    if not logged:
        return {"days_logged": 0, "recommendation": "最近 7 天没有饮食记录。开始记录后才能分析趋势。"}

    avg_cal = sum(r["total_calories"] for r in logged) / len(logged)
    avg_pro = sum(r.get("total_protein") or 0 for r in logged) / len(logged)
    avg_car = sum(r.get("total_carbs") or 0 for r in logged) / len(logged)
    avg_fat = sum(r.get("total_fat") or 0 for r in logged) / len(logged)

    profile = get_user_profile()
    target_cal = profile.get("target_calories")
    target_pro = profile.get("target_protein")

    # 稳定性分析
    if target_cal:
        diffs = [abs(r["total_calories"] - target_cal) for r in logged]
        avg_deviation = sum(diffs) / len(diffs)
        if avg_deviation < 150:
            cal_consistency = "稳定"
        elif avg_deviation < 350:
            cal_consistency = "波动一般"
        else:
            cal_consistency = "波动大"

        if avg_cal < target_cal * 0.85:
            cal_consistency = "偏少"
        elif avg_cal > target_cal * 1.15:
            cal_consistency = "偏多"
    else:
        cal_consistency = "暂无目标对比"

    # 蛋白质充足度
    if target_pro:
        if avg_pro >= target_pro * 0.95:
            pro_adequacy = "充足"
        elif avg_pro >= target_pro * 0.75:
            pro_adequacy = "良好"
        else:
            pro_adequacy = "不足"
    else:
        pro_adequacy = "暂无目标"

    # 生成建议
    rec_parts = []
    if target_cal:
        if cal_consistency == "波动大":
            rec_parts.append(f"热量波动较大（±{avg_deviation:.0f}kcal），建议固定三餐份量，减少零食随意性。")
        if cal_consistency == "偏少":
            rec_parts.append(f"日均 {avg_cal:.0f}kcal，低于目标 {target_cal:.0f}kcal。如果持续且体重下降过快，建议增加主食或加餐。")
        elif cal_consistency == "偏多":
            rec_parts.append(f"日均 {avg_cal:.0f}kcal，高于目标 {target_cal:.0f}kcal。建议减少晚餐碳水和烹饪用油。")

    if target_pro and pro_adequacy == "不足":
        pro_gap = target_pro - avg_pro
        rec_parts.append(f"蛋白质日均 {avg_pro:.0f}g，距目标差 {pro_gap:.0f}g。建议每天加 1-2 个鸡蛋或一勺蛋白粉。")
    elif target_pro and pro_adequacy == "充足":
        rec_parts.append(f"蛋白质摄入充足（日均 {avg_pro:.0f}g），继续保持！")

    coverage = sum(1 for d in (date.today() - timedelta(i) for i in range(7))
                   if any(r.get("record_date") == d.isoformat() for r in logged))
    rec_parts.append(f"7 天中有 {coverage} 天有记录，坚持记录有助于更精准的分析。")

    return {
        "avg_calories": round(avg_cal, 1),
        "avg_protein": round(avg_pro, 1),
        "avg_carbs": round(avg_car, 1),
        "avg_fat": round(avg_fat, 1),
        "days_logged": len(logged),
        "coverage_days": coverage,
        "calorie_consistency": cal_consistency,
        "protein_adequacy": pro_adequacy,
        "recommendation": " ".join(rec_parts),
    }


def check_connection() -> dict:
    """检查数据库连接状态。"""
    try:
        conn = _get_db()
        ver = conn.execute("SELECT sqlite_version()").fetchone()[0]
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
        ).fetchall()
        conn.close()
        return {
            "status": "ok",
            "sqlite_version": ver,
            "tables": [t[0] for t in tables],
            "db_path": DB_PATH,
        }
    except Exception as e:
        return {"status": "error", "error": str(e)}


# ==================== 饮食喜好 ====================

def save_preference(pref_type: str, food_name: str,
                    detail: str = None, confidence: str = "explicit") -> dict:
    """
    保存一条饮食喜好/厌恶/习惯。
    pref_type: 'like'（喜欢）, 'dislike'（不吃/讨厌）, 'habit'（习惯，如"吃食堂"）,
               'cuisine'（偏好菜系，如"川菜"）, 'meal_pattern'（进餐模式，如"不吃早餐"）
    confidence: 'explicit'（用户明确说）, 'inferred'（从记录中推断）
    """
    conn = _get_db()
    try:
        conn.execute("""
            INSERT INTO food_preferences (pref_type, food_name, detail, confidence)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(pref_type, food_name) DO UPDATE SET
                detail=excluded.detail,
                confidence=excluded.confidence,
                created_at=CURRENT_TIMESTAMP
        """, (pref_type, food_name, detail, confidence))
        conn.commit()
        return get_preference(pref_type, food_name)
    finally:
        conn.close()


def get_preference(pref_type: str, food_name: str) -> dict:
    """获取单条偏好。"""
    conn = _get_db()
    try:
        row = conn.execute(
            "SELECT * FROM food_preferences WHERE pref_type=? AND food_name=?",
            (pref_type, food_name)
        ).fetchone()
        return dict(row) if row else {}
    finally:
        conn.close()


def get_all_preferences() -> dict:
    """
    获取所有饮食喜好，按类型分组。
    返回: {
        "likes": ["鸡胸肉", "鱼", ...],
        "dislikes": ["羊肉", "香菜", ...],
        "habits": ["吃食堂", "周末自己做饭"],
        "cuisines": ["川菜", "粤菜"],
        "meal_patterns": ["不吃早餐"],
        "all_details": {pref_type: {food_name: detail}, ...}
    }
    """
    conn = _get_db()
    try:
        rows = conn.execute(
            "SELECT * FROM food_preferences ORDER BY pref_type, confidence DESC, id"
        ).fetchall()
        result = {
            "likes": [], "dislikes": [], "habits": [],
            "cuisines": [], "meal_patterns": [], "all_details": {}
        }
        for r in rows:
            t = r["pref_type"]
            fn = r["food_name"]
            if t == "like":
                result["likes"].append(fn)
            elif t == "dislike":
                result["dislikes"].append(fn)
            elif t == "habit":
                result["habits"].append(fn)
            elif t == "cuisine":
                result["cuisines"].append(fn)
            elif t == "meal_pattern":
                result["meal_patterns"].append(fn)
            if t not in result["all_details"]:
                result["all_details"][t] = {}
            result["all_details"][t][fn] = {
                "detail": r["detail"],
                "confidence": r["confidence"],
            }
        return result
    finally:
        conn.close()


def get_preference_summary() -> str:
    """
    返回人类可读的饮食喜好摘要。
    例如："✅ 喜欢：鱼、鸡胸肉、豆腐 | ❌ 不吃：羊肉、香菜 | 🍳 习惯：吃食堂 | 🌶️ 偏好菜系：川菜"
    """
    prefs = get_all_preferences()
    parts = []
    if prefs["likes"]:
        parts.append("✅ 喜欢：" + "、".join(prefs["likes"]))
    if prefs["dislikes"]:
        parts.append("❌ 不吃：" + "、".join(prefs["dislikes"]))
    if prefs["habits"]:
        parts.append("🍳 习惯：" + "、".join(prefs["habits"]))
    if prefs["cuisines"]:
        parts.append("🌶️ 偏好：" + "、".join(prefs["cuisines"]))
    if prefs["meal_patterns"]:
        parts.append("⏰ 模式：" + "、".join(prefs["meal_patterns"]))
    return " | ".join(parts) if parts else "📭 暂无饮食喜好记录"


def save_preferences_batch(preferences: list) -> int:
    """
    批量保存偏好。
    preferences: [{"pref_type": "like", "food_name": "鱼", "detail": "清蒸最好"}, ...]
    返回保存/更新的条数。
    """
    count = 0
    for p in preferences:
        save_preference(
            pref_type=p["pref_type"],
            food_name=p["food_name"],
            detail=p.get("detail"),
            confidence=p.get("confidence", "explicit"),
        )
        count += 1
    return count


def infer_preferences_from_history(min_count: int = 2) -> dict:
    """
    从历史饮食记录中自动推断喜好。
    规则：
    - 某种食物出现 >= min_count 次 → 推断为"喜欢"(like, confidence=inferred)
    - 已经明确记录(explicit)的不会被覆盖
    返回新增的偏好数量。
    """
    conn = _get_db()
    try:
        # 统计每餐中每种食物出现的次数
        rows = conn.execute("""
            SELECT food_name, COUNT(*) as cnt
            FROM meal_items
            GROUP BY food_name
            HAVING cnt >= ?
            ORDER BY cnt DESC
        """, (min_count,)).fetchall()

        added = 0
        for r in rows:
            food_name = r["food_name"]
            # 检查是否已存在（包括 dislike）
            existing = conn.execute(
                "SELECT pref_type, confidence FROM food_preferences WHERE food_name=?",
                (food_name,)
            ).fetchone()
            if existing:
                # 已有明确喜好不覆盖
                if existing["confidence"] == "explicit":
                    continue
                # 如果是 inferred 的 dislike 但吃了多次，转为 like
                if existing["pref_type"] == "dislike":
                    conn.execute("""
                        UPDATE food_preferences SET pref_type='like', confidence='inferred'
                        WHERE food_name=?
                    """, (food_name,))
                    added += 1
                    continue
            # 如果是明确的 dislike 就不添加
            if existing and existing["pref_type"] == "dislike" and existing["confidence"] == "explicit":
                continue
            # 新增 inferred like
            if not existing:
                conn.execute("""
                    INSERT OR IGNORE INTO food_preferences (pref_type, food_name, detail, confidence)
                    VALUES ('like', ?, '从历史记录中自动推断', 'inferred')
                """, (food_name,))
                added += 1

        conn.commit()
        return {
            "added": added,
            "total_inferred": conn.execute(
                "SELECT COUNT(*) FROM food_preferences WHERE confidence='inferred'"
            ).fetchone()[0],
            "total_explicit": conn.execute(
                "SELECT COUNT(*) FROM food_preferences WHERE confidence='explicit'"
            ).fetchone()[0],
        }
    finally:
        conn.close()


def get_preference_guided_recommendations(
    meal_type: str = None,
    max_items: int = 5,
    include_snacks: bool = False
) -> dict:
    """
    根据用户喜好生成个性化饮食推荐。
    返回: {
        "liked_foods": [...],   # 用户吃过的/喜欢的食物
        "avoid_foods": [...],   # 用户不吃的食物
        "recommended_meals": [  # 基于喜好推荐的具体组合
            {"meal": "早餐", "suggestions": ["牛奶燕麦+鸡蛋", ...]},
            ...
        ],
        "summary": str,         # 喜好摘要
    }
    """
    prefs = get_all_preferences()
    profile = get_user_profile()

    # 确定餐次时间参考
    meal_templates = {
        "breakfast": {
            "label": "早餐",
            "base": ["牛奶", "鸡蛋", "燕麦", "全麦面包", "豆浆", "红薯", "小米粥"],
            "protein_hint": ["鸡蛋", "牛奶", "豆浆", "酸奶"],
        },
        "lunch": {
            "label": "午餐",
            "base": ["米饭", "鸡胸肉", "豆腐", "青菜", "鱼", "牛肉", "鸡蛋"],
            "protein_hint": ["鸡胸肉", "鱼", "牛肉", "豆腐", "鸡蛋", "虾"],
        },
        "dinner": {
            "label": "晚餐",
            "base": ["杂粮饭", "鱼", "豆腐", "蔬菜", "鸡腿", "菌菇", "番茄"],
            "protein_hint": ["鱼", "豆腐", "鸡腿", "鸡蛋", "虾仁", "瘦肉"],
        },
        "snack": {
            "label": "加餐",
            "base": ["苹果", "香蕉", "坚果", "酸奶", "蛋白棒", "橙子", "黄瓜"],
            "protein_hint": ["蛋白棒", "酸奶", "坚果", "鸡蛋"],
        },
    }

    # 选择模板
    if meal_type and meal_type in meal_templates:
        templates = [meal_templates[meal_type]]
    elif include_snacks:
        templates = list(meal_templates.values())
    else:
        templates = [v for k, v in meal_templates.items() if k != "snack"]

    # 过滤掉不吃的
    dislikes = set(prefs.get("dislikes", []))
    likes = set(prefs.get("likes", []))
    cuisines = prefs.get("cuisines", [])

    recommended_meals = []
    for tmpl in templates:
        # 从 base 中筛掉不吃的
        candidates = [f for f in tmpl["base"] if f not in dislikes]

        # 把用户喜欢的优先排在前面
        liked_here = [f for f in tmpl["protein_hint"] if f in likes]
        other_ok = [f for f in tmpl["protein_hint"]
                    if f not in likes and f not in dislikes]
        preferred_protein = liked_here + other_ok

        # 组合建议
        suggestions = []
        if preferred_protein:
            prot = preferred_protein[0]
            suggestions.append(f"{prot}+蔬菜+主食")
        if len(preferred_protein) > 1:
            prot2 = preferred_protein[1]
            suggestions.append(f"{prot2}+菌菇+少量主食")
        # 如果有爱吃的主食
        liked_staple = [f for f in tmpl["base"] if f in likes and f not in tmpl["protein_hint"]]
        if liked_staple:
            staple = liked_staple[0]
            if preferred_protein:
                suggestions.append(f"{preferred_protein[0]}+{staple}")

        recommended_meals.append({
            "meal": tmpl["label"],
            "suggestions": suggestions[:max_items],
            "preferred_protein": preferred_protein[:3],
        })

    return {
        "liked_foods": list(likes),
        "avoid_foods": list(dislikes),
        "cuisines": cuisines,
        "habits": prefs.get("habits", []),
        "recommended_meals": recommended_meals,
        "summary": get_preference_summary(),
    }


def delete_preference(pref_type: str = None, food_name: str = None) -> bool:
    """删除偏好。可传 pref_type 删除一类，或 food_name 删除特定食物。"""
    conn = _get_db()
    try:
        if pref_type and food_name:
            conn.execute(
                "DELETE FROM food_preferences WHERE pref_type=? AND food_name=?",
                (pref_type, food_name)
            )
        elif pref_type:
            conn.execute(
                "DELETE FROM food_preferences WHERE pref_type=?",
                (pref_type,)
            )
        elif food_name:
            conn.execute(
                "DELETE FROM food_preferences WHERE food_name=?",
                (food_name,)
            )
        else:
            return False
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()
