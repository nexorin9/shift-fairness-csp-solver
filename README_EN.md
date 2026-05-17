# shift-fairness-csp-solver

Department Shift Scheduling Fairness Constraint Solver — Uses CSP exact algorithms to solve nurse scheduling fairness problems, outputs fairness scores, conflict node lists, and colorful CLI reports, helping head nurses quickly identify scheduling unfairness and obtain provably optimal solutions.

## Project Background

Nurse scheduling is a critical part of daily hospital management. Traditional manual scheduling by head nurses is time-consuming and often leads to fairness issues such as "excessive consecutive shifts," "uneven weekend distribution," and "night shift burden imbalance." Most existing scheduling software focuses on "auto-scheduling" rather than "fairness analysis and quantitative evaluation."

This tool focuses on **fairness detection and optimization suggestions**, not replacing head nurse decision-making, but providing explainable quantitative metrics and adjustment recommendations.

## Core Features

- **CSP Constraint Solving**: Based on python-constraint for exact solving, guaranteeing mathematical optimality
- **Multi-dimensional Fairness Evaluation**: Consecutive shifts, night shift frequency, weekend balance, total shift balance
- **Conflict Node Identification**: Locates specific nurse-date conflict combinations with severity scores
- **Colorful CLI Reports**: Visual dashboard output based on Rich library
- **JSON Output Support**: Easy integration with other systems
- **Configurable Constraints**: Custom department rules via YAML configuration

## Directory Structure

```
shift-fairness-csp-solver/
├── src/
│   ├── __init__.py
│   ├── models.py          # Data models
│   ├── data_loader.py     # Data loading
│   ├── constraint_model.py # CSP constraint modeling
│   ├── solver.py         # Constraint solver
│   ├── fairness.py       # Fairness calculation
│   ├── reporter.py       # CLI report generation
│   ├── config.py         # Configuration system
│   └── logger.py         # Logging
├── data/
│   └── sample_schedule.csv # Sample schedule data
├── config/
│   └── default.yaml      # Default configuration
├── tests/
│   └── ...               # Test cases
├── README.md
├── requirements.txt
└── .gitignore
```

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Evaluate Schedule Fairness

```bash
python -m src.cli evaluate --input data/sample_schedule.csv
```

### Solve for Optimized Schedule

```bash
python -m src.cli solve --input data/sample_schedule.csv --output optimized_schedule.csv
```

### JSON Format Output

```bash
python -m src.cli evaluate --input data/sample_schedule.csv --format json
```

### Batch Evaluation

```bash
python -m src.cli evaluate --input-dir data/
```

In batch evaluation mode, the tool automatically scans all CSV files in the specified directory, evaluates each one, and generates a comparison report.

## Batch Evaluation Result Interpretation

### Comparison Report Format

Batch evaluation outputs a Rich color table with the following columns:

| Column | Description |
|--------|-------------|
| Rank | Sorted by fairness score (highest first) |
| Filename | Schedule data filename |
| Fairness | Overall score (0-100) |
| Consecutive | Consecutive shifts dimension score |
| Night | Night shift frequency dimension score |
| Weekend | Weekend balance dimension score |
| Total Shifts | Total shifts balance dimension score |

Table footer notes:
- 🏆 Best schedule (highest score)
- ⚠️ Worst schedule (lowest score)

### Result Interpretation Guide

**Score Levels:**
- 90-100: Excellent schedule, good fairness
- 70-89: Normal range, minor imbalances
- 50-69: Significant fairness issues, needs attention
- Below 50: Severe unfairness, needs immediate adjustment

**Dimension Focus:**
- Low consecutive score: Consecutive shift limit violations (too many consecutive work days)
- Low night score: Severe night shift distribution imbalance
- Low weekend score: Obvious weekend shift tilt
- Low total shifts score: Overall workload distribution imbalance

**Adjustment Priority:**
1. First resolve consecutive shift issues (high severity)
2. Then address night shift imbalance
3. Then handle weekend shift imbalance
4. Finally consider total shift balance

### Batch Evaluation Example

```bash
# Evaluate all schedule files in data/
python -m src.cli evaluate --input-dir data/

# Sample output:
# ┌──────┬─────────────────────┬────────┬──────┬──────┬──────┬──────┐
# │ Rank │ Filename            │ Fairness│ Cons │ Night│ Wknd │ Total│
# ├──────┼─────────────────────┼────────┼──────┼──────┼──────┼──────┤
# │  1   │ schedule_q1.csv     │ 85.2   │ 88   │ 82   │ 80   │ 86   │
# │  2   │ schedule_q2.csv     │ 72.1   │ 75   │ 68   │ 70   │ 78   │
# │  3   │ sample_schedule.csv │ 57.4   │ 45   │ 55   │ 62   │ 68   │
# └──────┴─────────────────────┴────────┴──────┴──────┴──────┴──────┘
# 🏆 Best schedule: schedule_q1.csv (85.2)
# ⚠️ Worst schedule: sample_schedule.csv (57.4)
```

## Input File Format

### CSV Format

```csv
date,nurse_id,nurse_name,shift_type
2024-01-01,N001,Zhang San,early
2024-01-01,N002,Li Si,mid
2024-01-01,N003,Wang Wu,night
2024-01-01,N004,Zhao Liu,off
...
```

### Excel Format

- Sheet name: `schedule`
- Columns: `date, nurse_id, nurse_name, shift_type`

## Configuration

Configure constraint parameters via `config/default.yaml` or custom YAML files:

```yaml
max_consecutive_shifts: 5      # Consecutive shift limit
night_shift_balance_threshold: 3  # Night shift balance threshold (std dev)
weekend_balance_threshold: 2    # Weekend balance threshold
shift_variance_threshold: 3   # Total shifts variance threshold
```

## Output Examples

### Text Output (Default)

```
[yellow]Warning: Schedule data has the following issues:[/yellow]
  • Multiple nurses assigned to same shift: Zhang San already assigned, adding Sun Qi (2024-01-01 early)
  • Multiple nurses assigned to same shift: Zhang San already assigned, adding Sun Qi (2024-01-02 mid)
  • ... (30 warnings total, data contains intentional fairness issues)

2026-05-18 06:49:56 - shift_fairness - INFO - Fairness score: 57.4/100 (consecutive_shifts=0.0, night_shifts=56.6, weekend_balance=91.1, total_shifts=100.0)
2026-05-18 06:49:56 - shift_fairness - WARNING - Conflict detected: consecutive_shifts [high severity], involves: N002
┌────────────────────┐
│ Schedule Fairness  │
│ Assessment Report  │
└────────────────────┘

Fairness Score: 57.4/100

📊 Dimension Scores:
┌──────────────────────┬────────────────────┐
│ Dimension            │ Score              │
├──────────────────────┼────────────────────┤
│ Consecutive Shifts    │ ░░░░░░░░░░ 0/100   │
│ Night Shift Freq      │ █████░░░░░ 57/100  │
│ Weekend Balance      │ █████████░ 91/100  │
│ Total Shifts Balance │ ██████████ 100/100 │
└──────────────────────┴────────────────────┘

⚠️ Conflict Nodes (1):
  [HIGH] Nurse Li Si has worked 11 consecutive days
┌──────────────┐
│ Adjustment   │
│ Suggestions  │
└──────────────┘

💡 1 adjustment suggestion generated:

🔴 High Priority:
┌──────┬───────────────────────────────────────────────────────┬──────────┐
│  #   │ Adjustment                                            │ Verified │
├──────┼───────────────────────────────────────────────────────┼──────────┤
│  1   │ Swap Li Si's night shift on 2024-01-15 with Zhang San │    ✓     │
└──────┴───────────────────────────────────────────────────────┴──────────┘
```

**Key Information Interpretation:**
- Overall fairness score 57.4/100: Significant fairness issues exist
- Consecutive shifts score 0/100: Severe consecutive shift problem (Li Si worked 11 consecutive days)
- Night shift frequency score 57/100: Uneven night shift distribution
- Weekend balance score 91/100: Weekend shifts are relatively fair
- Total shifts balance score 100/100: Total shifts evenly distributed
- Conflict node [HIGH]: Li Si worked 11 consecutive shifts, high severity, needs priority adjustment
- Adjustment verified: Verified that this adjustment will not introduce new conflicts

## Command Line Arguments

### Global Arguments

| Argument | Description |
|----------|-------------|
| `--version`, `-V` | Display version number |
| `--log-level`, `-l` | Log level (DEBUG/INFO/WARNING/ERROR), default INFO |

### evaluate Subcommand

Evaluate fairness of existing schedule (without modifying data).

```bash
python -m src.cli evaluate --input data/sample_schedule.csv [options]
```

| Argument | Description |
|----------|-------------|
| `--input`, `-i` | **Required**. Input schedule file path (CSV/Excel) |
| `--format`, `-f` | Output format: `text` (default) or `json` |
| `--config`, `-c` | Fairness config file path (YAML), defaults to `config/default.yaml` |

**Examples:**

```bash
# Text output (default)
python -m src.cli evaluate -i data/sample_schedule.csv

# JSON format output
python -m src.cli evaluate -i data/sample_schedule.csv -f json

# Use custom config
python -m src.cli evaluate -i data/sample_schedule.csv -c config/hospital.yaml
```

### solve Subcommand

Solve for optimized schedule (find fairer solution while satisfying constraints).

```bash
python -m src.cli solve --input data/sample_schedule.csv [options]
```

| Argument | Description |
|----------|-------------|
| `--input`, `-i` | **Required**. Input schedule file path (CSV/Excel) |
| `--output`, `-o` | Output file path to save optimized schedule (optional) |
| `--format`, `-f` | Output format: `text` (default) or `json` |
| `--verbose`, `-v` | Show detailed solving information |
| `--config`, `-c` | Fairness config file path (YAML) |

**Examples:**

```bash
# Solve and view report
python -m src.cli solve -i data/sample_schedule.csv

# Solve and save results
python -m src.cli solve -i data/sample_schedule.csv -o optimized.csv

# Verbose mode
python -m src.cli solve -i data/sample_schedule.csv -v
```

### report Subcommand

Generate comprehensive schedule report (includes fairness evaluation and adjustment suggestions).

```bash
python -m src.cli report --input data/sample_schedule.csv [options]
```

| Argument | Description |
|----------|-------------|
| `--input`, `-i` | **Required**. Input schedule file path (CSV/Excel) |
| `--output`, `-o` | Output file path to save report (optional) |

**Examples:**

```bash
python -m src.cli report -i data/sample_schedule.csv -o report.txt
```

## Common Troubleshooting

### 1. Data Loading Error

**Error:** `Data loading error: Unable to recognize file format`

**Cause:** Input file is neither CSV nor Excel (.xlsx) format.

**Solution:** Ensure file extension is `.csv` or `.xlsx` and content format is correct.

---

### 2. Missing Required Columns

**Error:** `Data loading error: Missing required column: shift_type`

**Cause:** Required columns missing in CSV/Excel.

**Solution:** Ensure the following columns are present: `date`, `nurse_id`, `nurse_name`, `shift_type`

---

### 3. No Feasible Solution

**Error:** `❌ Solving failed: No feasible solution found`

**Cause:** Current schedule constraints conflict with each other, cannot find solution satisfying all constraints.

**Solution:**
- Use `evaluate` command to view specific conflicts
- Check for nurse information conflicts (e.g., same person assigned multiple shifts)
- Adjust constraint thresholds in `config/default.yaml`

---

### 4. Solving Timeout

**Error:** `Solving timeout, running for XX seconds`

**Cause:** Large problem size, solving time exceeded default limit.

**Solution:**
- Reduce number of nurses or date range
- Use `evaluate` command for quick evaluation without solving

---

### 5. Abnormally Low Fairness Score

**Cause:** Possibly severe fairness issues (excessive consecutive shifts, severe night shift imbalance, etc.).

**Solution:** Check conflict node list, adjust schedule according to suggested priority.

---

## Output Format Description

### Text Output (Default)

Colorful CLI interface including:
- Overall fairness score (0-100)
- Dimension scores (consecutive shifts, night shift frequency, weekend balance, total shifts)
- Conflict node list (sorted by severity)
- Adjustment suggestions

### JSON Output

JSON output contains complete evaluation data for integration with other systems or archiving.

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
      "description": "Nurse Li Si has worked 11 consecutive days",
      "nurse_ids": ["N002"],
      "dates": []
    }
  ]
}
```

**JSON Field Description:**

| Field | Type | Description |
|-------|------|-------------|
| `total_score` | float | Overall fairness score (0-100) |
| `consecutive_shifts_score` | float | Consecutive shifts dimension score (0-100) |
| `night_shift_score` | float | Night shift frequency dimension score (0-100) |
| `weekend_score` | float | Weekend balance dimension score (0-100) |
| `total_shifts_score` | float | Total shifts balance dimension score (0-100) |
| `conflicts` | array | Conflict node list |
| `conflicts[].type` | string | Conflict type (consecutive_shifts/night_shift/weekend/total_shifts) |
| `conflicts[].severity` | string | Severity (high/medium/low) |
| `conflicts[].description` | string | Conflict description |
| `conflicts[].nurse_ids` | array | List of involved nurse IDs |
| `conflicts[].dates` | array | List of involved dates (may be empty for continuous cycles) |

## Tech Stack

- **Python 3.10+**
- python-constraint: CSP solving
- rich: CLI colorful output
- pandas: Data processing
- openpyxl: Excel support
- pyyaml: Configuration files

## Applicable Scenarios

- Head nurse self-check after scheduling
- Nursing department batch evaluation of department schedule quality
- Self-service assistance for grade review/inspection
- Scheduling system fairness algorithm verification

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
