import streamlit as st
import json
import os
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(BASE_DIR, "live_state.json")
PREF_FILE = os.path.join(BASE_DIR, "user_preferences.json")

st.write("STATE FILE PATH:", STATE_FILE)


st.set_page_config(page_title="Adaptive Visual Comfort System", layout="centered")
st.title("Adaptive Visual Comfort Controller")


st.header("Current System State")

state_placeholder = st.empty()


st.header("User Preferences")


if os.path.exists(PREF_FILE):
    with open(PREF_FILE, "r") as f:
        prefs = json.load(f)
else:
    prefs = {
        "night_start_time": 22.0,
        "brightness_sensitivity": "medium",
        "energy_vs_comfort": "balanced"
    }

night_start = st.slider(
    "Night mode start time",
    min_value=18.0,
    max_value=24.0,
    step=0.25,
    value=float(prefs["night_start_time"])
)

brightness_sensitivity = st.selectbox(
    "Brightness change sensitivity",
    ["low", "medium", "high"],
    index=["low", "medium", "high"].index(prefs["brightness_sensitivity"])
)

energy_vs_comfort = st.selectbox(
    "Energy vs Comfort preference",
    ["energy_saving", "balanced", "comfort"],
    index=["energy_saving", "balanced", "comfort"].index(prefs["energy_vs_comfort"])
)

if st.button("💾 Save Preferences"):
    new_prefs = {
        "night_start_time": night_start,
        "brightness_sensitivity": brightness_sensitivity,
        "energy_vs_comfort": energy_vs_comfort
    }

    with open(PREF_FILE, "w") as f:
        json.dump(new_prefs, f, indent=4)

    st.success("Preferences saved! System will adapt automatically.")

st.divider()


while True:
    with state_placeholder.container():
        if not os.path.exists(STATE_FILE):
            st.warning("Waiting for controller to start...")
        else:
            try:
                with open(STATE_FILE, "r") as f:
                    state = json.load(f)

                st.success("Controller connected")

                col1, col2 = st.columns(2)
                col1.metric("Brightness (%)", state.get("brightness", "-"))
                comfort = state.get("predicted_comfort")
                if comfort is not None:
                    col2.metric("Predicted Comfort", f"{comfort:.3f}")
                else:
                    col2.metric("Predicted Comfort", "N/A")


                st.markdown("### 🧠 Context & Decisions")
                st.write("**Context:**", state.get("context"))
                st.write("**Color Temperature Mode:**", state.get("color_temperature_mode"))
                st.write("**Contrast Mode:**", state.get("contrast_mode"))

                st.markdown("### 🔍 Explanation")
                st.info(state.get("explanation", "—"))

                st.caption(f"Last updated at {state.get('time')}")

            except Exception as e:
                st.error(f"Error reading system state: {e}")

    time.sleep(1)
