import os
import json
import streamlit as st
from dotenv import load_dotenv
from google import genai
from faq_data import FAQS

from utils import (
    load_departments,
    find_department_by_category,
    get_category_options,
    get_department_by_display,
    clean_json_response,
    save_ticket,
    generate_ticket_pdf
)
from prompt import SYSTEM_PROMPT

load_dotenv()

st.set_page_config(page_title="CampusGuide AI", page_icon="🎓", layout="wide")

st.title("🎓 CampusGuide AI")
st.subheader("Find the correct university department for your problem")

st.markdown("## Frequently Asked Questions")

faq_questions = ["Select a question"] + [faq["question"] for faq in FAQS]
selected_faq = st.selectbox("Choose a common question", faq_questions)

if selected_faq != "Select a question":
    selected_faq_data = next(
        (faq for faq in FAQS if faq["question"] == selected_faq), None
    )

    if selected_faq_data:
        st.markdown("### FAQ Answer")
        st.write(f"**Answer:** {selected_faq_data['answer']}")
        st.write(f"**Department:** {selected_faq_data['department']}")
        st.write(f"**Location:** {selected_faq_data['location']}")
        st.write("**Required Documents:**")
        for doc in selected_faq_data["documents"]:
            st.write(f"- {doc}")
        st.info(f"Next Step: {selected_faq_data['next_step']}")

st.markdown("## Student Details")

col_a, col_b = st.columns(2)
with col_a:
    student_name = st.text_input("Enter your name")
with col_b:
    roll_number = st.text_input("Enter your roll number")

departments = load_departments()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    api_key = st.secrets.get("GEMINI_API_KEY", None)

if not api_key:
    st.error("GEMINI_API_KEY not found.")
    st.stop()

client = genai.Client(api_key=api_key)

if "result_mode" not in st.session_state:
    st.session_state.result_mode = None

if "result_data" not in st.session_state:
    st.session_state.result_data = None

st.markdown("## Select your issue")

category_options = ["Select Category"] + get_category_options(departments)
selected_category = st.selectbox("Choose Category", category_options)

selected_problem = None
selected_dept = None

if selected_category != "Select Category":
    selected_dept = get_department_by_display(selected_category, departments)
    problem_options = ["Select Problem"] + selected_dept["problems"]
    selected_problem = st.selectbox("Choose Problem", problem_options)

st.markdown("## Or describe your issue")
user_issue = st.text_area(
    "Type your issue here",
    height=120,
    placeholder="Example: My scholarship is not updated and I don't know where to go."
)

if st.button("Find Department"):
    if selected_dept and selected_problem and selected_problem != "Select Problem":
        st.session_state.result_mode = "dropdown"
        st.session_state.result_data = {
            "selected_category": selected_category,
            "selected_problem": selected_problem,
            "selected_dept": selected_dept
        }

    elif user_issue.strip():
        with st.spinner("Analyzing your issue with Gemini..."):
            try:
                prompt = f"""
{SYSTEM_PROMPT}

Student issue:
{user_issue}
"""
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )

                raw_text = response.text
                cleaned = clean_json_response(raw_text)
                result = json.loads(cleaned)

                category = result.get("category", "").lower()
                urgency = result.get("urgency", "medium")
                docs = result.get("required_documents", [])
                reason = result.get("reason", "")

                dept = find_department_by_category(category, departments)

                if dept:
                    st.session_state.result_mode = "ai"
                    st.session_state.result_data = {
                        "dept": dept,
                        "urgency": urgency,
                        "reason": reason,
                        "docs": docs,
                        "user_issue": user_issue
                    }
                else:
                    st.warning(
                        "Issue detected, but no matching department found in departments.json")
                    st.json(result)

            except Exception as e:
                st.error(f"Error: {e}")

    else:
        st.warning(
            "Please either select a problem from dropdown or type your issue.")

st.markdown("---")
st.markdown("## Result")

if st.session_state.result_mode == "dropdown" and st.session_state.result_data:
    data = st.session_state.result_data
    selected_category = data["selected_category"]
    selected_problem = data["selected_problem"]
    selected_dept = data["selected_dept"]

    st.success(f"Recommended Department: {selected_dept['department_name']}")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Selected Issue")
        st.write(f"**Category:** {selected_category}")
        st.write(f"**Problem:** {selected_problem}")
        st.write(f"**Priority Level:** {selected_dept['priority_level']}")

    with col2:
        st.markdown("### Department Details")
        st.write(f"**Office Location:** {selected_dept['office_location']}")
        st.write(f"**Office Hours:** {selected_dept['office_hours']}")
        st.write(f"**Contact Email:** {selected_dept['contact_email']}")
        st.write(f"**Contact Phone:** {selected_dept['contact_phone']}")
        st.write(
            f"**Alternate Department:** {selected_dept['alternate_department']}")

    st.markdown("### Required Documents")
    for doc in selected_dept["required_documents"]:
        st.write(f"- {doc}")

    st.info(
        f"Visit **{selected_dept['department_name']}** for this issue. "
        f"If not resolved, contact **{selected_dept['alternate_department']}**."
    )

    if st.button("Generate Complaint Ticket for Selected Issue"):
        if not student_name.strip() or not roll_number.strip():
            st.warning("Please enter your name and roll number first.")
        else:
            ticket_id = save_ticket(
                name=student_name,
                roll_number=roll_number,
                issue=selected_problem,
                category=selected_dept["issue_category"],
                department=selected_dept["department_name"],
                priority=selected_dept["priority_level"]
            )

            pdf_path = generate_ticket_pdf(
                ticket_id=ticket_id,
                name=student_name,
                roll_number=roll_number,
                issue=selected_problem,
                category=selected_dept["issue_category"],
                department=selected_dept["department_name"],
                priority=selected_dept["priority_level"]
            )

            st.success(f"Complaint ticket generated successfully: {ticket_id}")

            with open(pdf_path, "rb") as pdf_file:
                st.download_button(
                    label="Download Ticket PDF",
                    data=pdf_file,
                    file_name=f"{ticket_id}.pdf",
                    mime="application/pdf"
                )

elif st.session_state.result_mode == "ai" and st.session_state.result_data:
    data = st.session_state.result_data
    dept = data["dept"]
    urgency = data["urgency"]
    reason = data["reason"]
    docs = data["docs"]
    user_issue_saved = data["user_issue"]

    st.success(f"Recommended Department: {dept['department_name']}")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### AI Analysis")
        st.write(f"**Detected Category:** {dept['category_display']}")
        st.write(f"**Urgency:** {urgency}")
        st.write(f"**Reason:** {reason}")
        st.write("**Likely Required Documents:**")
        for d in docs:
            st.write(f"- {d}")

    with col2:
        st.markdown("### Department Details")
        st.write(f"**Office Location:** {dept['office_location']}")
        st.write(f"**Office Hours:** {dept['office_hours']}")
        st.write(f"**Contact Email:** {dept['contact_email']}")
        st.write(f"**Contact Phone:** {dept['contact_phone']}")
        st.write(f"**Alternate Department:** {dept['alternate_department']}")

    st.markdown("### Stored Required Documents")
    for d in dept["required_documents"]:
        st.write(f"- {d}")

    st.info(
        f"Visit **{dept['department_name']}** with your documents. "
        f"If your issue is not resolved, go to **{dept['alternate_department']}**."
    )

    if st.button("Generate Complaint Ticket for AI Issue"):
        if not student_name.strip() or not roll_number.strip():
            st.warning("Please enter your name and roll number first.")
        else:
            ticket_id = save_ticket(
                name=student_name,
                roll_number=roll_number,
                issue=user_issue_saved,
                category=dept["issue_category"],
                department=dept["department_name"],
                priority=urgency
            )

            pdf_path = generate_ticket_pdf(
                ticket_id=ticket_id,
                name=student_name,
                roll_number=roll_number,
                issue=user_issue_saved,
                category=dept["issue_category"],
                department=dept["department_name"],
                priority=urgency
            )

            st.success(f"Complaint ticket generated successfully: {ticket_id}")

            with open(pdf_path, "rb") as pdf_file:
                st.download_button(
                    label="Download Ticket PDF",
                    data=pdf_file,
                    file_name=f"{ticket_id}.pdf",
                    mime="application/pdf"
                )
