import os
from datetime import datetime
import pandas as pd
import streamlit as st

try:
    from groq import Groq
except ImportError:
    Groq = None


# ---------------------------------------------------------
# 1. Page Config & Styling
# ---------------------------------------------------------
st.set_page_config(
    page_title="HealthSphere | Role-Based HMS",
    page_icon="🏥",
    layout="wide",
)

st.markdown(
    """
    <style>
        .role-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.85rem;
            font-weight: 600;
            background-color: #e6f4ea;
            color: #137333;
            margin-bottom: 8px;
        }
        .metric-card {
            background-color: #f8f9fa;
            border: 1px solid #e0e3e7;
            border-radius: 10px;
            padding: 14px;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# ---------------------------------------------------------
# 2. Seeded Demo Data & Session State Initialization
# ---------------------------------------------------------
DEMO_USERS = {
    "admin@healthsphere.org": {
        "name": "Dr. Tariq Mehmood (Admin)",
        "role": "Admin",
        "department": "Hospital Administration",
        "patient_id": None,
    },
    "doctor@healthsphere.org": {
        "name": "Dr. Ayesha Khan",
        "role": "Doctor",
        "department": "General Medicine",
        "patient_id": None,
    },
    "reception@healthsphere.org": {
        "name": "Bilal Ahmed",
        "role": "Receptionist",
        "department": "Front Desk & Billing",
        "patient_id": None,
    },
    "patient1@healthsphere.org": {
        "name": "Zainab Raza",
        "role": "Patient",
        "department": "Outpatient",
        "patient_id": "PAT-101",
    },
    "patient2@healthsphere.org": {
        "name": "Hamza Siddiqui",
        "role": "Patient",
        "department": "Outpatient",
        "patient_id": "PAT-102",
    },
}

GROQ_MODEL_OPTIONS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]


def log_audit(actor_name: str, role: str, action: str, details: str):
    st.session_state.audit_logs.insert(
        0,
        {
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "User": actor_name,
            "Role": role,
            "Action": action,
            "Details": details,
        },
    )


def init_state():
    if "user" not in st.session_state:
        st.session_state.user = None

    if "users_db" not in st.session_state:
        st.session_state.users_db = {
            k: dict(v) for k, v in DEMO_USERS.items()
        }

    if "patients" not in st.session_state:
        st.session_state.patients = [
            {
                "patient_id": "PAT-101",
                "name": "Zainab Raza",
                "age": 26,
                "gender": "Female",
                "phone": "+92-300-1112233",
                "blood_group": "B+",
            },
            {
                "patient_id": "PAT-102",
                "name": "Hamza Siddiqui",
                "age": 34,
                "gender": "Male",
                "phone": "+92-301-4445566",
                "blood_group": "O+",
            },
        ]

    if "appointments" not in st.session_state:
        st.session_state.appointments = [
            {
                "appt_id": "APT-501",
                "patient_id": "PAT-101",
                "patient_name": "Zainab Raza",
                "doctor_name": "Dr. Ayesha Khan",
                "date_time": "2026-12-18 10:30",
                "reason": "Seasonal fever and fatigue",
                "status": "Scheduled",
            },
            {
                "appt_id": "APT-502",
                "patient_id": "PAT-102",
                "patient_name": "Hamza Siddiqui",
                "doctor_name": "Dr. Ayesha Khan",
                "date_time": "2026-12-18 11:15",
                "reason": "Routine blood pressure check",
                "status": "Scheduled",
            },
        ]

    if "clinical_records" not in st.session_state:
        st.session_state.clinical_records = [
            {
                "record_id": "REC-901",
                "patient_id": "PAT-101",
                "patient_name": "Zainab Raza",
                "doctor_name": "Dr. Ayesha Khan",
                "diagnosis": "Viral Upper Respiratory Infection",
                "prescription": "Hydration, rest, Paracetamol 500mg SOS (max 3/day)",
                "notes": "Follow up in 3 days if fever persists.",
                "created_at": "2026-12-15 09:45",
            },
            {
                "record_id": "REC-902",
                "patient_id": "PAT-102",
                "patient_name": "Hamza Siddiqui",
                "doctor_name": "Dr. Ayesha Khan",
                "diagnosis": "Mild Hypertension",
                "prescription": "Low-sodium diet, daily 30-min walk, BP log",
                "notes": "Private record belonging strictly to PAT-102.",
                "created_at": "2026-12-14 14:20",
            },
        ]

    if "invoices" not in st.session_state:
        st.session_state.invoices = [
            {
                "invoice_id": "INV-301",
                "patient_id": "PAT-101",
                "patient_name": "Zainab Raza",
                "service": "OPD Consultation",
                "amount_pkr": 1500,
                "status": "Paid",
            },
            {
                "invoice_id": "INV-302",
                "patient_id": "PAT-102",
                "patient_name": "Hamza Siddiqui",
                "service": "OPD Consultation + Vitals",
                "amount_pkr": 2000,
                "status": "Unpaid",
            },
        ]

    if "hospital_settings" not in st.session_state:
        st.session_state.hospital_settings = {
            "hospital_name": "HealthSphere General Hospital",
            "opd_fee_pkr": 1500,
            "groq_model": "openai/gpt-oss-120b",
        }

    if "audit_logs" not in st.session_state:
        st.session_state.audit_logs = [
            {
                "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "User": "System",
                "Role": "Admin",
                "Action": "SYSTEM_INIT",
                "Details": "HealthSphere demo workspace initialized with RBAC policies.",
            }
        ]

    if "ai_messages" not in st.session_state:
        st.session_state.ai_messages = []


init_state()


# ---------------------------------------------------------
# 3. Groq AI Helper (Role-Aware)
# ---------------------------------------------------------
def get_groq_api_key() -> str | None:
    if "GROQ_API_KEY" in st.secrets:
        return st.secrets["GROQ_API_KEY"]
    if os.environ.get("GROQ_API_KEY"):
        return os.environ.get("GROQ_API_KEY")
    if "runtime_groq_key" in st.session_state and st.session_state.runtime_groq_key:
        return st.session_state.runtime_groq_key
    return None


def ask_groq_assistant(prompt: str, role: str, context_summary: str) -> str:
    api_key = get_groq_api_key()
    model_name = st.session_state.hospital_settings.get(
        "groq_model", "openai/gpt-oss-120b"
    )
    if model_name not in GROQ_MODEL_OPTIONS:
        model_name = "openai/gpt-oss-120b"
        st.session_state.hospital_settings["groq_model"] = model_name

    role_instructions = {
        "Admin": "You are HealthSphere's Hospital Operations & Governance AI. Help summarize operational metrics, RBAC rules, and workflow improvements concisely.",
        "Doctor": "You are HealthSphere's Clinical Decision Support AI. Assist with differential checklists, clinical note structuring, and patient communication. Always remind clinicians to verify findings.",
        "Receptionist": "You are HealthSphere's Front-Desk & Scheduling AI. Help draft polite appointment reminders, triage queue tips, and billing explanations without accessing private clinical notes.",
        "Patient": "You are HealthSphere's Patient Health Guide AI. Explain general wellness, appointment prep, and prescription questions in plain language, and advise consulting a qualified doctor for medical advice.",
    }

    system_msg = (
        f"{role_instructions.get(role, 'You are a helpful hospital assistant.')}\n"
        f"Current User Role: {role}\n"
        f"Allowed Context: {context_summary}\n"
        "Never leak data outside the user's allowed role."
    )

    if not api_key or Groq is None:
        return (
            f"**[Demo Mode — No Groq API Key Detected]**\n\n"
            f"As a **{role}** assistant, here is a structured response to: *\"{prompt}\"*\n\n"
            f"- **Context Checked:** {context_summary}\n"
            f"- **Tip:** Add `GROQ_API_KEY` in Streamlit Secrets, `.env`, or the sidebar box to get live ultra-fast responses from Groq."
        )

    try:
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt},
            ],
            temperature=0.4,
            max_tokens=500,
        )
        return completion.choices[0].message.content
    except Exception as exc:
        return f"⚠️ Groq API error: `{exc}`"


# ---------------------------------------------------------
# 4. Login Screen
# ---------------------------------------------------------
def login_view():
    st.title("🏥 HealthSphere — Hospital Management System")
    st.caption(
        "Role-Based Access Control (RBAC) Hackathon Demo • Built with Streamlit & Groq AI"
    )

    col1, col2 = st.columns([1.2, 1], gap="large")

    with col1:
        st.subheader("Sign In to Your Role Workspace")
        with st.form("login_form"):
            email = st.text_input("Email Address", value="doctor@healthsphere.org")
            _password = st.text_input(
                "Password (Demo)", type="password", value="hackathon123"
            )
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)

        if submitted:
            user_record = st.session_state.users_db.get(email.strip().lower())
            if user_record:
                st.session_state.user = {
                    "email": email.strip().lower(),
                    **user_record,
                }
                log_audit(
                    user_record["name"],
                    user_record["role"],
                    "LOGIN",
                    f"Signed in via {email.strip().lower()}",
                )
                st.rerun()
            else:
                st.error("Unknown demo email. Use one of the quick demo buttons on the right.")

        st.markdown("---")
        st.markdown("**Quick 1-Click Demo Logins (Great for Live Pitching):**")
        q1, q2 = st.columns(2)
        with q1:
            if st.button("🛡️ Login as Admin", use_container_width=True):
                u = st.session_state.users_db["admin@healthsphere.org"]
                st.session_state.user = {"email": "admin@healthsphere.org", **u}
                log_audit(u["name"], u["role"], "QUICK_LOGIN", "Demo Admin session started")
                st.rerun()
            if st.button("📋 Login as Receptionist", use_container_width=True):
                u = st.session_state.users_db["reception@healthsphere.org"]
                st.session_state.user = {"email": "reception@healthsphere.org", **u}
                log_audit(u["name"], u["role"], "QUICK_LOGIN", "Demo Receptionist session started")
                st.rerun()
        with q2:
            if st.button("🩺 Login as Doctor", use_container_width=True):
                u = st.session_state.users_db["doctor@healthsphere.org"]
                st.session_state.user = {"email": "doctor@healthsphere.org", **u}
                log_audit(u["name"], u["role"], "QUICK_LOGIN", "Demo Doctor session started")
                st.rerun()
            if st.button("🧑 Login as Patient (Zainab)", use_container_width=True):
                u = st.session_state.users_db["patient1@healthsphere.org"]
                st.session_state.user = {"email": "patient1@healthsphere.org", **u}
                log_audit(u["name"], u["role"], "QUICK_LOGIN", "Demo Patient PAT-101 session started")
                st.rerun()

    with col2:
        st.subheader("How RBAC Protects HealthSphere")
        st.info(
            "**Admin:** Manages users, hospital settings, and full audit logs.\n\n"
            "**Doctor:** Views appointments, manages patient clinical diagnoses & prescriptions.\n\n"
            "**Receptionist:** Registers patients, schedules appointments, and generates invoices *(no access to private clinical notes)*.\n\n"
            "**Patient:** Views only their own profile, appointments, prescriptions, and bills."
        )


# ---------------------------------------------------------
# 5. Role Dashboards
# ---------------------------------------------------------
def admin_dashboard(user: dict):
    st.header("🛡️ Admin Control Center")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Registered Patients", len(st.session_state.patients))
    m2.metric("Appointments", len(st.session_state.appointments))
    m3.metric("Clinical Records", len(st.session_state.clinical_records))
    m4.metric("Audit Events", len(st.session_state.audit_logs))

    tab1, tab2, tab3 = st.tabs(["User & Role Management", "Hospital Settings", "Audit Logs"])

    with tab1:
        st.subheader("Active System Users & Assigned Roles")
        users_df = pd.DataFrame(
            [
                {
                    "Email": email,
                    "Name": info["name"],
                    "Role": info["role"],
                    "Department": info["department"],
                }
                for email, info in st.session_state.users_db.items()
            ]
        )
        st.dataframe(users_df, use_container_width=True, hide_index=True)

        st.markdown("#### Add / Update User Role")
        with st.form("add_user_form"):
            c1, c2, c3 = st.columns(3)
            new_email = c1.text_input("User Email", placeholder="nurse@healthsphere.org")
            new_name = c2.text_input("Full Name", placeholder="Sana Malik")
            new_role = c3.selectbox("Assigned Role", ["Admin", "Doctor", "Receptionist", "Patient"])
            new_dept = st.text_input("Department", value="General Ward")
            save_user = st.form_submit_button("Save User Role", type="primary")

        if save_user and new_email and new_name:
            clean_email = new_email.strip().lower()
            st.session_state.users_db[clean_email] = {
                "name": new_name.strip(),
                "role": new_role,
                "department": new_dept.strip(),
                "patient_id": "PAT-103" if new_role == "Patient" else None,
            }
            log_audit(user["name"], user["role"], "UPDATE_USER_ROLE", f"Set {clean_email} -> {new_role}")
            st.success(f"Saved {new_name} as {new_role}.")
            st.rerun()

    with tab2:
        st.subheader("Hospital Configuration")
        with st.form("settings_form"):
            h_name = st.text_input(
                "Hospital Name",
                value=st.session_state.hospital_settings["hospital_name"],
            )
            opd_fee = st.number_input(
                "Default OPD Fee (PKR)",
                min_value=0,
                step=100,
                value=int(st.session_state.hospital_settings["opd_fee_pkr"]),
            )
            current_model = st.session_state.hospital_settings.get(
                "groq_model", "openai/gpt-oss-120b"
            )
            default_idx = (
                GROQ_MODEL_OPTIONS.index(current_model)
                if current_model in GROQ_MODEL_OPTIONS
                else 0
            )
            groq_model = st.selectbox("Groq Model", GROQ_MODEL_OPTIONS, index=default_idx)
            save_settings = st.form_submit_button("Update Settings", type="primary")

        if save_settings:
            st.session_state.hospital_settings["hospital_name"] = h_name
            st.session_state.hospital_settings["opd_fee_pkr"] = opd_fee
            st.session_state.hospital_settings["groq_model"] = groq_model
            log_audit(user["name"], user["role"], "UPDATE_SETTINGS", f"OPD Fee={opd_fee}, Model={groq_model}")
            st.success("Hospital settings updated.")

    with tab3:
        st.subheader("Immutable Action Audit Log")
        st.dataframe(pd.DataFrame(st.session_state.audit_logs), use_container_width=True, hide_index=True)


def doctor_dashboard(user: dict):
    st.header("🩺 Doctor Clinical Workspace")

    tab1, tab2 = st.tabs(["Appointments & Queue", "Patient EHR & Prescriptions"])

    with tab1:
        st.subheader("Scheduled Appointments")
        appt_df = pd.DataFrame(st.session_state.appointments)
        st.dataframe(appt_df, use_container_width=True, hide_index=True)

        if st.session_state.appointments:
            st.markdown("#### Update Appointment Status")
            appt_ids = [a["appt_id"] for a in st.session_state.appointments]
            selected_appt = st.selectbox("Select Appointment", appt_ids)
            new_status = st.selectbox("Status", ["Scheduled", "Completed", "Cancelled"])
            if st.button("Update Status", type="primary"):
                for a in st.session_state.appointments:
                    if a["appt_id"] == selected_appt:
                        a["status"] = new_status
                log_audit(user["name"], user["role"], "UPDATE_APPOINTMENT", f"{selected_appt} -> {new_status}")
                st.success(f"Appointment {selected_appt} marked as {new_status}.")
                st.rerun()

    with tab2:
        st.subheader("Add Diagnosis & Prescription")
        patient_options = {
            f"{p['patient_id']} — {p['name']}": p for p in st.session_state.patients
        }
        if patient_options:
            chosen_label = st.selectbox("Select Patient", list(patient_options.keys()))
            chosen_patient = patient_options[chosen_label]

            with st.form("clinical_record_form"):
                diagnosis = st.text_input("Diagnosis", placeholder="e.g., Acute Bronchitis")
                prescription = st.text_area(
                    "Prescription / Treatment Plan",
                    placeholder="e.g., Amoxicillin 500mg TDS for 5 days, warm fluids",
                )
                notes = st.text_area("Private Clinical Notes", placeholder="Internal clinical observations")
                save_rec = st.form_submit_button("Save Clinical Record", type="primary")

            if save_rec and diagnosis and prescription:
                rec_id = f"REC-{900 + len(st.session_state.clinical_records) + 1}"
                st.session_state.clinical_records.append(
                    {
                        "record_id": rec_id,
                        "patient_id": chosen_patient["patient_id"],
                        "patient_name": chosen_patient["name"],
                        "doctor_name": user["name"],
                        "diagnosis": diagnosis.strip(),
                        "prescription": prescription.strip(),
                        "notes": notes.strip(),
                        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }
                )
                log_audit(
                    user["name"],
                    user["role"],
                    "CREATE_CLINICAL_RECORD",
                    f"Created {rec_id} for {chosen_patient['patient_id']}",
                )
                st.success(f"Saved clinical record {rec_id} for {chosen_patient['name']}.")
                st.rerun()

        st.markdown("#### Clinical Records")
        st.dataframe(pd.DataFrame(st.session_state.clinical_records), use_container_width=True, hide_index=True)


def receptionist_dashboard(user: dict):
    st.header("📋 Receptionist Desk — Registration, Appointments & Billing")
    st.caption(
        "RBAC Notice: Receptionists manage front-desk operations and billing, without access to private clinical diagnoses/notes."
    )

    tab1, tab2, tab3 = st.tabs(["Register Patient", "Book Appointment", "Billing & Invoices"])

    with tab1:
        st.subheader("New Patient Registration")
        with st.form("register_patient_form"):
            c1, c2 = st.columns(2)
            p_name = c1.text_input("Patient Full Name", placeholder="Sadia Noor")
            p_age = c2.number_input("Age", min_value=1, max_value=120, value=24)
            c3, c4 = st.columns(2)
            p_gender = c3.selectbox("Gender", ["Female", "Male", "Other"])
            p_blood = c4.selectbox("Blood Group", ["A+", "A-", "B+", "B-", "O+", "O-", "AB+", "AB-"])
            p_phone = st.text_input("Phone Number", placeholder="+92-302-7778899")
            reg_btn = st.form_submit_button("Register Patient", type="primary")

        if reg_btn and p_name:
            new_pid = f"PAT-{100 + len(st.session_state.patients) + 1}"
            st.session_state.patients.append(
                {
                    "patient_id": new_pid,
                    "name": p_name.strip(),
                    "age": int(p_age),
                    "gender": p_gender,
                    "phone": p_phone.strip(),
                    "blood_group": p_blood,
                }
            )
            log_audit(user["name"], user["role"], "REGISTER_PATIENT", f"Registered {new_pid} ({p_name})")
            st.success(f"Registered {p_name} with ID **{new_pid}**.")
            st.rerun()

        st.dataframe(pd.DataFrame(st.session_state.patients), use_container_width=True, hide_index=True)

    with tab2:
        st.subheader("Schedule Appointment")
        p_map = {f"{p['patient_id']} — {p['name']}": p for p in st.session_state.patients}
        with st.form("book_appt_form"):
            sel_p = st.selectbox("Patient", list(p_map.keys()))
            doc_name = st.selectbox("Assign Doctor", ["Dr. Ayesha Khan"])
            slot = st.text_input("Date & Time", value="2026-12-18 13:00")
            reason = st.text_input("Visit Reason", placeholder="Consultation / Checkup")
            book_btn = st.form_submit_button("Book Appointment", type="primary")

        if book_btn:
            p_info = p_map[sel_p]
            aid = f"APT-{500 + len(st.session_state.appointments) + 1}"
            st.session_state.appointments.append(
                {
                    "appt_id": aid,
                    "patient_id": p_info["patient_id"],
                    "patient_name": p_info["name"],
                    "doctor_name": doc_name,
                    "date_time": slot.strip(),
                    "reason": reason.strip() or "General Consultation",
                    "status": "Scheduled",
                }
            )
            log_audit(user["name"], user["role"], "BOOK_APPOINTMENT", f"Booked {aid} for {p_info['patient_id']}")
            st.success(f"Appointment {aid} booked for {p_info['name']}.")
            st.rerun()

        st.dataframe(pd.DataFrame(st.session_state.appointments), use_container_width=True, hide_index=True)

    with tab3:
        st.subheader("Generate & Manage Invoices")
        p_map = {f"{p['patient_id']} — {p['name']}": p for p in st.session_state.patients}
        with st.form("create_invoice_form"):
            sel_p_inv = st.selectbox("Patient for Billing", list(p_map.keys()), key="inv_p")
            service = st.text_input("Service Description", value="OPD Consultation")
            amount = st.number_input(
                "Amount (PKR)",
                min_value=0,
                step=100,
                value=int(st.session_state.hospital_settings["opd_fee_pkr"]),
            )
            status = st.selectbox("Payment Status", ["Unpaid", "Paid"])
            inv_btn = st.form_submit_button("Create Invoice", type="primary")

        if inv_btn:
            p_info = p_map[sel_p_inv]
            iid = f"INV-{300 + len(st.session_state.invoices) + 1}"
            st.session_state.invoices.append(
                {
                    "invoice_id": iid,
                    "patient_id": p_info["patient_id"],
                    "patient_name": p_info["name"],
                    "service": service.strip(),
                    "amount_pkr": int(amount),
                    "status": status,
                }
            )
            log_audit(user["name"], user["role"], "CREATE_INVOICE", f"Created {iid} ({amount} PKR) for {p_info['patient_id']}")
            st.success(f"Invoice {iid} created.")
            st.rerun()

        st.dataframe(pd.DataFrame(st.session_state.invoices), use_container_width=True, hide_index=True)


def patient_dashboard(user: dict):
    st.header("🧑 Patient Portal — My Records & Services")
    my_pid = user.get("patient_id")

    st.info(
        f"**Privacy Isolation Active:** Showing data strictly for **Patient ID: `{my_pid}`** ({user['name']}). "
        "Other patients' medical records, appointments, and invoices are hidden."
    )

    my_appts = [a for a in st.session_state.appointments if a["patient_id"] == my_pid]
    my_records = [
        {k: v for k, v in r.items() if k != "notes"}
        for r in st.session_state.clinical_records
        if r["patient_id"] == my_pid
    ]
    my_invoices = [i for i in st.session_state.invoices if i["patient_id"] == my_pid]

    tab1, tab2, tab3 = st.tabs(["My Appointments", "My Medical Records", "My Invoices"])

    with tab1:
        if my_appts:
            st.dataframe(pd.DataFrame(my_appts), use_container_width=True, hide_index=True)
        else:
            st.write("No appointments found for your account.")

    with tab2:
        if my_records:
            st.dataframe(pd.DataFrame(my_records), use_container_width=True, hide_index=True)
        else:
            st.write("No medical records found for your account.")

    with tab3:
        if my_invoices:
            st.dataframe(pd.DataFrame(my_invoices), use_container_width=True, hide_index=True)
        else:
            st.write("No invoices found for your account.")


# ---------------------------------------------------------
# 6. Role-Aware Groq AI Copilot Drawer / Section
# ---------------------------------------------------------
def ai_copilot_section(user: dict):
    st.markdown("---")
    st.subheader(f"🤖 HealthSphere AI Assistant ({user['role']} Mode)")

    if user["role"] == "Patient":
        context_summary = f"Patient ID {user.get('patient_id')} ({user['name']}) only."
    elif user["role"] == "Doctor":
        context_summary = f"{len(st.session_state.appointments)} appointments and {len(st.session_state.clinical_records)} clinical records."
    elif user["role"] == "Receptionist":
        context_summary = f"{len(st.session_state.patients)} registered patients and {len(st.session_state.invoices)} invoices."
    else:
        context_summary = f"Hospital system overview with {len(st.session_state.users_db)} users and {len(st.session_state.audit_logs)} audit events."

    for msg in st.session_state.ai_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_prompt = st.chat_input(f"Ask HealthSphere AI as {user['role']}...")
    if user_prompt:
        st.session_state.ai_messages.append({"role": "user", "content": user_prompt})
        with st.chat_message("user"):
            st.markdown(user_prompt)

        reply = ask_groq_assistant(user_prompt, user["role"], context_summary)
        st.session_state.ai_messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.markdown(reply)

        log_audit(user["name"], user["role"], "AI_COPILOT_QUERY", user_prompt[:80])


# ---------------------------------------------------------
# 7. Main App Entrypoint
# ---------------------------------------------------------
def main():
    if st.session_state.user is None:
        login_view()
        return

    user = st.session_state.user
    role = user["role"]

    with st.sidebar:
        st.markdown(f"<span class='role-badge'>{role.upper()}</span>", unsafe_allow_html=True)
        st.markdown(f"**{user['name']}**")
        st.caption(f"{user['email']} • {user['department']}")

        st.markdown("---")
        with st.expander("🔑 Groq API Key (Optional Runtime Override)"):
            key_input = st.text_input(
                "Paste Groq Key",
                type="password",
                value=st.session_state.get("runtime_groq_key", ""),
                help="Or set GROQ_API_KEY in .env / Streamlit Secrets",
            )
            if st.button("Apply Key"):
                st.session_state.runtime_groq_key = key_input.strip()
                st.success("API key saved for this session.")

        if st.button("🚪 Logout", use_container_width=True):
            log_audit(user["name"], role, "LOGOUT", "User signed out")
            st.session_state.user = None
            st.rerun()

    if role == "Admin":
        admin_dashboard(user)
    elif role == "Doctor":
        doctor_dashboard(user)
    elif role == "Receptionist":
        receptionist_dashboard(user)
    elif role == "Patient":
        patient_dashboard(user)
    else:
        st.error("Unauthorized role.")
        st.stop()

    ai_copilot_section(user)


if __name__ == "__main__":
    main()
