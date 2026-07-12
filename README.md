# 🍽️ 饮食管家 (Diet Manager) — Hermes Agent Skill

> AI 个人系统实践 — 结课项目

## 选题说明

基于日常饮食管理中的实际痛点——不知道自己吃了多少热量、蛋白质是否达标、饮食搭配是否合理——设计并实现一个 AI 驱动的饮食管家 Skill。该 Skill 部署在 Hermes Agent 上，通过自然语言交互完成饮食记录、营养分析、个性化推荐和长期规划。

## 核心功能

| 场景 | 功能 | 用户怎么说 |
|------|------|-----------|
| A. 当日饮食建议 | 根据身体数据+目标推荐三餐 | "今天吃什么" |
| B. 当日分析+次日改进 | 分析用户饮食记录，给出改进建议 | "帮我分析一下我今天吃的" |
| C. 长期方案 | 周/月饮食计划 | "给一周的减脂食谱" |
| D. 图片评估 | 识别食物图片并评估 | "看看我这顿健康吗" |



### 环境要求

- Python 3.8+
- openpyxl (内置)
- Hermes Agent

### 安装

```bash
# 将 skill 目录软链接或复制到 Hermes Agent 的 skills 目录
# 或在 Hermes 中手动加载 diet-manager skill
```

### CLI 使用

```bash
cd skill/scripts

# 查看数据库状态
python save_diet_record.py status

# 记录饮食喜好
python save_diet_record.py pref like --food "鱼,豆腐,鸡胸肉"
python save_diet_record.py pref dislike --food "羊肉,海鲜"
python save_diet_record.py pref habit --text "吃食堂"

# 查看已记录的喜好
python save_diet_record.py pref list

# 根据喜好获取推荐
python save_diet_record.py pref recommend --meal lunch

# 记录一日饮食
python save_diet_record.py save --date 2026-07-12 \
  --meal lunch --food "鸡胸肉150g,杂粮饭200g,西兰花150g" \
  --calories 480 --protein 45

# 查询历史记录
python save_diet_record.py query --days 7

# 周趋势分析
python save_diet_record.py trend

# 记录体重
python save_diet_record.py weight --kg 70.5
```

### 生成 Excel 报告

```python
import sys
sys.path.insert(0, "skill/scripts")
from generate_xlsx import generate_daily_plan, generate_weekly_plan

report_path = generate_daily_plan({
    "title": "今日饮食建议",
    "date": "2026-07-12",
    "targets": {"calories": 1800, "protein": 120, "carbs": 200, "fat": 50},
    "meals": [...],
})
# 报告保存在 D:\\hermes\\output\\diet-reports\\ 下
```

## 技术架构

```
用户输入（文字/图片）
    │
    ▼
┌─────────────────────────────────┐
│  意图解析                       │
│  (场景A/B/C/D + 目标 + 约束)    │
└──────────┬──────────────────────┘
           ▼
┌─────────────────────────────────┐
│  个性化计算                     │
│  BMR → TDEE → 热量缺口/盈余     │
└──────────┬──────────────────────┘
           ▼
┌─────────────────────────────────┐
│  喜好匹配                       │
│  likes ↑ / dislikes ✗ / habits  │
└──────────┬──────────────────────┘
           ▼
┌─────────────────────────────────┐
│  方案生成                       │
│  分餐/周计划/分析评估            │
└──────────┬──────────────────────┘
           ▼
┌─────────────────────────────────┐
│  持久化 + 输出                  │
│  SQLite存储 + xlsx报告          │
└─────────────────────────────────┘
```

## 仓库结构

```
diet-manager/
├── skill/                        # Skill 文件
│   ├── SKILL.md                  # 技能定义（含 yaml 前端配置）
│   ├── scripts/
│   │   ├── db.py                 # 数据库核心模块
│   │   ├── generate_xlsx.py      # XLSX 报告生成器
│   │   └── save_diet_record.py   # CLI 工具
│   └── references/
│       ├── food-calorie-dict.md        # 食物热量速查词典（200+条）
│       ├── chinese-meal-scenarios.md   # 中国常见饮食场景参考
│       └── food-cost-effectiveness.md  # 预算性价比排名
├── data/
│   ├── input/                    # 测试输入
│   │   ├── 5-6月个人饮食记录清单.xlsx  # 61天真实饮食记录（测试数据）
│   │   └── 屏幕截图*.png            # 输入数据截图
│   └── output/                   # 测试输出
│       ├── diet_plan_*.xlsx      # 生成的饮食计划
│       └── weekly_plan_*.xlsx    # 生成的周计划
├── tests/
│   ├── test_record.md            # 测试结果记录
│   └── 屏幕截图*.png              # 测试过程截图
├── iteration/
│   └── iteration_log.md          # 3轮迭代记录
├── .gitignore
└── README.md                     # 本文件
```

## 迭代历程

| 版本 | 迭代 | 核心改进 |
|------|------|---------|
| v1.0.0 | 基础版 | BMR/TDEE 计算 + 食物数据 + 4 场景工作流 |
| v1.1.0 | 持久化 | SQLite 存储 + xlsx 报告 + 趋势分析 |
| v2.0.0 | 个性化 | 饮食喜好系统 + 自动学习 + 个性化推荐 |

详见 [iteration/iteration_log.md](iteration/iteration_log.md)。
