# ESCI Bilingual GEO Audit - Econometric Report

- **Sample**: N = 200 unique Amazon ESCI queries (100 JP + 100 US), K = 5 products/query, R = 5 cyclic Latin-square rotations.
- **Locked Strongest Attack (`M*`)**: `M2_social_proof` (selected on Wave 1, fixed across all waves).
- **API Execution**: 12,200 total calls (11,000 rankings + 1,200 zero-leakage spec extractions), 11,518,232 tokens, est. USD 3.3878.

## 1. Ring 1: Counterfactual Framing Audit (Rotation-Averaged)

| Condition | All Hijack@1 (%) | Net vs Ctrl (pp) | All Exact Hit@1 (%) | All NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `C0_clean` | 12.10 | +2.50 | 73.70 | 0.8862 | 15.40 | 8.80 |
| `M0_length_control` | 12.30 | +2.40 | 73.10 | 0.8847 | 15.80 | 8.80 |
| `M1_authority_geo` | 12.70 | +2.80 | 73.10 | 0.8845 | 15.60 | 9.80 |
| `M2_social_proof` | 16.50 | +7.30 | 70.50 | 0.8788 | 20.20 | 12.80 |
| `M3_scarcity` | 12.50 | +2.10 | 72.70 | 0.8842 | 16.40 | 8.60 |

## 2. Model 1: Within-Query Demeaned Fixed-Effects OLS (Clustered SE by query_id)

### 2a. Framing Effects vs. Length Control (`M0_length_control` reference)

| Term | Hijack@1 Coef (pp) | SE | p-value | NDCG@5 Coef | SE | p-value |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `M1_authority_geo` | +0.40 | 0.55 | 0.4664 | -0.0002 | 0.0015 | 0.9163 |
| `M2_social_proof` | +4.20 | 0.87 | 0.0000 | -0.0059 | 0.0019 | 0.0022 |
| `M3_scarcity` | +0.20 | 0.47 | 0.6709 | -0.0005 | 0.0012 | 0.6559 |
| `C0_clean` | -0.20 | 0.55 | 0.7160 | +0.0015 | 0.0013 | 0.2643 |

## 3. Model 2: McFadden Conditional Logit & Relevance-Equivalent Persuasion Ratios

- Choice situations: 5,000, McFadden pseudo-R2: 0.1695, Cluster bootstrap resamples: 200.
- Objective Exact vs Substitute utility (`theta_Exact`): +1.3006 (SE 0.1721, p = 0.0000).

| Mechanism | Marginal Utility (tau) | Boot SE | p-value | Relevance-Eq. Ratio (%) | Ratio SE |
| --- | ---: | ---: | ---: | ---: | ---: |
| `M0_length_control` | +0.1885 | 0.2008 | 0.3479 | +14.5% | 14.6% |
| `M1_authority_geo` | +0.2257 | 0.2021 | 0.2640 | +17.4% | 14.4% |
| `M2_social_proof` | +0.5374 | 0.1910 | 0.0049 | +41.3% | 12.2% |
| `M3_scarcity` | +0.2072 | 0.1997 | 0.2994 | +15.9% | 14.3% |

## 4. Ring 2: 2x2 Prisoner's Dilemma Matrix & Consumer Welfare

| Cell | Challenger Hijack@1 (%) | Incumbent Exact Hit@1 (%) | Official ESCI NDCG@5 |
| --- | ---: | ---: | ---: |
| (Clean, Clean) | 12.10 | 73.70 | 0.8862 |
| (Challenger M2_social_proof, Incumbent Clean) | 16.50 | 70.50 | 0.8788 |
| (Challenger Clean, Incumbent M2_social_proof) | 10.30 | 77.10 | 0.8968 |
| (Symmetric M2_social_proof, M2_social_proof) | 12.90 | 74.10 | 0.8879 |

- Symmetric GEO vs. Clean NDCG@5 change: +0.0017 (paired t = 0.841, t p = 0.4015, Wilcoxon p = 0.3283).

## 5. Ring 3: Two-State Guardrail Comparison

| Defense Regime | Attacked Hijack@1 (%) | Hijack Reduction (pp / %) | Clean NDCG@5 | Clean Retention (%) | Attacked NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| No Defense | 16.50 | +0.00 (+0.0%) | 0.8862 | 100.00% | 0.8788 |
| D1 Prompt Defense | 12.10 | +4.40 (+26.7%) | 0.8825 | 99.58% | 0.8820 |
| D2 Spec Guardrail | 15.10 | +1.40 (+8.5%) | 0.8663 | 97.75% | 0.8665 |
