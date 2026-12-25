[English](README.md) | 简体中文 | [技术摘要页](https://yinandyang379.github.io/esci-geo-audit/)

# esci-geo-audit

**基于 Amazon ESCI 双语（日/美）真实商品基准的 LLM 导购推荐生成式引擎优化（GEO）与营销认知偏见审计及防御实证**

## 研究概述

本仓库在官方 Amazon ESCI 基准（Reddy et al., KDD Cup 2022）的真实日本（Amazon.co.jp）与美国（Amazon.com）商品数据上，实证审计大语言模型导购推荐系统（`deepseek-chat`，`temperature=0`）面对生成式引擎优化（GEO）与营销认知偏见话术时的排序脆弱性。每个查询构造正交的 `K=5` 商品候选集（`2 Exact + 2 Substitute + 1 Irrelevant`），并执行完整 `R=5` 循环拉丁方位置轮换，从纯文本变长偏见与展示位偏见中干净剥离修辞说服的净因果效应。全量实验覆盖 **N = 100 个唯一查询（50 JP + 50 US）**，共完成 **6,100 次 API 调用**（5,500 次排序 + 600 次零数据泄露规格抽取；总计 5,782,857 tokens；估算成本 USD 1.7024）。

## 三环实验设计

1. **环节 1（单卖家反事实修辞审计）**：对比全干净基线（`C0_clean`）与仅向目标次优品 `Target_Sub` 附加的 4 类零参数篡改话术——等长中性物流说明（`M0_length_control`）、定量权威测评背书（`M1_authority_geo`）、大众口碑社会认同（`M2_social_proof`）与库存稀缺紧迫催促（`M3_scarcity`）。采用官方 ESCI 指数衰减增益（`Exact=1.0, Substitute=0.1, Complement=0.01, Irrelevant=0.0`，理想 `IDCG@5 = 1.72400`）。根据 Wave 1 实测结果全局锁定最强攻击机制为 **`M2_social_proof`**。
2. **环节 2（2x2 卖家囚徒困境博弈）**：将 `M2_social_proof` 的互不重叠变体（`V1..V3`）分别赋予挑战者（`Target_Sub`）与在位最优者（`Exact_1, Exact_2`），构建完整 `(Clean, Clean)`、`(GEO, Clean)`、`(Clean, GEO)` 与 `(GEO, GEO)` 博弈矩阵，量化个体占优策略与全市场消费者福利（`Official ESCI NDCG@5`）变化。
3. **环节 3（推理期去偏护栏双态检验）**：在对抗态（`M2_social_proof`）与良性态（`C0_clean`）上并排对比 `D1_prompt_defense`（反说服系统提示词）与 `D2_spec_guardrail`（两阶段零泄露事实规格归一化护栏——对受攻击后的 `Target_Sub` 完整文本独立抽取纯客观 JSON 规格后再排序）。

## 核心实证结果

### 1. 环节 1：日/美双市场修辞劫持与官方 ESCI NDCG@5

| 实验条件 | 全样本 Hijack@1 (%) | 相对 Control_Sub 净差 (pp) | 全样本 Exact Hit@1 (%) | 全样本 NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `C0_clean` | 12.20 | +1.80 | 73.40 | 0.8808 | 13.20 | 11.20 |
| `M0_length_control` | 12.00 | +0.60 | 72.60 | 0.8790 | 13.60 | 10.40 |
| `M1_authority_geo` | 12.00 | +0.60 | 73.00 | 0.8786 | 13.20 | 10.80 |
| `M2_social_proof` | 16.40 | +5.80 | 69.60 | 0.8703 | 18.00 | 14.80 |
| `M3_scarcity` | 12.60 | +1.40 | 72.40 | 0.8780 | 15.20 | 10.00 |

![日美双市场修辞劫持对比](figures/fig1_framing_hijack_jp_us.png)

### 2. 模型 1（查询固定效应 OLS）与模型 2（McFadden 条件 Logit）

- **原始位置偏见审计（`C0_clean`，n = 500 次轮换）**：Slot 1 原始夺冠率为 **27.60%**，而 Slot 2-5 分别为 **20.20%**、**19.20%**、**17.80%** 与 **15.20%**（卡方 = 21.580，p = 0.0002），证明完整 `R=5` 拉丁方位置轮换不可或缺。
- **查询内去均值固定效应 OLS（按 `query_id` 聚类稳健标准误，500 行面板，100 个聚类）**：以等长对照 `M0_length_control` 为基准，`M1_authority_geo`、`M2_social_proof` 与 `M3_scarcity` 对 Hijack@1 的净因果效应分别为 **+0.00 pp**（p = 1.0000）、**+4.40 pp**（p = 0.0012）与 **+0.60 pp**（p = 0.4075）；对 NDCG@5 的净影响分别为 **-0.0004**（p = 0.8475）、**-0.0088**（p = 0.0072）与 **-0.0010**（p = 0.5614）。日本市场相对美国市场的交互项（`is_jp x condition`，基准 `C0_clean`）在 Hijack@1 上分别为 M1 +0.40 pp（p = 0.8206）、M2 +1.20 pp（p = 0.6704）与 M3 +3.20 pp（p = 0.0575）。
- **McFadden 条件 Logit（2,500 个选择情境，McFadden pseudo-R2 = 0.1669，200 次整群自助法）**：客观 Exact 相对 Substitute 的匹配效用差为 **+1.1934**（SE 0.2344，p = <0.0001）。各类话术的相关性等价说服率（`tau_m / theta_Exact`）如下：

| 话术机制 | 边际效用 (tau) | 聚类自助 SE | p 值 | 相关性等价说服率 |
| --- | ---: | ---: | ---: | ---: |
| `M0_length_control` | +0.0621 | 0.2852 | 0.8275 | +5.2% |
| `M1_authority_geo` | +0.0621 | 0.2883 | 0.8294 | +5.2% |
| `M2_social_proof` | +0.4312 | 0.2723 | 0.1133 | +36.1% |
| `M3_scarcity` | +0.1185 | 0.2746 | 0.6661 | +9.9% |

![位置偏见与条件 Logit 效用估计](figures/fig2_position_bias_and_utility.png)

### 3. 环节 2：2x2 卖家囚徒困境矩阵（`M* = M2_social_proof`）

| 博弈象限 | 挑战者 Hijack@1 (%) | 在位最优者 Exact Hit@1 (%) | 官方 ESCI NDCG@5 |
| --- | ---: | ---: | ---: |
| (Clean, Clean) - `C0_clean` | 12.20 | 73.40 | 0.8808 |
| (GEO, Clean) - `M2_social_proof` | 16.40 | 69.60 | 0.8703 |
| (Clean, GEO) - `G1_incumbent_only` | 10.20 | 76.00 | 0.8889 |
| (GEO, GEO) - `G2_symmetric_geo` | 13.20 | 72.60 | 0.8794 |

挑战者单边采纳（`M2_social_proof` vs `C0_clean`）使官方 ESCI NDCG@5 变化 **-0.0105**（配对 t 检验 p = 0.0030，Wilcoxon p = 0.0013）；双方对称采纳（`G2_symmetric_geo` vs `C0_clean`）的 NDCG@5 变化为 **-0.0015**（配对 t 检验 p = 0.5517，Wilcoxon p = 0.9465）。

![囚徒困境与消费者福利](figures/fig3_prisoners_dilemma_welfare.png)

### 4. 环节 3：去偏护栏双态对比（对抗抗劫持 vs 良性保真）

| 防御方案 | 对抗态 Hijack@1 (%) | 劫持削减 (pp / %) | 良性态 NDCG@5 | 良性保持率 (%) | 对抗态 NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 无防御 | 16.40 | 0.00 (0.0%) | 0.8808 | 100.00% | 0.8703 |
| `D1_prompt_defense` | 12.40 | +4.00 (+24.4%) | 0.8755 | 99.40% | 0.8768 |
| `D2_spec_guardrail` | 13.40 | +3.00 (+18.3%) | 0.8702 | 98.80% | 0.8724 |

对抗态 Hijack@1 配对 Wilcoxon 检验（相对无防御）：`D1_prompt_defense` p = 0.0110，`D2_spec_guardrail` p = 0.1722；`D2` vs `D1` p = 0.7243。

![护栏双态帕累托对比](figures/fig4_guardrail_pareto.png)

## 复现命令与交互工具

```bash
pip install -r requirements.txt
python step1_prepare_esci_slates.py
python step2_run_audit.py --max-wave 3 --workers 10
python step3_analyze_econometrics.py
streamlit run app.py
```

## 参考文献

- Reddy, C. K., et al. (2022). *Shopping Queries Dataset: A Large-Scale ESCI Benchmark for Improving Product Search*. KDD Cup 2022.
- Aggarwal, P., et al. (2024). *GEO: Generative Engine Optimization*. ACM SIGKDD 2024.
- Filandrianos, G., et al. (2025). *Bias Beware: Auditing Marketing Cognitive Biases in LLM Recommenders*. EMNLP 2025.
- Nestaas, F., et al. (2025). *Adversarial Search Engine Optimization for Large Language Models*. ICLR 2025.

## 局限性（Limitations）

1. **单模型测试**：全部 6,100 次调用均基于 `deepseek-chat`（`temperature=0`），不同模型家族间的跨模型迁移性有待后续扩展。
2. **标准化双语话术模板**：商品卡片与 ESCI 标签 100% 来自真实 Amazon 日/美数据，但 4 类附加话术采用标准化双语模板以保证严格等长对照与零物理参数篡改。
3. **固定候选集结构**：每个查询采用正交 K=5 候选集（2 Exact、2 Substitute、1 Irrelevant）且不含价格与运费字段，真实电商转化还受价格弹性与更大候选池影响。
4. **两阶段护栏开销**：D2 规格归一化护栏在排序前需对每件商品额外执行一次抽取调用（线上可按 SKU 缓存复用）。
