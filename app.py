from flask import Flask, request, jsonify, render_template
from transformers import pipeline
import json
import os
from datetime import datetime
import smtplib
from email.message import EmailMessage



KEYLOGGER_DATA_PATH = "Keylogger-data"
FINAL_DATA_PATH = "final-outcome"
EMAIL_CONFIG_FILE = "email_config.txt"



def load_email_password():
    try:
        with open(EMAIL_CONFIG_FILE, "r") as f:
            return f.read().strip()  
    except FileNotFoundError:
        print("Error: Email config file not found!")
        return None


ORG_EMAIL = "yourmail@gmail.com"  #Replace with your Email
ORG_PASSWORD = "xxxx xxxx xxxx" #Replace with your App Password or use load_email_password() 
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
ADMIN_EMAIL = "xxxxxx@gmail.com" #Replace with Admin Email


app = Flask(__name__)
sentiment_analyzer = pipeline("sentiment-analysis", model="distilbert-base-uncased-finetuned-sst-2-english")



def send_alert_email(employee_name, text, file_path):
    """Sends an email alert to the admin with the flagged message and attached JSON file."""
    try:
        msg = EmailMessage()
        msg["Subject"] = f"Alert: Unwanted Words Detected from {employee_name}"
        msg["From"] = ORG_EMAIL
        msg["To"] = ADMIN_EMAIL
        msg.set_content(f"""
        Dear Admin,

        The following message from employee '{employee_name}' contains flagged words.

        ---- Message ----
        {text}

        Please review the attached file for details.

        Regards,
        Security System
        """)

        with open(file_path, "rb") as f:
            msg.add_attachment(f.read(), maintype="application", subtype="json", filename=os.path.basename(file_path))

        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(ORG_EMAIL, ORG_PASSWORD)
            server.send_message(msg)

        print("Alert email sent successfully.")
    except Exception as e:
        print(f"Error sending email: {e}")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/dashboard', methods=['GET','POST'])
def dashboard():
    """Processes keylogger data, analyzes sentiment, and triggers alerts for negative sentiment."""
    try:
        os.makedirs(FINAL_DATA_PATH, exist_ok=True)

        for filename in os.listdir(KEYLOGGER_DATA_PATH):
            file_path = os.path.join(KEYLOGGER_DATA_PATH, filename)

            with open(file_path, "r") as file:
                text = file.read().strip()

            if not text:
                continue  

           
            result = sentiment_analyzer(text)[0]
            sentiment = result["label"]
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

           
            employee_name = os.path.splitext(filename)[0]

           
            json_record = {
                "EMPLOYEE": employee_name,
                "TIME": timestamp,
                "MESSAGE": text,
                "SENTIMENT": sentiment
            }

            final_file_path = os.path.join(FINAL_DATA_PATH, f"{employee_name}.json")
            with open(final_file_path, "w") as json_file:
                json.dump(json_record, json_file, indent=4)

           
            if sentiment == "NEGATIVE":
                send_alert_email(employee_name, text, final_file_path)

        return render_template("dashboard.html") 

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/get-history", methods=["GET"])
def get_history():
    """Reads all JSON files from final-data and returns them as a list."""
    try:
        records = []
        for filename in os.listdir(FINAL_DATA_PATH):
            file_path = os.path.join(FINAL_DATA_PATH, filename)
            with open(file_path, "r") as file:
                records.append(json.load(file))
        return jsonify(records)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True)