import base64
from datetime import date, datetime, timedelta
from html import escape
import json
import logging
import os
from pathlib import Path
from zoneinfo import ZoneInfo

import streamlit as st

from rainfall import weather
from rainfall.explain import top_drivers
from rainfall.model import load_pipeline, predict, trained_locations
from rainfall.observations import ATMOSPHERE, FIELDS, MOISTURE, TEMPERATURE, WIND, build_features
from rainfall.station_map import map_forecast, render_station_map


ROOT = Path(__file__).resolve().parent
MODEL_PATH = Path(os.environ.get("RAINFALL_MODEL_PATH", str(ROOT / "Nepal_Rainfall_XGBoost_Model.pkl")))
TODAY = datetime.now(ZoneInfo("Asia/Kathmandu")).date()
logger = logging.getLogger(__name__)

ASSETS = ROOT / "assets"
NOTEBOOK = "https://www.kaggle.com/code/bashcode223/rainfall-prediction-nepal-rf-ann-xgb"

st.set_page_config(page_title="Monsoon: Nepal rainfall forecasting", page_icon=":material/rainy:", layout="wide", initial_sidebar_state="collapsed")


def image_url(path):
    mime = "svg+xml" if path.suffix == ".svg" else "webp"
    return f"data:image/{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def render_styles():
    # Serve the local Tabler icons as masks so they inherit text and focus colors.
    icons = list((ASSETS / "icons").glob("*.svg")) + [ASSETS / f"{name}.svg" for name in ("cloud", "sun", "rain")]
    masks = "".join(f'--icon-{path.stem}:url("{image_url(path)}");' for path in icons)
    st.html(f"<style>:root{{{masks}}}{(ASSETS / 'style.css').read_text()}</style>")


@st.cache_resource
def get_model(path: str, modified_at: int):
    pipeline = load_pipeline(Path(path))
    return pipeline, trained_locations(pipeline)


def reset_observations():
    for field in FIELDS:
        st.session_state[field.name] = field.default
    st.session_state["observed_on"] = TODAY
    st.session_state.pop("imported", None)
    st.session_state.pop("forecast", None)


def fill_from_open_meteo():
    location, day = st.session_state.get("location"), st.session_state.get("observed_on", TODAY)
    try:
        values = weather.fetch_day(location, day)
    except weather.WeatherUnavailable as error:
        st.session_state["autofill_error"] = str(error)
        return
    st.session_state.update(values)
    st.session_state.pop("forecast", None)
    st.session_state["imported"] = (location, day, values)
    st.session_state["just_filled"] = True


def observation_note(location, day):
    imported = st.session_state.get("imported")
    if imported and imported[:2] != (location, day):
        station, when, _ = imported
        return f"Imported for {escape(station)} on {when:%d %b %Y}. Refill for the new selection."
    if imported:
        if any(st.session_state.get(key) != value for key, value in imported[2].items()):
            return "Edited Open-Meteo readings. Times are local to Nepal."
        return "Readings from Open-Meteo. Times are local to Nepal."
    if all(st.session_state.get(field.name, field.default) == field.default for field in FIELDS):
        return "Example readings. Use 9 AM and 3 PM values in Nepal time."
    return "Use 9 AM and 3 PM readings in Nepal time and the full day’s rainfall."


def render_fields(fields):
    for start in range(0, len(fields), 2):
        for column, field in zip(st.columns(2), fields[start:start + 2]):
            with column:
                name, unit = field.label.split(" · ")
                st.number_input(
                    f"{name} ({unit})", min_value=field.minimum, max_value=field.maximum,
                    value=field.default, step=field.step, key=field.name,
                    format="%.0f" if field.step == 1 else "%.1f",
                )


def icon(name):
    return f'<span class="symbol" style="--icon:var(--icon-{name})" aria-hidden="true"></span>'


def render_forecast(saved, observed_on, location):
    forecast_on = observed_on + timedelta(days=1)
    loc_display = escape(location) if location else "Nepal"
    if saved:
        forecast = saved["result"]
        percent = forecast.probability * 100
        title = "Rain expected" if forecast.rain else "Rain unlikely"
        icon_name = "rain" if forecast.rain else "sun"
        content = f"""
            <div class="result-heading">{icon(icon_name)}<h3>{title}</h3></div>
            <div class="chance"><strong class="probability">{percent:.1f}%</strong> chance of rain</div>
            <div class="probability-track" role="meter" aria-label="Probability of rain"
                 aria-valuemin="0" aria-valuemax="100" aria-valuenow="{percent:.1f}">
                <div style="width:{percent:.3f}%"></div>
            </div>
        """
    else:
        content = f"""
            <div class="result-heading">{icon('cloud')}<h3>No forecast yet</h3></div>
            <p>Generate a forecast to see the rain probability.</p>
        """
    backdrop = ASSETS / "himalayan-sky.webp"
    scenery = f'<img class="forecast-landscape" src="{image_url(backdrop)}" alt="">' if backdrop.exists() else ""
    st.html(f"""
        <section class="forecast-card" id="forecast-card" aria-live="polite">
            {scenery}
            <div class="forecast-place">
                <span>Next-day forecast</span><h2>{loc_display}</h2>
                <p>{forecast_on:%A, %d %B %Y}</p>
            </div>
            <div class="forecast-result">{content}</div>
            <div class="forecast-foot"><span>{icon('droplet')} Rainfall threshold</span><strong>Above 1 mm</strong></div>
        </section>
    """)


def render_navigation(has_stations):
    stations_link = '<a href="#stations">Stations</a>' if has_stations else ""
    st.html(f"""
        <header class="site-header" id="top">
            <a class="brand" href="#top">{icon('cloud')}Monsoon</a>
            <nav aria-label="Main navigation">
                <a href="#observations">Forecast</a>
                {stations_link}
            </nav>
            <a class="notebook" href="{NOTEBOOK}" target="_blank" rel="noopener">
                {icon('book-2')}Kaggle notebook{icon('arrow-up-right')}
            </a>
            <button id="theme-switch" type="button" aria-label="Switch to dark mode">
                <span class="symbol" aria-hidden="true"></span>
            </button>
        </header>
        <script>{(ASSETS / "theme.js").read_text()}</script>
    """, unsafe_allow_javascript=True)


def main():
    render_styles()
    pipeline, locations, model_error = None, (), None
    model_version = None
    try:
        model_version = (str(MODEL_PATH), MODEL_PATH.stat().st_mtime_ns)
        pipeline, locations = get_model(*model_version)
    except FileNotFoundError:
        model_error = "The saved model is missing. Place Nepal_Rainfall_XGBoost_Model.pkl beside app.py."
    except Exception:
        logger.exception("Could not load rainfall pipeline")
        model_error = "The model could not be loaded. Check that it is the full pipeline and that package versions match its training environment."

    render_navigation(bool(locations))
    if model_error:
        st.warning(model_error)

    with st.container(key="workspace"):
        inputs, output = st.columns([1.25, 1], gap="large")
    with inputs:
        with st.container(key="observations"):
            st.html('<h1 id="observations">Rainfall forecast</h1>')
            station_col, date_col = st.columns(2)
            with station_col:
                location = st.selectbox(
                    "Weather station", locations,
                    index=locations.index("Kathmandu") if "Kathmandu" in locations else (0 if locations else None),
                    placeholder="No trained stations available", disabled=not locations, key="location",
                )
            with date_col:
                observed_on = st.date_input("Observation date", value=TODAY, min_value=date(2010, 1, 1), max_value=TODAY, key="observed_on")
            with st.container(key="readings_heading", horizontal=True, vertical_alignment="center"):
                st.html('<h2>Weather observations</h2>')
                st.button("Fill from Open-Meteo", key="autofill", on_click=fill_from_open_meteo, disabled=not locations)
            error = st.session_state.pop("autofill_error", None)
            if error:
                st.error(error)
            with st.container(key="readings"):
                temp_tab, moisture_tab, wind_tab, air_tab = st.tabs(["Temperature", "Moisture", "Wind", "Pressure"])
                with temp_tab:
                    render_fields(TEMPERATURE)
                with moisture_tab:
                    render_fields(MOISTURE)
                with wind_tab:
                    render_fields(WIND)
                with air_tab:
                    render_fields(ATMOSPHERE)
            if st.session_state.pop("just_filled", False):
                st.success(f"Filled from Open-Meteo for {location} on {observed_on:%d %b %Y}.")
            else:
                st.html(f'<div class="input-note">{icon("info-circle")}<span>{observation_note(location, observed_on)}</span></div>')
            values = {field.name: st.session_state[field.name] for field in FIELDS}
            features, input_error = None, None
            if location:
                try:
                    features = build_features(observed_on, location, values)
                except ValueError as exc:
                    input_error = str(exc)
                    st.error(input_error)
            action, reset = st.columns([2, 1])
            with action:
                submitted = st.button("Generate forecast", key="generate", type="primary", width="stretch", disabled=pipeline is None or features is None)
            with reset:
                st.button("Reset values", key="reset", on_click=reset_observations, width="stretch")

    details = st.container(key="model_details", horizontal=True, vertical_alignment="center")
    with details:
        with st.expander("View model inputs"):
            if features is not None:
                st.dataframe(features.T.rename(columns={0: "Value"}).astype(str), width="stretch", height=310)
            else:
                st.caption(input_error or "Connect a model to select a trained station.")

    fingerprint = features.to_json() if features is not None else None
    if submitted:
        st.session_state.pop("forecast", None)
        try:
            with st.spinner("Calculating forecast…"):
                result = predict(pipeline, features)
            st.session_state["forecast"] = {"result": result, "inputs": fingerprint, "model_version": model_version, "location": location}
        except Exception:
            logger.exception("Rainfall prediction failed")
            with output:
                st.error("Could not generate a forecast. Check the model and its input format, then try again.")

    saved = st.session_state.get("forecast")
    changed = saved is not None and (saved["inputs"] != fingerprint or saved["model_version"] != model_version)
    if changed and features is not None:
        with inputs:
            message = "Observations changed." if saved["inputs"] != fingerprint else "The model changed."
            st.info(f"{message} Generate a new forecast.")
    with output:
        render_forecast(None if changed else saved, observed_on, location)
    if saved and not changed:
        if submitted:
            # On small screens the result sits below the button. Only scroll on explicit submission.
            st.html("""
                <script>
                  if (matchMedia("(max-width: 920px)").matches) {
                    requestAnimationFrame(() => {
                      document.getElementById("forecast-card")?.scrollIntoView({block: "nearest"});
                    });
                  }
                </script>
            """, unsafe_allow_javascript=True)
        report = {
            "location": location, "observed_on": observed_on.isoformat(),
            "forecast_for": (observed_on + timedelta(days=1)).isoformat(),
            "rain_tomorrow": saved["result"].rain,
            "rain_probability": saved["result"].probability,
            "model": MODEL_PATH.name,
            "observations": features.iloc[0].to_dict(),
        }
        with details:
            st.download_button(
                "Download forecast (JSON)", json.dumps(report, indent=2),
                file_name=f"rainfall-{observed_on.isoformat()}.json", mime="application/json",
                on_click="ignore",
            )
        try:
            drivers = top_drivers(pipeline, features)
        except Exception:
            logger.exception("Could not explain forecast")
            drivers = []
        if drivers:
            scale = max(abs(d.push) for d in drivers) or 1.0
            rows = "".join(
                f'<li><div class="driver-head"><strong>{escape(d.label)}</strong><span>{escape(d.value)}</span></div>'
                f'<div class="driver-bar {"up" if d.push > 0 else "down"}"><i style="width:{abs(d.push) / scale * 50:.1f}%"></i></div>'
                f'<small>{"Raises" if d.push > 0 else "Lowers"} the chance of rain</small></li>'
                for d in drivers
            )
            st.html(f"""
                <section class="drivers"><h3>Key influences</h3>
                <ul>{rows}</ul>
                </section>
            """)

    if locations:
        with st.container(key="stations"):
            st.html(f'<h2 id="stations">{icon("map")}Weather stations</h2>')
            render_station_map(locations, None if changed else map_forecast(saved, location, fingerprint))
            st.html('<a class="return" href="#observations">Back to forecast ↑</a>')

    st.html(f"""
        <footer class="site-footer">
            <span><strong>Monsoon</strong> / Nepal rainfall forecasting</span>
            <span>Weather data from Open-Meteo · XGBoost model</span>
            <a class="notebook" href="{NOTEBOOK}" target="_blank" rel="noopener">Kaggle notebook{icon('arrow-up-right')}</a>
        </footer>
    """)


if __name__ == "__main__":
    main()

