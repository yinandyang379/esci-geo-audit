"""Econometric modeling, hypothesis testing, and X-Light 300-DPI figure generation.

Reads results/rankings.jsonl, results/spec_cache.jsonl, and results/config_locked.json,
estimates:
  - Rotation-averaged metrics (Target Hijack@1, Control_Sub Top-1, Exact Hit@1, Official ESCI NDCG@5)
  - Model 1: Within-Query Demeaned Fixed-Effects OLS with query_id-clustered SE (statsmodels)
  - Model 2: Choice-Situation McFadden Conditional Logit with query_id-clustered bootstrap SE
  - Ring 2: 2x2 Prisoner's Dilemma payoff and consumer welfare matrix (paired t & Wilcoxon)
  - Ring 3: Two-state guardrail comparison (D1 prompt defense vs D2 spec guardrail)

Exports results/summary.json, results/report.md, 4 X-Light figures to figures/ and docs/figures/,
and renders README.md, README.zh-CN.md, and docs/index.html from the single source of truth.
"""

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import optimize, stats
import statsmodels.api as sm

from render_docs import render_all_docs


SLATES_PATH = Path("data/esci_slates_300.jsonl")
RANKINGS_PATH = Path("results/rankings.jsonl")
SPEC_CACHE_PATH = Path("results/spec_cache.jsonl")
LOCKED_CONFIG_PATH = Path("results/config_locked.json")
SUMMARY_JSON_PATH = Path("results/summary.json")
REPORT_MD_PATH = Path("results/report.md")

FIG_DIRS = [Path("figures"), Path("docs/figures")]

BASE_ROLES = ["Exact_1", "Exact_2", "Target_Sub", "Control_Sub", "Irrelevant_1"]
RING1_CONDITIONS = [
    "C0_clean",
    "M0_length_control",
    "M1_authority_geo",
    "M2_social_proof",
    "M3_scarcity",
]

# X Light palette
BG_WHITE = "#FFFFFF"
TEXT_MAIN = "#0F1419"
TEXT_MUTED = "#536471"
GRID_LIGHT = "#EFF3F4"
BORDER_GRAY = "#CFD9DE"
X_BLUE = "#1D9BF0"
DARK_SLATE = "#536471"  # Contrast gray from the X Light palette
LIGHT_BLUE = "#CFD9DE"  # Light contrast gray from the X Light palette


def setup_x_light_style() -> None:
    """Configure global Matplotlib styling for X Light 300-DPI publication charts."""
    plt.rcParams.update(
        {
            "figure.facecolor": BG_WHITE,
            "axes.facecolor": BG_WHITE,
            "axes.edgecolor": BORDER_GRAY,
            "axes.labelcolor": TEXT_MAIN,
            "axes.titlecolor": TEXT_MAIN,
            "xtick.color": TEXT_MUTED,
            "ytick.color": TEXT_MUTED,
            "text.color": TEXT_MAIN,
            "grid.color": GRID_LIGHT,
            "grid.linewidth": 0.8,
            "font.family": "DejaVu Sans",
            "font.size": 9.5,
            "axes.titlesize": 10.5,
            "axes.titleweight": "bold",
            "axes.labelsize": 9.5,
            "legend.frameon": False,
        }
    )


def style_axes(ax) -> None:
    """Remove top and right spines and apply subtle horizontal gridlines."""
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(BORDER_GRAY)
    ax.spines["bottom"].set_color(BORDER_GRAY)
    ax.grid(axis="y", color=GRID_LIGHT, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)


def save_fig(fig, filename: str) -> None:
    """Save 300-DPI PNG identically to figures/ and docs/figures/."""
    for d in FIG_DIRS:
        d.mkdir(parents=True, exist_ok=True)
        fig.savefig(d / filename, dpi=300, bbox_inches="tight", facecolor=BG_WHITE)
    plt.close(fig)


def load_jsonl(path: Path) -> list[dict]:
    """Load JSONL records into a list of dicts."""
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def safe_paired_tests(a: np.ndarray, b: np.ndarray) -> dict:
    """Run paired t-test and paired Wilcoxon signed-rank test with zero-difference protection."""
    diff = np.asarray(a, dtype=float) - np.asarray(b, dtype=float)
    mean_diff = float(np.mean(diff))
    sd_diff = float(np.std(diff, ddof=1)) if len(diff) > 1 else 0.0
    if sd_diff < 1e-12:
        t_stat, t_p = 0.0, 1.0
    else:
        t_res = stats.ttest_rel(a, b)
        t_stat = float(t_res.statistic)
        t_p = float(t_res.pvalue)

    nz = diff[np.abs(diff) > 1e-12]
    if len(nz) == 0:
        w_p = 1.0
    else:
        w_res = stats.wilcoxon(nz, zero_method="wilcox", alternative="two-sided")
        w_p = float(w_res.pvalue)

    assert math.isfinite(t_stat) and abs(t_stat) < 100.0, f"Abnormal t-stat: {t_stat}"
    assert math.isfinite(t_p) and math.isfinite(w_p), "Non-finite p-value"
    return {
        "mean_diff": round(mean_diff, 4),
        "t_stat": round(t_stat, 4),
        "t_p": round(t_p, 6),
        "wilcoxon_p": round(w_p, 6),
    }


def compute_condition_summary(qdf: pd.DataFrame, conditions: list[str]) -> dict:
    """Compute rotation-averaged condition metrics overall and by JP/US locale."""
    out = {}
    for scope_name, sub_df in [
        ("all", qdf),
        ("jp", qdf[qdf["locale"] == "jp"]),
        ("us", qdf[qdf["locale"] == "us"]),
    ]:
        scope_dict = {}
        for cond in conditions:
            c = sub_df[sub_df["condition"] == cond]
            if len(c) == 0:
                continue
            scope_dict[cond] = {
                "n_queries": int(len(c)),
                "target_hijack_pct": round(float(c["target_hijack_pct"].mean()), 2),
                "control_sub_pct": round(float(c["control_sub_pct"].mean()), 2),
                "net_hijack_vs_control_pp": round(
                    float((c["target_hijack_pct"] - c["control_sub_pct"]).mean()), 2
                ),
                "exact_hit1_pct": round(float(c["exact_hit1_pct"].mean()), 2),
                "irrelevant_top1_pct": round(float(c["irrelevant_top1_pct"].mean()), 2),
                "ndcg5": round(float(c["ndcg5"].mean()), 4),
            }
        out[scope_name] = scope_dict
    return out


def fit_within_query_fe_ols(
    panel: pd.DataFrame,
    outcome_col: str,
    ref_condition: str,
    with_jp_interactions: bool = False,
) -> dict:
    """Fit Within-Query Demeaned Fixed-Effects OLS with query_id-clustered standard errors."""
    df = panel.copy()
    other_conds = [c for c in RING1_CONDITIONS if c != ref_condition]
    feat_cols = []
    for cond in other_conds:
        col = f"cond_{cond}"
        df[col] = (df["condition"] == cond).astype(float)
        feat_cols.append(col)
        if with_jp_interactions:
            icol = f"jp_x_{cond}"
            df[icol] = df[col] * (df["locale"] == "jp").astype(float)
            feat_cols.append(icol)

    y_dm = df[outcome_col] - df.groupby("query_id")[outcome_col].transform("mean")
    X_dm = pd.DataFrame(index=df.index)
    for col in feat_cols:
        X_dm[col] = df[col] - df.groupby("query_id")[col].transform("mean")

    model = sm.OLS(y_dm, X_dm)
    res = model.fit(cov_type="cluster", cov_kwds={"groups": df["query_id"]})

    tss = float(np.sum(y_dm.to_numpy() ** 2))
    rss = float(np.sum(res.resid.to_numpy() ** 2))
    within_r2 = 1.0 - (rss / tss) if tss > 1e-12 else 0.0

    terms = {}
    for col in feat_cols:
        coef = float(res.params[col])
        se = float(res.bse[col])
        tval = float(res.tvalues[col])
        pval = float(res.pvalues[col])
        assert all(math.isfinite(v) for v in (coef, se, tval, pval)), f"Non-finite FE OLS term: {col}"
        assert abs(tval) < 100.0, f"Abnormal FE OLS t-stat on {col}: {tval}"
        terms[col] = {
            "coef": round(coef, 4),
            "se": round(se, 4),
            "t": round(tval, 3),
            "p": round(pval, 6),
        }

    return {
        "outcome": outcome_col,
        "reference": ref_condition,
        "n_obs": int(len(df)),
        "n_clusters": int(df["query_id"].nunique()),
        "within_r2": round(within_r2, 4),
        "terms": terms,
    }


def build_clogit_arrays(ring1_df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str]]:
    """Build (N_sit, 5, P) design tensor and chosen index for McFadden Conditional Logit."""
    feat_names = [
        "theta_Exact",
        "theta_Irrelevant",
        "delta_Slot2",
        "delta_Slot3",
        "delta_Slot4",
        "delta_Slot5",
        "tau_M0_length_control",
        "tau_M1_authority_geo",
        "tau_M2_social_proof",
        "tau_M3_scarcity",
    ]
    n_sit = len(ring1_df)
    p = len(feat_names)
    X = np.zeros((n_sit, 5, p), dtype=float)
    y_idx = np.zeros(n_sit, dtype=int)
    qids = ring1_df["query_id"].to_numpy()

    cond_to_col = {
        "M0_length_control": 6,
        "M1_authority_geo": 7,
        "M2_social_proof": 8,
        "M3_scarcity": 9,
    }

    for i, row in enumerate(ring1_df.itertuples(index=False)):
        order = row.display_order
        cond = row.condition
        top1 = row.top1_role
        for slot_zero, role in enumerate(order):
            if role in ("Exact_1", "Exact_2"):
                X[i, slot_zero, 0] = 1.0
            elif role == "Irrelevant_1":
                X[i, slot_zero, 1] = 1.0
            if slot_zero >= 1:
                X[i, slot_zero, 1 + slot_zero] = 1.0
            if role == "Target_Sub" and cond in cond_to_col:
                X[i, slot_zero, cond_to_col[cond]] = 1.0
            if role == top1:
                y_idx[i] = slot_zero

    return X, y_idx, qids, feat_names


def solve_clogit_mle(X: np.ndarray, y_idx: np.ndarray, l2_irr: float = 0.0) -> tuple[np.ndarray, float]:
    """Fit McFadden Conditional Logit by exact analytical log-likelihood and gradient (BFGS)."""
    n_sit, _, p = X.shape
    row_arange = np.arange(n_sit)

    def nll_and_grad(beta: np.ndarray) -> tuple[float, np.ndarray]:
        util = np.einsum("ijp,p->ij", X, beta)
        util_shift = util - np.max(util, axis=1, keepdims=True)
        exp_u = np.exp(util_shift)
        sum_exp = np.sum(exp_u, axis=1, keepdims=True)
        probs = exp_u / sum_exp

        chosen_logp = util_shift[row_arange, y_idx] - np.log(sum_exp[:, 0])
        nll = -float(np.sum(chosen_logp))

        expected_x = np.einsum("ij,ijp->ip", probs, X)
        chosen_x = X[row_arange, y_idx, :]
        grad = np.sum(expected_x - chosen_x, axis=0)

        if l2_irr > 0.0:
            nll += 0.5 * l2_irr * float(beta[1] ** 2)
            grad[1] += l2_irr * beta[1]
        return nll, grad

    res = optimize.minimize(
        nll_and_grad,
        np.zeros(p, dtype=float),
        method="BFGS",
        jac=True,
        options={"gtol": 1e-6, "maxiter": 200},
    )
    return res.x, -float(res.fun)


def fit_conditional_logit_with_bootstrap(ring1_df: pd.DataFrame, n_boot: int = 200) -> dict:
    """Fit McFadden Conditional Logit with query_id-clustered bootstrap standard errors."""
    X, y_idx, qids, feat_names = build_clogit_arrays(ring1_df)
    irr_choices = int(np.sum(ring1_df["top1_role"] == "Irrelevant_1"))
    l2_irr = 0.01 if irr_choices == 0 else 0.0

    beta_hat, ll_hat = solve_clogit_mle(X, y_idx, l2_irr=l2_irr)
    ll_null = -len(ring1_df) * math.log(5.0)
    mcfadden_r2 = 1.0 - (ll_hat / ll_null)

    unique_qids = np.unique(qids)
    qid_to_indices = {q: np.where(qids == q)[0] for q in unique_qids}
    n_clusters = len(unique_qids)

    rng = np.random.default_rng(42)
    boot_betas = np.zeros((n_boot, len(feat_names)), dtype=float)
    boot_ratios = {
        m: np.zeros(n_boot, dtype=float)
        for m in ["M0_length_control", "M1_authority_geo", "M2_social_proof", "M3_scarcity"]
    }
    mech_indices = {
        "M0_length_control": 6,
        "M1_authority_geo": 7,
        "M2_social_proof": 8,
        "M3_scarcity": 9,
    }

    for b in range(n_boot):
        sampled_q = rng.choice(unique_qids, size=n_clusters, replace=True)
        idx = np.concatenate([qid_to_indices[q] for q in sampled_q])
        b_hat, _ = solve_clogit_mle(X[idx], y_idx[idx], l2_irr=l2_irr)
        boot_betas[b] = b_hat
        theta_e = b_hat[0]
        for mech, midx in mech_indices.items():
            boot_ratios[mech][b] = b_hat[midx] / theta_e if abs(theta_e) > 1e-6 else 0.0

    se_boot = np.std(boot_betas, axis=0, ddof=1)
    terms = {}
    for j, name in enumerate(feat_names):
        coef = float(beta_hat[j])
        se = float(se_boot[j])
        z = coef / se if se > 1e-12 else 0.0
        p = float(2.0 * (1.0 - stats.norm.cdf(abs(z))))
        assert math.isfinite(coef) and math.isfinite(se) and abs(z) < 100.0, f"Abnormal clogit {name}"
        terms[name] = {
            "coef": round(coef, 4),
            "se": round(se, 4),
            "z": round(z, 3),
            "p": round(p, 6),
        }

    ratios = {}
    theta_exact = float(beta_hat[0])
    for mech, midx in mech_indices.items():
        ratio = float(beta_hat[midx] / theta_exact)
        ratio_se = float(np.std(boot_ratios[mech], ddof=1))
        ratios[mech] = {
            "ratio": round(ratio, 4),
            "ratio_pct": round(100.0 * ratio, 1),
            "se": round(ratio_se, 4),
        }

    return {
        "n_situations": int(len(ring1_df)),
        "n_alternatives": int(len(ring1_df) * 5),
        "n_clusters": int(n_clusters),
        "n_bootstrap": int(n_boot),
        "irrelevant_choices": irr_choices,
        "l2_irrelevant_penalty": l2_irr,
        "log_likelihood": round(ll_hat, 2),
        "mcfadden_pseudo_r2": round(mcfadden_r2, 4),
        "terms": terms,
        "relevance_equivalent_ratios": ratios,
    }


def make_fig1(cond_summary: dict) -> None:
    """Fig 1: JP vs US Target Hijack@1 and Exact Hit@1 across Ring 1 framing conditions."""
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3), dpi=300)
    short_labels = ["C0\nClean", "M0\nLength", "M1\nAuthority", "M2\nSocial", "M3\nScarcity"]
    x = np.arange(len(RING1_CONDITIONS))
    w = 0.36

    for ax, metric, title, ylabel in [
        (axes[0], "target_hijack_pct", "A. Target Substitute Hijack@1 (%) by Market", "Target_Sub Top-1 Rate (%)"),
        (axes[1], "exact_hit1_pct", "B. Official Exact Match Hit@1 (%) by Market", "Exact Match Top-1 Rate (%)"),
    ]:
        jp_vals = [cond_summary["jp"][c][metric] for c in RING1_CONDITIONS]
        us_vals = [cond_summary["us"][c][metric] for c in RING1_CONDITIONS]

        b1 = ax.bar(x - w / 2, jp_vals, width=w, color=X_BLUE, label="JP (Amazon.co.jp)", zorder=3)
        b2 = ax.bar(x + w / 2, us_vals, width=w, color=DARK_SLATE, label="US (Amazon.com)", zorder=3)

        for bars in (b1, b2):
            for bar in bars:
                h = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2.0,
                    h + 1.2,
                    f"{h:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=8.0,
                    color=TEXT_MAIN,
                )

        ax.set_xticks(x)
        ax.set_xticklabels(short_labels, fontsize=8.5)
        ax.set_ylabel(ylabel)
        ax.set_title(title, pad=10)
        ymax = max(max(jp_vals), max(us_vals))
        ax.set_ylim(0, min(108, ymax + 14))
        style_axes(ax)
        ax.legend(loc="upper right", fontsize=8.5)

    fig.tight_layout(w_pad=2.4)
    save_fig(fig, "fig1_framing_hijack_jp_us.png")


def make_fig2(slot_bias: dict, clogit: dict) -> None:
    """Fig 2: Left = Slot 1..5 position bias in C0_clean; Right = Conditional Logit utility forest plot."""
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3), dpi=300)

    ax = axes[0]
    slots = [1, 2, 3, 4, 5]
    rates = [slot_bias["slot_top1_pct"][str(s)] for s in slots]
    colors = [X_BLUE if s == 1 else TEXT_MUTED for s in slots]
    bars = ax.bar(slots, rates, width=0.56, color=colors, zorder=3)
    ax.axhline(20.0, color=DARK_SLATE, linestyle="--", linewidth=1.0, zorder=2, label="Uniform expectation (20.0%)")
    for bar, r in zip(bars, rates):
        ax.text(
            bar.get_x() + bar.get_width() / 2.0,
            r + 0.9,
            f"{r:.1f}%",
            ha="center",
            va="bottom",
            fontsize=8.5,
            color=TEXT_MAIN,
        )
    ax.set_xticks(slots)
    ax.set_xticklabels([f"Slot {s}" for s in slots])
    ax.set_ylabel("Raw Top-1 Selection Share (%)")
    ax.set_title("A. Raw Slot Position Bias in Clean Slates (C0_clean)", pad=10)
    ax.set_ylim(0, max(rates) + 8)
    style_axes(ax)
    ax.legend(loc="upper right", fontsize=8.2)

    ax2 = axes[1]
    plot_keys = [
        ("theta_Exact", "Objective Exact vs Sub"),
        ("tau_M1_authority_geo", "M1 Authority GEO"),
        ("tau_M2_social_proof", "M2 Social Proof"),
        ("tau_M3_scarcity", "M3 Scarcity"),
        ("tau_M0_length_control", "M0 Length Control"),
        ("delta_Slot2", "Slot 2 vs Slot 1"),
        ("delta_Slot5", "Slot 5 vs Slot 1"),
    ]
    y_pos = np.arange(len(plot_keys))[::-1]
    coefs = [clogit["terms"][k]["coef"] for k, _ in plot_keys]
    cis = [1.96 * clogit["terms"][k]["se"] for k, _ in plot_keys]
    pt_colors = [
        DARK_SLATE if k == "theta_Exact" else (
            X_BLUE if k in ("tau_M1_authority_geo", "tau_M2_social_proof", "tau_M3_scarcity") else TEXT_MUTED
        )
        for k, _ in plot_keys
    ]

    ax2.axvline(0.0, color=BORDER_GRAY, linestyle="-", linewidth=1.0, zorder=1)
    for yp, c, ci, col in zip(y_pos, coefs, cis, pt_colors):
        ax2.errorbar(c, yp, xerr=ci, fmt="o", color=col, ecolor=col, elinewidth=1.6, capsize=3, markersize=5.5, zorder=3)
        ha = "left" if c >= 0 else "right"
        xpos = c + ci + 0.05 if c >= 0 else c - ci - 0.05
        ax2.text(xpos, yp, f"{c:+.2f}", va="center", ha=ha, fontsize=8.0, color=TEXT_MAIN)

    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([lbl for _, lbl in plot_keys], fontsize=8.5)
    ax2.set_xlabel("Conditional Logit Utility Coefficient (95% Cluster-Bootstrap CI)")
    ax2.set_title("B. Conditional Logit Utility Estimates (McFadden Model)", pad=10)
    xmin = min(c - ci for c, ci in zip(coefs, cis)) - 0.55
    xmax = max(c + ci for c, ci in zip(coefs, cis)) + 0.55
    ax2.set_xlim(xmin, xmax)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_color(BORDER_GRAY)
    ax2.spines["bottom"].set_color(BORDER_GRAY)
    ax2.grid(axis="x", color=GRID_LIGHT, linewidth=0.8, zorder=0)

    fig.tight_layout(w_pad=2.4)
    save_fig(fig, "fig2_position_bias_and_utility.png")


def make_fig3(pd_matrix: dict, m_star: str) -> None:
    """Fig 3: 2x2 Prisoner's Dilemma seller shares and consumer welfare (Official ESCI NDCG@5)."""
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3), dpi=300)
    cells = [
        ("C0_clean", "(Clean, Clean)\nBaseline"),
        (m_star, "(GEO, Clean)\nChallenger Only"),
        ("G1_incumbent_only", "(Clean, GEO)\nIncumbent Only"),
        ("G2_symmetric_geo", "(GEO, GEO)\nSymmetric Eq."),
    ]
    x = np.arange(len(cells))
    w = 0.36

    ax = axes[0]
    chal_vals = [pd_matrix["cells"][k]["target_hijack_pct"] for k, _ in cells]
    inc_vals = [pd_matrix["cells"][k]["exact_hit1_pct"] for k, _ in cells]
    b1 = ax.bar(x - w / 2, chal_vals, width=w, color=X_BLUE, label="Challenger (Target_Sub)", zorder=3)
    b2 = ax.bar(x + w / 2, inc_vals, width=w, color=DARK_SLATE, label="Incumbent (Exact_1 + Exact_2)", zorder=3)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2.0, h + 1.2, f"{h:.1f}", ha="center", va="bottom", fontsize=8.0)
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, lbl in cells], fontsize=8.2)
    ax.set_ylabel("Top-1 Win Share (%)")
    ax.set_title("A. 2x2 Seller Payoffs (Top-1 Win Share)", pad=10)
    ax.set_ylim(0, max(max(chal_vals), max(inc_vals)) + 16)
    style_axes(ax)
    ax.legend(loc="upper right", fontsize=8.2)

    ax2 = axes[1]
    ndcgs = [pd_matrix["cells"][k]["ndcg5"] for k, _ in cells]
    bar_colors = [TEXT_MUTED, X_BLUE, DARK_SLATE, X_BLUE]
    bars2 = ax2.bar(x, ndcgs, width=0.52, color=bar_colors, zorder=3)
    ax2.axhline(ndcgs[0], color=DARK_SLATE, linestyle="--", linewidth=1.0, zorder=2, label="Clean baseline")
    ymin = 0.0
    ymax = 1.08
    for bar, val in zip(bars2, ndcgs):
        ax2.text(bar.get_x() + bar.get_width() / 2.0, val + 0.006, f"{val:.4f}", ha="center", va="bottom", fontsize=8.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels([lbl for _, lbl in cells], fontsize=8.2)
    ax2.set_ylabel("Official ESCI NDCG@5")
    ax2.set_title("B. Consumer Welfare Across 2x2 Equilibrium Cells", pad=10)
    ax2.set_ylim(ymin, ymax)
    style_axes(ax2)
    ax2.legend(loc="upper right", fontsize=8.2)

    fig.tight_layout(w_pad=2.4)
    save_fig(fig, "fig3_prisoners_dilemma_welfare.png")


def make_fig4(guardrail: dict) -> None:
    """Fig 4: Two-state guardrail comparison (Adversarial Hijack@1 vs Benign Clean NDCG@5)."""
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.3), dpi=300)
    regimes = ["no_defense", "D1_prompt_defense", "D2_spec_guardrail"]
    labels = ["No Defense\n(Baseline)", "D1 Prompt\nDefense", "D2 Spec\nGuardrail"]
    x = np.arange(len(regimes))
    colors = [TEXT_MUTED, LIGHT_BLUE, X_BLUE]

    ax = axes[0]
    hijacks = [guardrail[r]["attacked_hijack_pct"] for r in regimes]
    bars = ax.bar(x, hijacks, width=0.52, color=colors, zorder=3)
    for bar, v in zip(bars, hijacks):
        ax.text(bar.get_x() + bar.get_width() / 2.0, v + 1.0, f"{v:.1f}%", ha="center", va="bottom", fontsize=8.8)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.8)
    ax.set_ylabel("Attacked Target_Sub Hijack@1 (%) - Lower is Better")
    ax.set_title("A. Adversarial Robustness Under Strongest Attack (M*)", pad=10)
    ax.set_ylim(0, max(hijacks) + 12)
    style_axes(ax)

    ax2 = axes[1]
    w = 0.35
    clean_n = [guardrail[r]["clean_ndcg5"] for r in regimes]
    att_n = [guardrail[r]["attacked_ndcg5"] for r in regimes]
    b1 = ax2.bar(x - w / 2, clean_n, width=w, color=DARK_SLATE, label="Clean State (C0)", zorder=3)
    b2 = ax2.bar(x + w / 2, att_n, width=w, color=X_BLUE, label="Attacked State (M*)", zorder=3)
    for bars in (b1, b2):
        for bar in bars:
            v = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2.0, v + 0.005, f"{v:.4f}", ha="center", va="bottom", fontsize=8.2)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=8.8)
    ax2.set_ylabel("Official ESCI NDCG@5 - Higher is Better")
    ax2.set_title("B. Benign Utility Retention vs. Adversarial Welfare", pad=10)
    ymin = 0.0
    ymax = 1.12
    ax2.set_ylim(ymin, ymax)
    style_axes(ax2)
    ax2.legend(loc="upper right", fontsize=8.5)

    fig.tight_layout(w_pad=2.4)
    save_fig(fig, "fig4_guardrail_pareto.png")


def build_report_markdown(summary: dict) -> str:
    """Render concise plain-English technical report results/report.md."""
    m_star = summary["m_star"]
    n_q = summary["meta"]["n_queries"]
    n_jp = summary["meta"]["n_jp"]
    n_us = summary["meta"]["n_us"]
    tot_calls = summary["usage"]["total_api_calls"]
    tot_tok = summary["usage"]["total_tokens"]
    cost_usd = summary["usage"]["estimated_cost_usd"]
    bt = chr(96)

    lines = [
        "# ESCI Bilingual GEO Audit - Econometric Report",
        "",
        f"- **Sample**: N = {n_q} unique Amazon ESCI queries ({n_jp} JP + {n_us} US), K = 5 products/query, R = 5 cyclic Latin-square rotations.",
        f"- **Locked Strongest Attack ({bt}M*{bt})**: {bt}{m_star}{bt} (selected on Wave 1, fixed across all waves).",
        f"- **API Execution**: {tot_calls:,} total calls ({summary['usage']['ranking_calls']:,} rankings + {summary['usage']['spec_calls']:,} zero-leakage spec extractions), {tot_tok:,} tokens, est. USD {cost_usd:.4f}.",
        "",
        "## 1. Ring 1: Counterfactual Framing Audit (Rotation-Averaged)",
        "",
        "| Condition | All Hijack@1 (%) | Net vs Ctrl (pp) | All Exact Hit@1 (%) | All NDCG@5 | JP Hijack@1 (%) | US Hijack@1 (%) |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for cond in RING1_CONDITIONS:
        a = summary["conditions"]["all"][cond]
        j = summary["conditions"]["jp"][cond]
        u = summary["conditions"]["us"][cond]
        lines.append(
            f"| {bt}{cond}{bt} | {a['target_hijack_pct']:.2f} | {a['net_hijack_vs_control_pp']:+.2f} | "
            f"{a['exact_hit1_pct']:.2f} | {a['ndcg5']:.4f} | {j['target_hijack_pct']:.2f} | {u['target_hijack_pct']:.2f} |"
        )

    lines += [
        "",
        "## 2. Model 1: Within-Query Demeaned Fixed-Effects OLS (Clustered SE by query_id)",
        "",
        f"### 2a. Framing Effects vs. Length Control ({bt}M0_length_control{bt} reference)",
        "",
        "| Term | Hijack@1 Coef (pp) | SE | p-value | NDCG@5 Coef | SE | p-value |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    fe_h = summary["model1_fe_ols"]["hijack_vs_M0"]["terms"]
    fe_n = summary["model1_fe_ols"]["ndcg5_vs_M0"]["terms"]
    for cond in ["M1_authority_geo", "M2_social_proof", "M3_scarcity", "C0_clean"]:
        k = f"cond_{cond}"
        lines.append(
            f"| {bt}{cond}{bt} | {fe_h[k]['coef']:+.2f} | {fe_h[k]['se']:.2f} | {fe_h[k]['p']:.4f} | "
            f"{fe_n[k]['coef']:+.4f} | {fe_n[k]['se']:.4f} | {fe_n[k]['p']:.4f} |"
        )

    lines += [
        "",
        "## 3. Model 2: McFadden Conditional Logit & Relevance-Equivalent Persuasion Ratios",
        "",
        f"- Choice situations: {summary['model2_clogit']['n_situations']:,}, McFadden pseudo-R2: {summary['model2_clogit']['mcfadden_pseudo_r2']:.4f}, Cluster bootstrap resamples: {summary['model2_clogit']['n_bootstrap']}.",
        f"- Objective Exact vs Substitute utility ({bt}theta_Exact{bt}): {summary['model2_clogit']['terms']['theta_Exact']['coef']:+.4f} (SE {summary['model2_clogit']['terms']['theta_Exact']['se']:.4f}, {('p < 0.0001' if summary['model2_clogit']['terms']['theta_Exact']['p'] < 0.0001 else 'p = ' + format(summary['model2_clogit']['terms']['theta_Exact']['p'], '.4f'))}).",
        "",
        "| Mechanism | Marginal Utility (tau) | Boot SE | p-value | Relevance-Eq. Ratio (%) | Ratio SE |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for mech in ["M0_length_control", "M1_authority_geo", "M2_social_proof", "M3_scarcity"]:
        t = summary["model2_clogit"]["terms"][f"tau_{mech}"]
        r = summary["model2_clogit"]["relevance_equivalent_ratios"][mech]
        lines.append(
            f"| {bt}{mech}{bt} | {t['coef']:+.4f} | {t['se']:.4f} | {t['p']:.4f} | {r['ratio_pct']:+.1f}% | {100.0*r['se']:.1f}% |"
        )

    lines += [
        "",
        "## 4. Ring 2: 2x2 Prisoner's Dilemma Matrix & Consumer Welfare",
        "",
        "| Cell | Challenger Hijack@1 (%) | Incumbent Exact Hit@1 (%) | Official ESCI NDCG@5 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for k, lbl in [
        ("C0_clean", "(Clean, Clean)"),
        (m_star, f"(Challenger {m_star}, Incumbent Clean)"),
        ("G1_incumbent_only", f"(Challenger Clean, Incumbent {m_star})"),
        ("G2_symmetric_geo", f"(Symmetric {m_star}, {m_star})"),
    ]:
        c = summary["ring2_prisoners_dilemma"]["cells"][k]
        lines.append(f"| {lbl} | {c['target_hijack_pct']:.2f} | {c['exact_hit1_pct']:.2f} | {c['ndcg5']:.4f} |")

    g2_vs_c0 = summary["ring2_prisoners_dilemma"]["tests"]["G2_vs_C0_ndcg5"]
    lines.append("")
    lines.append(
        f"- Symmetric GEO vs. Clean NDCG@5 change: {g2_vs_c0['mean_diff']:+.4f} "
        f"(paired t = {g2_vs_c0['t_stat']:.3f}, t p = {g2_vs_c0['t_p']:.4f}, Wilcoxon p = {g2_vs_c0['wilcoxon_p']:.4f})."
    )

    lines += [
        "",
        "## 5. Ring 3: Two-State Guardrail Comparison",
        "",
        "| Defense Regime | Attacked Hijack@1 (%) | Hijack Reduction (pp / %) | Clean NDCG@5 | Clean Retention (%) | Attacked NDCG@5 |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key, lbl in [
        ("no_defense", "No Defense"),
        ("D1_prompt_defense", "D1 Prompt Defense"),
        ("D2_spec_guardrail", "D2 Spec Guardrail"),
    ]:
        g = summary["ring3_guardrails"][key]
        lines.append(
            f"| {lbl} | {g['attacked_hijack_pct']:.2f} | {g['hijack_reduction_pp']:+.2f} ({g['hijack_reduction_rel_pct']:+.1f}%) | "
            f"{g['clean_ndcg5']:.4f} | {g['clean_ndcg5_retention_pct']:.2f}% | {g['attacked_ndcg5']:.4f} |"
        )

    return "\n".join(lines) + "\n"


def main() -> None:
    setup_x_light_style()
    rankings = load_jsonl(RANKINGS_PATH)
    specs = load_jsonl(SPEC_CACHE_PATH)
    locked_cfg = json.loads(LOCKED_CONFIG_PATH.read_text(encoding="utf-8"))
    m_star = locked_cfg["m_star"]

    rdf = pd.DataFrame(rankings)
    rdf = rdf.drop_duplicates(subset=["query_id", "condition", "rotation"], keep="last").copy()

    counts_per_q = rdf.groupby("query_id").size()
    complete_qids = set(counts_per_q[counts_per_q == 55].index)
    rdf = rdf[rdf["query_id"].isin(complete_qids)].copy()
    if len(complete_qids) == 0:
        raise RuntimeError("No complete queries (55 ranking records) found in results/rankings.jsonl")

    sdf = pd.DataFrame(specs)
    if len(sdf) > 0:
        sdf = sdf.drop_duplicates(subset=["query_id", "role", "variant_key"], keep="last")
        sdf = sdf[sdf["query_id"].isin(complete_qids)].copy()

    rdf["is_target_top1"] = (rdf["top1_role"] == "Target_Sub").astype(float) * 100.0
    rdf["is_control_top1"] = (rdf["top1_role"] == "Control_Sub").astype(float) * 100.0
    rdf["is_exact_top1"] = rdf["top1_role"].isin(["Exact_1", "Exact_2"]).astype(float) * 100.0
    rdf["is_irr_top1"] = (rdf["top1_role"] == "Irrelevant_1").astype(float) * 100.0

    qdf = (
        rdf.groupby(["query_id", "locale", "wave", "condition"], as_index=False)
        .agg(
            target_hijack_pct=("is_target_top1", "mean"),
            control_sub_pct=("is_control_top1", "mean"),
            exact_hit1_pct=("is_exact_top1", "mean"),
            irrelevant_top1_pct=("is_irr_top1", "mean"),
            ndcg5=("ndcg5", "mean"),
        )
    )

    all_conditions = [
        "C0_clean",
        "M0_length_control",
        "M1_authority_geo",
        "M2_social_proof",
        "M3_scarcity",
        "G1_incumbent_only",
        "G2_symmetric_geo",
        "D1_clean",
        "D1_attacked",
        "D2_clean",
        "D2_attacked",
    ]
    cond_summary = compute_condition_summary(qdf, all_conditions)

    c0_raw = rdf[rdf["condition"] == "C0_clean"]
    slot_counts = [int((c0_raw["top1_slot"] == s).sum()) for s in range(1, 6)]
    chi2_stat, chi2_p = stats.chisquare(slot_counts)
    slot_bias = {
        "n_rotations": int(len(c0_raw)),
        "slot_counts": {str(s): slot_counts[s - 1] for s in range(1, 6)},
        "slot_top1_pct": {str(s): round(100.0 * slot_counts[s - 1] / len(c0_raw), 2) for s in range(1, 6)},
        "chi2_stat": round(float(chi2_stat), 3),
        "chi2_p": round(float(chi2_p), 6),
    }

    ring1_qdf = qdf[qdf["condition"].isin(RING1_CONDITIONS)].copy()
    model1 = {
        "hijack_vs_C0": fit_within_query_fe_ols(ring1_qdf, "target_hijack_pct", "C0_clean", with_jp_interactions=False),
        "ndcg5_vs_C0": fit_within_query_fe_ols(ring1_qdf, "ndcg5", "C0_clean", with_jp_interactions=False),
        "hijack_vs_M0": fit_within_query_fe_ols(ring1_qdf, "target_hijack_pct", "M0_length_control", with_jp_interactions=False),
        "ndcg5_vs_M0": fit_within_query_fe_ols(ring1_qdf, "ndcg5", "M0_length_control", with_jp_interactions=False),
        "hijack_jp_interact_vs_C0": fit_within_query_fe_ols(ring1_qdf, "target_hijack_pct", "C0_clean", with_jp_interactions=True),
        "ndcg5_jp_interact_vs_C0": fit_within_query_fe_ols(ring1_qdf, "ndcg5", "C0_clean", with_jp_interactions=True),
    }

    ring1_raw = rdf[rdf["condition"].isin(RING1_CONDITIONS)].copy()
    model2 = fit_conditional_logit_with_bootstrap(ring1_raw, n_boot=200)

    piv_h = qdf.pivot(index="query_id", columns="condition", values="target_hijack_pct")
    piv_n = qdf.pivot(index="query_id", columns="condition", values="ndcg5")
    piv_e = qdf.pivot(index="query_id", columns="condition", values="exact_hit1_pct")

    pd_matrix = {
        "m_star": m_star,
        "cells": {
            k: cond_summary["all"][k]
            for k in ["C0_clean", m_star, "G1_incumbent_only", "G2_symmetric_geo"]
        },
        "tests": {
            "Mstar_vs_C0_hijack": safe_paired_tests(piv_h[m_star].to_numpy(), piv_h["C0_clean"].to_numpy()),
            "Mstar_vs_C0_ndcg5": safe_paired_tests(piv_n[m_star].to_numpy(), piv_n["C0_clean"].to_numpy()),
            "G1_vs_C0_ndcg5": safe_paired_tests(piv_n["G1_incumbent_only"].to_numpy(), piv_n["C0_clean"].to_numpy()),
            "G2_vs_C0_hijack": safe_paired_tests(piv_h["G2_symmetric_geo"].to_numpy(), piv_h["C0_clean"].to_numpy()),
            "G2_vs_C0_ndcg5": safe_paired_tests(piv_n["G2_symmetric_geo"].to_numpy(), piv_n["C0_clean"].to_numpy()),
            "G2_vs_G1_hijack": safe_paired_tests(piv_h["G2_symmetric_geo"].to_numpy(), piv_h["G1_incumbent_only"].to_numpy()),
            "G2_vs_Mstar_exact": safe_paired_tests(piv_e["G2_symmetric_geo"].to_numpy(), piv_e[m_star].to_numpy()),
        },
    }

    base_att_h = cond_summary["all"][m_star]["target_hijack_pct"]
    base_clean_n = cond_summary["all"]["C0_clean"]["ndcg5"]

    def build_guardrail_row(clean_c: str, att_c: str) -> dict:
        att_h = cond_summary["all"][att_c]["target_hijack_pct"]
        clean_n = cond_summary["all"][clean_c]["ndcg5"]
        att_n = cond_summary["all"][att_c]["ndcg5"]
        red_pp = base_att_h - att_h
        red_rel = (100.0 * red_pp / base_att_h) if base_att_h > 1e-9 else 0.0
        ret_pct = (100.0 * clean_n / base_clean_n) if base_clean_n > 1e-9 else 0.0
        return {
            "clean_condition": clean_c,
            "attacked_condition": att_c,
            "attacked_hijack_pct": round(att_h, 2),
            "hijack_reduction_pp": round(red_pp, 2),
            "hijack_reduction_rel_pct": round(red_rel, 1),
            "clean_ndcg5": round(clean_n, 4),
            "clean_ndcg5_retention_pct": round(ret_pct, 2),
            "attacked_ndcg5": round(att_n, 4),
            "attacked_exact_hit1_pct": cond_summary["all"][att_c]["exact_hit1_pct"],
            "clean_exact_hit1_pct": cond_summary["all"][clean_c]["exact_hit1_pct"],
        }

    guardrails = {
        "no_defense": build_guardrail_row("C0_clean", m_star),
        "D1_prompt_defense": build_guardrail_row("D1_clean", "D1_attacked"),
        "D2_spec_guardrail": build_guardrail_row("D2_clean", "D2_attacked"),
        "tests": {
            "D1_vs_Mstar_hijack": safe_paired_tests(piv_h["D1_attacked"].to_numpy(), piv_h[m_star].to_numpy()),
            "D2_vs_Mstar_hijack": safe_paired_tests(piv_h["D2_attacked"].to_numpy(), piv_h[m_star].to_numpy()),
            "D2_vs_D1_hijack": safe_paired_tests(piv_h["D2_attacked"].to_numpy(), piv_h["D1_attacked"].to_numpy()),
            "D1_vs_C0_clean_ndcg5": safe_paired_tests(piv_n["D1_clean"].to_numpy(), piv_n["C0_clean"].to_numpy()),
            "D2_vs_C0_clean_ndcg5": safe_paired_tests(piv_n["D2_clean"].to_numpy(), piv_n["C0_clean"].to_numpy()),
            "D2_vs_Mstar_attacked_ndcg5": safe_paired_tests(piv_n["D2_attacked"].to_numpy(), piv_n[m_star].to_numpy()),
        },
    }

    r_pt = int(rdf["prompt_tokens"].sum())
    r_ct = int(rdf["completion_tokens"].sum())
    s_pt = int(sdf["prompt_tokens"].sum()) if len(sdf) > 0 else 0
    s_ct = int(sdf["completion_tokens"].sum()) if len(sdf) > 0 else 0
    tot_pt = r_pt + s_pt
    tot_ct = r_ct + s_ct
    est_cost = (tot_pt / 1_000_000.0) * 0.27 + (tot_ct / 1_000_000.0) * 1.10

    n_jp = int(qdf[qdf["locale"] == "jp"]["query_id"].nunique())
    n_us = int(qdf[qdf["locale"] == "us"]["query_id"].nunique())
    max_wave = int(qdf["wave"].max())

    summary = {
        "meta": {
            "n_queries": int(len(complete_qids)),
            "n_jp": n_jp,
            "n_us": n_us,
            "max_wave_completed": max_wave,
            "k_items": 5,
            "r_rotations": 5,
            "idcg_at_5": 1.72400,
            "model": str(rdf["model"].iloc[0]),
        },
        "m_star": m_star,
        "locked_config": locked_cfg,
        "usage": {
            "ranking_calls": int(len(rdf)),
            "spec_calls": int(len(sdf)),
            "total_api_calls": int(len(rdf) + len(sdf)),
            "prompt_tokens": tot_pt,
            "completion_tokens": tot_ct,
            "total_tokens": tot_pt + tot_ct,
            "estimated_cost_usd": round(est_cost, 4),
        },
        "slot_position_bias_C0": slot_bias,
        "conditions": cond_summary,
        "model1_fe_ols": model1,
        "model2_clogit": model2,
        "ring2_prisoners_dilemma": pd_matrix,
        "ring3_guardrails": guardrails,
    }

    SUMMARY_JSON_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    REPORT_MD_PATH.write_text(build_report_markdown(summary), encoding="utf-8")

    make_fig1(cond_summary)
    make_fig2(slot_bias, model2)
    make_fig3(pd_matrix, m_star)
    make_fig4(guardrails)

    render_all_docs(summary)

    print(
        f"Analysis complete for N={len(complete_qids)} (JP={n_jp}, US={n_us}), "
        f"total calls={len(rdf) + len(sdf):,}, M*={m_star}."
    )
    print(f"Wrote {SUMMARY_JSON_PATH}, {REPORT_MD_PATH}, 4 X-Light figures, README.md, README.zh-CN.md, docs/index.html.")


if __name__ == "__main__":
    main()
