import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import itertools

# ---------------------------------
# CONFIGURATION
# ---------------------------------
NUM_PATIENTS = 20
UPDATE_INTERVAL = 3  # seconds
DATA_PATH = r"C:\Users\Drishtanta\Desktop\PROJECT\ICU_monitoring\ICU_vitals_augmented_5000.csv.csv"




# ---------------------------------
# PATIENT INFORMATION
# ---------------------------------
PATIENTS = {
    1: {"name": "Ramesh Sarma", "room": "101", "age": 45, "condition": "Post-op Recovery"},
    2: {"name": "Deepak Kumar", "room": "102", "age": 32, "condition": "Respiratory Issue"},
    3: {"name": "Robert Davis", "room": "103", "age": 58, "condition": "Cardiac Monitoring"},
    4: {"name": "Sandeep", "room": "104", "age": 29, "condition": "Sepsis"},
    5: {"name": "Mohit Dev", "room": "105", "age": 67, "condition": "Pneumonia"},
    6: {"name": "Ravi Kumar", "room": "106", "age": 41, "condition": "Stroke Recovery"},
    7: {"name": "Rajesh", "room": "107", "age": 53, "condition": "Renal Failure"},
    8: {"name": "Mandeep Singh", "room": "108", "age": 38, "condition": "Trauma"},
    9: {"name": "Jaydeep", "room": "109", "age": 62, "condition": "COPD"},
    10: {"name": "Vivek", "room": "110", "age": 47, "condition": "Heart Failure"},
    11: {"name": "Kailash", "room": "111", "age": 34, "condition": "ARDS"},
    12: {"name": "Prabhu", "room": "112", "age": 71, "condition": "Septic Shock"},
    13: {"name": "Daniel White", "room": "113", "age": 56, "condition": "Liver Failure"},
    14: {"name": "Michelle", "room": "114", "age": 44, "condition": "Pancreatitis"},
    15: {"name": "Andrew Clark", "room": "115", "age": 39, "condition": "Multiple Trauma"},
    16: {"name": "Laura Lewis", "room": "116", "age": 51, "condition": "GI Bleed"},
    17: {"name": "James Walker", "room": "117", "age": 63, "condition": "MI Recovery"},
    18: {"name": "Stephanie Hall", "room": "118", "age": 36, "condition": "Asthma"},
    19: {"name": "Kevin Allen", "room": "119", "age": 48, "condition": "Hypertension"},
    20: {"name": "Nicole Young", "room": "120", "age": 42, "condition": "Diabetes"}
}


# ---------------------------------
# LOAD REAL DATA
# ---------------------------------
@st.cache_resource
def load_vitals_data():
    df = pd.read_csv(DATA_PATH)
    groups = {pid: g.reset_index(drop=True) for pid, g in df.groupby("ID")}
    iterators = {pid: itertools.cycle(g.to_dict("records")) for pid, g in groups.items()}
    return iterators

DATA_ITERATORS = load_vitals_data()


# ---------------------------------
# SESSION STATE INITIALIZATION
# ---------------------------------
def initialize_session_state():
    defaults = {
        'system_status': "OFFLINE",
        'start_time': None,
        'patient_vitals': {},
        'patient_history': {pid: [] for pid in PATIENTS},
        'active_alerts': [],
        'view_mode': 'dashboard',
        'last_update': 0
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

initialize_session_state()


# ---------------------------------
# FETCH REALTIME VITALS
# ---------------------------------
def generate_vitals(pid):
    """Fetch next record from preloaded iterator."""
    return next(DATA_ITERATORS.get(pid, itertools.cycle([{}])))


# ---------------------------------
# ALERT CHECKS
# ---------------------------------
def check_alerts(pid, vitals):
    alerts = []
    patient = PATIENTS[pid]
    if vitals['HR'] < 60:
        alerts.append((pid, patient['name'], "Low HR", f"{vitals['HR']} bpm"))
    elif vitals['HR'] > 100:
        alerts.append((pid, patient['name'], "High HR", f"{vitals['HR']} bpm"))
    if vitals['SpO2'] < 92:
        alerts.append((pid, patient['name'], "Low SpO₂", f"{vitals['SpO2']}%"))
    if vitals['Temperature'] > 38.5:
        alerts.append((pid, patient['name'], "Fever", f"{vitals['Temperature']} °C"))
    return alerts


# ---------------------------------
# UPDATE DATA
# ---------------------------------
def update_all_data():
    if st.session_state.system_status != "ONLINE":
        return

    now = time.time()
    if now - st.session_state.last_update >= UPDATE_INTERVAL:
        new_alerts = []
        for pid in PATIENTS:
            vitals = generate_vitals(pid)
            vitals['timestamp'] = datetime.now()
            st.session_state.patient_vitals[pid] = vitals
            st.session_state.patient_history[pid].append(vitals)
            st.session_state.patient_history[pid] = st.session_state.patient_history[pid][-50:]
            new_alerts.extend(check_alerts(pid, vitals))
        st.session_state.active_alerts = new_alerts
        st.session_state.last_update = now


# ---------------------------------
# DASHBOARD COMPONENTS
# ---------------------------------
def create_patient_status():
    st.subheader("🩺 Patient Status Overview")
    cols = st.columns(4)
    for i, pid in enumerate(PATIENTS):
        with cols[i % 4]:
            vitals = st.session_state.patient_vitals.get(pid)
            patient = PATIENTS[pid]
            if not vitals:
                st.info(f"{patient['name']} (Room {patient['room']})\n\nNo data yet.")
            else:
                color = "🟢"
                if vitals['SpO2'] < 90 or vitals['HR'] > 120:
                    color = "🔴"
                elif vitals['HR'] > 100:
                    color = "🟠"
                st.markdown(
                    f"**{color} {patient['name']} (Room {patient['room']})**  \n"
                    f"❤️ HR: {vitals['HR']} bpm  \n"
                    f"🫁 SpO₂: {vitals['SpO2']}%  \n"
                    f"🩸 BP: {vitals['BP_SYS']}/{vitals['BP_DIA']} mmHg  \n"
                    f"🌡 Temp: {vitals['Temperature']} °C"
                )


def create_active_alerts():
    st.subheader("🚨 Active Alerts")
    if not st.session_state.active_alerts:
        st.success("No active alerts.")
    else:
        for pid, name, alert_type, value in st.session_state.active_alerts:
            st.error(f"**{alert_type}** - {name} ({value})")


def create_vitals_chart():
    st.subheader("📊 Vital Trends (Last 10 readings)")
    patient = st.selectbox(
        "Select Patient to View Chart",
        options=list(PATIENTS.keys()),
        format_func=lambda pid: f"{PATIENTS[pid]['name']} (Room {PATIENTS[pid]['room']})"
    )

    history = st.session_state.patient_history.get(patient, [])
    if not history:
        st.info("No data yet for this patient.")
        return

    df = pd.DataFrame(history[-10:])
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['HR'], mode='lines+markers', name='Heart Rate'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['SpO2'], mode='lines+markers', name='SpO₂'))
    fig.add_trace(go.Scatter(x=df['timestamp'], y=df['Temperature'], mode='lines+markers', name='Temperature'))
    fig.update_layout(title="Recent Vitals", xaxis_title="Time", yaxis_title="Value", template="plotly_dark")
    st.plotly_chart(fig, use_container_width=True)


def create_patient_history_view():
    st.subheader("📜 Patient History Viewer")
    patient = st.selectbox(
        "Select Patient",
        options=list(PATIENTS.keys()),
        format_func=lambda pid: f"{PATIENTS[pid]['name']} (Room {PATIENTS[pid]['room']})"
    )
    df = pd.DataFrame(st.session_state.patient_history.get(patient, []))
    if df.empty:
        st.warning("No history available yet.")
    else:
        st.dataframe(df[::-1], use_container_width=True)


# ---------------------------------
# MAIN APPLICATION
# ---------------------------------
def main():
    st.set_page_config(page_title="ICU Patient Monitoring", page_icon="🏥", layout="wide")
    st.markdown("<h1 style='color:white;'>🏥 ICU Patient Monitoring System</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='color:lightgray;'>Real-time vital signs monitoring with complete patient history</h3>", unsafe_allow_html=True)
    st.markdown("<hr style='border:1px solid gray;'>", unsafe_allow_html=True)

    update_all_data()

    col1, col2, col3, col4 = st.columns([1, 1, 1, 2])
    with col1:
        if st.button("START", type="primary"):
            st.session_state.system_status = "ONLINE"
            st.session_state.start_time = time.time()
            st.session_state.last_update = time.time()
            st.rerun()
    with col2:
        if st.button("STOP"):
            st.session_state.system_status = "OFFLINE"
            st.rerun()
    with col3:
        if st.button("Dashboard"):
            st.session_state.view_mode = 'dashboard'
            st.rerun()
    with col4:
        if st.button("Patient History"):
            st.session_state.view_mode = 'history'
            st.rerun()

    # KPI Section
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Patients", NUM_PATIENTS)
    col2.metric("Active Alerts", len(st.session_state.active_alerts))
    col3.metric("System Status", st.session_state.system_status)
    uptime = (
        str(timedelta(seconds=int(time.time() - st.session_state.start_time)))
        if st.session_state.start_time else "0:00:00"
    )
    col4.metric("Uptime", uptime)
    st.markdown("---")

    # Live Dashboard or History
    if st.session_state.view_mode == 'dashboard':
        create_patient_status()
        st.markdown("---")
        create_active_alerts()
        st.markdown("---")
        create_vitals_chart()
    else:
        create_patient_history_view()

    if st.session_state.system_status == "ONLINE":
        time.sleep(UPDATE_INTERVAL)
        st.rerun()


if __name__ == "__main__":
    main()
