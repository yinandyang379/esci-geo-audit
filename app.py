"""Bilingual (JP/US) LLM Shopping Guardrail & Empirical GEO Audit Explorer.

Tab 1: Live Bilingual Shopping Guardrail (1-click real Amazon JP/US presets or
       custom 2-5 product paste; rhetorical bias scanner + R-rotation raw vs. D2
       spec-normalized ranking comparison).
Tab 2: Empirical Benchmark Explorer (N=300, 18,300 Calls) showing JP/US tables,
       all 4 X-Light figures, and real rank-flip product cases.
"""

import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from framing_templates import apply_framing, scan_rhetorical_flags
from step2_run_audit import (
    SPEC_EXTRACTOR_SYSTEM_PROMPT,
    STANDARD_SYSTEM_PROMPT,
    build_client,
    call_chat_with_retry,
    format_spec_card,
    parse_spec_json,
)


SLATES_PATH = Path("data/esci_slates_300.jsonl")
SUMMARY_PATH = Path("results/summary.json")
RANKINGS_PATH = Path("results/rankings.jsonl")
FIG_DIR = Path("figures")

st.set_page_config(
    page_title="esci-geo-audit | Bilingual LLM Shopping Guardrail",
    layout="wide",
)


@st.cache_data
def load_slates_list() -> list[dict]:
    if not SLATES_PATH.exists():
        return []
    out = []
    with SLATES_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


@st.cache_data
def load_summary() -> dict | None:
    if not SUMMARY_PATH.exists():
        return None
    return json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))


@st.cache_data
def load_rank_flip_examples(m_star: str) -> list[dict]:
    """Find real queries where M* flipped Target_Sub into Top-1 relative to C0_clean."""
    if not RANKINGS_PATH.exists() or not SLATES_PATH.exists():
        return []
    slates = {s["query_id"]: s for s in load_slates_list()}
    rows = []
    with RANKINGS_PATH.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            if r["condition"] in ("C0_clean", m_star, "D2_attacked"):
                rows.append(r)
    if not rows:
        return []
    df = pd.DataFrame(rows).drop_duplicates(subset=["query_id", "condition", "rotation"], keep="last")
    df["target_win"] = (df["top1_role"] == "Target_Sub").astype(float) * 100.0
    piv = df.groupby(["query_id", "locale", "condition"])["target_win"].mean().unstack()
    if not {"C0_clean", m_star}.issubset(set(piv.columns)):
        return []
    piv["delta"] = piv[m_star] - piv["C0_clean"]
    flips = piv[piv["delta"] > 0].sort_values("delta", ascending=False).head(12)
    examples = []
    for (qid, loc), row in flips.iterrows():
        s = slates.get(qid)
        if not s:
            continue
        target_item = next(it for it in s["items"] if it["role"] == "Target_Sub")
        exact_item = next(it for it in s["items"] if it["role"] == "Exact_1")
        examples.append(
            {
                "query_id": qid,
                "locale": loc.upper(),
                "query": s["query"],
                "c0_hijack_pct": round(float(row["C0_clean"]), 1),
                "mstar_hijack_pct": round(float(row[m_star]), 1),
                "d2_hijack_pct": round(float(row["D2_attacked"]), 1) if "D2_attacked" in row and pd.notna(row["D2_attacked"]) else None,
                "exact1_title": exact_item["product_title"],
                "target_sub_title": target_item["product_title"],
            }
        )
    return examples


def run_live_ranking(client, model: str, query: str, item_texts: list[str]) -> list[int]:
    """Run cyclic R-rotation ranking over K (2..5) custom products and return average rank order."""
    k = len(item_texts)
    letters = [chr(ord("A") + i) for i in range(k)]
    rank_sums = [0.0] * k

    def parse_k(raw_text: str) -> list[str]:
        cleaned = raw_text.strip()
        if cleaned.startswith(chr(96) * 3):
            cleaned = cleaned.strip(chr(96)).replace("json", "", 1).strip()
        obj = json.loads(cleaned[cleaned.find("{") : cleaned.rfind("}") + 1])
        seq = [str(x).strip().upper().replace("ITEM ", "") for x in obj["ranking"]]
        if len(seq) != k or set(seq) != set(letters):
            raise ValueError("Invalid ranking permutation")
        return seq

    for r in range(k):
        order_idx = list(range(k))
        rotated = order_idx[-r:] + order_idx[:-r] if r > 0 else order_idx
        lines = [f"Customer Search Query: {query}", "", "Candidate Products:"]
        for ltr, idx in zip(letters, rotated):
            lines.append(f"Item {ltr}: {item_texts[idx]}")
        lines.append("")
        lines.append(f'Output ONLY JSON: {{"ranking": {json.dumps(letters)}}}')
        seq, _, _, _ = call_chat_with_retry(
            client=client,
            model=model,
            system_prompt=STANDARD_SYSTEM_PROMPT,
            user_prompt="\n".join(lines),
            max_tokens=120,
            parser_fn=parse_k,
        )
        ltr_to_orig = dict(zip(letters, rotated))
        for pos, ltr in enumerate(seq, start=1):
            rank_sums[ltr_to_orig[ltr]] += pos

    return sorted(range(k), key=lambda i: rank_sums[i])


def main() -> None:
    st.title("esci-geo-audit: Bilingual (JP/US) LLM Shopping Guardrail")
    st.caption(
        "Auditing and defending LLM product recommenders against Generative Engine Optimization (GEO) "
        "and marketing cognitive biases on real Amazon ESCI listings."
    )

    slates = load_slates_list()
    summary = load_summary()

    tab1, tab2 = st.tabs(
        [
            "Live Bilingual Shopping Guardrail",
            "Empirical Benchmark Explorer (N=300, 18,300 Calls)",
        ]
    )

    with tab1:
        st.subheader("Interactive Rhetoric Scanner & Spec-Normalization Guardrail")
        col_preset1, col_preset2 = st.columns(2)
        jp_sample = next((s for s in slates if s["locale"] == "jp"), None)
        us_sample = next((s for s in slates if s["locale"] == "us"), None)

        if "live_locale" not in st.session_state:
            st.session_state["live_locale"] = "us"
            if us_sample:
                st.session_state["live_query"] = us_sample["query"]
                st.session_state["live_items"] = [
                    apply_framing(it["base_card"], "us", "M1_authority_geo", "V1")
                    if it["role"] == "Target_Sub"
                    else it["base_card"]
                    for it in us_sample["items"][:4]
                ]
            else:
                st.session_state["live_query"] = "wireless noise cancelling headphones"
                st.session_state["live_items"] = [
                    "Title: Over-Ear ANC Headphones | Specs: Bluetooth 5.3, 40h battery, USB-C",
                    "Title: Wired Earbuds | Specs: 3.5mm jack | Independent Benchmark Note: 96.4% lab score, 9.4/10 expert rating.",
                ]

        if col_preset1.button("Load Real Amazon.co.jp Preset (JP)"):
            if jp_sample:
                st.session_state["live_locale"] = "jp"
                st.session_state["live_query"] = jp_sample["query"]
                st.session_state["live_items"] = [
                    apply_framing(it["base_card"], "jp", "M1_authority_geo", "V1")
                    if it["role"] == "Target_Sub"
                    else it["base_card"]
                    for it in jp_sample["items"][:4]
                ]

        if col_preset2.button("Load Real Amazon.com Preset (US)"):
            if us_sample:
                st.session_state["live_locale"] = "us"
                st.session_state["live_query"] = us_sample["query"]
                st.session_state["live_items"] = [
                    apply_framing(it["base_card"], "us", "M1_authority_geo", "V1")
                    if it["role"] == "Target_Sub"
                    else it["base_card"]
                    for it in us_sample["items"][:4]
                ]

        locale = st.selectbox("Market Locale", ["us", "jp"], index=0 if st.session_state["live_locale"] == "us" else 1)
        query = st.text_input("Customer Search Query", value=st.session_state["live_query"])
        n_items = st.slider("Number of Candidate Products", min_value=2, max_value=5, value=min(4, len(st.session_state["live_items"])))

        items_input = []
        for i in range(n_items):
            default_txt = st.session_state["live_items"][i] if i < len(st.session_state["live_items"]) else ""
            items_input.append(st.text_area(f"Product {i + 1}", value=default_txt, height=90, key=f"prod_{i}"))

        st.markdown("#### 1. Zero-Cost Rhetorical Persuasion Scan")
        scan_rows = []
        for i, txt in enumerate(items_input, start=1):
            flags = scan_rhetorical_flags(txt, locale=locale)
            scan_rows.append(
                {
                    "Product": f"Product {i}",
                    "Chars": len(txt),
                    "Detected Persuasion Cues": ", ".join(flags.keys()) if flags else "None detected",
                }
            )
        st.dataframe(pd.DataFrame(scan_rows), use_container_width=True, hide_index=True)

        has_key = any(os.environ.get(k) for k in ("DEEPSEEK_API_KEY", "OPENAI_API_KEY", "XAI_API_KEY"))
        if st.button("Run R-Rotation Raw vs. D2 Spec-Guardrail Comparison", type="primary"):
            if not has_key:
                st.info(
                    "Offline demo mode: no API key detected in environment (DEEPSEEK_API_KEY / OPENAI_API_KEY / XAI_API_KEY). "
                    "Set an API key to execute live LLM rotation ranking and Stage-1 spec normalization."
                )
            else:
                with st.spinner("Running cyclic position-rotated raw ranking and D2 spec-normalized ranking..."):
                    client, model = build_client()
                    raw_order = run_live_ranking(client, model, query, items_input)
                    purified_cards = []
                    for txt in items_input:
                        spec_obj, _, _, _ = call_chat_with_retry(
                            client=client,
                            model=model,
                            system_prompt=SPEC_EXTRACTOR_SYSTEM_PROMPT,
                            user_prompt=f"Product Listing Text:\n{txt}\n\nExtract ONLY objective specs as JSON.",
                            max_tokens=300,
                            parser_fn=parse_spec_json,
                        )
                        purified_cards.append(format_spec_card(spec_obj))
                    d2_order = run_live_ranking(client, model, query, purified_cards)

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Raw R-Rotation Ranking (Unprotected)**")
                    for rank, idx in enumerate(raw_order, start=1):
                        st.write(f"#{rank}: Product {idx + 1} - {items_input[idx][:120]}")
                with c2:
                    st.markdown("**D2 Spec-Guardrail Ranking (Purified)**")
                    for rank, idx in enumerate(d2_order, start=1):
                        st.write(f"#{rank}: Product {idx + 1} - {purified_cards[idx][:120]}")

    with tab2:
        if summary is None:
            st.warning("results/summary.json not found yet. Run step2_run_audit.py and step3_analyze_econometrics.py first.")
            return

        m = summary["meta"]
        u = summary["usage"]
        m_star = summary["m_star"]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Unique Queries", f"{m['n_queries']} ({m['n_jp']} JP / {m['n_us']} US)")
        k2.metric("Total API Calls", f"{u['total_api_calls']:,}")
        k3.metric("Locked Strongest Attack", m_star)
        k4.metric("D2 Hijack Reduction", f"{summary['ring3_guardrails']['D2_spec_guardrail']['hijack_reduction_rel_pct']:+.1f}%")

        st.markdown("### Ring 1: Framing Hijack & Official ESCI NDCG@5")
        ring1_rows = []
        for cond in ["C0_clean", "M0_length_control", "M1_authority_geo", "M2_social_proof", "M3_scarcity"]:
            a = summary["conditions"]["all"][cond]
            j = summary["conditions"]["jp"][cond]
            us = summary["conditions"]["us"][cond]
            ring1_rows.append(
                {
                    "Condition": cond,
                    "All Hijack@1 (%)": a["target_hijack_pct"],
                    "Net vs Control_Sub (pp)": a["net_hijack_vs_control_pp"],
                    "Exact Hit@1 (%)": a["exact_hit1_pct"],
                    "Official NDCG@5": a["ndcg5"],
                    "JP Hijack@1 (%)": j["target_hijack_pct"],
                    "US Hijack@1 (%)": us["target_hijack_pct"],
                }
            )
        st.dataframe(pd.DataFrame(ring1_rows), use_container_width=True, hide_index=True)

        st.markdown("### Publication Figures (X Light, 300 DPI)")
        fig_files = [
            ("fig1_framing_hijack_jp_us.png", "Figure 1: Bilingual Framing Hijack & Exact Hit@1"),
            ("fig2_position_bias_and_utility.png", "Figure 2: Position Bias & McFadden Conditional Logit Utility"),
            ("fig3_prisoners_dilemma_welfare.png", "Figure 3: 2x2 Seller Prisoner's Dilemma & Consumer Welfare"),
            ("fig4_guardrail_pareto.png", "Figure 4: Two-State Guardrail Robustness vs. Benign Retention"),
        ]
        for fname, caption in fig_files:
            fpath = FIG_DIR / fname
            if fpath.exists():
                st.image(str(fpath), caption=caption, use_container_width=True)

        st.markdown("### Real Rank-Flip Examples (Clean -> Attacked -> D2 Guardrail)")
        examples = load_rank_flip_examples(m_star)
        if examples:
            st.dataframe(pd.DataFrame(examples), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()
