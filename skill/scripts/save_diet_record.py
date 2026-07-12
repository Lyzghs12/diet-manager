"""
饮食管家 — CLI 快捷记录保存/查询工具

用法：
  python scripts/save_diet_record.py save \\
    --meal lunch \\
    --food "番茄炒蛋,米饭200g,鸡胸肉100g" \\
    --calories 500 \\
    --protein 35 \\
    --date 2026-01-15

  python scripts/save_diet_record.py query --days 7

  python scripts/save_diet_record.py trend

  python scripts/save_diet_record.py weight --kg 65.5

  python scripts/save_diet_record.py status
"""

import sys
import os
import argparse

# 确保能找到同目录下的 db.py
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import (
    save_diet_record, get_diet_record, get_diet_records,
    get_weekly_trend, get_user_profile, save_user_profile,
    save_weight, get_weight_history, check_connection,
    save_analysis, get_recent_analyses,
    save_preference, get_all_preferences, get_preference_summary,
    get_preference_guided_recommendations, infer_preferences_from_history,
    save_preferences_batch, delete_preference
)


def cmd_save(args):
    """保存一条饮食记录。"""
    meal_items = []
    if args.food:
        foods = args.food.split(",")
        for f in foods:
            f = f.strip()
            if f:
                meal_items.append({
                    "meal_type": args.meal or "lunch",
                    "food_name": f,
                    "serving_size": args.serving or "",
                    "calories": args.calories or 0,
                    "protein": args.protein or 0,
                    "carbs": args.carbs or 0,
                    "fat": args.fat or 0,
                })

    result = save_diet_record(
        record_date=args.date,
        meal_items_data=meal_items if meal_items else None,
        total_calories=sum(i.get("calories", 0) for i in meal_items) if args.calories is None else args.calories,
        total_protein=sum(i.get("protein", 0) for i in meal_items) if args.protein is None else args.protein,
        total_carbs=sum(i.get("carbs", 0) for i in meal_items) if args.carbs is None else args.carbs,
        total_fat=sum(i.get("fat", 0) for i in meal_items) if args.fat is None else args.fat,
        notes=args.notes,
    )
    if result:
        print(f"✅ 已保存 {result.get('record_date', args.date)} 的饮食记录 (ID: {result.get('id')})")
        if result.get("meal_items"):
            print(f"   含 {len(result['meal_items'])} 项食物明细")
    else:
        print("⚠️ 保存失败或无数据")
    return result


def cmd_query(args):
    """查询最近 N 天的饮食记录。"""
    records = get_diet_records(days=args.days)
    if not records:
        print(f"📭 最近 {args.days} 天无饮食记录")
        return

    print(f"📊 最近 {args.days} 天饮食记录（共 {len(records)} 天有记录）：")
    print("-" * 60)
    for r in records:
        cal = r.get("total_calories", 0)
        pro = r.get("total_protein", 0)
        print(f"  {r['record_date']}  |  热量 {cal:.0f}kacl  |  蛋白质 {pro:.0f}g")
    print("-" * 60)

    logged = [r for r in records if r.get("total_calories")]
    if logged:
        avg_cal = sum(r["total_calories"] for r in logged) / len(logged)
        avg_pro = sum(r.get("total_protein", 0) for r in logged) / len(logged)
        print(f"  日均: 热量 {avg_cal:.0f}kcal  |  蛋白质 {avg_pro:.0f}g")


def cmd_trend(args):
    """输出周趋势分析。"""
    trend = get_weekly_trend()
    print("📈 最近 7 天饮食趋势分析：")
    print("-" * 50)
    print(f"  有记录天数: {trend['days_logged']} / 7")
    if trend["days_logged"] > 0:
        print(f"  日均热量:   {trend['avg_calories']:.0f} kcal")
        print(f"  日均蛋白质: {trend['avg_protein']:.0f} g")
        print(f"  日均碳水:   {trend['avg_carbs']:.0f} g")
        print(f"  日均脂肪:   {trend['avg_fat']:.0f} g")
        print(f"  热量稳定性: {trend['calorie_consistency']}")
        print(f"  蛋白质评估: {trend['protein_adequacy']}")
        print(f"\n  💡 {trend['recommendation']}")


def cmd_weight(args):
    """记录或查询体重。"""
    if args.kg is not None:
        result = save_weight(
            record_date=args.date,
            weight_kg=args.kg,
            body_fat_percent=args.body_fat,
            notes=args.notes,
        )
        print(f"✅ 已记录体重: {args.kg}kg ({args.date or '今天'})")
    else:
        history = get_weight_history(days=args.days or 30)
        if not history:
            print("📭 无体重记录")
            return
        print("📊 体重历史：")
        print("-" * 40)
        for w in history:
            bf = f"  体脂{ w['body_fat_percent']}%" if w.get("body_fat_percent") else ""
            print(f"  {w['record_date']}  {w['weight_kg']}kg{bf}")


def cmd_status(args):
    """查看数据库状态。"""
    conn_status = check_connection()
    print("🔌 数据库状态:")
    print(f"  状态: {conn_status['status']}")
    if conn_status["status"] == "ok":
        print(f"  SQLite: {conn_status['sqlite_version']}")
        print(f"  路径: {conn_status['db_path']}")
        print(f"  表: {', '.join(conn_status['tables'])}")

    profile = get_user_profile()
    if profile:
        print(f"\n👤 用户配置:")
        print(f"  身高: {profile.get('height_cm', '-')}cm")
        print(f"  体重: {profile.get('weight_kg', '-')}kg")
        print(f"  目标: {profile.get('goal', '-')}")
        print(f"  TDEE: {profile.get('tdee', '-')}kcal")
        print(f"  目标热量: {profile.get('target_calories', '-')}kcal")
    else:
        print("\n👤 用户配置: 未设置")

    # Show preferences too
    pref_summary = get_preference_summary()
    print(f"\n🍽️ 饮食喜好:")
    print(f"  {pref_summary}")


def cmd_pref(args):
    """管理饮食喜好。"""
    if args.action == "list":
        prefs = get_all_preferences()
        print("🍽️ 饮食喜好记录：")
        print("=" * 50)
        print(f"  {get_preference_summary()}")
        if prefs["all_details"]:
            print("\n📋 详细记录：")
            for ptype, foods in prefs["all_details"].items():
                for fname, info in foods.items():
                    conf = "⭐ 用户明确" if info["confidence"] == "explicit" else "🔍 自动推断"
                    detail_str = f" — {info['detail']}" if info.get("detail") else ""
                    print(f"  {conf} | {ptype}: {fname}{detail_str}")

    elif args.action == "add":
        count = 0
        for food in args.food.split(","):
            food = food.strip()
            if food:
                save_preference(args.pref_type, food, args.detail)
                count += 1
        print(f"✅ 已添加 {count} 条「{args.pref_type}」记录")

    elif args.action == "like":
        count = 0
        for food in args.food.split(","):
            food = food.strip()
            if food:
                save_preference("like", food, args.detail)
                count += 1
        print(f"✅ 已记录 {count} 个喜欢食物")

    elif args.action == "dislike":
        count = 0
        for food in args.food.split(","):
            food = food.strip()
            if food:
                save_preference("dislike", food, args.detail)
                count += 1
        print(f"✅ 已记录 {count} 个不喜欢食物")

    elif args.action == "infer":
        result = infer_preferences_from_history(min_count=args.min_count or 2)
        print("🔍 从历史记录自动推断喜好：")
        print(f"  新增推断: {result['added']} 条")
        print(f"  累计推断: {result['total_inferred']} 条")
        print(f"  用户明确: {result['total_explicit']} 条")

    elif args.action == "recommend":
        recs = get_preference_guided_recommendations(
            meal_type=args.meal,
            include_snacks=args.snacks
        )
        print("🎯 基于你口味的饮食推荐：")
        print(f"  {recs['summary']}")
        print()
        for meal in recs["recommended_meals"]:
            print(f"  🍳 {meal['meal']}：")
            for s in meal["suggestions"]:
                print(f"    • {s}")
            if meal["preferred_protein"]:
                print(f"    推荐蛋白来源: {', '.join(meal['preferred_protein'])}")
            print()

    elif args.action == "delete":
        ok = delete_preference(pref_type=args.pref_type, food_name=args.food_name)
        print(f"{'✅ 已删除' if ok else '⚠️ 未找到匹配记录'}")

    elif args.action == "habit":
        save_preference("habit", args.text, args.detail)
        print(f"✅ 已记录习惯: {args.text}")

    elif args.action == "cuisine":
        save_preference("cuisine", args.text, args.detail)
        print(f"✅ 已记录菜系偏好: {args.text}")


def main():
    parser = argparse.ArgumentParser(description="饮食管家 CLI")
    sub = parser.add_subparsers(dest="command")

    # save
    p_save = sub.add_parser("save", help="保存饮食记录")
    p_save.add_argument("--date", default=None, help="日期 (YYYY-MM-DD)")
    p_save.add_argument("--meal", default="lunch", choices=["breakfast", "lunch", "dinner", "snack"], help="餐次")
    p_save.add_argument("--food", default="", help="食物名（逗号分隔）")
    p_save.add_argument("--serving", default="", help="份量描述")
    p_save.add_argument("--calories", type=float, default=None, help="总热量")
    p_save.add_argument("--protein", type=float, default=None, help="总蛋白质")
    p_save.add_argument("--carbs", type=float, default=None, help="总碳水")
    p_save.add_argument("--fat", type=float, default=None, help="总脂肪")
    p_save.add_argument("--notes", default="", help="备注")
    p_save.set_defaults(func=cmd_save)

    # query
    p_q = sub.add_parser("query", help="查询饮食记录")
    p_q.add_argument("--days", type=int, default=7, help="最近 N 天")
    p_q.set_defaults(func=cmd_query)

    # trend
    p_t = sub.add_parser("trend", help="周趋势分析")
    p_t.set_defaults(func=cmd_trend)

    # weight
    p_w = sub.add_parser("weight", help="体重管理")
    p_w.add_argument("--kg", type=float, default=None, help="体重")
    p_w.add_argument("--body-fat", type=float, default=None, dest="body_fat", help="体脂率")
    p_w.add_argument("--date", default=None, help="日期")
    p_w.add_argument("--days", type=int, default=None, help="查询天数")
    p_w.add_argument("--notes", default="", help="备注")
    p_w.set_defaults(func=cmd_weight)

    # status
    sub.add_parser("status", help="查看状态").set_defaults(func=cmd_status)

    # ── 饮食喜好 ──
    p_pref = sub.add_parser("pref", help="管理饮食喜好")
    pref_sub = p_pref.add_subparsers(dest="action")

    p_pref_list = pref_sub.add_parser("list", help="列出所有喜好")
    p_pref_list.set_defaults(func=cmd_pref)

    p_pref_add = pref_sub.add_parser("add", help="添加偏好")
    p_pref_add.add_argument("--pref-type", default="like", choices=["like", "dislike", "habit", "cuisine", "meal_pattern"], help="偏好类型")
    p_pref_add.add_argument("--food", required=True, help="食物名（逗号分隔）")
    p_pref_add.add_argument("--detail", default="", help="备注")
    p_pref_add.set_defaults(func=cmd_pref)

    p_pref_like = pref_sub.add_parser("like", help="记录喜欢的食物")
    p_pref_like.add_argument("--food", required=True, help="喜欢的食物（逗号分隔）")
    p_pref_like.add_argument("--detail", default="", help="备注")
    p_pref_like.set_defaults(func=cmd_pref)

    p_pref_dislike = pref_sub.add_parser("dislike", help="记录不吃的食物")
    p_pref_dislike.add_argument("--food", required=True, help="不吃的食物（逗号分隔）")
    p_pref_dislike.add_argument("--detail", default="", help="备注，如'过敏'")
    p_pref_dislike.set_defaults(func=cmd_pref)

    p_pref_infer = pref_sub.add_parser("infer", help="从历史记录自动推断喜好")
    p_pref_infer.add_argument("--min-count", type=int, default=2, help="最少出现次数（默认2）")
    p_pref_infer.set_defaults(func=cmd_pref)

    p_pref_rec = pref_sub.add_parser("recommend", help="根据喜好推荐食物")
    p_pref_rec.add_argument("--meal", default=None, choices=["breakfast", "lunch", "dinner", "snack"], help="指定餐次")
    p_pref_rec.add_argument("--snacks", action="store_true", help="包含加餐")
    p_pref_rec.set_defaults(func=cmd_pref)

    p_pref_del = pref_sub.add_parser("delete", help="删除偏好")
    p_pref_del.add_argument("--pref-type", default=None, help="偏好类型")
    p_pref_del.add_argument("--food-name", default=None, help="食物名")
    p_pref_del.set_defaults(func=cmd_pref)

    p_pref_habit = pref_sub.add_parser("habit", help="记录饮食习惯")
    p_pref_habit.add_argument("--text", required=True, help="习惯描述，如'吃食堂'")
    p_pref_habit.add_argument("--detail", default="", help="备注")
    p_pref_habit.set_defaults(func=cmd_pref)

    p_pref_cuisine = pref_sub.add_parser("cuisine", help="记录菜系偏好")
    p_pref_cuisine.add_argument("--text", required=True, help="菜系，如'川菜'")
    p_pref_cuisine.add_argument("--detail", default="", help="备注")
    p_pref_cuisine.set_defaults(func=cmd_pref)

    args = parser.parse_args()
    if args.command:
        args.func(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
