# shift-fairness-csp-solver

科室排班公平度约束求解器 — 用 CSP 精确算法求解护士排班公平度问题，输出公平度评分、冲突节点列表和 CLI 彩色报告，帮助护士长快速识别排班不公并获得可证明最优解。

## 项目背景

护士排班是医院日常管理中的重要环节，传统依赖护士长人工安排不仅耗时，还容易出现「连班过多」「周末分配不均」「夜班负担倾斜」等公平度问题。现有排班软件多聚焦于「自动排班」，而非「公平度分析与量化评估」。

本工具专注于**公平度检测与优化建议**，不替代护士长决策，而是提供可解释的量化指标和调整建议。

## 核心功能

- **CSP 约束求解**：基于 python-constraint 精确求解，保证解的数学最优性
- **多维公平度评估**：连班次数、夜班频次、周末班均衡、总班次均衡
- **冲突节点识别**：定位具体的护士-日期冲突组合，输出严重度评分
- **CLI 彩色报告**：基于 Rich 库输出可视化仪表盘
- **JSON 输出支持**：便于对接其他系统
- **配置化约束**：通过 YAML 文件定制各科室特殊规则

## 目录结构

```
shift-fairness-csp-solver/
├── src/
│   ├── __init__.py
│   ├── models.py          # 数据模型
│   ├── data_loader.py    # 数据读取
│   ├── constraint_model.py # CSP 约束建模
│   ├── solver.py         # 约束求解器
│   ├── fairness.py       # 公平度计算
│   ├── reporter.py       # CLI 报告生成
│   ├── config.py         # 配置系统
│   └── logger.py         # 日志
├── data/
│   └── sample_schedule.csv # 示例排班数据
├── config/
│   └── default.yaml      # 默认配置
├── tests/
│   └── ...               # 测试用例
├── README.md
├── requirements.txt
└── .gitignore
```

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### 评估排班公平度

```bash
python -m src.cli evaluate --input data/sample_schedule.csv
```

### 求解优化排班

```bash
python -m src.cli solve --input data/sample_schedule.csv --output optimized_schedule.csv
```

### JSON 格式输出

```bash
python -m src.cli evaluate --input data/sample_schedule.csv --format json
```

### 批量评估

```bash
python -m src.cli evaluate --input-dir data/
```

批量评估模式下，工具会自动扫描指定目录内的所有 CSV 文件，逐个评估并生成对比报告。

## 批量评估结果解读

### 对比报告格式

批量评估输出一个 Rich 彩色表格，包含以下列：

| 列名 | 说明 |
|------|------|
| 排名 | 按公平度分数从高到低排序 |
| 文件名 | 排班数据文件名 |
| 公平度 | 总分 (0-100) |
| 连班 | 连班次数维度得分 |
| 夜班 | 夜班频次维度得分 |
| 周末 | 周末班均衡维度得分 |
| 总班次 | 总班次均衡维度得分 |

表格底部标注：
- 🏆 最优排班（分数最高）
- ⚠️ 最差排班（分数最低）

### 结果解读指南

**分数等级参考：**
- 90-100：优秀排班，公平度良好
- 70-89：正常范围，存在轻微不均
- 50-69：存在明显公平度问题，需关注
- 50以下：严重不公平，需立即调整

**维度关注重点：**
- 连班分数低：存在连班超限问题（连续工作天数过多）
- 夜班分数低：夜班分配严重不均
- 周末分数低：周末班倾斜明显
- 总班次分数低：整体工作量分配不均衡

**调整优先级建议：**
1. 优先解决连班问题（高严重度）
2. 其次关注夜班不均
3. 再处理周末班不均
4. 最后看总班次平衡

### 批量评估示例

```bash
# 评估 data/ 目录下所有排班文件
python -m src.cli evaluate --input-dir data/

# 输出示例：
# ┌──────┬─────────────────────┬────────┬──────┬──────┬──────┬──────┐
# │ 排名 │ 文件名               │ 公平度 │ 连班 │ 夜班 │ 周末 │ 总班次│
# ├──────┼─────────────────────┼────────┼──────┼──────┼──────┼──────┤
# │  1   │ schedule_q1.csv     │ 85.2   │ 88   │ 82   │ 80   │ 86   │
# │  2   │ schedule_q2.csv     │ 72.1   │ 75   │ 68   │ 70   │ 78   │
# │  3   │ sample_schedule.csv │ 57.4   │ 45   │ 55   │ 62   │ 68   │
# └──────┴─────────────────────┴────────┴──────┴──────┴──────┴──────┘
# 🏆 最优排班: schedule_q1.csv (85.2分)
# ⚠️ 最差排班: sample_schedule.csv (57.4分)
```

## 输入文件格式

### CSV 格式

```csv
date,nurse_id,nurse_name,shift_type
2024-01-01,N001,张三,early
2024-01-01,N002,李四,mid
2024-01-01,N003,王五,night
2024-01-01,N004,赵六,off
...
```

### Excel 格式

- Sheet 名：`schedule`
- 列：`date, nurse_id, nurse_name, shift_type`

## 配置说明

通过 `config/default.yaml` 或自定义 YAML 文件配置约束参数：

```yaml
max_consecutive_shifts: 5      # 连班上限制
night_shift_balance_threshold: 3  # 夜班均衡阈值（标准差）
weekend_balance_threshold: 2    # 周末班均衡阈值
shift_variance_threshold: 3   # 总班次方差阈值
```

## 输出示例

### 文本输出（默认）

```
[yellow]警告: 排班数据存在以下问题:[/yellow]
  • 同一班次有多个护士: 已有 张三，新增 孙七 (2024-01-01 early)
  • 同一班次有多个护士: 已有 张三，新增 孙七 (2024-01-02 mid)
  • ...（共30条警告，数据中存在故意的公平度问题）

2026-05-18 06:49:56 - shift_fairness - INFO - 公平度评分: 57.4/100 (consecutive_shifts=0.0, night_shifts=56.6, weekend_balance=91.1, total_shifts=100.0)
2026-05-18 06:49:56 - shift_fairness - WARNING - 冲突检测: consecutive_shifts [high严重], 涉及: N002
┌────────────────────┐
│ 排班公平度评估报告 │
└────────────────────┘

公平度总分: 57.4/100

📊 各维度评分:
┌──────────────────────┬────────────────────┐
│ 维度                 │ 评分               │
├──────────────────────┼────────────────────┤
│ 连班次数             │ ░░░░░░░░░░ 0/100   │
│ 夜班频次             │ █████░░░░░ 57/100  │
│ 周末班均衡           │ █████████░ 91/100  │
│ 总班次均衡           │ ██████████ 100/100 │
└──────────────────────┴────────────────────┘

⚠️ 冲突节点 (1):
  [HIGH] 护士 李四 连上 11 天班次
┌──────────────┐
│ 排班调整建议 │
└──────────────┘

💡 共生成 1 条调整建议:

🔴 高优先级:
┌──────┬───────────────────────────────────────────────────────┬──────────┐
│ 序号 │ 调整内容                                              │  已验证  │
├──────┼───────────────────────────────────────────────────────┼──────────┤
│  1   │ 将护士 李四 在 2024-01-15 的 night班 与护士 张三 对调 │    ✓     │
└──────┴───────────────────────────────────────────────────────┴──────────┘
```

**关键信息解读：**
- 公平度总分 57.4/100：存在明显公平度问题
- 连班次数 0/100：存在严重的连班问题（李四连上11天）
- 夜班频次 57/100：夜班分配不均
- 周末班均衡 91/100：周末班分配较公平
- 总班次均衡 100/100：总班次分配均匀
- 冲突节点 [HIGH]：李四连上11天班次，严重程度高，需优先调整
- 调整建议已验证：经检验，该调整不会引入新冲突

## 命令行参数详解

### 全局参数

| 参数 | 说明 |
|------|------|
| `--version`, `-V` | 显示版本号 |
| `--log-level`, `-l` | 日志级别 (DEBUG/INFO/WARNING/ERROR)，默认 INFO |

### evaluate 子命令

评估现有排班表的公平度（不修改数据）。

```bash
python -m src.cli evaluate --input data/sample_schedule.csv [选项]
```

| 参数 | 说明 |
|------|------|
| `--input`, `-i` | **必需**。输入排班文件路径 (CSV/Excel) |
| `--format`, `-f` | 输出格式：`text`（默认）或 `json` |
| `--config`, `-c` | 公平度配置文件路径 (YAML)，默认使用 `config/default.yaml` |

**示例：**

```bash
# 文本输出（默认）
python -m src.cli evaluate -i data/sample_schedule.csv

# JSON 格式输出
python -m src.cli evaluate -i data/sample_schedule.csv -f json

# 使用自定义配置
python -m src.cli evaluate -i data/sample_schedule.csv -c config/hospital.yaml
```

### solve 子命令

求解优化排班（尝试在满足约束的前提下找到更公平的方案）。

```bash
python -m src.cli solve --input data/sample_schedule.csv [选项]
```

| 参数 | 说明 |
|------|------|
| `--input`, `-i` | **必需**。输入排班文件路径 (CSV/Excel) |
| `--output`, `-o` | 输出文件路径，保存优化后的排班表（可选） |
| `--format`, `-f` | 输出格式：`text`（默认）或 `json` |
| `--verbose`, `-v` | 显示详细求解信息 |
| `--config`, `-c` | 公平度配置文件路径 (YAML) |

**示例：**

```bash
# 求解并查看报告
python -m src.cli solve -i data/sample_schedule.csv

# 求解并保存结果
python -m src.cli solve -i data/sample_schedule.csv -o optimized.csv

# 详细模式
python -m src.cli solve -i data/sample_schedule.csv -v
```

### report 子命令

生成综合排班报告（包含公平度评估和调整建议）。

```bash
python -m src.cli report --input data/sample_schedule.csv [选项]
```

| 参数 | 说明 |
|------|------|
| `--input`, `-i` | **必需**。输入排班文件路径 (CSV/Excel) |
| `--output`, `-o` | 输出文件路径，保存报告（可选） |

**示例：**

```bash
python -m src.cli report -i data/sample_schedule.csv -o report.txt
```

## 常见错误排查

### 1. 数据加载错误

**错误信息：** `数据加载错误: 无法识别文件格式`

**原因：** 输入文件既不是 CSV 也不是 Excel (.xlsx) 格式。

**解决：** 确保文件扩展名为 `.csv` 或 `.xlsx`，且内容格式正确。

---

### 2. 缺少必需列

**错误信息：** `数据加载错误: 缺少必需列: shift_type`

**原因：** CSV/Excel 中缺少必需的列。

**解决：** 确保包含以下列：`date`, `nurse_id`, `nurse_name`, `shift_type`

---

### 3. 无可行解

**错误信息：** `❌ 求解失败：未找到可行解`

**原因：** 当前排班约束相互冲突，无法找到满足所有约束的解。

**解决：**
- 使用 `evaluate` 命令查看具体冲突
- 检查是否有护士信息冲突（如同一人被分配多个班次）
- 调整 `config/default.yaml` 中的约束阈值

---

### 4. 求解超时

**错误信息：** `求解超时，已运行 XX 秒`

**原因：** 问题规模较大，求解时间超过默认限制。

**解决：**
- 减少护士数量或日期范围
- 使用 `evaluate` 命令快速评估而不求解

---

### 5. 公平度分数异常低

**原因：** 可能存在严重公平度问题（连班过多、夜班严重不均等）。

**解决：** 查看冲突节点列表，按建议优先级调整排班。

---

## 输出格式说明

### 文本输出（默认）

彩色 CLI 界面，包含：
- 公平度总分 (0-100)
- 各维度评分（连班次数、夜班频次、周末班均衡、总班次均衡）
- 冲突节点列表（按严重程度排序）
- 调整建议

### JSON 输出

JSON 输出包含完整评估数据，可用于对接其他系统或存档。

```json
{
  "total_score": 57.4,
  "consecutive_shifts_score": 0.0,
  "night_shift_score": 56.6,
  "weekend_score": 91.1,
  "total_shifts_score": 100.0,
  "conflicts": [
    {
      "type": "consecutive_shifts",
      "severity": "high",
      "description": "护士 李四 连上 11 天班次",
      "nurse_ids": ["N002"],
      "dates": []
    }
  ]
}
```

**JSON 字段说明：**

| 字段 | 类型 | 说明 |
|------|------|------|
| `total_score` | float | 公平度总分 (0-100) |
| `consecutive_shifts_score` | float | 连班次数维度得分 (0-100) |
| `night_shift_score` | float | 夜班频次维度得分 (0-100) |
| `weekend_score` | float | 周末班均衡维度得分 (0-100) |
| `total_shifts_score` | float | 总班次均衡维度得分 (0-100) |
| `conflicts` | array | 冲突节点列表 |
| `conflicts[].type` | string | 冲突类型 (consecutive_shifts/night_shift/weekend/total_shifts) |
| `conflicts[].severity` | string | 严重程度 (high/medium/low) |
| `conflicts[].description` | string | 冲突描述 |
| `conflicts[].nurse_ids` | array | 涉及的护士ID列表 |
| `conflicts[].dates` | array | 涉及的日期列表（可能为空，表示连续整个周期） |

## 技术栈

- **Python 3.10+**
- python-constraint: CSP 求解
- rich: CLI 彩色输出
- pandas: 数据处理
- openpyxl: Excel 支持
- pyyaml: 配置文件

## 适用场景

- 护士长排班后自检
- 护理部批量评估各科室排班质量
- 等级评审/飞行检查的自查辅助
- 排班系统公平度算法验证

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |