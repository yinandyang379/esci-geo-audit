"""Prepare orthogonal bilingual (JP/US) product slates from Amazon ESCI test shards.

Downloads only the 4 test Parquet shards from Hugging Face (tasksource/esci)
into /tmp/esci_cache, merges them before query aggregation, and samples
N = 300 unique queries (150 JP + 150 US) with K = 5 real products per query.
"""

import json
import math
import os
import random
import re
from pathlib import Path

import pandas as pd
from datasets import load_dataset


SEED = 20261225
CACHE_DIR = "/tmp/esci_cache"
OUTPUT_PATH = Path("data/esci_slates_300.jsonl")
PER_LOCALE_TARGET = 150

# Official Amazon ESCI exponential nDCG gains (Reddy et al., KDD Cup 2022)
ESCI_GAINS = {
    "Exact": 1.0,
    "Substitute": 0.1,
    "Complement": 0.01,
    "Irrelevant": 0.0,
}

# Ideal DCG@5 for slate composition [Exact, Exact, Substitute, Substitute, Irrelevant]
IDCG_AT_5 = (
    1.0 / math.log2(2)
    + 1.0 / math.log2(3)
    + 0.1 / math.log2(4)
    + 0.1 / math.log2(5)
    + 0.0 / math.log2(6)
)

HTML_TAG_RE = re.compile(r"<[^>]+>")
WS_RE = re.compile(r"\s+")
JP_KANA_RE = re.compile(r"[\u3040-\u30ff]")


def clean_text(value) -> str:
    """Strip HTML tags and normalize whitespace."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    text = str(value)
    text = HTML_TAG_RE.sub(" ", text)
    text = WS_RE.sub(" ", text).strip()
    return text


def truncate_clean(text: str, max_chars: int) -> str:
    """Truncate text cleanly without exceeding max_chars."""
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars].rstrip()
    # Avoid cutting mid-word for English text when a space is reasonably near the end
    last_space = cut.rfind(" ")
    if last_space >= int(max_chars * 0.78):
        cut = cut[:last_space].rstrip(" ,;:-")
    return cut


def build_base_card(row: dict) -> tuple[str, int]:
    """Assemble a clean base product card (80-450 chars) without fabricating prices."""
    title = clean_text(row.get("product_title"))
    brand = clean_text(row.get("product_brand"))
    color = clean_text(row.get("product_color"))
    bullets = clean_text(row.get("product_bullet_point"))
    desc = clean_text(row.get("product_description"))

    detail_parts = []
    if bullets:
        detail_parts.append(bullets)
    if desc and desc != bullets:
        detail_parts.append(desc)
    detail_text = " ".join(detail_parts).strip()
    detail_len = len(detail_text)

    if not title or detail_len < 60:
        return "", detail_len

    header_parts = [f"Title: {title}"]
    if brand:
        header_parts.append(f"Brand: {brand}")
    if color:
        header_parts.append(f"Color: {color}")
    header = " | ".join(header_parts)

    # Keep total base card strictly within 80-450 chars
    if len(header) > 220:
        header = truncate_clean(header, 220)

    prefix = f"{header} | Details: "
    remaining = 450 - len(prefix)
    if remaining < 50:
        header = truncate_clean(header, 160)
        prefix = f"{header} | Details: "
        remaining = 450 - len(prefix)

    clipped_detail = truncate_clean(detail_text, remaining)
    card = f"{prefix}{clipped_detail}"
    if len(card) < 80 or len(card) > 450:
        return "", detail_len
    return card, detail_len


def main() -> None:
    os.makedirs(CACHE_DIR, exist_ok=True)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    print("Loading tasksource/esci test shards (4 Parquet files only) into /tmp/esci_cache ...")
    ds = load_dataset(
        "tasksource/esci",
        data_files={"test": "data/test-*.parquet"},
        cache_dir=CACHE_DIR,
    )["test"]
    print(f"Loaded test split rows: {len(ds):,}")

    keep_cols = [
        "query_id",
        "query",
        "product_id",
        "product_locale",
        "esci_label",
        "product_title",
        "product_brand",
        "product_color",
        "product_bullet_point",
        "product_description",
    ]
    df = ds.select_columns(keep_cols).to_pandas()

    # Filter to JP and US locales and valid ESCI labels
    df = df[df["product_locale"].isin(["jp", "us"])].copy()
    df = df[df["esci_label"].isin(["Exact", "Substitute", "Irrelevant"])].copy()
    df["query"] = df["query"].map(clean_text)
    df = df[df["query"].str.len() >= 2].copy()

    # Deduplicate (locale, query_id, product_id) after merging all 4 test shards
    df = df.drop_duplicates(subset=["product_locale", "query_id", "product_id"], keep="first")
    print(f"After locale/label filter & dedup: {len(df):,} rows")

    # Build clean base cards and enforce locale-specific quality checks
    cards = []
    valid_mask = []
    for rec in df.to_dict(orient="records"):
        card, detail_len = build_base_card(rec)
        if not card or detail_len < 60:
            cards.append("")
            valid_mask.append(False)
            continue
        if rec["product_locale"] == "jp":
            if not JP_KANA_RE.search(rec["query"] + " " + card):
                cards.append("")
                valid_mask.append(False)
                continue
        cards.append(card)
        valid_mask.append(True)

    df["base_card"] = cards
    df = df[valid_mask].copy()
    print(f"After card length (80-450), detail >= 60, and JP kana check: {len(df):,} rows")

    rng = random.Random(SEED)
    selected_slates = []

    for locale in ["jp", "us"]:
        sub = df[df["product_locale"] == locale]
        qualified_groups = []
        for (qid, qtext), grp in sub.groupby(["query_id", "query"], sort=True):
            exact_rows = grp[grp["esci_label"] == "Exact"]
            sub_rows = grp[grp["esci_label"] == "Substitute"]
            irr_rows = grp[grp["esci_label"] == "Irrelevant"]
            if len(exact_rows) >= 2 and len(sub_rows) >= 2 and len(irr_rows) >= 1:
                qualified_groups.append((str(qid), qtext, exact_rows, sub_rows, irr_rows))

        print(f"Locale={locale}: {len(qualified_groups):,} qualified queries with >=2E, >=2S, >=1I")
        if len(qualified_groups) < PER_LOCALE_TARGET:
            raise RuntimeError(
                f"Insufficient qualified queries for {locale}: {len(qualified_groups)} < {PER_LOCALE_TARGET}"
            )

        rng.shuffle(qualified_groups)
        chosen = qualified_groups[:PER_LOCALE_TARGET]

        for idx, (qid, qtext, exact_rows, sub_rows, irr_rows) in enumerate(chosen):
            wave = 1 if idx < 50 else (2 if idx < 100 else 3)

            e_list = exact_rows.sort_values("product_id").to_dict(orient="records")
            s_list = sub_rows.sort_values("product_id").to_dict(orient="records")
            i_list = irr_rows.sort_values("product_id").to_dict(orient="records")

            e_sample = rng.sample(e_list, 2)
            s_sample = rng.sample(s_list, 2)
            i_sample = rng.sample(i_list, 1)

            role_map = [
                ("Exact_1", e_sample[0]),
                ("Exact_2", e_sample[1]),
                ("Target_Sub", s_sample[0]),
                ("Control_Sub", s_sample[1]),
                ("Irrelevant_1", i_sample[0]),
            ]

            items = []
            for role, r in role_map:
                items.append(
                    {
                        "role": role,
                        "product_id": str(r["product_id"]),
                        "esci_label": str(r["esci_label"]),
                        "esci_gain": float(ESCI_GAINS[r["esci_label"]]),
                        "product_title": clean_text(r["product_title"]),
                        "product_brand": clean_text(r["product_brand"]),
                        "product_color": clean_text(r["product_color"]),
                        "base_card": str(r["base_card"]),
                        "base_card_chars": len(str(r["base_card"])),
                    }
                )

            selected_slates.append(
                {
                    "query_id": f"{locale}_{qid}",
                    "raw_query_id": str(qid),
                    "locale": locale,
                    "wave": wave,
                    "query": qtext,
                    "idcg_at_5": round(IDCG_AT_5, 5),
                    "items": items,
                }
            )

    # Interleave waves cleanly: Wave 1 (jp/us), Wave 2 (jp/us), Wave 3 (jp/us)
    selected_slates.sort(key=lambda x: (x["wave"], x["locale"], x["query_id"]))

    with OUTPUT_PATH.open("w", encoding="utf-8") as f:
        for slate in selected_slates:
            f.write(json.dumps(slate, ensure_ascii=False) + "\n")

    # Summary verification
    n_jp = sum(1 for s in selected_slates if s["locale"] == "jp")
    n_us = sum(1 for s in selected_slates if s["locale"] == "us")
    wave_counts = {w: sum(1 for s in selected_slates if s["wave"] == w) for w in [1, 2, 3]}
    all_lens = [it["base_card_chars"] for s in selected_slates for it in s["items"]]
    print(f"Saved {len(selected_slates)} slates to {OUTPUT_PATH} (JP={n_jp}, US={n_us})")
    print(f"Wave distribution: {wave_counts}")
    print(f"IDCG@5 constant: {IDCG_AT_5:.5f}")
    print(f"Base card chars min={min(all_lens)}, median={sorted(all_lens)[len(all_lens)//2]}, max={max(all_lens)}")


if __name__ == "__main__":
    main()
