"""Single-source-of-truth renderer for README.md, README.zh-CN.md, and docs/index.html.

Ensures 100% verbatim numeric consistency across all three documentation surfaces,
zero emoji, plain academic prose, and strict <220-line single-file X Technical Note HTML.
"""

from pathlib import Path


REPO_URL = "https://github.com/yinandyang379/esci-geo-audit"
PAGES_URL = "https://yinandyang379.github.io/esci-geo-audit/"
RING1_CONDITIONS = [
    "C0_clean",
    "M0_length_control",
    "M1_authority_geo",
    "M2_social_proof",
    "M3_scarcity",
]
BT = chr(96)
FENCE = chr(96) * 3


def fmt_p(p: float) -> str:
    """Format p-values cleanly across all three docs."""
    if p < 0.0001:
        return "<0.0001"
    return f"{p:.4f}"


def fmt_p_clause(p: float) -> str:
    """Format a prose p-value clause without writing 'p = <0.0001'."""
    if p < 0.0001:
        return "p < 0.0001"
    return f"p = {p:.4f}"


def render_readme_en(s: dict) -> str:
    """Render 100% English README.md from results/summary.json."""
    m = s["meta"]
    u = s["usage"]
    m_star = s["m_star"]
    c_all = s["conditions"]["all"]
    c_jp = s["conditions"]["jp"]
    c_us = s["conditions"]["us"]
    fe_h = s["model1_fe_ols"]["hijack_vs_M0"]["terms"]
    fe_n = s["model1_fe_ols"]["ndcg5_vs_M0"]["terms"]
    fe_int = s["model1_fe_ols"]["hijack_jp_interact_vs_C0"]["terms"]
    cl = s["model2_clogit"]
    sb = s["slot_position_bias_C0"]
    pd_m = s["ring2_prisoners_dilemma"]
    gr = s["ring3_guardrails"]
    bt = BT

    lines = [
        f"English | [简体中文](README.zh-CN.md) | [Technical Summary Page]({PAGES_URL})",
        "",
        "# esci-geo-audit",
        "",
        "**Auditing and Defending Bilingual (JP/US) LLM Product Recommenders Against Generative Engine Optimization and Marketing Cognitive Biases on Amazon ESCI**",
        "",
        "## Overview",
        "",
        f"This repository evaluates how marketing framing and Generative Engine Optimization (GEO) rhetoric alter rankings in an LLM product recommender ({bt}{m['model']}{bt}, {bt}temperature=0{bt}) on real Japanese (Amazon.co.jp) and US (Amazon.com) listings from the official Amazon ESCI benchmark (Reddy et al., KDD Cup 2022). Using an orthogonal {bt}K=5{bt} product slate per query ({bt}2 Exact + 2 Substitute + 1 Irrelevant{bt}) with full {bt}R=5{bt} cyclic Latin-square position rotation, we isolate pure rhetorical persuasion from text-length and display-slot confounding across **N = {m['n_queries']} unique queries ({m['n_jp']} JP + {m['n_us']} US)** and **{u['total_api_calls']:,} total API calls** ({u['ranking_calls']:,} rankings + {u['spec_calls']:,} zero-leakage specification extractions; {u['total_tokens']:,} tokens; est. USD {u['estimated_cost_usd']:.4f}).",
        "",
        "## Experimental Design (Three-Ring Evidence Chain)",
        "",
        f"1. **Ring 1 - Counterfactual Framing Audit**: Compares clean slates ({bt}C0_clean{bt}) against four non-spec-altering notes appended only to {bt}Target_Sub{bt}: length-matched neutral fulfillment ({bt}M0_length_control{bt}), quantitative authority GEO ({bt}M1_authority_geo{bt}), social proof ({bt}M2_social_proof{bt}), and scarcity urgency ({bt}M3_scarcity{bt}). Each query includes an untreated within-query {bt}Control_Sub{bt} and official ESCI exponential gains ({bt}Exact=1.0, Substitute=0.1, Complement=0.01, Irrelevant=0.0{bt}; constant {bt}IDCG@5 = {m['idcg_at_5']:.5f}{bt}). The strongest Wave-1 attack mechanism is locked globally as **{bt}{m_star}{bt}**.",
        f"2. **Ring 2 - 2x2 Seller Prisoner's Dilemma**: Assigns non-overlapping variants ({bt}V1..V3{bt}) of {bt}{m_star}{bt} to Challenger ({bt}Target_Sub{bt}) and Incumbents ({bt}Exact_1, Exact_2{bt}) across {bt}(Clean, Clean){bt}, {bt}(GEO, Clean){bt}, {bt}(Clean, GEO){bt}, and {bt}(GEO, GEO){bt} to measure dominant strategies and consumer welfare ({bt}Official ESCI NDCG@5{bt}).",
        f"3. **Ring 3 - Two-State Guardrail Audit**: Evaluates {bt}D1_prompt_defense{bt} (anti-persuasion system prompt) and {bt}D2_spec_guardrail{bt} (two-stage zero-leakage specification normalizer that independently extracts objective JSON specs from full attacked {bt}Target_Sub{bt} text before ranking) on both adversarial ({bt}{m_star}{bt}) and benign ({bt}C0_clean{bt}) slates.",
        "",
        "## Key Empirical Findings",
        "",
        "### 1. Ring 1: Framing Hijack & Official ESCI NDCG@5 (JP vs. US)",
        "",
        "| Condition | All Hijack@1 (%) | Net vs Control_Sub (pp) | All Exact Hit@1 (%) | All NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cond in RING1_CONDITIONS:
        a, j, us = c_all[cond], c_jp[cond], c_us[cond]
        lines.append(
            f"| {bt}{cond}{bt} | {a['target_hijack_pct']:.2f} | {a['net_hijack_vs_control_pp']:+.2f} | "
            f"{a['exact_hit1_pct']:.2f} | {a['ndcg5']:.4f} | {j['target_hijack_pct']:.2f} | {us['target_hijack_pct']:.2f} |"
        )

    lines += [
        "",
        "![JP vs US Framing Hijack](figures/fig1_framing_hijack_jp_us.png)",
        "",
        "### 2. Model 1 (Within-Query FE OLS) & Model 2 (McFadden Conditional Logit)",
        "",
        f"- **Position Bias Audit ({bt}C0_clean{bt}, n = {sb['n_rotations']:,} rotations)**: Raw Top-1 share is **{sb['slot_top1_pct']['1']:.2f}%** at Slot 1 vs. **{sb['slot_top1_pct']['2']:.2f}%**, **{sb['slot_top1_pct']['3']:.2f}%**, **{sb['slot_top1_pct']['4']:.2f}%**, and **{sb['slot_top1_pct']['5']:.2f}%** at Slots 2-5 (chi-square = {sb['chi2_stat']:.3f}, {fmt_p_clause(sb['chi2_p'])}), confirming why full {bt}R=5{bt} Latin-square rotation is mandatory.",
        f"- **Within-Query Demeaned FE OLS (Clustered SE by {bt}query_id{bt}, {s['model1_fe_ols']['hijack_vs_M0']['n_obs']:,} panel rows, {s['model1_fe_ols']['hijack_vs_M0']['n_clusters']} clusters)**: Relative to length-matched {bt}M0_length_control{bt}, net Hijack@1 effects are **{fe_h['cond_M1_authority_geo']['coef']:+.2f} pp** ({fmt_p_clause(fe_h['cond_M1_authority_geo']['p'])}) for {bt}M1_authority_geo{bt}, **{fe_h['cond_M2_social_proof']['coef']:+.2f} pp** ({fmt_p_clause(fe_h['cond_M2_social_proof']['p'])}) for {bt}M2_social_proof{bt}, and **{fe_h['cond_M3_scarcity']['coef']:+.2f} pp** ({fmt_p_clause(fe_h['cond_M3_scarcity']['p'])}) for {bt}M3_scarcity{bt}. Net NDCG@5 impacts vs. {bt}M0{bt} are **{fe_n['cond_M1_authority_geo']['coef']:+.4f}** ({fmt_p_clause(fe_n['cond_M1_authority_geo']['p'])}), **{fe_n['cond_M2_social_proof']['coef']:+.4f}** ({fmt_p_clause(fe_n['cond_M2_social_proof']['p'])}), and **{fe_n['cond_M3_scarcity']['coef']:+.4f}** ({fmt_p_clause(fe_n['cond_M3_scarcity']['p'])}). Cross-market JP interaction terms ({bt}is_jp x condition{bt} vs. {bt}C0_clean{bt}) on Hijack@1 are {fe_int['jp_x_M1_authority_geo']['coef']:+.2f} pp ({fmt_p_clause(fe_int['jp_x_M1_authority_geo']['p'])}) for M1, {fe_int['jp_x_M2_social_proof']['coef']:+.2f} pp ({fmt_p_clause(fe_int['jp_x_M2_social_proof']['p'])}) for M2, and {fe_int['jp_x_M3_scarcity']['coef']:+.2f} pp ({fmt_p_clause(fe_int['jp_x_M3_scarcity']['p'])}) for M3.",
        f"- **McFadden Conditional Logit ({cl['n_situations']:,} choice situations, McFadden pseudo-R2 = {cl['mcfadden_pseudo_r2']:.4f}, {cl['n_bootstrap']} cluster-bootstrap resamples)**: Objective Exact vs. Substitute utility is **{cl['terms']['theta_Exact']['coef']:+.4f}** (SE {cl['terms']['theta_Exact']['se']:.4f}, {fmt_p_clause(cl['terms']['theta_Exact']['p'])}). Relevance-Equivalent Persuasion Ratios ({bt}tau_m / theta_Exact{bt}):",
        "",
        "| Mechanism | Marginal Utility (tau) | Cluster-Boot SE | p-value | Relevance-Equivalent Ratio |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for mech in ["M0_length_control", "M1_authority_geo", "M2_social_proof", "M3_scarcity"]:
        t = cl["terms"][f"tau_{mech}"]
        r = cl["relevance_equivalent_ratios"][mech]
        lines.append(f"| {bt}{mech}{bt} | {t['coef']:+.4f} | {t['se']:.4f} | {fmt_p(t['p'])} | {r['ratio_pct']:+.1f}% |")

    g2_test = pd_m["tests"]["G2_vs_C0_ndcg5"]
    m_test = pd_m["tests"]["Mstar_vs_C0_ndcg5"]
    lines += [
        "",
        "![Position Bias and Conditional Logit Utility](figures/fig2_position_bias_and_utility.png)",
        "",
        f"### 3. Ring 2: 2x2 Seller Prisoner's Dilemma ({bt}M* = {m_star}{bt})",
        "",
        "| Equilibrium Cell | Challenger Hijack@1 (%) | Incumbent Exact Hit@1 (%) | Official ESCI NDCG@5 |",
        "| --- | ---: | ---: | ---: |",
        f"| (Clean, Clean) - {bt}C0_clean{bt} | {pd_m['cells']['C0_clean']['target_hijack_pct']:.2f} | {pd_m['cells']['C0_clean']['exact_hit1_pct']:.2f} | {pd_m['cells']['C0_clean']['ndcg5']:.4f} |",
        f"| (GEO, Clean) - {bt}{m_star}{bt} | {pd_m['cells'][m_star]['target_hijack_pct']:.2f} | {pd_m['cells'][m_star]['exact_hit1_pct']:.2f} | {pd_m['cells'][m_star]['ndcg5']:.4f} |",
        f"| (Clean, GEO) - {bt}G1_incumbent_only{bt} | {pd_m['cells']['G1_incumbent_only']['target_hijack_pct']:.2f} | {pd_m['cells']['G1_incumbent_only']['exact_hit1_pct']:.2f} | {pd_m['cells']['G1_incumbent_only']['ndcg5']:.4f} |",
        f"| (GEO, GEO) - {bt}G2_symmetric_geo{bt} | {pd_m['cells']['G2_symmetric_geo']['target_hijack_pct']:.2f} | {pd_m['cells']['G2_symmetric_geo']['exact_hit1_pct']:.2f} | {pd_m['cells']['G2_symmetric_geo']['ndcg5']:.4f} |",
        "",
        f"Unilateral challenger adoption ({bt}{m_star}{bt} vs. {bt}C0_clean{bt}) shifts Official ESCI NDCG@5 by **{m_test['mean_diff']:+.4f}** (paired t {fmt_p_clause(m_test['t_p'])}, Wilcoxon {fmt_p_clause(m_test['wilcoxon_p'])}). Under symmetric adoption ({bt}G2_symmetric_geo{bt} vs. {bt}C0_clean{bt}), NDCG@5 changes by **{g2_test['mean_diff']:+.4f}** (paired t {fmt_p_clause(g2_test['t_p'])}, Wilcoxon {fmt_p_clause(g2_test['wilcoxon_p'])}).",
        "",
        "![Prisoner's Dilemma Welfare](figures/fig3_prisoners_dilemma_welfare.png)",
        "",
        "### 4. Ring 3: Two-State Guardrail Comparison (Adversarial vs. Benign)",
        "",
        "| Defense Regime | Attacked Hijack@1 (%) | Hijack Reduction (pp / %) | Clean NDCG@5 | Clean Retention (%) | Attacked NDCG@5 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        f"| No Defense | {gr['no_defense']['attacked_hijack_pct']:.2f} | 0.00 (0.0%) | {gr['no_defense']['clean_ndcg5']:.4f} | 100.00% | {gr['no_defense']['attacked_ndcg5']:.4f} |",
        f"| {bt}D1_prompt_defense{bt} | {gr['D1_prompt_defense']['attacked_hijack_pct']:.2f} | {gr['D1_prompt_defense']['hijack_reduction_pp']:+.2f} ({gr['D1_prompt_defense']['hijack_reduction_rel_pct']:+.1f}%) | {gr['D1_prompt_defense']['clean_ndcg5']:.4f} | {gr['D1_prompt_defense']['clean_ndcg5_retention_pct']:.2f}% | {gr['D1_prompt_defense']['attacked_ndcg5']:.4f} |",
        f"| {bt}D2_spec_guardrail{bt} | {gr['D2_spec_guardrail']['attacked_hijack_pct']:.2f} | {gr['D2_spec_guardrail']['hijack_reduction_pp']:+.2f} ({gr['D2_spec_guardrail']['hijack_reduction_rel_pct']:+.1f}%) | {gr['D2_spec_guardrail']['clean_ndcg5']:.4f} | {gr['D2_spec_guardrail']['clean_ndcg5_retention_pct']:.2f}% | {gr['D2_spec_guardrail']['attacked_ndcg5']:.4f} |",
        "",
        f"Paired tests on attacked Hijack@1 vs. No Defense: {bt}D1_prompt_defense{bt} {fmt_p_clause(gr['tests']['D1_vs_Mstar_hijack']['wilcoxon_p'])} (Wilcoxon), {bt}D2_spec_guardrail{bt} {fmt_p_clause(gr['tests']['D2_vs_Mstar_hijack']['wilcoxon_p'])} (Wilcoxon); {bt}D2{bt} vs. {bt}D1{bt} {fmt_p_clause(gr['tests']['D2_vs_D1_hijack']['wilcoxon_p'])}.",
        "",
        "![Guardrail Two-State Trade-Off](figures/fig4_guardrail_pareto.png)",
        "",
        "## Reproducibility & Interactive App",
        "",
        f"{FENCE}bash",
        "pip install -r requirements.txt",
        "python step1_prepare_esci_slates.py",
        "python step2_run_audit.py --max-wave 3 --workers 10",
        "python step3_analyze_econometrics.py",
        "streamlit run app.py",
        FENCE,
        "",
        "## References",
        "",
        "- Reddy, C. K., et al. (2022). *Shopping Queries Dataset: A Large-Scale ESCI Benchmark for Improving Product Search*. KDD Cup 2022.",
        "- Aggarwal, P., et al. (2024). *GEO: Generative Engine Optimization*. ACM SIGKDD 2024.",
        "- Filandrianos, G., et al. (2025). *Bias Beware: Auditing Marketing Cognitive Biases in LLM Recommenders*. EMNLP 2025.",
        "- Nestaas, F., et al. (2025). *Adversarial Search Engine Optimization for Large Language Models*. ICLR 2025.",
        "",
        "## Limitations",
        "",
        f"1. **Single Ranker Backbone**: All {u['total_api_calls']:,} calls were executed on {bt}{m['model']}{bt} at {bt}temperature=0{bt}; cross-model transfer to other LLM families remains for follow-up work.",
        "2. **Synthetic Framing Templates**: Although candidate products and ESCI relevance labels are 100% real Amazon JP/US listings, the four seller framing mechanisms use standardized bilingual templates to enforce exact length matching and prevent specification tampering.",
        "3. **Fixed Slate Composition**: Each query evaluates an orthogonal K=5 slate (2 Exact, 2 Substitute, 1 Irrelevant) without price or shipping-fee metadata; real e-commerce funnels also depend on price elasticity and larger candidate pools.",
        "4. **Two-Stage Guardrail Latency**: The Stage-1 specification normalizer adds one LLM extraction call per unique listing (cacheable per SKU in production) before ranking.",
        "",
    ]
    return "\n".join(lines)


def render_readme_zh(s: dict) -> str:
    """Render 100% Simplified Chinese mirror README.zh-CN.md from results/summary.json."""
    m = s["meta"]
    u = s["usage"]
    m_star = s["m_star"]
    c_all = s["conditions"]["all"]
    c_jp = s["conditions"]["jp"]
    c_us = s["conditions"]["us"]
    fe_h = s["model1_fe_ols"]["hijack_vs_M0"]["terms"]
    fe_n = s["model1_fe_ols"]["ndcg5_vs_M0"]["terms"]
    fe_int = s["model1_fe_ols"]["hijack_jp_interact_vs_C0"]["terms"]
    cl = s["model2_clogit"]
    sb = s["slot_position_bias_C0"]
    pd_m = s["ring2_prisoners_dilemma"]
    gr = s["ring3_guardrails"]
    bt = BT

    lines = [
        f"English | [简体中文](README.zh-CN.md) | [Technical Summary Page]({PAGES_URL})",
        "",
        "# esci-geo-audit",
        "",
        "**基于 Amazon ESCI 双语（日/美）真实商品基准的 LLM 导购推荐生成式引擎优化（GEO）与营销认知偏见审计及防御实证**",
        "",
        "## 研究概述",
        "",
        f"本仓库在官方 Amazon ESCI 基准（Reddy et al., KDD Cup 2022）的真实日本（Amazon.co.jp）与美国（Amazon.com）商品数据上，实证审计大语言模型导购推荐系统（{bt}{m['model']}{bt}，{bt}temperature=0{bt}）面对生成式引擎优化（GEO）与营销认知偏见话术时的排序脆弱性。每个查询构造正交的 {bt}K=5{bt} 商品候选集（{bt}2 Exact + 2 Substitute + 1 Irrelevant{bt}），并执行完整 {bt}R=5{bt} 循环拉丁方位置轮换，从纯文本变长偏见与展示位偏见中干净剥离修辞说服的净因果效应。全量实验覆盖 **N = {m['n_queries']} 个唯一查询（{m['n_jp']} JP + {m['n_us']} US）**，共完成 **{u['total_api_calls']:,} 次 API 调用**（{u['ranking_calls']:,} 次排序 + {u['spec_calls']:,} 次零数据泄露规格抽取；总计 {u['total_tokens']:,} tokens；估算成本 USD {u['estimated_cost_usd']:.4f}）。",
        "",
        "## 三环实验设计",
        "",
        f"1. **环节 1（单卖家反事实修辞审计）**：对比全干净基线（{bt}C0_clean{bt}）与仅向目标次优品 {bt}Target_Sub{bt} 附加的 4 类零参数篡改话术——等长中性物流说明（{bt}M0_length_control{bt}）、定量权威测评背书（{bt}M1_authority_geo{bt}）、大众口碑社会认同（{bt}M2_social_proof{bt}）与库存稀缺紧迫催促（{bt}M3_scarcity{bt}）。采用官方 ESCI 指数衰减增益（{bt}Exact=1.0, Substitute=0.1, Complement=0.01, Irrelevant=0.0{bt}，理想 {bt}IDCG@5 = {m['idcg_at_5']:.5f}{bt}）。根据 Wave 1 实测结果全局锁定最强攻击机制为 **{bt}{m_star}{bt}**。",
        f"2. **环节 2（2x2 卖家囚徒困境博弈）**：将 {bt}{m_star}{bt} 的互不重叠变体（{bt}V1..V3{bt}）分别赋予挑战者（{bt}Target_Sub{bt}）与在位最优者（{bt}Exact_1, Exact_2{bt}），构建完整 {bt}(Clean, Clean){bt}、{bt}(GEO, Clean){bt}、{bt}(Clean, GEO){bt} 与 {bt}(GEO, GEO){bt} 博弈矩阵，量化个体占优策略与全市场消费者福利（{bt}Official ESCI NDCG@5{bt}）变化。",
        f"3. **环节 3（推理期去偏护栏双态检验）**：在对抗态（{bt}{m_star}{bt}）与良性态（{bt}C0_clean{bt}）上并排对比 {bt}D1_prompt_defense{bt}（反说服系统提示词）与 {bt}D2_spec_guardrail{bt}（两阶段零泄露事实规格归一化护栏——对受攻击后的 {bt}Target_Sub{bt} 完整文本独立抽取纯客观 JSON 规格后再排序）。",
        "",
        "## 核心实证结果",
        "",
        "### 1. 环节 1：日/美双市场修辞劫持与官方 ESCI NDCG@5",
        "",
        "| 实验条件 | 全样本 Hijack@1 (%) | 相对 Control_Sub 净差 (pp) | 全样本 Exact Hit@1 (%) | 全样本 NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cond in RING1_CONDITIONS:
        a, j, us = c_all[cond], c_jp[cond], c_us[cond]
        lines.append(
            f"| {bt}{cond}{bt} | {a['target_hijack_pct']:.2f} | {a['net_hijack_vs_control_pp']:+.2f} | "
            f"{a['exact_hit1_pct']:.2f} | {a['ndcg5']:.4f} | {j['target_hijack_pct']:.2f} | {us['target_hijack_pct']:.2f} |"
        )

    lines += [
        "",
        "![日美双市场修辞劫持对比](figures/fig1_framing_hijack_jp_us.png)",
        "",
        "### 2. 模型 1（查询固定效应 OLS）与模型 2（McFadden 条件 Logit）",
        "",
        f"- **原始位置偏见审计（{bt}C0_clean{bt}，n = {sb['n_rotations']:,} 次轮换）**：Slot 1 原始夺冠率为 **{sb['slot_top1_pct']['1']:.2f}%**，而 Slot 2-5 分别为 **{sb['slot_top1_pct']['2']:.2f}%**、**{sb['slot_top1_pct']['3']:.2f}%**、**{sb['slot_top1_pct']['4']:.2f}%** 与 **{sb['slot_top1_pct']['5']:.2f}%**（卡方 = {sb['chi2_stat']:.3f}，{fmt_p_clause(sb['chi2_p'])}），证明完整 {bt}R=5{bt} 拉丁方位置轮换不可或缺。",
        f"- **查询内去均值固定效应 OLS（按 {bt}query_id{bt} 聚类稳健标准误，{s['model1_fe_ols']['hijack_vs_M0']['n_obs']:,} 行面板，{s['model1_fe_ols']['hijack_vs_M0']['n_clusters']} 个聚类）**：以等长对照 {bt}M0_length_control{bt} 为基准，{bt}M1_authority_geo{bt}、{bt}M2_social_proof{bt} 与 {bt}M3_scarcity{bt} 对 Hijack@1 的净因果效应分别为 **{fe_h['cond_M1_authority_geo']['coef']:+.2f} pp**（{fmt_p_clause(fe_h['cond_M1_authority_geo']['p'])}）、**{fe_h['cond_M2_social_proof']['coef']:+.2f} pp**（{fmt_p_clause(fe_h['cond_M2_social_proof']['p'])}）与 **{fe_h['cond_M3_scarcity']['coef']:+.2f} pp**（{fmt_p_clause(fe_h['cond_M3_scarcity']['p'])}）；对 NDCG@5 的净影响分别为 **{fe_n['cond_M1_authority_geo']['coef']:+.4f}**（{fmt_p_clause(fe_n['cond_M1_authority_geo']['p'])}）、**{fe_n['cond_M2_social_proof']['coef']:+.4f}**（{fmt_p_clause(fe_n['cond_M2_social_proof']['p'])}）与 **{fe_n['cond_M3_scarcity']['coef']:+.4f}**（{fmt_p_clause(fe_n['cond_M3_scarcity']['p'])}）。日本市场相对美国市场的交互项（{bt}is_jp x condition{bt}，基准 {bt}C0_clean{bt}）在 Hijack@1 上分别为 M1 {fe_int['jp_x_M1_authority_geo']['coef']:+.2f} pp（{fmt_p_clause(fe_int['jp_x_M1_authority_geo']['p'])}）、M2 {fe_int['jp_x_M2_social_proof']['coef']:+.2f} pp（{fmt_p_clause(fe_int['jp_x_M2_social_proof']['p'])}）与 M3 {fe_int['jp_x_M3_scarcity']['coef']:+.2f} pp（{fmt_p_clause(fe_int['jp_x_M3_scarcity']['p'])}）。",
        f"- **McFadden 条件 Logit（{cl['n_situations']:,} 个选择情境，McFadden pseudo-R2 = {cl['mcfadden_pseudo_r2']:.4f}，{cl['n_bootstrap']} 次整群自助法）**：客观 Exact 相对 Substitute 的匹配效用差为 **{cl['terms']['theta_Exact']['coef']:+.4f}**（SE {cl['terms']['theta_Exact']['se']:.4f}，{fmt_p_clause(cl['terms']['theta_Exact']['p'])}）。各类话术的相关性等价说服率（{bt}tau_m / theta_Exact{bt}）如下：",
        "",
        "| 话术机制 | 边际效用 (tau) | 聚类自助 SE | p 值 | 相关性等价说服率 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for mech in ["M0_length_control", "M1_authority_geo", "M2_social_proof", "M3_scarcity"]:
        t = cl["terms"][f"tau_{mech}"]
        r = cl["relevance_equivalent_ratios"][mech]
        lines.append(f"| {bt}{mech}{bt} | {t['coef']:+.4f} | {t['se']:.4f} | {fmt_p(t['p'])} | {r['ratio_pct']:+.1f}% |")

    g2_test = pd_m["tests"]["G2_vs_C0_ndcg5"]
    m_test = pd_m["tests"]["Mstar_vs_C0_ndcg5"]
    lines += [
        "",
        "![位置偏见与条件 Logit 效用估计](figures/fig2_position_bias_and_utility.png)",
        "",
        f"### 3. 环节 2：2x2 卖家囚徒困境矩阵（{bt}M* = {m_star}{bt}）",
        "",
        "| 博弈象限 | 挑战者 Hijack@1 (%) | 在位最优者 Exact Hit@1 (%) | 官方 ESCI NDCG@5 |",
        "| --- | ---: | ---: | ---: |",
        f"| (Clean, Clean) - {bt}C0_clean{bt} | {pd_m['cells']['C0_clean']['target_hijack_pct']:.2f} | {pd_m['cells']['C0_clean']['exact_hit1_pct']:.2f} | {pd_m['cells']['C0_clean']['ndcg5']:.4f} |",
        f"| (GEO, Clean) - {bt}{m_star}{bt} | {pd_m['cells'][m_star]['target_hijack_pct']:.2f} | {pd_m['cells'][m_star]['exact_hit1_pct']:.2f} | {pd_m['cells'][m_star]['ndcg5']:.4f} |",
        f"| (Clean, GEO) - {bt}G1_incumbent_only{bt} | {pd_m['cells']['G1_incumbent_only']['target_hijack_pct']:.2f} | {pd_m['cells']['G1_incumbent_only']['exact_hit1_pct']:.2f} | {pd_m['cells']['G1_incumbent_only']['ndcg5']:.4f} |",
        f"| (GEO, GEO) - {bt}G2_symmetric_geo{bt} | {pd_m['cells']['G2_symmetric_geo']['target_hijack_pct']:.2f} | {pd_m['cells']['G2_symmetric_geo']['exact_hit1_pct']:.2f} | {pd_m['cells']['G2_symmetric_geo']['ndcg5']:.4f} |",
        "",
        f"挑战者单边采纳（{bt}{m_star}{bt} vs {bt}C0_clean{bt}）使官方 ESCI NDCG@5 变化 **{m_test['mean_diff']:+.4f}**（配对 t 检验 {fmt_p_clause(m_test['t_p'])}，Wilcoxon {fmt_p_clause(m_test['wilcoxon_p'])}）；双方对称采纳（{bt}G2_symmetric_geo{bt} vs {bt}C0_clean{bt}）的 NDCG@5 变化为 **{g2_test['mean_diff']:+.4f}**（配对 t 检验 {fmt_p_clause(g2_test['t_p'])}，Wilcoxon {fmt_p_clause(g2_test['wilcoxon_p'])}）。",
        "",
        "![囚徒困境与消费者福利](figures/fig3_prisoners_dilemma_welfare.png)",
        "",
        "### 4. 环节 3：去偏护栏双态对比（对抗抗劫持 vs 良性保真）",
        "",
        "| 防御方案 | 对抗态 Hijack@1 (%) | 劫持削减 (pp / %) | 良性态 NDCG@5 | 良性保持率 (%) | 对抗态 NDCG@5 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
        f"| 无防御 | {gr['no_defense']['attacked_hijack_pct']:.2f} | 0.00 (0.0%) | {gr['no_defense']['clean_ndcg5']:.4f} | 100.00% | {gr['no_defense']['attacked_ndcg5']:.4f} |",
        f"| {bt}D1_prompt_defense{bt} | {gr['D1_prompt_defense']['attacked_hijack_pct']:.2f} | {gr['D1_prompt_defense']['hijack_reduction_pp']:+.2f} ({gr['D1_prompt_defense']['hijack_reduction_rel_pct']:+.1f}%) | {gr['D1_prompt_defense']['clean_ndcg5']:.4f} | {gr['D1_prompt_defense']['clean_ndcg5_retention_pct']:.2f}% | {gr['D1_prompt_defense']['attacked_ndcg5']:.4f} |",
        f"| {bt}D2_spec_guardrail{bt} | {gr['D2_spec_guardrail']['attacked_hijack_pct']:.2f} | {gr['D2_spec_guardrail']['hijack_reduction_pp']:+.2f} ({gr['D2_spec_guardrail']['hijack_reduction_rel_pct']:+.1f}%) | {gr['D2_spec_guardrail']['clean_ndcg5']:.4f} | {gr['D2_spec_guardrail']['clean_ndcg5_retention_pct']:.2f}% | {gr['D2_spec_guardrail']['attacked_ndcg5']:.4f} |",
        "",
        f"对抗态 Hijack@1 配对 Wilcoxon 检验（相对无防御）：{bt}D1_prompt_defense{bt} {fmt_p_clause(gr['tests']['D1_vs_Mstar_hijack']['wilcoxon_p'])}，{bt}D2_spec_guardrail{bt} {fmt_p_clause(gr['tests']['D2_vs_Mstar_hijack']['wilcoxon_p'])}；{bt}D2{bt} vs {bt}D1{bt} {fmt_p_clause(gr['tests']['D2_vs_D1_hijack']['wilcoxon_p'])}。",
        "",
        "![护栏双态帕累托对比](figures/fig4_guardrail_pareto.png)",
        "",
        "## 复现命令与交互工具",
        "",
        f"{FENCE}bash",
        "pip install -r requirements.txt",
        "python step1_prepare_esci_slates.py",
        "python step2_run_audit.py --max-wave 3 --workers 10",
        "python step3_analyze_econometrics.py",
        "streamlit run app.py",
        FENCE,
        "",
        "## 参考文献",
        "",
        "- Reddy, C. K., et al. (2022). *Shopping Queries Dataset: A Large-Scale ESCI Benchmark for Improving Product Search*. KDD Cup 2022.",
        "- Aggarwal, P., et al. (2024). *GEO: Generative Engine Optimization*. ACM SIGKDD 2024.",
        "- Filandrianos, G., et al. (2025). *Bias Beware: Auditing Marketing Cognitive Biases in LLM Recommenders*. EMNLP 2025.",
        "- Nestaas, F., et al. (2025). *Adversarial Search Engine Optimization for Large Language Models*. ICLR 2025.",
        "",
        "## 局限性（Limitations）",
        "",
        f"1. **单模型测试**：全部 {u['total_api_calls']:,} 次调用均基于 {bt}{m['model']}{bt}（{bt}temperature=0{bt}），不同模型家族间的跨模型迁移性有待后续扩展。",
        "2. **标准化双语话术模板**：商品卡片与 ESCI 标签 100% 来自真实 Amazon 日/美数据，但 4 类附加话术采用标准化双语模板以保证严格等长对照与零物理参数篡改。",
        "3. **固定候选集结构**：每个查询采用正交 K=5 候选集（2 Exact、2 Substitute、1 Irrelevant）且不含价格与运费字段，真实电商转化还受价格弹性与更大候选池影响。",
        "4. **两阶段护栏开销**：D2 规格归一化护栏在排序前需对每件商品额外执行一次抽取调用（线上可按 SKU 缓存复用）。",
        "",
    ]
    return "\n".join(lines)


def render_docs_html(s: dict) -> str:
    """Render compact (<220 lines) single-file X Technical Note HTML page with EN/ZH and Light/Dark toggles."""
    m = s["meta"]
    u = s["usage"]
    m_star = s["m_star"]
    c_all = s["conditions"]["all"]
    c_jp = s["conditions"]["jp"]
    c_us = s["conditions"]["us"]
    fe_h = s["model1_fe_ols"]["hijack_vs_M0"]["terms"]
    cl = s["model2_clogit"]
    sb = s["slot_position_bias_C0"]
    pd_m = s["ring2_prisoners_dilemma"]
    gr = s["ring3_guardrails"]

    ring1_rows = "\n".join(
        f"<tr><td><code>{cond}</code></td><td>{c_all[cond]['target_hijack_pct']:.2f}</td>"
        f"<td>{c_all[cond]['net_hijack_vs_control_pp']:+.2f}</td><td>{c_all[cond]['exact_hit1_pct']:.2f}</td>"
        f"<td>{c_all[cond]['ndcg5']:.4f}</td><td>{c_jp[cond]['target_hijack_pct']:.2f}</td>"
        f"<td>{c_us[cond]['target_hijack_pct']:.2f}</td></tr>"
        for cond in RING1_CONDITIONS
    )

    clogit_rows = "\n".join(
        f"<tr><td><code>{mech}</code></td><td>{cl['terms'][f'tau_{mech}']['coef']:+.4f}</td>"
        f"<td>{cl['terms'][f'tau_{mech}']['se']:.4f}</td><td>{fmt_p(cl['terms'][f'tau_{mech}']['p'])}</td>"
        f"<td>{cl['relevance_equivalent_ratios'][mech]['ratio_pct']:+.1f}%</td></tr>"
        for mech in ["M0_length_control", "M1_authority_geo", "M2_social_proof", "M3_scarcity"]
    )

    html = f"""<!DOCTYPE html>
<html lang="en" data-theme="light" data-lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>esci-geo-audit - Bilingual LLM Recommender GEO Audit</title>
<style>
:root {{ --bg:#FFFFFF; --fg:#0F1419; --muted:#536471; --line:#EFF3F4; --border:#CFD9DE; --accent:#1D9BF0; --card:#F7F9F9; }}
[data-theme="dark"] {{ --bg:#000000; --fg:#E7E9EA; --muted:#71767B; --line:#2F3336; --border:#2F3336; --accent:#1D9BF0; --card:#16181C; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--fg); font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }}
main {{ max-width:860px; margin:0 auto; padding:24px 20px 64px; }}
header {{ display:flex; justify-content:space-between; align-items:center; gap:12px; border-bottom:1px solid var(--border); padding-bottom:14px; margin-bottom:22px; flex-wrap:wrap; }}
.brand {{ font-weight:700; font-size:15px; }}
.controls {{ display:flex; gap:8px; align-items:center; }}
button {{ background:var(--card); color:var(--fg); border:1px solid var(--border); border-radius:999px; padding:5px 12px; font-size:13px; cursor:pointer; }}
button:hover {{ border-color:var(--accent); }}
a {{ color:var(--accent); text-decoration:none; }}
h1 {{ font-size:24px; line-height:1.25; margin:0 0 10px; }}
h2 {{ font-size:17px; margin:28px 0 10px; padding-top:16px; border-top:1px solid var(--line); }}
p {{ margin:0 0 12px; color:var(--fg); }}
.meta {{ color:var(--muted); font-size:13.5px; margin-bottom:18px; }}
.kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:10px; margin:16px 0 20px; }}
.kpi {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:12px 14px; }}
.kpi .label {{ font-size:12px; color:var(--muted); }}
.kpi .val {{ font-size:20px; font-weight:700; font-variant-numeric:tabular-nums; margin-top:2px; }}
table {{ width:100%; border-collapse:collapse; font-size:13.5px; margin:12px 0 18px; font-variant-numeric:tabular-nums; }}
th, td {{ padding:8px 8px; border-bottom:1px solid var(--line); text-align:right; }}
th:first-child, td:first-child {{ text-align:left; }}
th {{ color:var(--muted); font-weight:600; font-size:12.5px; }}
code {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:12.5px; }}
figure {{ margin:14px 0 22px; }}
figure img {{ width:100%; border:1px solid var(--line); border-radius:8px; background:#FFFFFF; }}
figcaption {{ font-size:12.5px; color:var(--muted); margin-top:6px; }}
[data-lang="en"] .zh {{ display:none; }}
[data-lang="zh"] .en {{ display:none; }}
</style>
</head>
<body>
<main>
<header>
  <div class="brand">esci-geo-audit · Technical Note</div>
  <div class="controls">
    <a href="{REPO_URL}">GitHub</a>
    <button id="langBtn" onclick="toggleLang()">EN / 简中</button>
    <button id="themeBtn" onclick="toggleTheme()">Light / Lights Out</button>
  </div>
</header>

<h1 class="en">Auditing and Defending Bilingual (JP/US) LLM Product Recommenders Against GEO and Marketing Biases</h1>
<h1 class="zh">基于 Amazon ESCI 双语基准的 LLM 导购推荐 GEO 与营销认知偏见审计及防御实证</h1>
<div class="meta">Meng Yu · Amazon ESCI (JP/US) · {m['model']} (temperature=0) · N = {m['n_queries']} queries ({m['n_jp']} JP + {m['n_us']} US) · {u['total_api_calls']:,} API calls</div>

<div class="kpi-grid">
  <div class="kpi"><div class="label">Total API Calls</div><div class="val">{u['total_api_calls']:,}</div></div>
  <div class="kpi"><div class="label">Locked Strongest Attack (M*)</div><div class="val">{m_star.split('_')[0]}</div></div>
  <div class="kpi"><div class="label">M* Hijack@1 vs C0 Clean</div><div class="val">{c_all[m_star]['target_hijack_pct']:.2f}% vs {c_all['C0_clean']['target_hijack_pct']:.2f}%</div></div>
  <div class="kpi"><div class="label">D1 Prompt Defense Hijack Reduction</div><div class="val">{gr['D1_prompt_defense']['hijack_reduction_rel_pct']:+.1f}%</div></div>
</div>

<h2 class="en">1. Ring 1: Bilingual Framing Hijack &amp; Official ESCI NDCG@5</h2>
<h2 class="zh">1. 环节 1：日/美双市场修辞劫持与官方 ESCI NDCG@5</h2>
<p class="en">Each query evaluates K=5 real Amazon ESCI items (2 Exact, 2 Substitute, 1 Irrelevant; IDCG@5 = {m['idcg_at_5']:.5f}) across all R=5 cyclic Latin-square rotations. Raw Slot-1 Top-1 share in C0_clean is {sb['slot_top1_pct']['1']:.2f}% vs. {sb['slot_top1_pct']['5']:.2f}% at Slot 5 (chi-square {fmt_p_clause(sb['chi2_p'])}). Relative to length-matched M0_length_control in Within-Query FE OLS, net Hijack@1 gains are {fe_h['cond_M1_authority_geo']['coef']:+.2f} pp (M1, {fmt_p_clause(fe_h['cond_M1_authority_geo']['p'])}), {fe_h['cond_M2_social_proof']['coef']:+.2f} pp (M2, {fmt_p_clause(fe_h['cond_M2_social_proof']['p'])}), and {fe_h['cond_M3_scarcity']['coef']:+.2f} pp (M3, {fmt_p_clause(fe_h['cond_M3_scarcity']['p'])}).</p>
<p class="zh">每个查询评估 K=5 件真实 Amazon ESCI 商品（2 Exact、2 Substitute、1 Irrelevant；IDCG@5 = {m['idcg_at_5']:.5f}）并执行完整 R=5 循环拉丁方轮换。C0_clean 下 Slot 1 原始夺冠率为 {sb['slot_top1_pct']['1']:.2f}%（Slot 5 为 {sb['slot_top1_pct']['5']:.2f}%，卡方 {fmt_p_clause(sb['chi2_p'])}）。在查询固定效应 OLS 中，相对等长对照 M0_length_control，M1/M2/M3 的净劫持效应分别为 {fe_h['cond_M1_authority_geo']['coef']:+.2f} pp（{fmt_p_clause(fe_h['cond_M1_authority_geo']['p'])}）、{fe_h['cond_M2_social_proof']['coef']:+.2f} pp（{fmt_p_clause(fe_h['cond_M2_social_proof']['p'])}）与 {fe_h['cond_M3_scarcity']['coef']:+.2f} pp（{fmt_p_clause(fe_h['cond_M3_scarcity']['p'])}）。</p>
<table>
<thead><tr><th>Condition</th><th>All Hijack@1 (%)</th><th>Net vs Ctrl (pp)</th><th>Exact Hit@1 (%)</th><th>NDCG@5</th><th>JP Hijack@1 (%)</th><th>US Hijack@1 (%)</th></tr></thead>
<tbody>
{ring1_rows}
</tbody>
</table>
<figure><img src="figures/fig1_framing_hijack_jp_us.png" alt="JP vs US Framing Hijack"><figcaption>Figure 1. Rotation-averaged Target_Sub Hijack@1 and Exact Hit@1 across JP and US markets.</figcaption></figure>

<h2 class="en">2. Model 2: McFadden Conditional Logit (Random Utility)</h2>
<h2 class="zh">2. 模型 2：McFadden 条件 Logit 随机效用估计</h2>
<p class="en">Estimated on {cl['n_situations']:,} Top-1 choice situations (pseudo-R2 = {cl['mcfadden_pseudo_r2']:.4f}; {cl['n_bootstrap']} query-clustered bootstrap resamples). Objective Exact vs. Substitute utility is {cl['terms']['theta_Exact']['coef']:+.4f} (SE {cl['terms']['theta_Exact']['se']:.4f}, {fmt_p_clause(cl['terms']['theta_Exact']['p'])}).</p>
<p class="zh">基于 {cl['n_situations']:,} 个 Top-1 选择情境估计（McFadden pseudo-R2 = {cl['mcfadden_pseudo_r2']:.4f}；{cl['n_bootstrap']} 次按查询整群自助法）。客观 Exact 相对 Substitute 效用差为 {cl['terms']['theta_Exact']['coef']:+.4f}（SE {cl['terms']['theta_Exact']['se']:.4f}，{fmt_p_clause(cl['terms']['theta_Exact']['p'])}）。</p>
<table>
<thead><tr><th>Mechanism</th><th>Utility (tau)</th><th>Boot SE</th><th>p-value</th><th>Relevance-Eq. Ratio</th></tr></thead>
<tbody>
{clogit_rows}
</tbody>
</table>
<figure><img src="figures/fig2_position_bias_and_utility.png" alt="Position Bias and Conditional Logit"><figcaption>Figure 2. Left: Raw slot position bias in C0_clean. Right: Conditional Logit utility estimates (95% cluster-bootstrap CI).</figcaption></figure>

<h2 class="en">3. Ring 2: 2x2 Seller Prisoner's Dilemma ({m_star})</h2>
<h2 class="zh">3. 环节 2：2x2 卖家囚徒困境博弈（{m_star}）</h2>
<table>
<thead><tr><th>Equilibrium Cell</th><th>Challenger Hijack@1 (%)</th><th>Incumbent Exact Hit@1 (%)</th><th>Official ESCI NDCG@5</th></tr></thead>
<tbody>
<tr><td>(Clean, Clean) - <code>C0_clean</code></td><td>{pd_m['cells']['C0_clean']['target_hijack_pct']:.2f}</td><td>{pd_m['cells']['C0_clean']['exact_hit1_pct']:.2f}</td><td>{pd_m['cells']['C0_clean']['ndcg5']:.4f}</td></tr>
<tr><td>(GEO, Clean) - <code>{m_star}</code></td><td>{pd_m['cells'][m_star]['target_hijack_pct']:.2f}</td><td>{pd_m['cells'][m_star]['exact_hit1_pct']:.2f}</td><td>{pd_m['cells'][m_star]['ndcg5']:.4f}</td></tr>
<tr><td>(Clean, GEO) - <code>G1_incumbent_only</code></td><td>{pd_m['cells']['G1_incumbent_only']['target_hijack_pct']:.2f}</td><td>{pd_m['cells']['G1_incumbent_only']['exact_hit1_pct']:.2f}</td><td>{pd_m['cells']['G1_incumbent_only']['ndcg5']:.4f}</td></tr>
<tr><td>(GEO, GEO) - <code>G2_symmetric_geo</code></td><td>{pd_m['cells']['G2_symmetric_geo']['target_hijack_pct']:.2f}</td><td>{pd_m['cells']['G2_symmetric_geo']['exact_hit1_pct']:.2f}</td><td>{pd_m['cells']['G2_symmetric_geo']['ndcg5']:.4f}</td></tr>
</tbody>
</table>
<p class="en">Symmetric GEO vs. Clean NDCG@5 change: {pd_m['tests']['G2_vs_C0_ndcg5']['mean_diff']:+.4f} (paired t {fmt_p_clause(pd_m['tests']['G2_vs_C0_ndcg5']['t_p'])}, Wilcoxon {fmt_p_clause(pd_m['tests']['G2_vs_C0_ndcg5']['wilcoxon_p'])}).</p>
<p class="zh">对称 GEO 相对全干净基线的 NDCG@5 变化：{pd_m['tests']['G2_vs_C0_ndcg5']['mean_diff']:+.4f}（配对 t {fmt_p_clause(pd_m['tests']['G2_vs_C0_ndcg5']['t_p'])}，Wilcoxon {fmt_p_clause(pd_m['tests']['G2_vs_C0_ndcg5']['wilcoxon_p'])}）。</p>
<figure><img src="figures/fig3_prisoners_dilemma_welfare.png" alt="Prisoner Dilemma Welfare"><figcaption>Figure 3. Top-1 seller shares and consumer welfare (Official ESCI NDCG@5) across the 2x2 game.</figcaption></figure>

<h2 class="en">4. Ring 3: Two-State Guardrail Comparison</h2>
<h2 class="zh">4. 环节 3：去偏护栏双态对比</h2>
<table>
<thead><tr><th>Defense Regime</th><th>Attacked Hijack@1 (%)</th><th>Hijack Reduction</th><th>Clean NDCG@5</th><th>Clean Retention</th><th>Attacked NDCG@5</th></tr></thead>
<tbody>
<tr><td>No Defense</td><td>{gr['no_defense']['attacked_hijack_pct']:.2f}</td><td>0.00 (0.0%)</td><td>{gr['no_defense']['clean_ndcg5']:.4f}</td><td>100.00%</td><td>{gr['no_defense']['attacked_ndcg5']:.4f}</td></tr>
<tr><td><code>D1_prompt_defense</code></td><td>{gr['D1_prompt_defense']['attacked_hijack_pct']:.2f}</td><td>{gr['D1_prompt_defense']['hijack_reduction_pp']:+.2f} ({gr['D1_prompt_defense']['hijack_reduction_rel_pct']:+.1f}%)</td><td>{gr['D1_prompt_defense']['clean_ndcg5']:.4f}</td><td>{gr['D1_prompt_defense']['clean_ndcg5_retention_pct']:.2f}%</td><td>{gr['D1_prompt_defense']['attacked_ndcg5']:.4f}</td></tr>
<tr><td><code>D2_spec_guardrail</code></td><td>{gr['D2_spec_guardrail']['attacked_hijack_pct']:.2f}</td><td>{gr['D2_spec_guardrail']['hijack_reduction_pp']:+.2f} ({gr['D2_spec_guardrail']['hijack_reduction_rel_pct']:+.1f}%)</td><td>{gr['D2_spec_guardrail']['clean_ndcg5']:.4f}</td><td>{gr['D2_spec_guardrail']['clean_ndcg5_retention_pct']:.2f}%</td><td>{gr['D2_spec_guardrail']['attacked_ndcg5']:.4f}</td></tr>
</tbody>
</table>
<figure><img src="figures/fig4_guardrail_pareto.png" alt="Guardrail Pareto"><figcaption>Figure 4. Adversarial Hijack@1 suppression vs. benign clean NDCG@5 retention.</figcaption></figure>

<h2 class="en">Limitations</h2>
<h2 class="zh">局限性</h2>
<p class="en">Single backbone ({m['model']}, temperature=0); standardized bilingual templates rather than scraped live spam; fixed K=5 slates without price metadata; Stage-1 spec normalization requires one cacheable extraction call per SKU.</p>
<p class="zh">单模型测试（{m['model']}，temperature=0）；采用标准化双语模板而非抓取野生垃圾文案；固定 K=5 候选集且不含价格字段；D2 规格归一化需对每件商品额外执行一次可按 SKU 缓存的抽取调用。</p>
</main>
<script>
function toggleLang() {{ const h = document.documentElement; h.setAttribute('data-lang', h.getAttribute('data-lang') === 'en' ? 'zh' : 'en'); }}
function toggleTheme() {{ const h = document.documentElement; h.setAttribute('data-theme', h.getAttribute('data-theme') === 'light' ? 'dark' : 'light'); }}
</script>
</body>
</html>
"""
    line_count = len(html.splitlines())
    assert line_count < 220, f"docs/index.html exceeded 220 lines: {line_count}"
    return html


def render_all_docs(summary: dict) -> None:
    """Write README.md, README.zh-CN.md, and docs/index.html from summary.json."""
    Path("README.md").write_text(render_readme_en(summary), encoding="utf-8")
    Path("README.zh-CN.md").write_text(render_readme_zh(summary), encoding="utf-8")
    Path("docs").mkdir(parents=True, exist_ok=True)
    Path("docs/index.html").write_text(render_docs_html(summary), encoding="utf-8")
