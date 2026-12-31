# RaahKharch
India toll estimator: FastAPI + SQLite backend, Streamlit dashboard. No Google API, no keys, no paid services.

## Run
    pip install -r requirements.txt
    uvicorn backend:app            # terminal 1
    streamlit run app.py           # terminal 2
API docs: http://127.0.0.1:8000/docs

## How the fee is worked out
- Route: OSRM. Place search: Nominatim. Plazas: OpenStreetMap toll booths via Overpass.
- Estimate = min(route km, plazas x 60) x car rate x vehicle factor. You can edit each plaza's car fee.
- Without FASTag = 1.25x (UPI). Return within 24 h with FASTag = 1.5x of one way.

## Limits
Estimates only. OSM may miss or add plazas. The free public servers are for light use, not heavy production traffic.

## Data science and Power BI
`python analytics.py` rebuilds powerbi/*.csv. Follow powerbi/GUIDE.md. The data is synthetic.
- Power BI view tab and sidebar themes. Matching Power BI themes are in powerbi/themes/.
