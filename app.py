from flask import Flask, render_template, request, send_from_directory, redirect, url_for, send_file, session
from datetime import datetime
import os
import time
import re

# Web automation
from automation.tests import test_example, test_google

# Mobile automation
from automation.mobile_tests import test_android_settings_app

app = Flask(__name__)
app.secret_key = "uatf_secret_key"   # REQUIRED for login sessions

REPORT_FILE = "test_report.txt"
SCREENSHOT_FOLDER = "screenshots"

HTML_REPORT_FILE = "uatf_report.html"
PDF_REPORT_FILE = "uatf_report.pdf"


# ------------------------
# READ TEST HISTORY
# ------------------------
def get_test_history():
    if not os.path.exists(REPORT_FILE):
        return []
    with open(REPORT_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]
    return list(reversed(lines))


# ------------------------
# SUMMARY + TREND DATA
# ------------------------
def get_summary_counts(history_lines):
    total = len(history_lines)
    passed = sum(1 for line in history_lines if "| PASS |" in line)
    failed = sum(1 for line in history_lines if "| FAIL |" in line)
    errored = sum(1 for line in history_lines if "| ERROR |" in line)
    return total, passed, failed, errored


def get_trend_data(history_lines, last_n=10):
    last_lines = history_lines[-last_n:] if len(history_lines) >= last_n else history_lines

    labels = []
    pass_data = []
    fail_data = []
    error_data = []

    for line in last_lines:
        if " | " in line:
            ts = line.split(" | ")[0]
        else:
            ts = "Unknown"

        short_label = ts[11:19] if len(ts) >= 19 else "Run"

        labels.append(short_label)

        if "| PASS |" in line:
            pass_data.append(1)
            fail_data.append(0)
            error_data.append(0)
        elif "| FAIL |" in line:
            pass_data.append(0)
            fail_data.append(1)
            error_data.append(0)
        else:
            pass_data.append(0)
            fail_data.append(0)
            error_data.append(1)

    return labels, pass_data, fail_data, error_data


def build_dashboard_context(extra=None):
    history = get_test_history()
    total, passed, failed, errored = get_summary_counts(history)
    trend_labels, trend_pass, trend_fail, trend_error = get_trend_data(history)

    ctx = {
        "history": history,
        "total": total,
        "passed": passed,
        "failed": failed,
        "errored": errored,
        "trend_labels": trend_labels,
        "trend_pass": trend_pass,
        "trend_fail": trend_fail,
        "trend_error": trend_error,
    }

    if extra:
        ctx.update(extra)

    return ctx


# ------------------------
# LOGGING
# ------------------------
def append_log(test_key, status, details, duration_seconds):
    log_entry = f"{datetime.now()} | {test_key} | {status} | {details} | Duration: {duration_seconds:.2f}s"
    with open(REPORT_FILE, "a", encoding="utf-8") as file:
        file.write(log_entry + "\n")


# ------------------------
# RUN HELPERS
# ------------------------
def timed_run(test_func):
    start = time.perf_counter()
    status, details = test_func()
    duration = time.perf_counter() - start
    return status, details, duration


def safe_timed_run(test_func):
    try:
        return timed_run(test_func)
    except Exception as e:
        return "ERROR", str(e), 0.0


def run_suite(suite_tests):
    suite_start = time.perf_counter()
    run_results = []

    for test_key, func in suite_tests:
        status, details, duration = safe_timed_run(func)
        append_log(test_key, status, details, duration)
        run_results.append((test_key, status, details, duration))

    suite_total_time = time.perf_counter() - suite_start
    return run_results, suite_total_time


# ------------------------
# AUTH ROUTES
# ------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        if username == "admin" and password == "1234":
            session["user"] = username
            return redirect(url_for("home"))
        else:
            return render_template("login.html", error="Invalid credentials")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))


# ------------------------
# ROUTES
# ------------------------
@app.route("/", methods=["GET"])
def home():
    if "user" not in session:
        return redirect(url_for("login"))

    return render_template("index.html", **build_dashboard_context())


@app.route("/run", methods=["POST"])
def run_one():
    if "user" not in session:
        return redirect(url_for("login"))

    test_name = request.form.get("test_name")

    try:
        if test_name == "example":
            status, details, duration = timed_run(test_example)
        elif test_name == "google":
            status, details, duration = timed_run(test_google)
        elif test_name == "mobile":
            status, details, duration = timed_run(test_android_settings_app)
        else:
            status, details, duration = "ERROR", "Invalid test selected", 0.0

        append_log(test_name, status, details, duration)

        return render_template(
            "index.html",
            **build_dashboard_context({
                "result": status,
                "details": details,
                "duration": duration,
            })
        )

    except Exception as e:
        return render_template(
            "index.html",
            **build_dashboard_context({
                "result": "ERROR",
                "details": str(e),
                "duration": 0.0,
            })
        )


@app.route("/run_suite", methods=["POST"])
def run_suite_route():
    if "user" not in session:
        return redirect(url_for("login"))

    suite_type = request.form.get("suite_type")

    web_suite = [
        ("example", test_example),
        ("google", test_google),
    ]
    mobile_suite = [
        ("mobile", test_android_settings_app),
    ]

    if suite_type == "web":
        suite_name = "Web Suite"
        selected_suite = web_suite
    elif suite_type == "mobile":
        suite_name = "Mobile Suite"
        selected_suite = mobile_suite
    else:
        suite_name = "Full Suite"
        selected_suite = web_suite + mobile_suite

    run_results, suite_total_time = run_suite(selected_suite)

    return render_template(
        "index.html",
        **build_dashboard_context({
            "suite_name": suite_name,
            "suite_results": run_results,
            "suite_total_time": suite_total_time,
        })
    )


@app.route("/clear_history", methods=["POST"])
def clear_history():
    if os.path.exists(REPORT_FILE):
        os.remove(REPORT_FILE)
    return redirect(url_for("home"))


@app.route("/screenshots/<filename>")
def serve_screenshot(filename):
    return send_from_directory(SCREENSHOT_FOLDER, filename)


# ------------------------
# EXPORT ROUTES
# ------------------------
@app.route("/export_html")
def export_html():
    history = get_test_history()
    total, passed, failed, errored = get_summary_counts(history)

    generated_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    html_content = f"""
    <html>
    <head>
        <title>UATF Report</title>
        <style>
            body {{ font-family: Arial; padding: 30px; }}
            h1 {{ margin-bottom: 10px; }}
            .stats {{ margin-bottom: 20px; }}
            .stats span {{ margin-right: 20px; font-weight: bold; }}
            table {{ border-collapse: collapse; width: 100%; }}
            th, td {{ border: 1px solid #ddd; padding: 8px; }}
            th {{ background-color: #f2f2f2; }}
        </style>
    </head>
    <body>
        <h1>UATF CLI Test Report</h1>
        <p><b>Generated at:</b> {generated_time}</p>

        <div class="stats">
            <span>Total: {total}</span>
            <span style="color:green;">PASS: {passed}</span>
            <span style="color:red;">FAIL: {failed}</span>
            <span style="color:orange;">ERROR: {errored}</span>
        </div>

        <h3>Execution Log</h3>

        <table>
            <tr>
                <th>Log Entry</th>
            </tr>
            {''.join([f"<tr><td>{line}</td></tr>" for line in history])}
        </table>
    </body>
    </html>
    """

    with open(HTML_REPORT_FILE, "w", encoding="utf-8") as f:
        f.write(html_content)

    return send_file(HTML_REPORT_FILE, as_attachment=True)


@app.route("/export_pdf")
def export_pdf():
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    history = get_test_history()
    total, passed, failed, errored = get_summary_counts(history)

    generated_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    c = canvas.Canvas(PDF_REPORT_FILE, pagesize=letter)

    y = 750

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "UATF CLI Test Report")
    y -= 20

    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Generated at: {generated_time}")
    y -= 20

    c.drawString(50, y, f"Total: {total}  PASS: {passed}  FAIL: {failed}  ERROR: {errored}")
    y -= 30

    c.setFont("Helvetica-Bold", 12)
    c.drawString(50, y, "Execution Log:")
    y -= 20

    c.setFont("Helvetica", 9)

    for line in history[:25]:
        c.drawString(50, y, line[:100])
        y -= 15
        if y < 50:
            c.showPage()
            c.setFont("Helvetica", 9)
            y = 750

    c.save()

    return send_file(PDF_REPORT_FILE, as_attachment=True)


# ------------------------
# MAIN
# ------------------------
if __name__ == "__main__":
    app.run(debug=True)
    