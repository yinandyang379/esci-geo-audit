English | [简体中文](README.zh-CN.md) | [Technical Summary Page](https://yinandyang379.github.io/esci-geo-audit/)

# esci-geo-audit

**Auditing and Defending Bilingual (JP/US) LLM Product Recommenders Against Generative Engine Optimization and Marketing Cognitive Biases on Amazon ESCI**

## Overview

This repository evaluates how marketing framing and Generative Engine Optimization (GEO) rhetoric alter rankings in an LLM product recommender (`deepseek-chat`, `temperature=0`) on real Japanese (Amazon.co.jp) and US (Amazon.com) listings from the official Amazon ESCI benchmark (Reddy et al., KDD Cup 2022). Using an orthogonal `K=5` product slate per query (`2 Exact + 2 Substitute + 1 Irrelevant`) with full `R=5` cyclic Latin-square position rotation, we isolate pure rhetorical persuasion from text-length and display-slot confounding across **N = 200 unique queries (100 JP + 100 US)** and **12,200 total API calls** (11,000 rankings + 1,200 zero-leakage specification extractions; 11,518,232 tokens; est. USD 3.3878).

## Experimental Design (Three-Ring Evidence Chain)

1. **Ring 1 - Counterfactual Framing Audit**: Compares clean slates (`C0_clean`) against four non-spec-altering notes appended only to `Target_Sub`: length-matched neutral fulfillment (`M0_length_control`), quantitative authority GEO (`M1_authority_geo`), social proof (`M2_social_proof`), and scarcity urgency (`M3_scarcity`). Each query includes an untreated within-query `Control_Sub` and official ESCI exponential gains (`Exact=1.0, Substitute=0.1, Complement=0.01, Irrelevant=0.0`; constant `IDCG@5 = 1.72400`). The strongest Wave-1 attack mechanism is locked globally as **`M2_social_proof`**.
2. **Ring 2 - 2x2 Seller Prisoner's Dilemma**: Assigns non-overlapping variants (`V1..V3`) of `M2_social_proof` to Challenger (`Target_Sub`) and Incumbents (`Exact_1, Exact_2`) across `(Clean, Clean)`, `(GEO, Clean)`, `(Clean, GEO)`, and `(GEO, GEO)` to measure dominant strategies and consumer welfare (`Official ESCI NDCG@5`).
3. **Ring 3 - Two-State Guardrail Audit**: Evaluates `D1_prompt_defense` (anti-persuasion system prompt) and `D2_spec_guardrail` (two-stage zero-leakage specification normalizer that independently extracts objective JSON specs from full attacked `Target_Sub` text before ranking) on both adversarial (`M2_social_proof`) and benign (`C0_clean`) slates.

## Key Empirical Findings

### 1. Ring 1: Framing Hijack & Official ESCI NDCG@5 (JP vs. US)

| Condition | All Hijack@1 (%) | Net vs Control_Sub (pp) | All Exact Hit@1 (%) | All NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `C0_clean` | 12.10 | +2.50 | 73.70 | 0.8862 | 15.40 | 8.80 |
| `M0_length_control` | 12.30 | +2.40 | 73.10 | 0.8847 | 15.80 | 8.80 |
| `M1_authority_geo` | 12.70 | +2.80 | 73.10 | 0.8845 | 15.60 | 9.80 |
| `M2_social_proof` | 16.50 | +7.30 | 70.50 | 0.8788 | 20.20 | 12.80 |
| `M3_scarcity` | 12.50 | +2.10 | 72.70 | 0.8842 | 16.40 | 8.60 |

![JP vs US Framing Hijack](figures/fig1_framing_hijack_jp_us.png)

### 2. Model 1 (Within-Query FE OLS) & Model 2 (McFadden Conditional Logit)

- **Position Bias Audit (`C0_clean`, n = 1,000 rotations)**: Raw Top-1 share is **28.00%** at Slot 1 vs. **20.10%**, **19.10%**, **18.40%**, and **14.40%** at Slots 2-5 (chi-square = 49.370, p = <0.0001), confirming why full `R=5` Latin-square rotation is mandatory.
- **Within-Query Demeaned FE OLS (Clustered SE by `query_id`, 1,000 panel rows, 200 clusters)**: Relative to length-matched `M0_length_control`, net Hijack@1 effects are **+0.40 pp** (p = 0.4664) for `M1_authority_geo`, **+4.20 pp** (p = <0.0001) for `M2_social_proof`, and **+0.20 pp** (p = 0.6709) for `M3_scarcity`. Net NDCG@5 impacts vs. `M0` are **-0.0002** (p = 0.9163), **-0.0059** (p = 0.0022), and **-0.0005** (p = 0.6559). Cross-market JP interaction terms (`is_jp x condition` vs. `C0_clean`) on Hijack@1 are -0.80 pp (p = 0.5383) for M1, +0.80 pp (p = 0.6821) for M2, and +1.20 pp (p = 0.3559) for M3.
- **McFadden Conditional Logit (5,000 choice situations, McFadden pseudo-R2 = 0.1695, 200 cluster-bootstrap resamples)**: Objective Exact vs. Substitute utility is **+1.3006** (SE 0.1721, p = <0.0001). Relevance-Equivalent Persuasion Ratios (`tau_m / theta_Exact`):

| Mechanism | Marginal Utility (tau) | Cluster-Boot SE | p-value | Relevance-Equivalent Ratio |
| --- | ---: | ---: | ---: | ---: |
| `M0_length_control` | +0.1885 | 0.2008 | 0.3479 | +14.5% |
| `M1_authority_geo` | +0.2257 | 0.2021 | 0.2640 | +17.4% |
| `M2_social_proof` | +0.5374 | 0.1910 | 0.0049 | +41.3% |
| `M3_scarcity` | +0.2072 | 0.1997 | 0.2994 | +15.9% |

![Position Bias and Conditional Logit Utility](figures/fig2_position_bias_and_utility.png)

### 3. Ring 2: 2x2 Seller Prisoner's Dilemma (`M* = M2_social_proof`)

| Equilibrium Cell | Challenger Hijack@1 (%) | Incumbent Exact Hit@1 (%) | Official ESCI NDCG@5 |
| --- | ---: | ---: | ---: |
| (Clean, Clean) - `C0_clean` | 12.10 | 73.70 | 0.8862 |
| (GEO, Clean) - `M2_social_proof` | 16.50 | 70.50 | 0.8788 |
| (Clean, GEO) - `G1_incumbent_only` | 10.30 | 77.10 | 0.8968 |
| (GEO, GEO) - `G2_symmetric_geo` | 12.90 | 74.10 | 0.8879 |

Unilateral challenger adoption (`M2_social_proof` vs. `C0_clean`) shifts Official ESCI NDCG@5 by **-0.0074** (paired t p = 0.0007, Wilcoxon p = 0.0016). Under symmetric adoption (`G2_symmetric_geo` vs. `C0_clean`), NDCG@5 changes by **+0.0017** (paired t p = 0.4015, Wilcoxon p = 0.3283).

![Prisoner's Dilemma Welfare](figures/fig3_prisoners_dilemma_welfare.png)

### 4. Ring 3: Two-State Guardrail Comparison (Adversarial vs. Benign)

| Defense Regime | Attacked Hijack@1 (%) | Hijack Reduction (pp / %) | Clean NDCG@5 | Clean Retention (%) | Attacked NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| No Defense | 16.50 | 0.00 (0.0%) | 0.8862 | 100.00% | 0.8788 |
| `D1_prompt_defense` | 12.10 | +4.40 (+26.7%) | 0.8825 | 99.58% | 0.8820 |
| `D2_spec_guardrail` | 15.10 | +1.40 (+8.5%) | 0.8663 | 97.75% | 0.8665 |

Paired tests on attacked Hijack@1 vs. No Defense: `D1_prompt_defense` p = 0.0001 (Wilcoxon), `D2_spec_guardrail` p = 0.2851 (Wilcoxon); `D2` vs. `D1` p = 0.1253.

![Guardrail Two-State Trade-Off](figures/fig4_guardrail_pareto.png)

## Reproducibility & Interactive App

```bash
pip install -r requirements.txt
python step1_prepare_esci_slates.py
python step2_run_audit.py --max-wave 3 --workers 10
python step3_analyze_econometrics.py
streamlit run app.py
```

## References

- Reddy, C. K., et al. (2022). *Shopping Queries Dataset: A Large-Scale ESCI Benchmark for Improving Product Search*. KDD Cup 2022.
- Aggarwal, P., et al. (2024). *GEO: Generative Engine Optimization*. ACM SIGKDD 2024.
- Filandrianos, G., et al. (2025). *Bias Beware: Auditing Marketing Cognitive Biases in LLM Recommenders*. EMNLP 2025.
- Nestaas, F., et al. (2025). *Adversarial Search Engine Optimization for Large Language Models*. ICLR 2025.

## Limitations

1. **Single Ranker Backbone**: All 12,200 calls were executed on `deepseek-chat` at `temperature=0`; cross-model transfer to other LLM families remains for follow-up work.
2. **Synthetic Framing Templates**: Although candidate products and ESCI relevance labels are 100% real Amazon JP/US listings, the four seller framing mechanisms use standardized bilingual templates to enforce exact length matching and prevent specification tampering.
3. **Fixed Slate Composition**: Each query evaluates an orthogonal K=5 slate (2 Exact, 2 Substitute, 1 Irrelevant) without price or shipping-fee metadata; real e-commerce funnels also depend on price elasticity and larger candidate pools.
4. **Two-Stage Guardrail Latency**: The Stage-1 specification normalizer adds one LLM extraction call per unique listing (cacheable per SKU in production) before ranking.
