"""Power BI style view of the same data used by the .pbip report."""
import pandas as pd
import plotly.express as px
import streamlit as st
import extras

def show(theme):
    d = pd.read_csv("powerbi/trips.csv", parse_dates=["Date"])
    f = st.columns(3)
    veh = f[0].multiselect("Vehicles", sorted(d.Vehicle.unique()), key="pb_veh")
    months = f[1].slider("Months", 1, 12, (1, 12), key="pb_months")
    dist = f[2].slider("Distance (km)", 0, 1500, (0, 1500), key="pb_km")
    d = d[d.Date.dt.month.between(*months) & d.DistanceKm.between(*dist)]
    if veh:
        d = d[d.Vehicle.isin(veh)]
    if d.empty:
        st.info("No trips match these filters. Widen a filter to see charts.")
        return
    k = st.columns(4)
    k[0].metric("Total trips", f"{len(d):,}")
    k[1].metric("FASTag toll", f"₹{d.FastagToll.sum()/1e5:,.1f} L")
    k[2].metric("UPI toll", f"₹{d.UpiToll.sum()/1e5:,.1f} L")
    k[3].metric("FASTag saving", f"₹{(d.UpiToll - d.FastagToll).sum()/1e5:,.1f} L")
    by = d.groupby("Vehicle", as_index=False).agg(Toll=("FastagToll", "sum"), Trips=("TripID", "count"), Km=("DistanceKm", "sum"))
    month = d.groupby(d.Date.dt.month)[["FastagToll", "UpiToll"]].sum().reset_index()
    a, b = st.columns(2)
    a.plotly_chart(px.bar(by, x="Vehicle", y="Toll", color="Vehicle", title="FASTag toll by vehicle"), theme=None)
    b.plotly_chart(px.pie(by, names="Vehicle", values="Trips", hole=.6, title="Trips by vehicle"), theme=None)
    st.plotly_chart(px.line(month, x="Date", y=["FastagToll", "UpiToll"], markers=True, title="Monthly toll",
                            labels={"Date": "Month"}), theme=None)
    a, b = st.columns(2)
    a.plotly_chart(px.histogram(d, x="DistanceKm", nbins=30, title="Trip distances"), theme=None)
    by["Toll per km"] = (by.Toll / by.Km).round(2)
    b.plotly_chart(px.bar(by, x="Toll per km", y="Vehicle", orientation="h", title="Toll per km (₹)"), theme=None)
    st.dataframe(by, hide_index=True)
    extras.insights(d)
    st.download_button("Download filtered data", d.to_csv(index=False), "filtered_trips.csv")
    st.subheader("Power BI Desktop")
    st.download_button("Download Power BI dashboard", extras.dashboard_zip(theme), "RaahKharch_dashboard.zip", "application/zip")
    st.caption("Unzip, open RaahKharch.pbip and click Refresh. For these colours, import theme.json from View, Themes.")
