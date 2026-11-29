# SafeCHRIST

Real-time campus safety and facility incident dashboard for CHRIST University, built with Streamlit, Pandas, NumPy and Plotly.

Students submit anonymous incident reports. The dashboard updates with live counts, a hotspot map, category and time-of-day analysis, and resolution tracking.

## Features

- Live summary: active incidents, active accidents, reports today, average resolution time
- Hotspot map with K-Means risk zones ranked by severity
- Peak-hour detection using mean + z standard deviations
- Category, weekday-by-hour, daily trend and location views
- Resolution time against a target, and a list of facility issues
- Anonymous report form that writes to `incidents.csv`
- Filters by period, category and severity

## Run

```
pip install -r requirements.txt
streamlit run app.py
```

Sample data is generated into `incidents.csv` on the first run. Delete the file to reset it.

## Deploy

1. Push this folder to a public GitHub repository with `app.py` at the root.
2. On share.streamlit.io, create a new app and select the repository, branch and `app.py`.

Reports added on Streamlit Community Cloud are lost when the app restarts.

## Files

- `app.py`: interface and charts
- `data.py`: constants, sample data generator, reading and writing reports
- `analytics.py`: K-Means and peak detection
- `incidents.csv`: data store
- `.streamlit/config.toml`: dark theme (keep it with `app.py`)
