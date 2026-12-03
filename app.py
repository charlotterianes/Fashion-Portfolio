"""Wardrobe Portfolio Tracker: treat your closet like an investment portfolio."""
from pathlib import Path

import pandas as pd
import streamlit as st

from wardrobe import metrics as m

ROOT = Path(__file__).parent
ITEMS_CSV = ROOT / "data" / "items.csv"
OUTFITS_CSV = ROOT / "data" / "outfits.csv"
IMAGES_DIR = ROOT / "images"

st.set_page_config(page_title="Wardrobe Portfolio", page_icon="👗", layout="wide")


@st.cache_data
def load():
    items = m.load_items(str(ITEMS_CSV))
    outfits = m.load_outfits(str(OUTFITS_CSV))
    return items, outfits


items, outfits = load()
df = m.item_metrics(items, outfits)
summary = m.portfolio_summary(df)

st.title("👗 Wardrobe Portfolio Tracker")
st.caption("Every item is an asset. Every outfit photo is a trade log.")

# ---- sidebar ---------------------------------------------------------------
with st.sidebar:
    st.header("Settings")
    currency = st.text_input("Currency symbol", "$")
    basis_label = st.radio("Allocation based on", ["Current resale value", "Purchase cost"])
    basis = "resale_value" if basis_label.startswith("Current") else "purchase_price"
    threshold = st.slider("Over-concentration threshold", 0.20, 0.80, 0.40, 0.05, format="%.2f")

fmt = lambda x: f"{currency}{x:,.0f}"

tab_overview, tab_items, tab_portfolio, tab_gallery = st.tabs(
    ["Overview", "Items", "Portfolio", "Outfit gallery"]
)

# ---- overview --------------------------------------------------------------
with tab_overview:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Invested", fmt(summary["invested"]))
    c2.metric("Market value", fmt(summary["market_value"]))
    c3.metric("P&L", fmt(summary["pnl"]), f"{summary['return_pct']:.1%}")
    c4.metric("Avg cost per wear", f"{currency}{summary['avg_cost_per_wear']:,.2f}")

    left, right = st.columns(2)
    with left:
        st.subheader("Best cost-per-wear")
        best = df.sort_values("cost_per_wear").head(5)
        st.dataframe(
            best[["name", "category", "total_wears", "cost_per_wear"]],
            hide_index=True,
            column_config={"cost_per_wear": st.column_config.NumberColumn(format=f"{currency}%.2f")},
        )
    with right:
        st.subheader("Biggest losers (P&L)")
        worst = df.sort_values("pnl").head(5)
        st.dataframe(
            worst[["name", "category", "purchase_price", "resale_value", "pnl"]],
            hide_index=True,
        )

    st.subheader("Dead weight: consider selling")
    dw = m.dead_weight(df)
    if dw.empty:
        st.success("Nothing sitting unworn. Nice.")
    else:
        st.dataframe(dw[["name", "category", "days_held", "total_wears", "resale_value"]], hide_index=True)

# ---- items -----------------------------------------------------------------
with tab_items:
    cats = st.multiselect("Category", sorted(df["category"].unique()), default=sorted(df["category"].unique()))
    view = df[df["category"].isin(cats)]
    st.dataframe(
        view[[
            "name", "brand", "category", "purchase_price", "resale_value", "pnl",
            "depreciation_pct", "total_wears", "cost_per_wear", "days_held", "annual_return",
        ]],
        hide_index=True,
        column_config={
            "depreciation_pct": st.column_config.NumberColumn("Depreciation", format="percent"),
            "annual_return": st.column_config.NumberColumn("Annualised return", format="percent"),
            "cost_per_wear": st.column_config.NumberColumn("Cost / wear", format=f"{currency}%.2f"),
        },
    )
    st.scatter_chart(view, x="total_wears", y="purchase_price", color="category", size="resale_value")
    st.caption("Bottom-right (high wears, low price) = great value. Top-left = expensive and unworn.")

# ---- portfolio -------------------------------------------------------------
with tab_portfolio:
    alloc = m.allocation(df, basis)
    flags = m.concentration_flags(alloc, threshold)
    hhi = m.herfindahl(alloc)

    a, b = st.columns([2, 1])
    with a:
        st.subheader("Allocation by category")
        st.bar_chart(alloc["share"])
    with b:
        st.metric("Concentration (HHI)", f"{hhi:.2f}", help="1/n = perfectly diversified, 1.0 = all in one category")
        if flags.empty:
            st.success(f"No category above {threshold:.0%}.")
        for cat, row in flags.iterrows():
            st.warning(f"**{cat}** is {row['share']:.0%} of your portfolio (limit {threshold:.0%}).")
    st.dataframe(alloc, column_config={"share": st.column_config.NumberColumn(format="percent")})

# ---- gallery ---------------------------------------------------------------
with tab_gallery:
    st.subheader("Outfit entries")
    name_by_id = df.set_index("item_id")["name"].to_dict()
    price_by_id = df.set_index("item_id")["cost_per_wear"].to_dict()
    cols = st.columns(3)
    for i, row in outfits.sort_values("date", ascending=False).reset_index(drop=True).iterrows():
        with cols[i % 3]:
            photo = IMAGES_DIR / str(row["photo"])
            if photo.exists():
                st.image(str(photo), use_container_width=True)
            st.markdown(f"**{row['caption']}**  \n{row['date']:%d %b %Y}")
            worn = [name_by_id.get(x, x) for x in row["item_list"]]
            st.caption(" · ".join(worn))
            if row["item_list"]:
                total = sum(price_by_id.get(x, 0) for x in row["item_list"])
                st.caption(f"Combined cost-per-wear today: {currency}{total:,.2f}")
