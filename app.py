from io import BytesIO
from openpyxl import Workbook
from flask import send_file
from flask import Flask, jsonify, send_from_directory
import requests
import os
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)

ODOO_URL = os.getenv("ODOO_URL")
ODOO_API_KEY = os.getenv("ODOO_API_KEY")

MODEL = "x_student_registration"

HEADERS = {
    "Authorization": f"Bearer {ODOO_API_KEY}",
    "Content-Type": "application/json",
}


def odoo_request(method, data):
    url = f"{ODOO_URL}/json/2/{MODEL}/{method}"
    response = requests.post(
        url,
        headers=HEADERS,
        json=data,
        timeout=30
    )
    response.raise_for_status()
    return response.json()


@app.route("/")
def home():
    return send_from_directory(".", "index.html")


@app.route("/students")
def students():
    try:
        # Discover the actual field names in Odoo
        fields_info = odoo_request("fields_get", {
            "attributes": ["string", "type"]
        })

        percentage_field = "x_studio_attendance_percentage"

        warning_field = next(
            (
                name for name, info in fields_info.items()
                if info.get("string", "").lower() == "attendance warning"
            ),
            None
        )

        fields = ["display_name", percentage_field]

        if warning_field:
            fields.append(warning_field)

        records = odoo_request("search_read", {
            "fields": fields,
            "limit": 500
        })

        result = []

        for record in records:
            result.append({
                "name": record.get("display_name", ""),
                "percentage": record.get(percentage_field) or 0,
                "warning": record.get(warning_field) or "Not Set"
                if warning_field else "Not Set"
            })

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/download-excel")
def download_excel():
    try:
        records = odoo_request("search_read", {
            "fields": [
                "display_name",
                "x_studio_attendance_percentage"
            ],
            "limit": 500
        })

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Student Attendance"

        sheet.append([
            "Student Name",
            "Attendance Percentage"
        ])

        for record in records:
            sheet.append([
                record.get("display_name", ""),
                record.get("x_studio_attendance_percentage", 0)
            ])

        output = BytesIO()
        workbook.save(output)
        output.seek(0)

        return send_file(
            output,
            as_attachment=True,
            download_name="SRITW_Attendance.xlsx",
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

    except Exception as e:
        return jsonify({"error": str(e)}), 500
@app.route("/attendance-summary")
def attendance_summary():
    try:
        response = requests.post(
            f"{ODOO_URL}/json/2/x_student_attendance/search_read",
            headers=HEADERS,
            json={
                "fields": ["x_studio_attendances_status"],
                "limit": 500
            },
            timeout=30
        )

        response.raise_for_status()
        records = response.json()

        summary = {
            "Present": 0,
            "Absent": 0,
            "Late": 0,
            "Half Day": 0
        }

        for record in records:
            status = record.get("x_studio_attendances_status")

            if status == "Present":
               summary["Present"] += 1
            elif status == "Absent":
               summary["Absent"] += 1
            elif status == "Late":
               summary["Late"] += 1
            elif status == "Half Day":
               summary["Half Day"] += 1

        return jsonify(summary)

    except Exception as e:
        return jsonify({"error": str(e)}), 500 
@app.route("/debug-attendance")
def debug_attendance():
    try:
        response = requests.post(
            f"{ODOO_URL}/json/2/x_student_attendance/search_read",
            headers=HEADERS,
            json={
                "fields": ["display_name", "x_studio_attendances_status"],
                "limit": 20
            },
            timeout=30
        )

        response.raise_for_status()
        return jsonify(response.json())

    except Exception as e:
        return jsonify({"error": str(e)}), 500
if __name__ == "__main__":
    app.run(debug=True)