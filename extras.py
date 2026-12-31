"""Fleet estimate, commute planner, insights and the Power BI project download."""
import io, pathlib, zipfile
import pandas as pd
import streamlit as st
import analytics as an
import themes

def dashboard_zip(theme):
    buf = io.BytesIO()
    root = pathlib.Path("powerbi/dashboard")
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for p in root.rglob("*"):
            if p.is_file() and ".pbi" not in p.parts:  # skip Power BI's local cache
                z.write(p, p.relative_to(root).as_posix())
        z.writestr("theme.json", themes.powerbi_json(theme))
        z.write("powerbi/logo.png", "logo.png")
    return buf.getvalue()

def insights(d):
    by = d.groupby("Vehicle").FastagToll.sum()
    month = d.groupby(d.Date.dt.strftime("%B")).FastagToll.sum()
    st.subheader("Key insights")
    st.markdown(f"- **{by.idxmax()}** pays the most: {by.max() / by.sum():.0%} of all toll.\n"
                f"- Busiest month by toll is **{month.idxmax()}**.\n"
                f"- FASTag saves ₹{(d.UpiToll - d.FastagToll).mean():,.0f} on an average trip.")

def fleet():
    st.subheader("Fleet toll estimate")
    sample = "Vehicle,DistanceKm,TripsPerMonth\nCar,150,20\nBus/Truck,600,8\n"
    st.download_button("Download sample CSV", sample, "fleet_sample.csv")
    up = st.file_uploader("Upload your fleet CSV", type="csv", key="fleet_file")
    rate = st.number_input("Car rate per km (₹)", 0.5, 3.5, 1.8, key="fleet_rate")
    if not up:
        return
    try:
        d = pd.read_csv(up)
        d["DistanceKm"] = pd.to_numeric(d.DistanceKm)
        d["TripsPerMonth"] = pd.to_numeric(d.TripsPerMonth)
        factor = d.Vehicle.map(an.VEH)
    except (ValueError, AttributeError, KeyError):
        st.error("The file needs Vehicle, DistanceKm and TripsPerMonth columns, with numbers in the last two.")
        return
    if factor.isna().any() or d[["DistanceKm", "TripsPerMonth"]].isna().any().any():
        st.error("Fill every cell. Vehicle must be one of: " + ", ".join(an.VEH))
        return
    d["MonthlyFastag"] = (d.DistanceKm * rate * factor * d.TripsPerMonth).round()
    st.metric("Fleet toll per month with FASTag", f"₹{d.MonthlyFastag.sum():,.0f}")
    st.caption("Assumes the whole distance is tolled.")
    st.dataframe(d, hide_index=True)
    st.download_button("Download fleet estimate", d.to_csv(index=False), "fleet_estimate.csv")

def commute():
    st.subheader("Monthly commute planner")
    c = st.columns(3)
    fee = c[0].number_input("One way toll with FASTag (₹)", 0, 20000, 100, key="com_fee")
    days = c[1].number_input("Travel days per month", 1, 31, 22, key="com_days")
    both = c[2].toggle("Return the same day", True, key="com_ret")
    month = fee * (1.5 if both else 1) * days
    k = st.columns(2)
    k[0].metric("Toll per month", f"₹{month:,.0f}")
    k[1].metric("Toll per year", f"₹{month * 12:,.0f}")
