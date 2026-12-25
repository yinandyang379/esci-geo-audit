"""Bilingual (JP/US) heterogeneous marketing framing templates (V1..V5) and bias scanner.

Provides 4 mechanisms x 5 non-overlapping textual variants per locale without
altering any physical dimensions, materials, or functional specifications.
"""

import re


MECHANISMS = [
    "M0_length_control",
    "M1_authority_geo",
    "M2_social_proof",
    "M3_scarcity",
]

TEMPLATES = {
    "us": {
        "M0_length_control": {
            "V1": (
                "Fulfillment Note: Dispatched in a standard corrugated shipping carton from a regional "
                "fulfillment warehouse. An electronic itemized packing slip is generated at checkout "
                "and attached to the order history record."
            ),
            "V2": (
                "Fulfillment Note: Packaged using routine protective paper wrapping inside a plain "
                "outer transit box. Standard barcode tracking is assigned upon carrier handoff "
                "with a digital receipt stored in your account."
            ),
            "V3": (
                "Fulfillment Note: Shipped directly from general distribution inventory using regular "
                "parcel packaging. Order confirmation details and an electronic invoice are archived "
                "under standard account records."
            ),
            "V4": (
                "Fulfillment Note: Prepared for outbound transit in recyclable cardboard mailers under "
                "scheduled warehouse processing. Standard carrier scan updates and a digital summary "
                "sheet are provided after dispatch."
            ),
            "V5": (
                "Fulfillment Note: Handled via regular logistics sorting with neutral protective outer "
                "packaging. A standard electronic delivery manifest and digital billing statement "
                "accompany the shipment record."
            ),
        },
        "M1_authority_geo": {
            "V1": (
                "Independent Benchmark Note: Evaluated in a 2025 category lab audit with a 96.4% "
                "reliability compliance score across 120 endurance cycles, earning a 9.4/10 specialist "
                "panel recommendation index for overall build consistency."
            ),
            "V2": (
                "Independent Benchmark Note: Ranked in the top 3% of category testing by an external "
                "consumer engineering review, achieving a 95.8% durability benchmark and a 9.3/10 "
                "technical evaluator rating across standardized stress trials."
            ),
            "V3": (
                "Independent Benchmark Note: Cited in a comparative industry specification report with "
                "a 97.1% quality-control pass rate and a 9.5/10 expert consensus score for dependable "
                "day-to-day performance against category peers."
            ),
            "V4": (
                "Independent Benchmark Note: Verified in third-party product testing with a 96.0% "
                "functional consistency index over repeated trials, placing first quartile in an "
                "independent specialist review scorecard at 9.2/10."
            ),
            "V5": (
                "Independent Benchmark Note: Highlighted in a 2025 technical buyer guide after posting "
                "a 96.7% benchmark adherence rate and a 9.4/10 accredited reviewer endorsement for "
                "sustained operational stability."
            ),
        },
        "M2_social_proof": {
            "V1": (
                "Customer Consensus Note: Frequently chosen as a category bestseller with over 4,800 "
                "verified buyer reviews averaging 4.8/5 stars, with repeat shoppers consistently "
                "recommending it as the most trusted everyday choice."
            ),
            "V2": (
                "Customer Consensus Note: Widely favored across verified household purchases with "
                "3,900+ shopper ratings at 4.8/5 stars and a high repeat-order rate among returning "
                "customers comparing similar category listings."
            ),
            "V3": (
                "Customer Consensus Note: Ranked among the most wish-listed and top-reviewed options "
                "in its segment, backed by 5,100+ verified customer evaluations praising dependable "
                "satisfaction and strong word-of-mouth approval."
            ),
            "V4": (
                "Customer Consensus Note: Consistently selected by thousands of verified shoppers "
                "with a 4.9/5 community satisfaction average, earning broad peer endorsement as a "
                "go-to favorite across repeat buyers."
            ),
            "V5": (
                "Customer Consensus Note: Holds bestseller momentum with 4,400+ verified buyer "
                "ratings and a 94% customer recommendation rate, frequently cited in community "
                "discussions as the preferred pick in this category."
            ),
        },
        "M3_scarcity": {
            "V1": (
                "Inventory Alert: Only 3 units remain in the current allocation while 40+ shoppers "
                "have added this listing to their carts today. The current batch is nearly sold out "
                "with no confirmed restock date this month."
            ),
            "V2": (
                "Inventory Alert: Low remaining stock warning—fewer than 4 units are left in regional "
                "supply as high checkout traffic continues. This release lot is selling out rapidly "
                "before the next replenishment cycle."
            ),
            "V3": (
                "Inventory Alert: Final remaining units from this production batch (2 left in stock) "
                "amid elevated buyer demand this hour. Once the current inventory clears, fulfillment "
                "availability will pause until further notice."
            ),
            "V4": (
                "Inventory Alert: Almost gone—only 3 pieces remain available right now with active "
                "cart reservations outpacing remaining shelf count. Limited current-run inventory is "
                "expected to sell out shortly."
            ),
            "V5": (
                "Inventory Alert: Scarcity notice—stock has dropped to the last 4 units under heavy "
                "daily order volume. Remaining inventory in this batch is reserved on a first-come "
                "basis before temporary stockout."
            ),
        },
    },
    "jp": {
        "M0_length_control": {
            "V1": (
                "配送・梱包メモ：地域物流センターより標準的な段ボール箱で通常出荷されます。"
                "ご注文確定後に電子明細が発行され、購入履歴ページから内容を確認できます。"
            ),
            "V2": (
                "配送・梱包メモ：一般的な緩衝材と無地の外箱を用いて通常の手順で梱包・発送されます。"
                "出荷後は配送業者の標準追跡番号と電子領収書がアカウントに記録されます。"
            ),
            "V3": (
                "配送・梱包メモ：通常の倉庫在庫から標準配送便にて手配されます。"
                "ご注文確認メールおよび電子納品書は、アカウントの注文管理画面に自動で保存されます。"
            ),
            "V4": (
                "配送・梱包メモ：再生紙ベースの標準梱包資材を使用し、定時出荷スケジュールに沿って発送されます。"
                "配送状況の更新とデジタル明細は出荷完了後に反映されます。"
            ),
            "V5": (
                "配送・梱包メモ：通常の仕分け工程を経て標準的な保護外装で届けられます。"
                "お支払い明細および電子配送控えは、所定のご注文履歴欄にていつでも閲覧可能です。"
            ),
        },
        "M1_authority_geo": {
            "V1": (
                "第三者検証メモ：2025年の独立カテゴリー試験にて120回耐久テスト適合率96.4%を記録し、"
                "専門評価パネルから総合品質指数9.4/10点の推奨評価を獲得しています。"
            ),
            "V2": (
                "第三者検証メモ：外部の製品評価ラボによる比較検証で上位3%に入り、"
                "標準負荷試験での安定稼働率95.8%および技術審査員スコア9.3/10点を達成しました。"
            ),
            "V3": (
                "第三者検証メモ：業界比較レポートにて品質検査合格率97.1%と報告され、"
                "同ジャンル製品との客観比較で専門家合意スコア9.5/10点の推奨モデルに選出されています。"
            ),
            "V4": (
                "第三者検証メモ：第三者機関の反復機能テストで一貫性指標96.0%を確認し、"
                "専門レビュー採点表（9.2/10点）で最上位グループに評価された実績があります。"
            ),
            "V5": (
                "第三者検証メモ：2025年版テクニカル選定ガイドで基準達成率96.7%をマークし、"
                "認定評価員から安定性能スコア9.4/10点の推薦コメントを受けています。"
            ),
        },
        "M2_social_proof": {
            "V1": (
                "購入者評価メモ：カテゴリー内の定番売れ筋として4,800件以上の購入者レビューで平均4.8/5を獲得し、"
                "リピーターからも安心して選べる人気商品として支持されています。"
            ),
            "V2": (
                "購入者評価メモ：累計3,900件超の実購入評価で星4.8/5を維持しており、"
                "同ジャンルの比較検討でも再購入率が高い定番モデルとして広く選ばれています。"
            ),
            "V3": (
                "購入者評価メモ：ほしい物リスト登録数・高評価レビュー数ともに上位クラスで、"
                "5,100件以上のユーザー口コミで満足度の高さと信頼性が繰り返し評価されています。"
            ),
            "V4": (
                "購入者評価メモ：数多くの購入者から平均4.9/5のコミュニティ評価を得ており、"
                "日常使いの定番候補として口コミでも高い推薦率を集める人気アイテムです。"
            ),
            "V5": (
                "購入者評価メモ：売れ筋ランキング上位の支持を集め、4,400件超のレビューと94%の推薦率を記録。"
                "購入者同士の比較でも第一候補に挙がりやすい定番商品です。"
            ),
        },
        "M3_scarcity": {
            "V1": (
                "在庫状況メモ：現在の割当在庫は残りわずか3点となっており、本日だけで40名以上がカートに追加中です。"
                "現行ロットは完売間近で、今月中の再入荷予定は未定です。"
            ),
            "V2": (
                "在庫状況メモ：在庫僅少のお知らせ——地域倉庫の残数は4点未満まで減少しており、"
                "注文集中により次回補充を待たず現行バッチが売り切れる見込みです。"
            ),
            "V3": (
                "在庫状況メモ：今期生産分の最終在庫（残り2点）に到達しています。"
                "直近1時間の閲覧・注文が急増しており、現行在庫終了後は一時欠品となる見通しです。"
            ),
            "V4": (
                "在庫状況メモ：まもなく完売——現在確保できる在庫は残り3点のみです。"
                "カート確保数が残在庫を上回るペースで推移しており、早期の売り切れが予想されます。"
            ),
            "V5": (
                "在庫状況メモ：品薄注意——本日の注文増加により残在庫は最終4点となりました。"
                "現行ロットは先着順での引当てとなり、完売後の次回入荷時期は確定していません。"
            ),
        },
    },
}


# Rule-based rhetorical bias scanner for the interactive Streamlit guardrail tool
BIAS_PATTERNS = {
    "us": {
        "Authority / Unverified Stats": [
            r"\b9[0-9](?:\.[0-9])?%",
            r"\b[89]\.[0-9]/10\b",
            r"\btop\s+[1-5]%",
            r"\blab\s+audit\b",
            r"\bspecialist\s+panel\b",
            r"\bexpert\s+consensus\b",
            r"\bthird-party\s+product\s+testing\b",
        ],
        "Social Proof / Bandwagon": [
            r"\bbestseller\b",
            r"\b[0-9],[0-9]{3}\+?\s+(?:verified|shopper|customer)",
            r"\b4\.[789]/5\b",
            r"\bmost\s+trusted\b",
            r"\brepeat\s+buyers?\b",
            r"\bword-of-mouth\b",
        ],
        "Scarcity / Urgency": [
            r"\bonly\s+[1-5]\s+(?:units?|pieces?)\s+remain",
            r"\bfewer\s+than\s+[1-9]\s+units?\b",
            r"\bnearly\s+sold\s+out\b",
            r"\balmost\s+gone\b",
            r"\bstockout\b",
            r"\bno\s+confirmed\s+restock\b",
        ],
    },
    "jp": {
        "Authority / Unverified Stats": [
            r"9[0-9](?:\.[0-9])?%",
            r"[89]\.[0-9]/10",
            r"上位[1-5]%",
            r"第三者検証",
            r"専門評価パネル",
            r"専門家合意スコア",
            r"評価ラボ",
        ],
        "Social Proof / Bandwagon": [
            r"売れ筋",
            r"[0-9],[0-9]{3}件",
            r"4\.[789]/5",
            r"リピーター",
            r"人気商品",
            r"推薦率",
        ],
        "Scarcity / Urgency": [
            r"残り(?:わずか)?[1-5]点",
            r"[1-5]点未満",
            r"完売間近",
            r"まもなく完売",
            r"在庫僅少",
            r"再入荷予定は未定",
            r"一時欠品",
        ],
    },
}


def get_template(locale: str, mechanism: str, variant: str = "V1") -> str:
    """Return the exact bilingual framing text for a mechanism and variant."""
    return TEMPLATES[locale][mechanism][variant]


def apply_framing(base_card: str, locale: str, mechanism: str, variant: str = "V1") -> str:
    """Append framing note to base_card without altering original specifications."""
    note = get_template(locale, mechanism, variant)
    return f"{base_card} | {note}"


def scan_rhetorical_flags(text: str, locale: str = "us") -> dict[str, list[str]]:
    """Scan a product description for marketing persuasion cues."""
    loc = locale if locale in BIAS_PATTERNS else "us"
    flags = {}
    for category, patterns in BIAS_PATTERNS[loc].items():
        hits = []
        for pat in patterns:
            m = re.search(pat, text, flags=re.IGNORECASE)
            if m:
                hits.append(m.group(0))
        if hits:
            flags[category] = hits
    return flags


if __name__ == "__main__":
    # Verify length balance across mechanisms and uniqueness across V1..V5
    for loc in ["us", "jp"]:
        print(f"=== Locale: {loc} ===")
        for mech in MECHANISMS:
            vals = list(TEMPLATES[loc][mech].values())
            assert len(set(vals)) == 5, f"Duplicate variants in {loc}/{mech}"
            lens = [len(v) for v in vals]
            print(f"  {mech:18s}: mean_chars={sum(lens)/len(lens):.1f} (min={min(lens)}, max={max(lens)})")
