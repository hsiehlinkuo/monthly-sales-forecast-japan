# 店铺定位与销量预测系统

## 系统概述

本系统为日本 HokkaHokkaTei（ほっかほっか亭）便当连锁店提供智能化的店铺定位分析与销量预测服务。系统由两个核心模块组成：

1. **销量预测引擎** (`sales_prediction/`) - 基于 LangGraph 的 AI 预测工作流
2. **API 服务** (`api/`) - 基于 FastAPI 的 RESTful 接口服务

## 技术架构

```
┌─────────────────────────────────────────────────────────────┐
│                        前端应用层                            │
│                   (React/Vue/Angular)                       │
└─────────────────────────────────────────────────────────────┘
                            │ HTTP/REST
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      API 服务层                              │
│                    (FastAPI + Uvicorn)                      │
│  ┌──────────────┬──────────────┬──────────────────────┐    │
│  │ 店铺管理接口  │ 预测报告接口  │ 新店铺预测接口        │    │
│  └──────────────┴──────────────┴──────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    销量预测引擎                              │
│                  (LangGraph + LLM)                          │
│  ┌──────────────────────────────────────────────────────┐  │
│  │  数据检查 → 数据准备 → 训练循环 → 预测循环 → 评估    │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                      数据存储层                              │
│  ┌──────────┬──────────┬──────────┬──────────────────┐    │
│  │ 销量数据  │ 人流数据  │ 促销数据  │ 卫星图像数据      │    │
│  └──────────┴──────────┴──────────┴──────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

## 快速开始

### 1. 克隆仓库

**重要：本项目使用 Git LFS 管理大文件（卫星图片和Excel文件）**

```bash
# 首先安装 Git LFS
# macOS
brew install git-lfs

# Windows: 从 https://git-lfs.github.com/ 下载安装
# Linux
sudo apt-get install git-lfs

# 初始化 Git LFS
git lfs install

# 克隆仓库
git clone https://github.com/hsiehlinkuo/MonthlySalesForecastMaterialsforJapan-PkuScl-.git
cd MonthlySalesForecastMaterialsforJapan-PkuScl-
```

### 2. 配置API密钥

```bash
# 复制环境变量模板
cp sales_prediction/.env.example sales_prediction/.env

# 编辑 .env 文件，填入你的 DeepSeek API 密钥
# LLM_API_KEY=your_api_key_here
# LLM_BASE_URL=https://api.deepseek.com
# LLM_MODEL=deepseek-chat
```

### 3. 安装依赖

```bash
cd sales_prediction
pip install -r requirements.txt
```

### 4. 运行预测

```bash
# 预测指定店铺
python run.py --shop-id 330155
```

---

## 目录

- [项目概述](#项目概述)
- [系统架构](#系统架构)
- [安装配置](#安装配置)
- [使用方法](#使用方法)
- [工作流程详解](#工作流程详解)
- [数据结构](#数据结构)
- [Prompt类型选择](#prompt类型选择)
- [反思学习机制](#反思学习机制)
- [评估指标](#评估指标)
- [文件说明](#文件说明)

---

## 项目概述

本系统为日本 HokkaHokkaTei（ほっかほっか亭）便当连锁店提供月度销售等级预测。

**核心特点：**
- 使用 LangGraph 编排复杂的预测工作流
- 支持多种数据源（销量、人流、卫星图像、促销）
- 动态选择 Prompt 类型（按月份实际数据可用性）
- 反思学习机制：从历史预测错误中学习
- 完整的训练-预测-评估流程

**预测目标：**
- 输入：当月销售数据 + 历史趋势 + 可选数据（卫星图/人流/促销）
- 输出：下月销售等级（1-20级）

---

## 系统架构

```
sales_prediction/
├── config.py              # 配置文件（API、路径、参数）
├── state.py               # LangGraph 状态定义
├── graph.py               # 工作流图定义与编排
├── run.py                 # 命令行入口
├── .env                   # 环境变量（API Key）
├── requirements.txt       # Python 依赖
│
├── nodes/                 # 工作流节点
│   ├── __init__.py
│   ├── data_check.py      # 数据检查与自动生成节点
│   ├── data_prepare.py    # 数据准备节点
│   ├── load_month.py      # 月份数据加载节点
│   ├── predict.py         # 预测节点（初始/反思后）
│   ├── reflect.py         # 反思节点
│   └── evaluate.py        # 评估节点
│
└── utils/                 # 工具模块
    ├── __init__.py
    ├── data_loader.py     # 数据加载器
    ├── prompt_builder.py  # Prompt 构建器
    └── llm_client.py      # LLM API 客户端
```

---

## 安装配置

### 1. 安装依赖

```bash
cd sales_prediction
pip install -r requirements.txt
```

依赖列表：
- `langgraph` - 工作流编排
- `langchain-core` - LangGraph 基础
- `openai` - LLM API 客户端
- `pandas` - 数据处理
- `numpy` - 数值计算
- `openpyxl` - Excel 读取
- `python-dotenv` - 环境变量

### 2. 配置 API Key

在 `sales_prediction/.env` 文件中配置：

```env
LLM_API_KEY=sk-44130d732fa3478d8803469ee7d93056
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat

# 深度思考配置（可选）
LLM_ENABLE_THINKING=true      # 启用深度思考模式
LLM_THINKING_BUDGET=4096      # 思考token预算
```

**支持的 API：**
- DeepSeek API（默认）
- 小米 MiMo API
- 任何兼容 OpenAI 接口的 API

**深度思考模式说明：**
- `LLM_ENABLE_THINKING=true`: 启用深度思考，LLM会在回答前进行更深入的推理
- `LLM_ENABLE_THINKING=false`: 禁用深度思考，直接生成回答（更快但可能不够深入）
- `LLM_THINKING_BUDGET`: 思考阶段的token预算，默认4096（越大思考越深入，但成本越高）

### 3. 准备数据

确保以下数据目录结构存在：

```
data/
├── raw/
│   ├── sales/              # 销量 Excel 文件
│   ├── traffic/            # 人流 CSV
│   │   └── matched_with_meshdata_results.csv
│   ├── promotion/          # 促销 CSV
│   │   └── HokaTwitter_filtered_marked_with_shop.csv
│   ├── satellite/          # 卫星图像 PNG
│   │   └── {shop_id}.png
│   └── shop_sales_stats.xlsx  # 店铺销量统计
│
├── processed/              # 生成的 JSON 数据
│   └── shop_{id}/
│       ├── sales/          # 月度销量 JSON
│       └── promotion/      # 月度促销 JSON
│
└── scripts/                # 数据生成脚本
    ├── generate_sales_json.py
    ├── generate_sales_with_traffic_json.py
    └── generate_promotion_json.py
```

---

## 使用方法

### 基本用法

```bash
# 完整流程：24个月训练 + 11个月预测
python run.py --shop "山陽下市店"

# 使用店铺ID
python run.py --shop-id 330155
```

### 自定义月份范围

```bash
# 指定训练和预测月份
python run.py --shop "山陽下市店" \

    --train-months 202204 202205 202206 202207 202208 \
    --predict-months 202404 202405 202406

# 跳过训练（使用已有反思记录）
python run.py --shop "山陽下市店" --skip-train
```

### 输出结果

结果保存在 `results/` 目录：

```
results/
├── predictions/
│   ├── {shop_id}_evaluation.json    # 评估报告
│   └── {shop_id}_annual_report.json # 全年报告
│
└── reflections/
    ├── {shop_id}_{month}_reflection.json  # 错误反思记录
    └── {shop_id}_{month}_true.json        # 正确预测记录
```

#### 终端报告格式
- **预测月份**: 显示预测目标月份（next_month），而非数据来源月份
- **真实销售额**: 从 `shop_sales_stats.xlsx` 读取的实际销售额，而非等级转换的平均值
- **评估指标**: MAE/MAPE/wMAPE 基于销售等级差异计算，而非销售额差异

#### 评估文件结构 (`{shop_id}_evaluation.json`)
- `predict_results_initial`: 初始预测结果（包含 next_month 字段）
- `predict_results_with_reflection`: 反思后预测结果（包含 next_month 字段）
- `predict_results_with_sales`: 包含真实销售额的详细结果
  - `actual_sales`: 从Excel文件读取的真实销售额
  - `actual_sales_from_level`: 等级转换的销售额（用于对比）

---

## 工作流程详解

### 整体流程图

```
┌─────────────────────────────────────────────────────────────────┐
│                           START                                 │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  check_data                                                     │
│  ├─ 检查原始数据可用性（销量/人流/促销/卫星图）                     │
│  ├─ 对比已生成的JSON文件                                         │
│  └─ 自动生成缺失的JSON数据                                        │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  prepare_data                                                   │
│  ├─ 获取店铺ID                                                   │
│  ├─ 检测数据可用性（卫星图/人流/促销）                              │
│  ├─ 加载卫星图像（base64）                                        │
│  └─ 加载真实销售等级                                              │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      训练阶段循环                                 │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                                                            │ │
│  │  load_month ──► predict_initial ──► reflect ──► increment  │ │
│  │       ▲                                              │     │ │
│  │       └──────────────── 下一月份 ◄───────────────────┘     │ │
│  │                                                            │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                 │
│  训练月份：202204 - 202402（23个月）                              │
└─────────────────────────────────────────────────────────────────┘
                                │ 训练完成
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  switch_to_predict                                              │
│  └─ 切换到预测阶段，重置月份索引                                   │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      预测阶段循环                                 │
│  ┌────────────────────────────────────────────────────────────┐ │
│  │                                                            │ │
│  │  load_month ──► predict_initial ──► save_initial           │ │
│  │       ▲                                  │                 │ │
│  │       │                                  ▼                 │ │
│  │       │                    predict_with_reflection         │ │
│  │       │                    (加载同月份历史反思)               │ │
│  │       │                                  │                 │ │
│  │       └────────── 下一月份 ◄─────────────┘                 │ │
│  │                                                            │ │
│  └────────────────────────────────────────────────────────────┘ │
│                                                                 │
│  预测月份：202403 - 202502（12个月）                              │
└─────────────────────────────────────────────────────────────────┘
                                │ 预测完成
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  evaluate                                                       │
│  ├─ 计算 QWK（等级预测准确性）                                     │
│  ├─ 计算 MAE/MAPE/wMAPE（等级误差）                                │
│  └─ 生成评估报告                                                  │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                            END                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 节点详解

| 节点 | 功能 | 输入 | 输出 |
|------|------|------|------|
| `check_data` | 检查并生成数据 | shop_name/shop_id | data_report |
| `prepare_data` | 初始化店铺数据 | shop_name | shop_data, satellite_image |
| `load_month` | 加载月份数据 | month_index | month_data, prompt_type |
| `predict_initial` | 初始预测 | month_data | prediction |
| `reflect` | 反思分析 | prediction, actual | reflection_record |
| `predict_with_reflection` | 反思后预测 | month_data, reflections | prediction |
| `evaluate` | 计算指标 | all_results | evaluation |

---

## 数据检查与自动生成

系统在预测前会自动检查数据完整性：

### 检查流程

```
┌─────────────────────────────────────────────────────────────────┐
│  1. 检查原始数据                                                 │
│     ├─ 销量数据：使用 shop_sales_stats.xlsx 快速检查              │
│     ├─ 人流数据：检查 traffic CSV 中是否有该店铺                   │
│     ├─ 促销数据：检查 promotion CSV                              │
│     └─ 卫星图像：检查 {shop_id}.png 是否存在                      │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  2. 检查已生成的JSON                                             │
│     ├─ 销量JSON：data/processed/shop_{id}/sales/                 │
│     └─ 促销JSON：data/processed/shop_{id}/promotion/             │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│  3. 对比并生成缺失数据                                            │
│     ├─ 如果JSON缺失，自动调用生成脚本                              │
│     └─ 根据人流数据可用性选择脚本                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 输出示例

```
[data_check] 店铺: 島之内店 (271122)
[data_check] === 原始数据检查 ===
  销量数据: ✓ (36个月)
  人流数据: ✓ (36个月)
  促销数据: ✓
  卫星图像: ✓
[data_check] === 已生成数据检查 ===
  销量JSON: 0个文件
  促销JSON: 0个文件
[data_check] 需要生成 35 个月份的JSON数据
[data_check] 开始自动生成数据...
[generate] 成功: 店铺 島之内店 (271122): 生成 35 个JSON文件
```

---

## 数据结构

### 销量 JSON 格式

```json
{
  "current month": "202404",
  "sales level in current month": 16,
  "surrounding crowd flow volume in current month": 173807,
  "surrounding crowd flow volume in the next month": 177515,
  "menu items to be removed in the next month": ["item1", "item2"],
  "menu items to be added in the next month": ["item3", "item4"]
}
```

### 促销 JSON 格式

```json
{
  "current month": "202404",
  "number of promotional posts in current month": 3,
  "number of promotional posts in the next month": 9,
  "promotional posts in current month": ["post1", "post2"],
  "promotional posts in the next month": ["post3", "post4"]
}
```

### 反思记录格式

```json
{
  "next month": "202405",
  "actual sales level in the next month": 16,
  "previous prediction": {
    "next month": "202405",
    "sales level in the next month": 18
  },
  "relative error": 2,
  "why wrong": "Overestimated the impact of promotions...",
  "revision process": "Should consider seasonal factors...",
  "revised reasoning": {
    "reasoning of the sales in the next month": ["reason1", "reason2"],
    "next month": "202405",
    "sales level in the next month": 16
  }
}
```

### 销售等级定义

| 等级 | 销售额范围（日元） | 区间平均值 |
|------|------------------|-----------|
| 1 | 0 - 10,000 | 5,000 |
| 2 | 10,000 - 100,000 | 55,000 |
| 3 | 100,000 - 300,000 | 200,000 |
| 4 | 300,000 - 900,000 | 600,000 |
| 5 | 900,000 - 1,500,000 | 1,200,000 |
| 6 | 1,500,000 - 2,100,000 | 1,800,000 |
| 7 | 2,100,000 - 2,700,000 | 2,400,000 |
| 8 | 2,700,000 - 3,000,000 | 2,850,000 |
| 9 | 3,000,000 - 3,300,000 | 3,150,000 |
| 10 | 3,300,000 - 3,600,000 | 3,450,000 |
| 11 | 3,600,000 - 3,900,000 | 3,750,000 |
| 12 | 3,900,000 - 4,500,000 | 4,200,000 |
| 13 | 4,500,000 - 5,100,000 | 4,800,000 |
| 14 | 5,100,000 - 5,700,000 | 5,400,000 |
| 15 | 5,700,000 - 6,300,000 | 6,000,000 |
| 16 | 6,300,000 - 6,900,000 | 6,600,000 |
| 17 | 6,900,000 - 7,500,000 | 7,200,000 |
| 18 | 7,500,000 - 8,100,000 | 7,800,000 |
| 19 | 8,100,000 - 10,000,000 | 9,050,000 |
| 20 | 10,000,000+ | 10,000,000 |

---

## Prompt类型选择

系统根据每个月份实际可用的数据动态选择 Prompt 类型：

| 可用数据 | Prompt类型 | 输入维度 |
|---------|-----------|---------|
| 分析时只考虑核心原因（后缀1） | 输入11 | Baseline, Trend, Time, Menu |
| 分析时考虑不同角度（后缀2） | 输入12 | Baseline, Trend, Time, Menu |
| +卫星图像 | 输入22 | Baseline, Trend, Geography, Time, Menu |
| +卫星图像 + 人流 | 输入42 | 上述 + Crowd Flow |
| +卫星图像 + 促销 | 输入52 | 上述 + Promotion |
| +卫星图像 + 人流 + 促销 | 输入32 | 全部7维度 |

**注意：** 只有以下6家店铺有促销活动数据，这些店铺会使用含促销数据的Prompt模板：
- 山陽下市店（330155）
- 西宮北インター店（282007）
- 諸口店（272085）
- 星田店（274145）
- 立川店（310112）
- 神水店（430079）

### 选择逻辑

```python
def select_prompt_type_for_month(month, has_satellite, has_traffic, shop_id):
    # 检查该月份销量JSON是否包含人流数据
    has_trf = check_traffic_in_json(month)
    
    # 只要店铺在促销店铺列表中，就使用含促销数据的prompt
    has_prm = shop_id in SHOPS_WITH_PROMOTION
    
    if has_satellite and has_trf and has_prm:
        return "输入32"
    elif has_satellite and has_trf:
        return "输入42"
    elif has_satellite and has_prm:
        return "输入52"
    elif has_satellite:
        return "输入22"
    else:
        return "输入11"
```

---

## 反思学习机制

### 工作原理

```
┌─────────────────────────────────────────────────────────────┐
│                      训练阶段                                │
│                                                             │
│   202204 预测 → 对比真实值 → 生成反思记录                      │
│   202205 预测 → 对比真实值 → 生成反思记录                      │
│   ...                                                       │
│   202402 预测 → 对比真实值 → 生成反思记录                      │
│                                                             │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      预测阶段                                │
│                                                             │
│   202404 预测时：                                            │
│   ├─ 初始预测（不使用反思）                                    │
│   └─ 反思后预测（加载 202304, 202204 的反思记录）              │
│                                                             │
│   202405 预测时：                                            │
│   ├─ 初始预测                                                │
│   └─ 反思后预测（加载 202305, 202205 的反思记录）              │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

### 反思记录类型

1. **错误反思** (`*_reflection.json`)
   - 分析预测错误原因
   - 记录修正过程
   - 提供修正后的推理

2. **正确记录** (`*_true.json`)
   - 记录成功的预测案例
   - 固化正确的推理模式

### 趋势计算规则

- 使用该店铺3年整的数据统计历史趋势
- 统计同月份在不同年份的变化方向
- 全部上涨 → `upward`
- 全部下降 → `downward`
- 混合 → `fluctuating`

---

## 评估指标

### QWK (Quadratic Weighted Kappa)

衡量等级预测的一致性：
- QWK = 1.0：完美预测
- QWK = 0.0：与随机猜测相当
- QWK < 0：比随机猜测更差

### 其他指标

| 指标 | 说明 | 计算方式 |
|------|------|---------|
| Accuracy | 等级完全匹配的比例 | 基于销售等级 |
| MAE | 平均绝对误差 | **基于真实销售额**（如MAE=707,772表示平均误差70万日元） |
| MAPE | 平均绝对百分比误差 | **基于真实销售额**（如MAPE=10.55%表示平均误差10.55%） |
| wMAPE | 加权平均绝对百分比误差 | **基于真实销售额** |

**重要说明：**
- **训练阶段**：所有指标基于销售等级计算（因为训练阶段主要关注等级预测能力）
- **预测阶段**：
  - QWK和Accuracy基于销售等级计算（衡量等级预测准确性）
  - MAE、MAPE、wMAPE基于真实销售额计算（衡量实际业务误差）
  - 预测销售额 = 等级转换的区间平均值
  - 真实销售额 = 从`shop_sales_stats.xlsx`读取的实际销售数据

### 评估报告示例

```
============================================================
评估报告
============================================================
店铺ID: 330155
店铺名: 山陽下市店

--- 训练阶段 ---
样本数: 23
QWK: 0.6585
准确率: 0.1739
MAE: 0.9565
MAPE: 5.62%
wMAPE: 5.68%

--- 预测阶段（初始）---
预测月份: 12, 有真实值: 12
QWK: 0.5957
准确率: 0.1667
MAE: 1.0833
MAPE: 6.37%
wMAPE: 6.43%

--- 预测阶段（反思后）---
预测月份: 12, 有真实值: 12
QWK: 0.6859
准确率: 0.1667
MAE: 0.8333
MAPE: 4.90%
wMAPE: 4.95%
============================================================
```

---

## 文件说明

### 核心文件

| 文件 | 说明 |
|------|------|
| `config.py` | API配置、路径配置、实验参数 |
| `state.py` | LangGraph 状态类型定义 |
| `graph.py` | 工作流图构建与条件分支 |
| `run.py` | CLI 入口，支持多种运行模式 |

### 节点文件

| 文件 | 说明 |
|------|------|
| `nodes/data_check.py` | 数据检查：检测原始数据、对比JSON、自动生成 |
| `nodes/data_prepare.py` | 数据准备：检测可用性、加载基础数据 |
| `nodes/load_month.py` | 月份加载：读取JSON、选择Prompt类型 |
| `nodes/predict.py` | 预测：初始预测、反思后预测 |
| `nodes/reflect.py` | 反思：分析错误、生成记录 |
| `nodes/evaluate.py` | 评估：计算QWK等指标 |

### 工具文件

| 文件 | 说明 |
|------|------|
| `utils/data_loader.py` | 数据加载、Prompt类型选择 |
| `utils/prompt_builder.py` | Prompt模板加载与构建 |
| `utils/llm_client.py` | LLM API调用、JSON解析、重试机制 |

