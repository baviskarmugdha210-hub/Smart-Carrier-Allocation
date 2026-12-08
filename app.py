'''
# Project Name : Smart Carrier Allocation
# Use Case     : 4 – Smart Carrier Allocation for Outbound Freight
# Company      : Crevavi Technologies
# Author       : Mugdha Sunil Baviskar
# Date         : 23-11-2026
# Technologies : Python, Streamlit, Pandas, NumPy, CSV
# Description  : Allocates outbound shipments to carriers using a cost model that combines freight cost with expected late-delivery cost, within each carrier's monthly capacity.
'''
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

st.set_page_config(page_title="Smart Carrier Allocation", page_icon="🚚", layout="wide")

st.markdown("""
<style>
.stApp {background:#F2F3F0;color:#263238}
.block-container {padding:1.2rem 2rem;max-width:1450px}
header[data-testid="stHeader"] {background:transparent}
section[data-testid="stSidebar"] {background:#263B3A}
section[data-testid="stSidebar"] * {color:#F4F5F0 !important}
section[data-testid="stSidebar"] hr {border-color:#526765}
h1,h2,h3,h4 {color:#263B3A !important}
p,label,.stMarkdown,.stCaption {color:#52615E}
div[data-testid="stMetric"] {
    background:#FFFFFF;border:1px solid #E0E5DF;
    padding:13px;border-radius:10px
}
div[data-testid="stMetricLabel"] {color:#687873 !important}
div[data-testid="stMetricValue"] {color:#263B3A !important}
div[data-testid="stVerticalBlockBorderWrapper"] {
    background:#FFFFFF;border:1px solid #E0E5DF;border-radius:11px
}
div[data-testid="stDataFrame"] {background:#FFFFFF;border-radius:9px}
.stButton button,.stDownloadButton button {
    background:#34766C;color:white;border:0;border-radius:7px
}
.stButton button:hover,.stDownloadButton button:hover {
    background:#285D55;color:white
}
.stSelectbox label,.stMultiSelect label,.stTextInput label {
    color:#40534E !important
}
.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"],
.stTextInput input {background:white;color:#263B3A}
footer {visibility:hidden}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data():
    s = pd.read_csv("data/shipments.csv", parse_dates=["shipment_date"])
    c = pd.read_csv("data/carriers.csv")
    cap = pd.read_csv("data/carrier_capacity.csv")
    s["month"] = s["month"].astype(str)
    cap["month"] = cap["month"].astype(str)
    return s, c, cap


shipments, carriers, capacity = load_data()

st.sidebar.markdown("## 🚚 FREIGHT INSIGHTS")
st.sidebar.caption("Smart Carrier Allocation")
st.sidebar.divider()
page = st.sidebar.radio("PAGES", [
    "Overview", "Carrier Performance", "Smart Allocation", "Shipments"
])


def heading(title, subtitle):
    st.markdown(f"<h2 style='margin:0'>{title}</h2>"
                f"<p style='color:#687873;margin:3px 0 18px'>{subtitle}</p>",
                unsafe_allow_html=True)


def filters(df, key):
    a, b = st.columns(2)
    with a:
        regions = st.multiselect("Region", sorted(df.region.dropna().unique()), key=key+"r")
    with b:
        names = st.multiselect("Carrier", sorted(df.current_carrier.dropna().unique()), key=key+"c")
    if regions:
        df = df[df.region.isin(regions)]
    if names:
        df = df[df.current_carrier.isin(names)]
    return df


def table(df, height=300):
    st.dataframe(df, use_container_width=True, hide_index=True, height=height)


def style(ax):
    ax.set_facecolor("white")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color("#DFE5E0")
    ax.tick_params(colors="#52615E", labelsize=8)
    ax.grid(axis="x", color="#E9EDE9")
    ax.set_axisbelow(True)


@st.cache_data(show_spinner=False)
def allocate(data, carrier_data, capacity_data):
    remaining = capacity_data.set_index(
        ["month", "carrier"]
    )["monthly_capacity"].to_dict()

    names = carrier_data.carrier.to_numpy()
    rates = carrier_data.cost_per_km.to_numpy()
    fees = carrier_data.fixed_fee.to_numpy()
    risks = carrier_data.late_probability.to_numpy()
    results = []

    for month, group in data.groupby("month", sort=True):
        for row in group.sort_values("late_penalty", ascending=False).itertuples():
            costs = row.distance_km * rates + fees + risks * row.late_penalty
            available = np.array([remaining.get((month, n), 0) > 0 for n in names])

            if available.any():
                idx = np.argmin(np.where(available, costs, np.inf))
                chosen, estimated = names[idx], float(costs[idx])
                remaining[(month, chosen)] -= 1
            else:
                chosen, estimated = row.current_carrier, row.freight_cost

            results.append((
                row.shipment_id, month, row.region, row.current_carrier,
                chosen, row.freight_cost, estimated, row.freight_cost-estimated
            ))

    return pd.DataFrame(results, columns=[
        "Shipment ID", "Month", "Region", "Current Carrier",
        "Recommended Carrier", "Current Cost", "Estimated Cost", "Savings"
    ])


if page == "Overview":
    heading("Operations Overview", "A clear view of shipment activity and delivery performance")
    df = filters(shipments.copy(), "ov")
    total = len(df)
    delayed = int(df.late_delivery.sum())
    rate = delayed / total * 100 if total else 0

    cols = st.columns(4)
    for col, label, value in zip(cols,
        ["Total Shipments", "On-Time Rate", "Delayed Shipments", "Freight Cost"],
        [f"{total:,}", f"{100-rate:.1f}%", f"{delayed:,}", f"₹{df.freight_cost.sum():,.0f}"]):
        col.metric(label, value)

    left, right = st.columns([1, 1.15])
    with left:
        with st.container(border=True):
            st.markdown("**Delivery Status**")
            if total:
                st.progress((total-delayed)/total)
                st.caption(f"On time · {total-delayed:,} shipments")
                st.progress(delayed/total)
                st.caption(f"Delayed · {delayed:,} shipments")
            else:
                st.info("No matching shipments.")

    with right:
        with st.container(border=True):
            st.markdown("**Regional Shipment Volume**")
            if total:
                p = df.region.value_counts().sort_values()
                fig, ax = plt.subplots(figsize=(5, 2.5))
                ax.barh(p.index, p.values, color="#54877D", height=.5)
                style(ax)
                fig.tight_layout()
                st.pyplot(fig)
                plt.close(fig)

    with st.container(border=True):
        st.markdown("**Carrier Distribution**")
        if total:
            p = df.current_carrier.value_counts().sort_values()
            fig, ax = plt.subplots(figsize=(7, 2.2))
            ax.barh(p.index, p.values, color="#54877D", height=.5)
            style(ax)
            fig.tight_layout()
            st.pyplot(fig)
            plt.close(fig)


elif page == "Carrier Performance":
    heading("Carrier Performance", "Compare reliability, cost and available monthly capacity")
    df = filters(shipments.copy(), "cp")

    if df.empty:
        st.warning("No matching shipments.")
    else:
        comp = df.groupby("current_carrier").agg(
            Shipments=("shipment_id", "count"),
            Delayed=("late_delivery", "sum"),
            Avg_Cost=("freight_cost", "mean"),
            Avg_Delay=("delay_days", "mean")
        ).reset_index()
        comp["On_Time_Rate"] = (
            (comp.Shipments-comp.Delayed)/comp.Shipments*100
        ).round(1)

        table(comp.round(2).rename(columns={"current_carrier": "Carrier"}))

        left, right = st.columns(2)
        for col, label, field, color in [
            (left, "On-Time Rate", "On_Time_Rate", "#54877D"),
            (right, "Average Freight Cost", "Avg_Cost", "#71868B")
        ]:
            with col:
                with st.container(border=True):
                    st.markdown(f"**{label}**")
                    p = comp.sort_values(field)
                    fig, ax = plt.subplots(figsize=(4.5, 2.5))
                    ax.barh(p.current_carrier, p[field], color=color, height=.5)
                    style(ax)
                    fig.tight_layout()
                    st.pyplot(fig)
                    plt.close(fig)

        with st.container(border=True):
            st.markdown("**Monthly Carrier Capacity**")
            table(capacity.pivot(index="carrier", columns="month",
                                 values="monthly_capacity").fillna(0), 240)


elif page == "Smart Allocation":
    heading("Smart Allocation", "Find suitable carriers while respecting monthly capacity")
    df = filters(shipments.copy(), "al")

    if df.empty:
        st.warning("No matching shipments.")
    else:
        with st.spinner("Evaluating carrier options..."):
            result = allocate(df, carriers, capacity)

        changed = (result["Current Carrier"] != result["Recommended Carrier"]).sum()
        a, b, c = st.columns(3)
        a.metric("Shipments Evaluated", f"{len(result):,}")
        b.metric("Carrier Changes", f"{changed:,}")
        c.metric("Estimated Savings", f"₹{result.Savings.sum():,.0f}")

        left, right = st.columns([.9, 1.1])
        with left:
            with st.container(border=True):
                st.markdown("**Allocation Summary**")
                st.metric("Average Savings", f"₹{result.Savings.mean():,.0f}")
                st.metric("Unchanged Assignments", f"{len(result)-changed:,}")
                st.caption("Recommendations consider cost, delay risk and capacity.")

        with right:
            with st.container(border=True):
                st.markdown("**Recommended Carrier Mix**")
                p = result["Recommended Carrier"].value_counts().sort_values()
                fig, ax = plt.subplots(figsize=(4.5, 2.5))
                ax.barh(p.index, p.values, color="#54877D", height=.5)
                style(ax)
                fig.tight_layout()
                st.pyplot(fig)
                plt.close(fig)

        with st.container(border=True):
            st.markdown("**Allocation Recommendations**")
            table(result.round(2).head(40), 280)
            st.caption(f"Showing 40 of {len(result):,} shipments. Download the full report below.")

        st.download_button("Download Full Allocation Report",
            result.to_csv(index=False).encode("utf-8"),
            "carrier_allocation_report.csv", "text/csv")
        st.caption("Uses a greedy capacity-constrained allocation method; results are not guaranteed globally optimal.")


elif page == "Shipments":
    heading("Shipment Explorer", "Search and review individual shipment records")
    df = filters(shipments.copy(), "se")
    search = st.text_input("Search shipment ID, origin or destination")

    if search:
        mask = (
            df.shipment_id.astype(str).str.contains(search, case=False, na=False)
            | df.origin.astype(str).str.contains(search, case=False, na=False)
            | df.destination.astype(str).str.contains(search, case=False, na=False)
        )
        df = df[mask]

    table(df[["shipment_id", "shipment_date", "region", "origin", "destination",
              "current_carrier", "freight_cost", "late_delivery", "delay_days"]])

    if not df.empty:
        selected = st.selectbox("Shipment Details", df.shipment_id.tolist())
        row = df[df.shipment_id == selected].iloc[0]
        a, b, c = st.columns(3)
        a.metric("Carrier", row.current_carrier)
        b.metric("Freight Cost", f"₹{row.freight_cost:,.0f}")
        c.metric("Delay", f"{row.delay_days} days")
