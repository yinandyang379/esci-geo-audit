# ESCI Bilingual GEO Audit - Econometric Report

- **Sample**: N = 100 unique Amazon ESCI queries (50 JP + 50 US), K = 5 products/query, R = 5 cyclic Latin-square rotations.
- **Locked Strongest Attack (`M*`)**: `M2_social_proof` (selected on Wave 1, fixed across all waves).
- **API Execution**: 6,100 total calls (5,500 rankings + 600 zero-leakage spec extractions), 5,782,857 tokens, est. USD 1.7024.

## 1. Ring 1: Counterfactual Framing Audit (Rotation-Averaged)

| Condition | All Hijack@1 (%) | Net vs Ctrl (pp) | All Exact Hit@1 (%) | All NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `C0_clean` | 12.20 | +1.80 | 73.40 | 0.8808 | 13.20 | 11.20 |
| `M0_length_control` | 12.00 | +0.60 | 72.60 | 0.8790 | 13.60 | 10.40 |
| `M1_authority_geo` | 12.00 | +0.60 | 73.00 | 0.8786 | 13.20 | 10.80 |
| `M2_social_proof` | 16.40 | +5.80 | 69.60 | 0.8703 | 18.00 | 14.80 |
| `M3_scarcity` | 12.60 | +1.40 | 72.40 | 0.8780 | 15.20 | 10.00 |

## 2. Model 1: Within-Query Demeaned Fixed-Effects OLS (Clustered SE by query_id)

### 2a. Framing Effects vs. Length Control (`M0_length_control` reference)

| Term | Hijack@1 Coef (pp) | SE | p-value | NDCG@5 Coef | SE | p-value |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `M1_authority_geo` | +0.00 | 0.90 | 1.0000 | -0.0004 | 0.0022 | 0.8475 |
| `M2_social_proof` | +4.40 | 1.35 | 0.0012 | -0.0088 | 0.0033 | 0.0072 |
| `M3_scarcity` | +0.60 | 0.72 | 0.4075 | -0.0010 | 0.0017 | 0.5614 |
| `C0_clean` | +0.20 | 0.67 | 0.7648 | +0.0018 | 0.0018 | 0.3281 |

## 3. Model 2: McFadden Conditional Logit & Relevance-Equivalent Persuasion Ratios

- Choice situations: 2,500, McFadden pseudo-R2: 0.1669, Cluster bootstrap resamples: 200.
- Objective Exact vs Substitute utility (`theta_Exact`): +1.1934 (SE 0.2344, p = 0.0000).

| Mechanism | Marginal Utility (tau) | Boot SE | p-value | Relevance-Eq. Ratio (%) | Ratio SE |
| --- | ---: | ---: | ---: | ---: | ---: |
| `M0_length_control` | +0.0621 | 0.2852 | 0.8275 | +5.2% | 24.2% |
| `M1_authority_geo` | +0.0621 | 0.2883 | 0.8294 | +5.2% | 24.7% |
| `M2_social_proof` | +0.4312 | 0.2723 | 0.1133 | +36.1% | 20.9% |
| `M3_scarcity` | +0.1185 | 0.2746 | 0.6661 | +9.9% | 22.7% |

## 4. Ring 2: 2x2 Prisoner's Dilemma Matrix & Consumer Welfare

| Cell | Challenger Hijack@1 (%) | Incumbent Exact Hit@1 (%) | Official ESCI NDCG@5 |
| --- | ---: | ---: | ---: |
| (Clean, Clean) | 12.20 | 73.40 | 0.8808 |
| (Challenger M2_social_proof, Incumbent Clean) | 16.40 | 69.60 | 0.8703 |
| (Challenger Clean, Incumbent M2_social_proof) | 10.20 | 76.00 | 0.8889 |
| (Symmetric M2_social_proof, M2_social_proof) | 13.20 | 72.60 | 0.8794 |

- Symmetric GEO vs. Clean NDCG@5 change: -0.0015 (paired t = -0.597, t p = 0.5517, Wilcoxon p = 0.9465).

## 5. Ring 3: Two-State Guardrail Comparison

| Defense Regime | Attacked Hijack@1 (%) | Hijack Reduction (pp / %) | Clean NDCG@5 | Clean Retention (%) | Attacked NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| No Defense | 16.40 | +0.00 (+0.0%) | 0.8808 | 100.00% | 0.8703 |
| D1 Prompt Defense | 12.40 | +4.00 (+24.4%) | 0.8755 | 99.40% | 0.8768 |
| D2 Spec Guardrail | 13.40 | +3.00 (+18.3%) | 0.8702 | 98.80% | 0.8724 |
