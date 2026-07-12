# 饮食管家 Skill — 迭代升级说明

> 记录格式：做了什么 → 要求是什么 → 最终实现了什么功能

---

## 迭代 1：基础饮食管家（v1.0.0）

### 做了什么

创建了饮食管家 Skill 的第一个版本。从零开始搭建了整个技能框架。

### 要求是什么

需要能处理用户的饮食营养相关需求：
- 用户描述目标（减脂、增肌、维持体重）后能给出饮食建议
- 用户上传饮食记录后能进行营养分析
- 能以中餐场景为核心（食堂、外卖、在家做饭）
- 要有科学的营养计算公式，不能凭感觉推荐

### 实现了什么功能

完成了一套完整的饮食管理技能框架：

**核心公式支持：**
- Mifflin-St Jeor BMR 公式（男/女分别计算）
- 5 级 PAL 活动系数 → TDEE 计算
- 5 种热量策略（减脂快速/温和、维持、增肌干净/增重）

**参考数据：**
- 食物热量速查词典（200+ 条，主食/肉类/水产/蔬菜/水果/零食/中餐菜品/酱料/外卖/补剂 10 大类）
- 中国常见饮食场景参考（13 个场景：食堂、外卖、便利店、聚餐、火锅、烧烤、差旅等）

**四大工作流场景：**
| 场景 | 功能 |
|------|------|
| A. 当日饮食建议 | 根据身体数据+目标计算热量，推荐三餐+加餐 |
| B. 当日分析+次日改进 | 解析用户饮食记录，评估营养，给出改进建议和明日参考菜单 |
| C. 长期营养方案 | 7 天食谱循环，考虑食材复用和预算 |
| D. 图片评估 | 识别图片中的食物并评估搭配合理性 |

---

## 迭代 2：持久化存储与 Excel 报告（v1.1.0）

### 做了什么

在第一版的基础上，增加了数据库存储和文件导出能力。

### 要求是什么

- 第一版所有分析"看过就忘"，不能追踪历史趋势
- 生成的计划不能保存到本地
- 没有体重追踪功能
- 无法对比连续多天的饮食变化

### 实现了什么功能

**SQLite 持久化（3 个脚本）：**

| 脚本 | 功能 |
|------|------|
| `scripts/db.py` | 数据库核心模块。6 张表（user_profile、diet_records、meal_items、weight_records、analysis_history、food_preferences），完整的 CRUD + 趋势分析 |
| `scripts/generate_xlsx.py` | XLSX 报告生成器。3 种报告（当日计划 / 分析报告 / 周计划），含格式化的 Excel 表格（深色表头、交替行底色、营养素占比多 Sheet） |
| `scripts/save_diet_record.py` | CLI 快捷工具。支持 save/query/trend/weight/status 等 6 个子命令 |

**趋势分析机制：**
- `get_weekly_trend()` 自动扫描过去 7 天饮食记录
- 分析热量稳定性（稳定/波动大/偏少/偏多）
- 分析蛋白质充足度（充足/不足/良好）
- 生成可读的建议文本

**所有 4 个场景集成了持久化步骤：**
- 用户配置保存后可复用
- 每次分析结果自动入库
- 输出文件统一为 `.xlsx` 格式，保存在 `D:\hermes\output\diet-reports\`

---

## 迭代 3：个性化推荐 — 饮食喜好系统（v2.0.0）

### 做了什么

给系统加上了"记忆口味"的能力。

### 要求是什么

- 推荐总是"千人一面"——喜欢鱼的人得到鸡胸肉推荐，不吃羊肉的人方案里出现羊肉
- 用户说"随便吃什么"时系统做不出有依据的选择
- 历史饮食记录没有被用来学习用户的口味偏好
- 希望系统能越用越懂用户

### 实现了什么功能

**新增 `food_preferences` 表，支持 5 种偏好类型：**

| 类型 | 说明 | 示例 |
|------|------|------|
| `like` | 喜欢的食物 | 鱼、豆腐、鸡胸肉 |
| `dislike` | 不吃的食物/过敏原 | 羊肉、海鲜 |
| `habit` | 饮食习惯 | 吃食堂、周末自己做饭 |
| `cuisine` | 偏好菜系 | 川菜、清淡 |
| `meal_pattern` | 进餐模式 | 不吃早餐 |

**两种来源：**
- **explicit（明确记录）** — 用户直接告诉系统。优先级高，不会被自动推断覆盖。
- **inferred（自动推断）** — 同一种食物在历史记录中出现 ≥2 次，自动学会。通过 `infer_preferences_from_history()` 实现。

**个性化推荐规则（`get_preference_guided_recommendations()`）：**
1. ✅ 优先推荐用户喜欢列表中的食物作为蛋白质来源
2. ❌ 完全避开用户不吃的任何食物
3. 🍳 匹配饮食习惯调整推荐场景（食堂/外卖/自炊）
4. 🌶️ 匹配菜系偏好调整风味风格

**所有 4 个场景新增 Step 0（喜好检查）：**
- 每次推荐前先查用户的口味
- 如果有 dislikes 则永久排除
- 如果有 likes 则优先选用
- 用户记录饮食后自动调用 `infer_preferences_from_history()` 更新推断

**CLI 新增 `pref` 子命令：**
```bash
python save_diet_record.py pref list         # 列出所有喜好
python save_diet_record.py pref like --food "鱼,豆腐"  # 记录喜欢
python save_diet_record.py pref dislike --food "羊肉"  # 记录不吃
python save_diet_record.py pref habit --text "吃食堂"  # 记录习惯
python save_diet_record.py pref cuisine --text "川菜"  # 记录菜系
python save_diet_record.py pref infer                # 自动推断
python save_diet_record.py pref recommend --meal lunch # 获取个性化推荐
```

---

## 最终成果总结

| 版本 | 核心能力 | 规模 |
|------|---------|------|
| v1.0.0 | BMR/TDEE 计算 + 4 场景工作流 + 200+ 条食物数据 | SKILL.md + 2 references |
| v1.1.0 | SQLite 持久化（6 表）+ xlsx 报告 + CLI 工具 | +3 scripts |
| v2.0.0 | 喜好系统（5 种偏好）+ 自动推断 + 个性化推荐 | 更新 db.py + SKILL.md |

**当前项目文件（共 12 个）：**
```
diet-manager/
├── skill/SKILL.md                    # 技能定义（含 yaml 前端配置，~450 行）
├── skill/scripts/db.py               # 数据库核心（~750 行，含 CRUD + 趋势 + 偏好）
├── skill/scripts/generate_xlsx.py    # XLSX 报告生成器（~500 行）
├── skill/scripts/save_diet_record.py # CLI 工具（~300 行）
├── skill/references/food-calorie-dict.md        # 食物热量词典（200+ 条）
├── skill/references/chinese-meal-scenarios.md   # 饮食场景参考（13 场景）
├── skill/references/food-cost-effectiveness.md  # 预算性价比排名
├── data/input/5-6月个人饮食记录清单.xlsx          # 真实测试数据（61 天记录）
├── data/output/                               # 生成的 xlsx 报告
├── tests/test_record.md                        # 测试记录（8 项测试，全部通过）
├── iteration/iteration_log.md                  # 本文件
└── README.md                                   # 项目说明
```
