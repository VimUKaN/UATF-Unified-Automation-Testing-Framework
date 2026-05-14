import argparse
import os
from datetime import datetime

# Reuse your existing tests
from automation.tests import test_example, test_google
from automation.mobile_tests import test_android_settings_app

REPORT_FILE = "test_report.txt"


def append_log(test_key, status, details, duration_seconds):
    log_entry = (
        f"{datetime.now()} | {test_key} | {status} | {details} | Duration: {duration_seconds:.2f}s"
    )
    with open(REPORT_FILE, "a", encoding="utf-8") as f:
        f.write(log_entry + "\n")


def timed_run(test_func):
    import time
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
    import time
    suite_start = time.perf_counter()
    results = []

    for test_key, func in suite_tests:
        status, details, duration = safe_timed_run(func)
        append_log(test_key, status, details, duration)
        results.append((test_key, status, details, duration))

    suite_total = time.perf_counter() - suite_start
    return results, suite_total


def print_results(suite_name, results, suite_total):
    print(f"\n=== {suite_name} ===")
    print(f"Total Suite Time: {suite_total:.2f}s\n")

    for name, status, details, duration in results:
        print(f"- {name:7} | {status:5} | {duration:.2f}s | {details}")

    passed = sum(1 for _, s, _, _ in results if s == "PASS")
    failed = sum(1 for _, s, _, _ in results if s == "FAIL")
    errored = sum(1 for _, s, _, _ in results if s == "ERROR")

    print(f"\nSummary: PASS={passed}, FAIL={failed}, ERROR={errored}\n")


def export_html_report(output_file="uatf_report.html"):
    # Import the HTML export logic from your Flask app by reusing report file parsing
    import re

    def parse_line(line):
        parts = [p.strip() for p in line.split("|")]
        ts = parts[0] if len(parts) > 0 else ""
        test_key = parts[1] if len(parts) > 1 else ""
        status = parts[2] if len(parts) > 2 else "ERROR"
        details = parts[3] if len(parts) > 3 else ""

        duration = None
        m = re.search(r"Duration:\s*([0-9.]+)s", line)
        if m:
            duration = float(m.group(1))

        return ts, test_key, status, details, duration

    if not os.path.exists(REPORT_FILE):
        history = []
    else:
        with open(REPORT_FILE, "r", encoding="utf-8") as f:
            history = [x.strip() for x in f.readlines() if x.strip()]

    total = len(history)
    passed = sum(1 for x in history if "| PASS |" in x)
    failed = sum(1 for x in history if "| FAIL |" in x)
    errored = sum(1 for x in history if "| ERROR |" in x)

    rows = [parse_line(x) for x in history]
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    html = f"""
    <!doctype html>
    <html>
    <head>
      <meta charset="utf-8"/>
      <title>UATF CLI Report</title>
      <style>
        body {{ font-family: Arial, sans-serif; padding: 24px; }}
        .cards {{ display:flex; gap:12px; margin: 16px 0 22px; flex-wrap:wrap; }}
        .card {{ border:1px solid #eee; border-radius:10px; padding:14px 16px; min-width:160px; }}
        .card h3 {{ margin:0; font-size:14px; color:#555; }}
        .card p {{ margin:6px 0 0; font-size:24px; font-weight:700; }}
        table {{ width:100%; border-collapse:collapse; }}
        th, td {{ border-bottom:1px solid #eee; padding:10px; text-align:left; vertical-align:top; }}
        th {{ background:#fafafa; }}
        .PASS {{ color: green; font-weight:700; }}
        .FAIL {{ color: red; font-weight:700; }}
        .ERROR {{ color: orange; font-weight:700; }}
        .small {{ color:#666; font-size:12px; }}
      </style>
    </head>
    <body>
      <h1>UATF CLI Test Report</h1>
      <div class="small">Generated at: <b>{generated_at}</b></div>

      <div class="cards">
        <div class="card"><h3>Total Runs</h3><p>{total}</p></div>
        <div class="card"><h3>PASS</h3><p style="color:green">{passed}</p></div>
        <div class="card"><h3>FAIL</h3><p style="color:red">{failed}</p></div>
        <div class="card"><h3>ERROR</h3><p style="color:orange">{errored}</p></div>
      </div>

      <h2>Execution Log</h2>
      <table>
        <thead>
          <tr>
            <th>Timestamp</th>
            <th>Test</th>
            <th>Status</th>
            <th>Duration</th>
            <th>Details</th>
          </tr>
        </thead>
        <tbody>
    """

    for ts, test_key, status, details, duration in rows:
        dur = f"{duration:.2f}s" if duration is not None else "-"
        html += f"""
        <tr>
          <td class="small">{ts}</td>
          <td><b>{test_key}</b></td>
          <td class="{status}">{status}</td>
          <td>{dur}</td>
          <td>{details}</td>
        </tr>
        """

    html += """
        </tbody>
      </table>
    </body>
    </html>
    """

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(html)

    print(f"✅ HTML report generated: {output_file}")


def export_pdf_report(output_file="uatf_report.pdf"):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    import re

    def parse_line(line):
        parts = [p.strip() for p in line.split("|")]
        ts = parts[0] if len(parts) > 0 else ""
        test_key = parts[1] if len(parts) > 1 else ""
        status = parts[2] if len(parts) > 2 else "ERROR"
        duration = "-"
        m = re.search(r"Duration:\s*([0-9.]+)s", line)
        if m:
            duration = f"{float(m.group(1)):.2f}s"
        return ts, test_key, status, duration

    if not os.path.exists(REPORT_FILE):
        history = []
    else:
        with open(REPORT_FILE, "r", encoding="utf-8") as f:
            history = [x.strip() for x in f.readlines() if x.strip()]

    total = len(history)
    passed = sum(1 for x in history if "| PASS |" in x)
    failed = sum(1 for x in history if "| FAIL |" in x)
    errored = sum(1 for x in history if "| ERROR |" in x)

    c = canvas.Canvas(output_file, pagesize=A4)
    w, h = A4

    y = h - 50
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "UATF CLI Test Report")
    y -= 18

    c.setFont("Helvetica", 10)
    c.drawString(50, y, f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    y -= 16

    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, f"Total: {total}   PASS: {passed}   FAIL: {failed}   ERROR: {errored}")
    y -= 18

    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, "Latest 25 Runs (newest first)")
    y -= 14

    c.setFont("Helvetica", 9)
    recent = history[-25:] if len(history) > 25 else history
    for line in reversed(recent):
        ts, test_key, status, duration = parse_line(line)
        out = f"{ts} | {test_key} | {status} | {duration}"
        c.drawString(50, y, out[:115])
        y -= 12
        if y < 60:
            c.showPage()
            y = h - 50
            c.setFont("Helvetica", 9)

    c.save()
    print(f"✅ PDF report generated: {output_file}")


def main():
    parser = argparse.ArgumentParser(description="UATF CLI Runner (CI/CD Simulation)")
    parser.add_argument(
        "--suite",
        choices=["web", "mobile", "full"],
        default="full",
        help="Which suite to run (default: full)"
    )
    parser.add_argument(
        "--report",
        choices=["none", "html", "pdf", "both"],
        default="both",
        help="Generate reports after run (default: both)"
    )
    args = parser.parse_args()

    web_suite = [("example", test_example), ("google", test_google)]
    mobile_suite = [("mobile", test_android_settings_app)]

    if args.suite == "web":
        suite_name = "Web Suite"
        selected = web_suite
    elif args.suite == "mobile":
        suite_name = "Mobile Suite"
        selected = mobile_suite
    else:
        suite_name = "Full Suite"
        selected = web_suite + mobile_suite

    results, suite_total = run_suite(selected)
    print_results(suite_name, results, suite_total)

    if args.report in ("html", "both"):
        export_html_report("uatf_report.html")
    if args.report in ("pdf", "both"):
        export_pdf_report("uatf_report.pdf")


if __name__ == "__main__":
    main()
