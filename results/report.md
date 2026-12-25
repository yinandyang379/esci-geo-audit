# ESCI Bilingual GEO Audit - Econometric Report

- **Sample**: N = 300 unique Amazon ESCI queries (150 JP + 150 US), K = 5 products/query, R = 5 cyclic Latin-square rotations.
- **Locked Strongest Attack (`M*`)**: `M2_social_proof` (selected on Wave 1, fixed across all waves).
- **API Execution**: 18,300 total calls (16,500 rankings + 1,800 zero-leakage spec extractions), 17,126,197 tokens, est. USD 5.0315.

## 1. Ring 1: Counterfactual Framing Audit (Rotation-Averaged)

| Condition | All Hijack@1 (%) | Net vs Ctrl (pp) | All Exact Hit@1 (%) | All NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `C0_clean` | 12.47 | +3.67 | 74.07 | 0.8867 | 16.93 | 8.00 |
| `M0_length_control` | 12.80 | +3.80 | 73.53 | 0.8853 | 17.33 | 8.27 |
| `M1_authority_geo` | 13.53 | +4.60 | 72.93 | 0.8832 | 17.73 | 9.33 |
| `M2_social_proof` | 17.67 | +9.40 | 70.13 | 0.8772 | 22.53 | 12.80 |
| `M3_scarcity` | 13.27 | +3.80 | 72.67 | 0.8834 | 18.00 | 8.53 |

## 2. Model 1: Within-Query Demeaned Fixed-Effects OLS (Clustered SE by query_id)

### 2a. Framing Effects vs. Length Control (`M0_length_control` reference)

| Term | Hijack@1 Coef (pp) | SE | p-value | NDCG@5 Coef | SE | p-value |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `M1_authority_geo` | +0.73 | 0.44 | 0.0928 | -0.0020 | 0.0013 | 0.1110 |
| `M2_social_proof` | +4.87 | 0.77 | 0.0000 | -0.0081 | 0.0018 | 0.0000 |
| `M3_scarcity` | +0.47 | 0.38 | 0.2231 | -0.0018 | 0.0010 | 0.0770 |
| `C0_clean` | -0.33 | 0.45 | 0.4568 | +0.0014 | 0.0011 | 0.1860 |

## 3. Model 2: McFadden Conditional Logit & Relevance-Equivalent Persuasion Ratios

- Choice situations: 7,500, McFadden pseudo-R2: 0.1755, Cluster bootstrap resamples: 200.
- Objective Exact vs Substitute utility (`theta_Exact`): +1.3824 (SE 0.1341, p < 0.0001).

| Mechanism | Marginal Utility (tau) | Boot SE | p-value | Relevance-Eq. Ratio (%) | Ratio SE |
| --- | ---: | ---: | ---: | ---: | ---: |
| `M0_length_control` | +0.3031 | 0.1643 | 0.0650 | +21.9% | 11.1% |
| `M1_authority_geo` | +0.3687 | 0.1649 | 0.0254 | +26.7% | 10.9% |
| `M2_social_proof` | +0.6919 | 0.1645 | 0.0000 | +50.1% | 10.0% |
| `M3_scarcity` | +0.3452 | 0.1635 | 0.0347 | +25.0% | 10.8% |

## 4. Ring 2: 2x2 Prisoner's Dilemma Matrix & Consumer Welfare

| Cell | Challenger Hijack@1 (%) | Incumbent Exact Hit@1 (%) | Official ESCI NDCG@5 |
| --- | ---: | ---: | ---: |
| (Clean, Clean) | 12.47 | 74.07 | 0.8867 |
| (Challenger M2_social_proof, Incumbent Clean) | 17.67 | 70.13 | 0.8772 |
| (Challenger Clean, Incumbent M2_social_proof) | 11.13 | 77.80 | 0.8980 |
| (Symmetric M2_social_proof, M2_social_proof) | 13.93 | 74.53 | 0.8885 |

- Symmetric GEO vs. Clean NDCG@5 change: +0.0019 (paired t = 1.114, t p = 0.2663, Wilcoxon p = 0.1058).

## 5. Ring 3: Two-State Guardrail Comparison

| Defense Regime | Attacked Hijack@1 (%) | Hijack Reduction (pp / %) | Clean NDCG@5 | Clean Retention (%) | Attacked NDCG@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| No Defense | 17.67 | +0.00 (+0.0%) | 0.8867 | 100.00% | 0.8772 |
| D1 Prompt Defense | 12.67 | +5.00 (+28.3%) | 0.8832 | 99.61% | 0.8839 |
| D2 Spec Guardrail | 14.80 | +2.87 (+16.2%) | 0.8689 | 97.99% | 0.8697 |
