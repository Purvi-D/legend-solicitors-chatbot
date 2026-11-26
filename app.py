import streamlit as st
import csv
import os
import html
import re
import smtplib
from email.message import EmailMessage
from datetime import datetime

# ---------------------------------
# PAGE CONFIG & COMPACT STYLING
# ---------------------------------
st.set_page_config(
    page_title="Legend Solicitors | Virtual Legal Assistant",
    page_icon="⚖️",
    layout="centered",
)

st.markdown("""
    <style>
    /* Compact padding so it looks great inside a 400px floating widget */
    .block-container {
        padding-top: 1rem !important;
        padding-bottom: 1rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
    }

    /* CUSTOM HIGH-CONTRAST CHAT BUBBLES */
    .bot-msg {
        background-color: #0F294A;
        color: #FFFFFF;
        padding: 12px 15px;
        border-radius: 14px 14px 14px 4px;
        margin-bottom: 10px;
        border-left: 4px solid #FBBF24;
        font-size: 0.92rem;
        line-height: 1.45;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);
    }
    .bot-msg strong {
        color: #FBBF24;
    }
    .user-msg {
        background-color: #FEF3C7;
        color: #78350F;
        padding: 10px 14px;
        border-radius: 14px 14px 4px 14px;
        margin-bottom: 10px;
        margin-left: 22%;
        border: 1px solid #F59E0B;
        font-size: 0.92rem;
        font-weight: 600;
        text-align: right;
        box-shadow: 0 2px 6px rgba(0,0,0,0.06);
    }

    /* OPTION BUTTONS */
    .stButton>button {
        border-radius: 8px;
        border: 1px solid #0F294A;
        color: #0F294A;
        background-color: #FFFFFF;
        text-align: left;
        padding: 0.55rem 0.85rem;
        font-weight: 500;
        font-size: 0.9rem;
        transition: all 0.2s ease;
    }
    .stButton>button:hover {
        background-color: #0F294A;
        color: #FFFFFF;
        border-color: #0F294A;
    }

    /* TOP HEADER BANNER */
    .firm-header {
        background-color: #0F294A;
        color: #FFFFFF;
        padding: 0.85rem 1rem;
        border-radius: 10px;
        margin-bottom: 0.75rem;
    }
    .firm-header h4 {
        margin: 0;
        color: #FFFFFF;
        font-size: 1.05rem;
    }
    .firm-header p {
        margin: 0.2rem 0 0 0;
        color: #D1D5DB;
        font-size: 0.78rem;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------------
# EMAIL & LEAD SAVING CONFIG (READS FROM ST.SECRETS WHEN DEPLOYED)
# ---------------------------------
def get_secret(key, default=""):
    try:
        return st.secrets[key]
    except Exception:
        return default

ENABLE_EMAIL_ALERTS = bool(get_secret("ENABLE_EMAIL_ALERTS", False))
SENDER_GMAIL = get_secret("SENDER_GMAIL", "")
GMAIL_APP_PASSWORD = get_secret("GMAIL_APP_PASSWORD", "")
SOLICITOR_RECEIVER_EMAIL = get_secret("SOLICITOR_RECEIVER_EMAIL", "purvidawda9@gmail.com")

# ---------------------------------
# COUNTRY CODES & INPUT VALIDATION
# ---------------------------------
COUNTRY_CODES = {
    "🇬🇧 +44 (UK)": {"code": "+44", "lengths": [10]},
    "🇮🇳 +91 (India)": {"code": "+91", "lengths": [10]},
    "🇵🇰 +92 (Pakistan)": {"code": "+92", "lengths": [10]},
    "🇳🇬 +234 (Nigeria)": {"code": "+234", "lengths": [10]},
    "🇺🇸 +1 (US/Canada)": {"code": "+1", "lengths": [10]},
    "🇦🇪 +971 (UAE)": {"code": "+971", "lengths": [9]},
    "🇧🇩 +880 (Bangladesh)": {"code": "+880", "lengths": [10]},
    "🌍 Other": {"code": "", "lengths": list(range(7, 16))},
}

def validate_contact_inputs(name, email, country_label, phone_digits):
    errors = []

    if len(name.strip()) < 2:
        errors.append("Please enter your full name (at least 2 characters).")

    email_clean = email.strip()
    if not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", email_clean):
        errors.append("Please enter a valid email address (for example, name@example.com).")

    raw_phone = phone_digits.strip()
    formatted_phone = ""

    if raw_phone:
        cleaned = re.sub(r"[\s\-]", "", raw_phone)

        if not cleaned.isdigit():
            errors.append("Phone number must contain digits only (no letters or symbols).")
        else:
            country_info = COUNTRY_CODES[country_label]
            # Strip leading '0' for UK/IN/PK/NG/BD numbers (e.g. 07700900123 -> 7700900123)
            if country_info["code"] in ["+44", "+91", "+92", "+234", "+880"] and cleaned.startswith("0"):
                cleaned = cleaned[1:]

            allowed_lengths = country_info["lengths"]
            if len(cleaned) not in allowed_lengths:
                req_len = f"{allowed_lengths[0]}" if len(allowed_lengths) == 1 else "7 to 15"
                errors.append(f"For {country_label}, please enter a valid {req_len}-digit mobile number.")
            else:
                prefix = f"{country_info['code']} " if country_info["code"] else "+"
                formatted_phone = f"{prefix}{cleaned}"

    return errors, formatted_phone

def send_email_alert(name, email, phone, service, topic, qualification_summary, notes):
    if not ENABLE_EMAIL_ALERTS or not SENDER_GMAIL or not GMAIL_APP_PASSWORD:
        return True
    try:
        msg = EmailMessage()
        msg["Subject"] = f"New Website Enquiry: {topic} - {name}"
        msg["From"] = SENDER_GMAIL
        msg["To"] = SOLICITOR_RECEIVER_EMAIL
        msg.set_content(
            f"New enquiry received via the Legend Solicitors Virtual Assistant:\n\n"
            f"Name: {name}\n"
            f"Email: {email}\n"
            f"Phone/WhatsApp: {phone or 'Not provided'}\n"
            f"Department: {service}\n"
            f"Topic: {topic}\n"
            f"Pre-Qualification Answers: {qualification_summary or 'N/A'}\n"
            f"Additional Notes: {notes or 'None'}\n"
            f"Submitted: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n"
        )
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
            smtp.login(SENDER_GMAIL, GMAIL_APP_PASSWORD)
            smtp.send_message(msg)
        return True
    except Exception as e:
        st.warning(f"Lead saved locally, but email alert failed: {e}")
        return False

def save_lead(name, email, phone, service, topic, qualification_summary, notes):
    file_exists = os.path.isfile("leads.csv")
    with open("leads.csv", mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Timestamp", "Name", "Email", "Phone", "Service", "Topic", "Pre-Qualification", "Notes"])
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            name, email, phone, service, topic, qualification_summary, notes
        ])
    send_email_alert(name, email, phone, service, topic, qualification_summary, notes)

def add_message(role, content):
    st.session_state.messages.append({"role": role, "content": content})

def render_nav_footer(back_step=None, back_label="← Back"):
    st.markdown("<div style='margin-top: 8px;'></div>", unsafe_allow_html=True)
    if back_step:
        col1, col2 = st.columns(2)
        with col1:
            if st.button(back_label, key=f"back_{st.session_state.step}", use_container_width=True):
                st.session_state.step = back_step
                st.rerun()
        with col2:
            if st.button("🔄 Start Over", key=f"reset_{st.session_state.step}", use_container_width=True):
                st.session_state.clear()
                st.rerun()
    else:
        if st.button("🔄 Start Over", key=f"reset_{st.session_state.step}", use_container_width=True):
            st.session_state.clear()
            st.rerun()

# ---------------------------------
# IMMIGRATION PRE-QUALIFICATION DATA
# ---------------------------------
IMMIGRATION_ROUTES = {
    "💼 Skilled Worker Visa": {
        "summary": "**Skilled Worker Visa:** Requires a job offer from a Home Office-licensed UK sponsor, an eligible role, and meeting the minimum salary & English requirements.",
        "q1": "Where are you currently located?",
        "q1_opts": ["Inside the UK (Switching/Extending)", "Outside the UK (Entry Clearance)"],
        "q2": "Do you already have a UK job offer from a licensed sponsor?",
        "q2_opts": ["Yes, I have a job offer / CoS", "No, still looking", "I am an employer seeking a Sponsor Licence"],
    },
    "❤️ Spouse & Family Visas": {
        "summary": "**Spouse & Partner Visas:** For partners or fiancés of British citizens or settled persons. Requires genuine relationship proof, suitable accommodation, and meeting the financial requirement.",
        "q1": "Where is the applicant currently based?",
        "q1_opts": ["Inside the UK", "Outside the UK"],
        "q2": "What is your current relationship status?",
        "q2_opts": ["Married or Civil Partners", "Unmarried Partners (lived together 2+ years)", "Fiancé(e) planning to marry in the UK"],
    },
    "🎓 Student & Graduate Visas": {
        "summary": "**Student & Graduate Routes:** For international students holding a CAS or recent graduates switching into the Graduate or Skilled Worker routes.",
        "q1": "Which stage are you at?",
        "q1_opts": ["Applying for a Student Visa (have CAS)", "Switching from Student to Graduate / Skilled Worker", "Need help with a Student Visa issue"],
        "q2": "Where are you currently located?",
        "q2_opts": ["Inside the UK", "Outside the UK"],
    },
    "🏡 Indefinite Leave to Remain (ILR)": {
        "summary": "**Settlement (ILR):** Usually available after 5 years of continuous lawful UK residence, passing the Life in the UK Test, and meeting absence limits.",
        "q1": "How long have you lived continuously in the UK?",
        "q1_opts": ["5 years or more", "10 years (Long Residence)", "Less than 5 years (checking early eligibility)"],
        "q2": "Have you passed the Life in the UK Test?",
        "q2_opts": ["Yes, passed", "Not yet"],
    },
    "🇬🇧 British Citizenship": {
        "summary": "**British Citizenship:** Usually requires holding ILR for at least 12 months (or immediately upon ILR if married to a British citizen), plus residency and good character checks.",
        "q1": "Do you currently hold Indefinite Leave to Remain (ILR) or Settled Status?",
        "q1_opts": ["Yes, for 12+ months", "Yes, less than 12 months (married to a British citizen)", "Not yet"],
        "q2": "Are you applying for yourself or a child?",
        "q2_opts": ["Adult Naturalisation", "Child Registration"],
    },
    "📄 Visa Refusals & Appeals": {
        "summary": "**Refusals & Appeals:** Strict deadlines apply (often 14 days inside the UK or 28 days outside). Prompt legal review is critical.",
        "q1": "When did you receive the refusal decision?",
        "q1_opts": ["Within the last 14 days (Urgent)", "15 to 28 days ago", "More than 28 days ago"],
        "q2": "Where was the application made?",
        "q2_opts": ["Inside the UK", "Outside the UK"],
    },
}

# ---------------------------------
# INITIALISE SESSION STATE
# ---------------------------------
if "messages" not in st.session_state:
    st.session_state.messages = [
        {
            "role": "assistant",
            "content": (
                "Welcome to **Legend Solicitors**! 👋\n\n"
                "How can we assist you today? Select a service below to get started.\n\n"
                "*Disclaimer: Guidance provided here is general information only and not formal legal advice.*"
            ),
        }
    ]
    st.session_state.step = "service"
    st.session_state.selected_service = ""
    st.session_state.selected_topic = ""
    st.session_state.qual_answers = []

# ---------------------------------
# HEADER
# ---------------------------------
st.markdown("""
    <div class="firm-header">
        <h4>⚖️ Legend Solicitors</h4>
        <p>Virtual Legal Assistant • <a href="https://legendsolicitors.org/" target="_blank" style="color:#FBBF24; text-decoration:none;">legendsolicitors.org</a></p>
    </div>
""", unsafe_allow_html=True)

# Render high-contrast chat history
for msg in st.session_state.messages:
    if msg["role"] == "assistant":
        formatted = html.escape(msg["content"])
        while "**" in formatted:
            formatted = formatted.replace("**", "<strong>", 1).replace("**", "</strong>", 1)
        formatted = formatted.replace("\n", "<br>")
        st.markdown(f'<div class="bot-msg">⚖️ {formatted}</div>', unsafe_allow_html=True)
    else:
        safe_user_text = html.escape(msg["content"])
        st.markdown(f'<div class="user-msg">{safe_user_text}</div>', unsafe_allow_html=True)

st.divider()

# ---------------------------------
# STEP 1: MAIN SERVICE SELECTION
# ---------------------------------
if st.session_state.step == "service":
    st.write("**Choose a legal area:**")
    services = [
        "🌍 Immigration",
        "🏠 Property and Conveyancing",
        "💼 Business Services",
        "⚖️ Other Legal Services",
        "❓ Help me choose",
    ]
    for service in services:
        if st.button(service, key=f"srv_{service}", use_container_width=True):
            st.session_state.selected_service = service
            st.session_state.qual_answers = []
            add_message("user", service)

            if service == "🌍 Immigration":
                add_message("assistant", "We advise individuals, families, and businesses on all UK visa and nationality routes. Which route applies to you?")
                st.session_state.step = "immigration_topic"
            elif service == "🏠 Property and Conveyancing":
                st.session_state.selected_topic = "Property & Conveyancing"
                add_message("assistant", "**Property & Conveyancing:** Our team handles residential sales, purchases, remortgages, and commercial leases. Would you like a tailored quote or callback?")
                st.session_state.step = "service_info"
            elif service == "💼 Business Services":
                st.session_state.selected_topic = "Business Services"
                add_message("assistant", "**Business Services:** We assist with UK Sponsor Licences, commercial contracts, and company law. Would you like to speak with our business team?")
                st.session_state.step = "service_info"
            elif service == "⚖️ Other Legal Services":
                st.session_state.selected_topic = "Other Legal Services"
                add_message("assistant", "**Other Legal Services:** We also cover Family Law, Wills & Probate, Dispute Resolution, and Landlord & Tenant matters. How can we help?")
                st.session_state.step = "service_info"
            elif service == "❓ Help me choose":
                st.session_state.selected_topic = "General Guidance"
                add_message(
                    "assistant",
                    "Here is a quick guide:\n"
                    "- Visas, ILR, Citizenship, or Refusals → **Immigration**\n"
                    "- Buying, selling, or leasing property → **Property & Conveyancing**\n"
                    "- Hiring overseas staff or contracts → **Business Services**\n\n"
                    "Or request a callback below and we'll route you to the right solicitor."
                )
                st.session_state.step = "service_info"
            st.rerun()

# ---------------------------------
# STEP 2A: IMMIGRATION ROUTE SELECTION
# ---------------------------------
elif st.session_state.step == "immigration_topic":
    st.write("**Select an immigration route:**")
    for route_name, route_data in IMMIGRATION_ROUTES.items():
        if st.button(route_name, key=f"rt_{route_name}", use_container_width=True):
            st.session_state.selected_topic = route_name
            st.session_state.qual_answers = []
            add_message("user", route_name)
            add_message("assistant", f"{route_data['summary']}\n\nTo help our solicitor prepare, please answer 2 quick questions:\n\n**1. {route_data['q1']}**")
            st.session_state.step = "qual_q1"
            st.rerun()

    render_nav_footer("service", "← All Services")

# ---------------------------------
# STEP 2B: PRE-QUALIFICATION QUESTION 1
# ---------------------------------
elif st.session_state.step == "qual_q1":
    route_data = IMMIGRATION_ROUTES[st.session_state.selected_topic]
    st.write(f"**{route_data['q1']}**")
    for opt in route_data["q1_opts"]:
        if st.button(opt, key=f"q1_{opt}", use_container_width=True):
            st.session_state.qual_answers.append(f"Q1: {opt}")
            add_message("user", opt)
            add_message("assistant", f"**2. {route_data['q2']}**")
            st.session_state.step = "qual_q2"
            st.rerun()

    render_nav_footer("immigration_topic", "← Routes")

# ---------------------------------
# STEP 2C: PRE-QUALIFICATION QUESTION 2
# ---------------------------------
elif st.session_state.step == "qual_q2":
    route_data = IMMIGRATION_ROUTES[st.session_state.selected_topic]
    st.write(f"**{route_data['q2']}**")
    for opt in route_data["q2_opts"]:
        if st.button(opt, key=f"q2_{opt}", use_container_width=True):
            st.session_state.qual_answers.append(f"Q2: {opt}")
            add_message("user", opt)
            add_message(
                "assistant",
                "Thank you! Based on your answers, our immigration team can review your eligibility and advise on next steps.\n\n"
                "Would you like to book a consultation?"
            )
            st.session_state.step = "followup"
            st.rerun()

    render_nav_footer("qual_q1", "← Previous")

# ---------------------------------
# STEP 2D: NON-IMMIGRATION SERVICE INFO
# ---------------------------------
elif st.session_state.step == "service_info":
    if st.button("📅 Request a Consultation", use_container_width=True):
        add_message("user", "Request a Consultation")
        add_message("assistant", "Please share your details below and our team will contact you.")
        st.session_state.step = "lead_form"
        st.rerun()

    render_nav_footer("service", "← All Services")

# ---------------------------------
# STEP 3: IMMIGRATION FOLLOW-UP CTA
# ---------------------------------
elif st.session_state.step == "followup":
    if st.button("📅 Book an Eligibility Assessment", use_container_width=True):
        add_message("user", "Book an Eligibility Assessment")
        add_message("assistant", "Please complete the short form below so a solicitor can review your answers and contact you.")
        st.session_state.step = "lead_form"
        st.rerun()

    if st.button("← Check another immigration route", use_container_width=True):
        st.session_state.step = "immigration_topic"
        st.rerun()

    render_nav_footer("service", "← All Services")

# ---------------------------------
# STEP 4: LEAD CAPTURE FORM
# ---------------------------------
elif st.session_state.step == "lead_form":
    qual_summary = " | ".join(st.session_state.qual_answers)
    with st.form("contact_form"):
        name = st.text_input("Full Name *")
        email = st.text_input("Email Address *")

        st.markdown("<small><strong>Phone / WhatsApp Number (optional)</strong></small>", unsafe_allow_html=True)
        col_code, col_num = st.columns([1.2, 1.8])
        with col_code:
            country_label = st.selectbox("Code", list(COUNTRY_CODES.keys()), label_visibility="collapsed")
        with col_num:
            phone_digits = st.text_input("Mobile number", placeholder="e.g. 7700900123", label_visibility="collapsed")

        notes = st.text_area("Additional details (optional)")
        consent = st.checkbox("I consent to Legend Solicitors contacting me regarding my enquiry in line with their Privacy Policy. *")
        submitted = st.form_submit_button("Submit Enquiry")

        if submitted:
            validation_errors, formatted_phone = validate_contact_inputs(name, email, country_label, phone_digits)
            if not consent:
                validation_errors.append("Please tick the consent box to proceed.")

            if validation_errors:
                for err in validation_errors:
                    st.error(err)
            else:
                save_lead(
                    name.strip(),
                    email.strip(),
                    formatted_phone,
                    st.session_state.selected_service,
                    st.session_state.selected_topic,
                    qual_summary,
                    notes.strip(),
                )
                add_message("user", f"Submitted enquiry for {name.strip()} ({email.strip()})")
                add_message(
                    "assistant",
                    f"Thank you, **{name.strip()}**! Your enquiry regarding **{st.session_state.selected_topic}** "
                    "has been logged. A specialist from **Legend Solicitors** will reach out shortly."
                )
                st.session_state.step = "done"
                st.rerun()

    render_nav_footer("service", "← Cancel")

# ---------------------------------
# STEP 5: COMPLETED
# ---------------------------------
elif st.session_state.step == "done":
    if st.button("Start a new conversation", use_container_width=True):
        st.session_state.clear()
        st.rerun()