import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import itertools

NUM_PATIENTS = 20
UPDATE_INTERVAL = 3
DATA_PATH = r"C:\Users\Drishtanta\Desktop\PROJECT\ICU_monitoring\ICU_vitals_augmented_5000.csv.csv"

PATIENTS = {
    1: {"name": "Ramesh Sarma", "room": "101", "condition": "Post-op Recovery"},
    2: {"name": "Deepak Kumar", "room": "102", "condition": "Respiratory Issue"},
    3: {"name": "Robert Davis", "room": "103", "condition": "Cardiac Monitoring"},
    4: {"name": "Sandeep", "room": "104", "condition": "Sepsis"},
    5: {"name": "Mohit Dev", "room": "105", "condition": "Pneumonia"},
    6: {"name": "Ravi Kumar", "room": "106", "condition": "Stroke Recovery"},
    7: {"name": "Rajesh", "room": "107", "condition": "Renal Failure"},
    8: {"name": "Mandeep Singh", "room": "108", "condition": "Trauma"},
    9: {"name": "Jaydeep", "room": "109", "condition": "COPD"},
    10: {"name": "Vivek", "room": "110", "condition": "Heart Failure"},
    11: {"name": "Kailash", "room": "111", "condition": "ARDS"},
    12: {"name": "Prabhu", "room": "112", "condition": "Septic Shock"},
    13: {"name": "Daniel White", "room": "113", "condition": "Liver Failure"},
    14: {"name": "Michelle", "room": "114", "condition": "Pancreatitis"},
    15: {"name": "Andrew Clark", "room": "115", "condition": "Multiple Trauma"},
    16: {"name": "Laura Lewis", "room": "116", "condition": "GI Bleed"},
    17: {"name": "James Walker", "room": "117", "condition": "MI Recovery"},
    18: {"name": "Stephanie Hall", "room": "118", "condition": "Asthma"},
    19: {"name": "Kevin Allen", "room": "119", "condition": "Hypertension"},
    20: {"name": "Nicole Young", "room": "120", "condition": "Diabetes"}
}

@st.cache_resource
def load_vitals_data():
    df = pd.read_csv(DATA_PATH)
    groups = {pid: g.reset_index(drop=True) for pid, g in df.groupby("ID")}
    iterators = {pid: itertools.cycle(g.to_dict("records")) for pid, g in groups.items()}
    return iterators

DATA_ITERATORS = load_vitals_data()
DATA_ITERATORS = {pid: DATA_ITERATORS.get(pid, itertools.cycle([{}])) for pid in PATIENTS}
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

def generate_vitals(pid):
    return next(DATA_ITERATORS.get(pid, itertools.cycle([{}])))

def check_alerts(pid, vitals):
    alerts = []
    p = PATIENTS[pid]
    hr = vitals.get('HR')
    spo2 = vitals.get('SpO2')
    temp = vitals.get('Temperature')
    
    # Only check alerts if values exist
    if hr is not None:
        if hr < 60:
            alerts.append((pid, p['name'], "Low HR", f"{hr} bpm"))
        elif hr > 100:
            alerts.append((pid, p['name'], "High HR", f"{hr} bpm"))
    
    if spo2 is not None and spo2 < 92:
        alerts.append((pid, p['name'], "Low SpO₂", f"{spo2}%"))
    
    if temp is not None and temp > 38.5:
        alerts.append((pid, p['name'], "Fever", f"{temp} °C"))
    
    return alerts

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

def patient_details_section(pid):
    vitals = st.session_state.patient_vitals.get(pid)
    p = PATIENTS[pid]
    if not vitals:
        st.info("No data yet for this patient.")
        return
    sex = "Male" if vitals.get("Sex", 1) == 1 else "Female"
    st.subheader("👤 Patient Details")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ID", pid)
    c2.metric("Name", p["name"])
    c3.metric("Sex", sex)
    c4.metric("Age", vitals.get("Age", "N/A"))
    st.markdown(f"**Condition:** {p['condition']}  \n**Room:** {p['room']}")

def create_patient_status():
    st.subheader("🩺 Patient Status Overview")
    cols = st.columns(4)
    for i, pid in enumerate(PATIENTS):
        with cols[i % 4]:
            v = st.session_state.patient_vitals.get(pid)
            p = PATIENTS[pid]
            if not v:
                st.info(f"{p['name']} (Room {p['room']})\n\nNo data yet.")
            else:
                hr = v.get('HR', 'N/A')
                spo2 = v.get('SpO2', 'N/A')
                bp_sys = v.get('BP_SYS', 'N/A')
                bp_dia = v.get('BP_DIA', 'N/A')
                temp = v.get('Temperature', 'N/A')
                color = "🟢"
                if (isinstance(spo2, (int, float)) and spo2 < 90) or (isinstance(hr, (int, float)) and hr > 120):
                    color = "🔴"
                elif isinstance(hr, (int, float)) and hr > 100:
                    color = "🟠"
                st.markdown(
                    f"**{color} {p['name']} (Room {p['room']})**  \n"
                    f"❤️ HR: {hr} bpm  \n"
                    f"🫁 SpO₂: {spo2}%  \n"
                    f"🩸 BP: {bp_sys}/{bp_dia} mmHg  \n"
                    f"🌡 Temp: {temp} °C"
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
    pid = st.selectbox("Select Patient", options=list(PATIENTS.keys()),
                       format_func=lambda pid: f"{PATIENTS[pid]['name']} (Room {PATIENTS[pid]['room']})")
    # show patient summary using the existing function
    patient_details_section(pid)

    # Prepare recent history (last 10 readings)
    history = st.session_state.patient_history.get(pid, [])[-10:]
    if not history:
        st.info("No history yet for this patient.")
        return

    df = pd.DataFrame(history)
    # Ensure timestamp exists and is datetime
    if 'timestamp' in df.columns:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
    else:
        df['timestamp'] = pd.to_datetime([datetime.now() - timedelta(seconds=(len(df)-i)) for i in range(len(df))])

    fig = go.Figure()
    if 'HR' in df.columns:
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['HR'], mode='lines+markers', name='HR'))
    if 'SpO2' in df.columns:
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['SpO2'], mode='lines+markers', name='SpO₂', yaxis='y2'))
    if 'Temperature' in df.columns:
        fig.add_trace(go.Scatter(x=df['timestamp'], y=df['Temperature'], mode='lines+markers', name='Temp', yaxis='y2'))

    fig.update_layout(
        xaxis_title='Time',
        yaxis=dict(title='HR (bpm)'),
        yaxis2=dict(title='SpO₂ / Temp', overlaying='y', side='right'),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )

    st.plotly_chart(fig, use_container_width=True)

def create_patient_history_view():
    st.subheader("📜 Patient History Viewer")
    pid = st.selectbox("Select Patient", options=list(PATIENTS.keys()),
                       format_func=lambda pid: f"{PATIENTS[pid]['name']} (Room {PATIENTS[pid]['room']})")
    df = pd.DataFrame(st.session_state.patient_history.get(pid, []))
    if df.empty:
        st.warning("No history available yet.")
    else:
        st.dataframe(df[::-1], use_container_width=True)

def main():
    st.set_page_config(page_title="ICU Patient Monitoring", page_icon="🏥", layout="wide")
    st.markdown("<h1 style='color:white;'>🏥 ICU Patient Monitoring System</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='color:lightgray;'>Real-time vital signs monitoring with patient details</h3>", unsafe_allow_html=True)
    st.markdown("<hr style='border:1px solid gray;'>", unsafe_allow_html=True)

    update_all_data()

    c1, c2, c3, c4 = st.columns([1, 1, 1, 2])
    with c1:
        if st.button("START", type="primary"):
            st.session_state.system_status = "ONLINE"
            st.session_state.start_time = time.time()
            st.session_state.last_update = time.time()
            st.rerun()
    with c2:
        if st.button("STOP"):
            st.session_state.system_status = "OFFLINE"
            st.rerun()
    with c3:
        if st.button("Dashboard"):
            st.session_state.view_mode = 'dashboard'
            st.rerun()
    with c4:
        if st.button("Patient History"):
            st.session_state.view_mode = 'history'
            st.rerun()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Patients", NUM_PATIENTS)
    c2.metric("Active Alerts", len(st.session_state.active_alerts))
    c3.metric("System Status", st.session_state.system_status)
    uptime = str(timedelta(seconds=int(time.time() - st.session_state.start_time))) if st.session_state.start_time else "0:00:00"
    c4.metric("Uptime", uptime)
    st.markdown("---")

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
