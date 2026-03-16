import csv
import uuid
from datetime import datetime
import json
import re
import os
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import inch

def load_departments(file_path="departments.json"):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    full_path = os.path.join(base_dir, file_path)
    with open(full_path, "r", encoding="utf-8") as f:
        return json.load(f)


def find_department_by_category(category, departments):
    category = category.strip().lower()
    for dept in departments:
        if dept.get("issue_category", "").lower() == category:
            return dept
    return None


def get_category_options(departments):
    return [dept.get("category_display", dept.get("issue_category", "Unknown").title()) for dept in departments]


def get_department_by_display(category_display, departments):
    for dept in departments:
        display_name = dept.get(
            "category_display", dept.get("issue_category", "").title())
        if display_name == category_display:
            return dept
    return None


def clean_json_response(text):
    text = text.strip()
    text = re.sub(r"^```json", "", text)
    text = re.sub(r"^```", "", text)
    text = re.sub(r"```$", "", text)
    return text.strip()


def generate_ticket_id():
    return "TKT-" + str(uuid.uuid4())[:8].upper()


def save_ticket(name, roll_number, issue, category, department, priority, file_path="tickets.csv"):
    ticket_id = generate_ticket_id()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "Open"

    with open(file_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            ticket_id,
            name,
            roll_number,
            issue,
            category,
            department,
            status,
            priority,
            created_at
        ])

    return ticket_id

def generate_ticket_pdf(ticket_id, name, roll_number, issue, category, department, priority, status="Open"):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    pdf_folder = os.path.join(base_dir, "generated_tickets")

    if not os.path.exists(pdf_folder):
        os.makedirs(pdf_folder)

    file_path = os.path.join(pdf_folder, f"{ticket_id}.pdf")

    c = canvas.Canvas(file_path, pagesize=A4)
    width, height = A4

    # Title
    c.setFont("Helvetica-Bold", 20)
    c.setFillColor(colors.darkblue)
    c.drawString(50, height - 50, "CampusGuide AI - Complaint Ticket")

    # Line under title
    c.setStrokeColor(colors.grey)
    c.line(50, height - 60, width - 50, height - 60)

    # Section header
    c.setFont("Helvetica-Bold", 14)
    c.setFillColor(colors.black)
    c.drawString(50, height - 100, "Ticket Details")

    # Ticket content
    c.setFont("Helvetica", 12)

    details = [
        f"Ticket ID: {ticket_id}",
        f"Student Name: {name}",
        f"Roll Number: {roll_number}",
        f"Issue: {issue}",
        f"Category: {category}",
        f"Department: {department}",
        f"Priority: {priority}",
        f"Status: {status}",
        f"Generated On: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ]

    y = height - 130
    for line in details:
        c.drawString(60, y, line)
        y -= 25

    # Footer note
    c.setFont("Helvetica-Oblique", 10)
    c.setFillColor(colors.darkgray)
    c.drawString(50, 50, "Please carry this ticket while visiting the concerned department.")

    c.save()
    return file_path