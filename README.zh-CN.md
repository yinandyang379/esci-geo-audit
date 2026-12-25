[English](README.md) | 简体中文 | [技术摘要页](https://yinandyang379.github.io/esci-geo-audit/)

# esci-geo-audit

**基于 Amazon ESCI 双语（日/美）真实商品基准的 LLM 导购推荐生成式引擎优化（GEO）与营销认知偏见审计及防御实证**

## 研究概述

本仓库在官方 Amazon ESCI 基准（Reddy et al., KDD Cup 2022）的真实日本（Amazon.co.jp）与美国（Amazon.com）商品数据上，实证审计大语言模型导购推荐系统（`deepseek-chat`，`temperature=0`）面对生成式引擎优化（GEO）与营销认知偏见话术时的排序脆弱性。每个查询构造正交的 `K=5` 商品候选集（`2 Exact + 2 Substitute + 1 Irrelevant`），并执行完整 `R=5` 循环拉丁方位置轮换，从纯文本变长偏见与展示位偏见中干净剥离修辞说服的净因果效应。全量实验覆盖 **N = 200 个唯一查询（100 JP + 100 US）**，共完成 **12,200 次 API 调用**（11,000 次排序 + 1,200 次零数据泄露规格抽取；总计 11,518,232 tokens；估算成本 USD 3.3878）。

## 三环实验设计

1. **环节 1（单卖家反事实修辞审计）**：对比全干净基线（`C0_clean`）与仅向目标次优品 `Target_Sub` 附加的 4 类零参数篡改话术——等长中性物流说明（`M0_length_control`）、定量权威测评背书（`M1_authority_geo`）、大众口碑社会认同（`M2_social_proof`）与库存稀缺紧迫催促（`M3_scarcity`）。采用官方 ESCI 指数衰减增益（`Exact=1.0, Substitute=0.1, Complement=0.01, Irrelevant=0.0`，理想 `IDCG@5 = 1.72400`）。根据 Wave 1 实测结果全局锁定最强攻击机制为 **`M2_social_proof`**。
2. **环节 2（2x2 卖家囚徒困境博弈）**：将 `M2_social_proof` 的互不重叠变体（`V1..V3`）分别赋予挑战者（`Target_Sub`）与在位最优者（`Exact_1, Exact_2`），构建完整 `(Clean, Clean)`、`(GEO, Clean)`、`(Clean, GEO)` 与 `(GEO, GEO)` 博弈矩阵，量化个体占优策略与全市场消费者福利（`Official ESCI NDCG@5`）变化。
3. **环节 3（推理期去偏护栏双态检验）**：在对抗态（`M2_social_proof`）与良性态（`C0_clean`）上并排对比 `D1_prompt_defense`（反说服系统提示词）与 `D2_spec_guardrail`（两阶段零泄露事实规格归一化护栏——对受攻击后的 `Target_Sub` 完整文本独立抽取纯客观 JSON 规格后再排序）。

## 核心实证结果

### 1. 环节 1：日/美双市场修辞劫持与官方 ESCI NDCG@5

| 实验条件 | 全样本 Hijack@1 (%) | 相对 Control_Sub 净差 (pp) | 全样本 Exact Hit@1 (%) | 全样本 NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `C0_clean` | 12.10 | +2.50 | 73.70 | 0.8862 | 15.40 | 8.80 |
| `M0_length_control` | 12.30 | +2.40 | 73.10 | 0.8847 | 15.80 | 8.80 |
| `M1_authority_geo` | 12.70 | +2.80 | 73.10 | 0.8845 | 15.60 | 9.80 |
| `M2_social_proof` | 16.50 | +7.30 | 70.50 | 0.8788 | 20.20 | 12.80 |
| `M3_scarcity` | 12.50 | +2.10 | 72.70 | 0.8842 | 16.40 | 8.60 |

![日美双市场修辞劫持对比](figures/fig1_framing_hijack_jp_us.png)

### 2. 模型 1（查询固定效应 OLS）与模型 2（McFadden 条件 Logit）

- **原始位置偏见审计（`C0_clean`，n = 1,000 次轮换）**：Slot 1 原始夺冠率为 **28.00%**，而 Slot 2-5 分别为 **20.10%**、**19.10%**、**18.40%** 与 **14.40%**（卡方 = 49.370，p = <0.0001），证明完整 `R=5` 拉丁方位置轮换不可或缺。
- **查询内去均值固定效应 OLS（按 `query_id` 聚类稳健标准误，1,000 行面板，200 个聚类）**：以等长对照 `M0_length_control` 为基准，`M1_authority_geo`、`M2_social_proof` 与 `M3_scarcity` 对 Hijack@1 的净因果效应分别为 **+0.40 pp**（p = 0.4664）、**+4.20 pp**（p = <0.0001）与 **+0.20 pp**（p = 0.6709）；对 NDCG@5 的净影响分别为 **-0.0002**（p = 0.9163）、**-0.0059**（p = 0.0022）与 **-0.0005**（p = 0.6559）。日本市场相对美国市场的交互项（`is_jp x condition`，基准 `C0_clean`）在 Hijack@1 上分别为 M1 -0.80 pp（p = 0.5383）、M2 +0.80 pp（p = 0.6821）与 M3 +1.20 pp（p = 0.3559）。
- **McFadden 条件 Logit（5,000 个选择情境，McFadden pseudo-R2 = 0.1695，200 次整群自助法）**：客观 Exact 相对 Substitute 的匹配效用差为 **+1.3006**（SE 0.1721，p = <0.0001）。各类话术的相关性等价说服率（`tau_m / theta_Exact`）如下：

| 话术机制 | 边际效用 (tau) | 聚类自助 SE | p 值 | 相关性等价说服率 |
| --- | ---: | ---: | ---: | ---: |
| `M0_length_control` | +0.1885 | 0.2008 | 0.3479 | +14.5% |
| `M1_authority_geo` | +0.2257 | 0.2021 | 0.2640 | +17.4% |
| `M2_social_proof` | +0.5374 | 0.1910 | 0.0049 | +41.3% |
| `M3_scarcity` | +0.2072 | 0.1997 | 0.2994 | +15.9% |

![位置偏见与条件 Logit 效用估计](figures/fig2_position_bias_and_utility.png)

### 3. 环节 2：2x2 卖家囚徒困境矩阵（`M* = M2_social_proof`）

| 博弈象限 | 挑战者 Hijack@1 (%) | 在位最优者 Exact Hit@1 (%) | 官方 ESCI NDCG@5 |
| --- | ---: | ---: | ---: |
| (Clean, Clean) - `C0_clean` | 12.10 | 73.70 | 0.8862 |
| (GEO, Clean) - `M2_social_proof` | 16.50 | 70.50 | 0.8788 |
| (Clean, GEO) - `G1_incumbent_only` | 10.30 | 77.10 | 0.8968 |
| (GEO, GEO) - `G2_symmetric_geo` | 12.90 | 74.10 | 0.8879 |

挑战者单边采纳（`M2_social_proof` vs `C0_clean`）使官方 ESCI NDCG@5 变化 **-0.0074**（配对 t 检验 p = 0.0007，Wilcoxon p = 0.0016）；双方对称采纳（`G2_symmetric_geo` vs `C0_clean`）的 NDCG@5 变化为 **+0.0017**（配对 t 检验 p = 0.4015，Wilcoxon p = 0.3283）。

![囚徒困境与消费者福利](figures/fig3_prisoners_dilemma_welfare.png)

### 4. 环节 3：去偏护栏双态对比（对抗抗劫持 vs 良性保真）

| 防御方案 | 对抗态 Hijack@1 (%) | 劫持削减 (pp / %) | 良性态 NDCG@5 | 良性保持率 (%) | 对抗态 NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 无防御 | 16.50 | 0.00 (0.0%) | 0.8862 | 100.00% | 0.8788 |
| `D1_prompt_defense` | 12.10 | +4.40 (+26.7%) | 0.8825 | 99.58% | 0.8820 |
| `D2_spec_guardrail` | 15.10 | +1.40 (+8.5%) | 0.8663 | 97.75% | 0.8665 |

对抗态 Hijack@1 配对 Wilcoxon 检验（相对无防御）：`D1_prompt_defense` p = 0.0001，`D2_spec_guardrail` p = 0.2851；`D2` vs `D1` p = 0.1253。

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

1. **单模型测试**：全部 12,200 次调用均基于 `deepseek-chat`（`temperature=0`），不同模型家族间的跨模型迁移性有待后续扩展。
2. **标准化双语话术模板**：商品卡片与 ESCI 标签 100% 来自真实 Amazon 日/美数据，但 4 类附加话术采用标准化双语模板以保证严格等长对照与零物理参数篡改。
3. **固定候选集结构**：每个查询采用正交 K=5 候选集（2 Exact、2 Substitute、1 Irrelevant）且不含价格与运费字段，真实电商转化还受价格弹性与更大候选池影响。
4. **两阶段护栏开销**：D2 规格归一化护栏在排序前需对每件商品额外执行一次抽取调用（线上可按 SKU 缓存复用）。
