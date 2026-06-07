from flask import Flask, render_template, request, redirect
import smtplib
import pandas as pd
import re
import os
import time
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

app = Flask(__name__)

# =====================================================
# CONFIGURATION
# =====================================================

SENDER_EMAIL = "your_mail@gmail.com"
SENDER_PASSWORD = "app_password"

UPLOAD_FOLDER = "uploads"

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# =====================================================
# EMAIL VALIDATION
# =====================================================

def is_valid_email(email):

    pattern = r'^[\w\.-]+@[\w\.-]+\.\w+$'

    return re.match(pattern, email)

# =====================================================
# HTML TEMPLATE
# =====================================================

def create_html_template(name, message):

    return f"""
    <html>

    <body style="font-family: Arial;">

        <div style="
            padding:20px;
            background:#f5f5f5;
            border-radius:10px;
        ">

            <h2 style="color:blue;">
                Hello {name},
            </h2>

            <p>{message}</p>

            <br>

            <b>Regards,</b><br>
            College Management

        </div>

    </body>

    </html>
    """

# =====================================================
# HOME PAGE
# =====================================================

@app.route('/')

def index():

    return render_template("index.html")

# =====================================================
# SEND MAIL
# =====================================================

@app.route('/send_mail', methods=['POST'])

def send_mail():

    subject = request.form['subject']

    message = request.form['message']

    department = request.form['department']

    csv_file = request.files['csv_file']

    attachment = request.files['attachment']

    # Save uploaded CSV
    csv_path = os.path.join(
        app.config['UPLOAD_FOLDER'],
        csv_file.filename
    )

    csv_file.save(csv_path)

    # Save attachment
    attachment_path = None

    if attachment.filename != "":

        attachment_path = os.path.join(
            app.config['UPLOAD_FOLDER'],
            attachment.filename
        )

        attachment.save(attachment_path)

    # Load CSV
    students = pd.read_csv(csv_path)

    # Department Filter
    if department != "ALL":

        students = students[
            students['department'] == department
        ]

    # Remove duplicates
    students = students.drop_duplicates(
        subset=['email']
    )

    # Counters
    total = 0
    success = 0
    failed = 0
    invalid = 0

    logs = []

    try:

        server = smtplib.SMTP(
            "smtp.gmail.com",
            587
        )

        server.starttls()

        server.login(
            SENDER_EMAIL,
            SENDER_PASSWORD
        )

        # =============================================
        # SEND LOOP
        # =============================================

        for index, row in students.iterrows():

            name = row['name']

            email = row['email']

            total += 1

            # Email validation
            if not is_valid_email(email):

                invalid += 1

                logs.append(
                    f"Invalid Email: {email}"
                )

                continue

            try:

                msg = MIMEMultipart()

                msg['From'] = SENDER_EMAIL

                msg['To'] = email

                msg['Subject'] = subject

                # HTML content
                html = create_html_template(
                    name,
                    message
                )

                msg.attach(
                    MIMEText(html, 'html')
                )

                # Attachment
                if attachment_path:

                    with open(
                        attachment_path,
                        "rb"
                    ) as file:

                        part = MIMEBase(
                            'application',
                            'octet-stream'
                        )

                        part.set_payload(
                            file.read()
                        )

                    encoders.encode_base64(part)

                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename={attachment.filename}'
                    )

                    msg.attach(part)

                # Send email
                server.sendmail(
                    SENDER_EMAIL,
                    email,
                    msg.as_string()
                )

                success += 1

                current_time = datetime.now().strftime(
                    "%d-%m-%Y %H:%M:%S"
                )

                logs.append(
                    f"[SUCCESS] {email} - {current_time}"
                )

                time.sleep(1)

            except Exception as e:

                failed += 1

                logs.append(
                    f"[FAILED] {email} - {e}"
                )

        server.quit()

    except Exception as e:

        logs.append(f"SERVER ERROR: {e}")

    # Save Logs
    with open("mail_logs.txt", "w") as file:

        for log in logs:

            file.write(log + "\n")

    # Report Data
    report = {

        "total": total,
        "success": success,
        "failed": failed,
        "invalid": invalid,
        "logs": logs
    }

    return render_template(
        "report.html",
        report=report
    )

# =====================================================

if __name__ == "__main__":

    app.run(debug=True)