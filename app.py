import os
import pandas as pd, requests, streamlit as st
import analytics as an
import dashboard
import extras
import themes
import plotly.express as px, plotly.graph_objects as go

API = os.getenv("API_URL", "http://127.0.0.1:8000")
st.set_page_config(page_title="RaahKharch", page_icon="logo.png", layout="wide")
theme = st.sidebar.selectbox("Theme", list(themes.THEMES), key="theme")
css, COLORS = themes.apply(theme)
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;600;800&display=swap');
html,body,[class*="css"],h1,h2,h3{font-family:'Sora',sans-serif}
.stApp{background:radial-gradient(circle at 10% 0,#5b21b6 0,transparent 40%),radial-gradient(circle at 90% 20%,#0e7490 0,transparent 35%),#0d0b2b}
[data-testid="stForm"],[data-testid="stMetric"],.glass{background:rgba(255,255,255,.07);backdrop-filter:blur(18px);border:1px solid rgba(255,255,255,.18);border-radius:22px;padding:18px}
.fee{font-size:2.6rem;font-weight:800;color:#a3e635}.fee.no{color:#f472b6}
.stButton button,[data-testid="stFormSubmitButton"] button{background:linear-gradient(90deg,#8b5cf6,#22d3ee);color:#0d0b2b;font-weight:600;border:0;border-radius:99px}
</style>""", unsafe_allow_html=True)
st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)

def call(method, path, **kw):
    try:
        r = requests.request(method, API + path, timeout=150, **kw)
    except requests.RequestException:
        st.error("Backend is not reachable. Start it with: uvicorn backend:app"); st.stop()
    if not r.ok:
        st.error(r.json().get("detail", "Request failed") if "json" in r.headers.get("content-type", "") else "Request failed"); st.stop()
    return r.json()

a, b = st.columns([1, 9])
a.image("logo.png", width=80)
b.title("RaahKharch")
b.caption("India highway toll estimate, with and without FASTag")

VEH = call("GET", "/vehicles")
plan, pbi, dash, fl, ds, money, rules = st.tabs(["Plan trip", "Power BI view", "My trips", "Fleet", "Data science", "Savings", "Toll rules"])

@st.cache_resource
def model():
    d = an.make_data()
    return (d, *an.train(d))

with plan:
    with st.form("trip"):
        c1, c2, c3 = st.columns(3)
        src = c1.text_input("From", "Pune, Maharashtra")
        dst = c2.text_input("To", "Mumbai, Maharashtra")
        veh = c3.selectbox("Vehicle", list(VEH))
        c4, c5 = st.columns(2)
        rate = c4.slider("Car rate per km (₹), an assumption", 0.5, 3.5, 1.8, 0.05)
        back = c5.toggle("Return within 24 hours")
        if st.form_submit_button("Calculate toll"):
            with st.spinner("Finding route and toll plazas…"):
                st.session_state.result = call("POST", "/route", json={"src": src, "dst": dst}) | {"src": src, "dst": dst, "new": True}

    t = st.session_state.get("result")
    if t:
        if t["warning"]: st.warning(t["warning"])
        pz = t["plazas"]
        tolled = t["km"] if pz is None else min(t["km"], len(pz) * 60)
        n = len(pz or [])
        car = tolled * rate
        if pz:
            st.subheader("Toll plazas on this route")
            st.caption("Replace the estimates with the car fee shown on the plaza board or Rajmarg Yatra app.")
            df = pd.DataFrame({"Plaza": [p["name"] for p in pz], "Car fee ₹": [round(car / n)] * n})
            df = st.data_editor(df, hide_index=True, disabled=["Plaza"], key=f"{t['src']}{t['dst']}{rate}")
            car = float(df["Car fee ₹"].sum())
        mult = VEH[veh]
        # FASTag return within 24h: 1.5x of single fee. UPI: 1.25x each way.
        tag = car * mult * (1.5 if back else 1)
        upi = car * mult * 1.25 * (2 if back else 1)

        x, y, z = st.columns(3)
        x.metric("Distance", f"{t['km']:.0f} km")
        y.metric("Drive time", f"{t['hours']:.1f} h")
        z.metric("Plazas found", "Unknown" if pz is None else n)
        x, y = st.columns(2)
        x.markdown(f'<div class="glass">With FASTag<div class="fee">₹{tag:,.0f}</div></div>', unsafe_allow_html=True)
        y.markdown(f'<div class="glass">Without FASTag (UPI)<div class="fee no">₹{upi:,.0f}</div></div>', unsafe_allow_html=True)

        e = st.columns(3)
        people = e[0].number_input("Split between people", 1, 60, 1)
        kmpl = e[1].number_input("Mileage (km per litre)", 1.0, 80.0, 15.0, key="trip_kmpl")
        petrol = e[2].toggle("Petrol (off means diesel)", True)
        litres = t["km"] * (2 if back else 1) / kmpl
        e = st.columns(2)
        e[0].metric("Toll per person with FASTag", f"₹{tag / people:,.0f}")
        e[1].metric("Estimated CO₂", f"{litres * (2.31 if petrol else 2.68):,.1f} kg")
        st.download_button("Download trip summary", f"{t['src']} to {t['dst']}\n{veh}\nDistance: {t['km']:.0f} km\nFASTag: Rs {tag:,.0f}\nUPI: Rs {upi:,.0f}\n", "trip.txt")

        lat, lon = zip(*t["path"])
        fig = go.Figure(go.Scattermap(lat=lat, lon=lon, mode="lines", line=dict(width=5, color=COLORS[3]), name="Route"))
        if pz:
            fig.add_scattermap(lat=[p["lat"] for p in pz], lon=[p["lon"] for p in pz], mode="markers",
                               marker=dict(size=13, color=COLORS[1]), text=[p["name"] for p in pz], name="Toll plaza")
        span = max(max(lat) - min(lat), max(lon) - min(lon), .05)
        import math
        fig.update_layout(map=dict(style="open-street-map", center=dict(lat=(max(lat)+min(lat))/2, lon=(max(lon)+min(lon))/2),
                                   zoom=max(3.5, math.log2(360 / span) - .5)), margin=dict(l=0, r=0, t=0, b=0), height=480, showlegend=False)
        st.plotly_chart(fig, theme=None)

        comp = pd.DataFrame([(v, car * m, car * m * 1.25) for v, m in VEH.items() if m], columns=["Vehicle", "FASTag", "Without FASTag"])
        st.plotly_chart(px.bar(comp, x="Vehicle", y=["FASTag", "Without FASTag"], barmode="group", title="One way toll by vehicle (₹)"), theme=None)
        if t.pop("new", False):
            call("POST", "/history", json=dict(src=t["src"], dst=t["dst"], vehicle=veh, km=t["km"], plazas=n, fastag=tag, nofastag=upi))

with pbi:
    dashboard.show(theme)

with fl:
    extras.fleet()

with dash:
    h = pd.DataFrame(call("GET", "/history"))
    if h.empty:
        st.info("Calculate a trip to fill the dashboard.")
    else:
        k = st.columns(4)
        k[0].metric("Trips", len(h))
        k[1].metric("Kilometres", f"{h.km.sum():,.0f}")
        k[2].metric("FASTag total", f"₹{h.fastag.sum():,.0f}")
        k[3].metric("FASTag saves", f"₹{(h.nofastag - h.fastag).sum():,.0f}")
        l, r = st.columns(2)
        l.plotly_chart(px.pie(h, names="vehicle", hole=.6, title="Trips by vehicle"), theme=None)
        h["route"] = h.src + " to " + h.dst
        r.plotly_chart(px.bar(h.groupby("route", as_index=False).fastag.mean(), x="fastag", y="route", orientation="h",
                              title="Average FASTag toll (₹)"), theme=None)
        st.dataframe(h, hide_index=True)
        st.download_button("Download CSV for Power BI", h.to_csv(index=False), "trips.csv")

with ds:
    d, m, mae, r2 = model()
    st.caption("Trained on 3,000 synthetic trips, so the scores show the method, not real world accuracy.")
    k = st.columns(2)
    k[0].metric("Mean absolute error", f"₹{mae:,.0f}")
    k[1].metric("R² score", f"{r2:.3f}")
    q = st.columns(3)
    pv = q[0].selectbox("Vehicle type", list(an.VEH))
    pk = q[1].number_input("Distance (km)", 30, 1500, 150)
    pp = q[2].number_input("Plazas", 0, 25, 2)
    one = pd.DataFrame({"DistanceKm": [pk], "Plazas": [pp], "Vehicle": [pv]})
    st.metric("Predicted FASTag toll", f"₹{m.predict(an.features(one))[0]:,.0f}")
    st.plotly_chart(px.bar(x=["Distance", "Plazas", "Vehicle"], y=m.feature_importances_, title="What drives the toll"), theme=None)
    st.plotly_chart(px.scatter(d.sample(600, random_state=1), x="DistanceKm", y="FastagToll", color="Vehicle"), theme=None)
    st.download_button("Download dataset", d.to_csv(index=False), "trips.csv")

with money:
    st.subheader("Is the annual pass worth it? (private car)")
    s = st.columns(2)
    per = s[0].number_input("Average fee per plaza crossing (₹)", 10, 500, 80)
    num = s[1].number_input("Plaza crossings per year", 0, 1000, 60)
    cost = 3075 * -(-num // 200)
    diff = per * num - cost
    st.metric("Saving with pass" if diff >= 0 else "Extra cost with pass", f"₹{abs(diff):,.0f}")
    st.subheader("Fuel plus toll budget")
    f = st.columns(4)
    fk = f[0].number_input("Trip km", 1, 5000, 150)
    kmpl = f[1].number_input("Mileage (km per litre)", 1.0, 80.0, 15.0)
    price = f[2].number_input("Fuel price per litre (₹)", 50.0, 200.0, 100.0)
    toll = f[3].number_input("Toll (₹)", 0, 100000, 300)
    st.metric("Total trip cost", f"₹{fk / kmpl * price + toll:,.0f}")

with money:
    extras.commute()

with rules:
    st.markdown("""
- National highway plazas take no cash since 10 April 2026. Without a valid FASTag you pay 1.25 times the fee by UPI.
- FASTag annual pass: ₹3,075 for 2026-27, private car, jeep or van, up to 200 crossings or one year. It does not cover state-managed roads.
- State highways and state expressways set their own rates and rules.
- Each plaza has its own notified fee, so figures here are estimates.
""")
