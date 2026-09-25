import os
import uuid
import threading
import tempfile

from flask import Flask, render_template, request, send_file, jsonify, abort

try:
    from dotenv import load_dotenv
    load_dotenv()  # loads GOOGLE_PSI_API_KEY / VT_API_KEY from a local .env file, if present
except ImportError:
    pass  # python-dotenv is optional; env vars can still be set directly in the shell

from utils.audit import run_audit
from utils.pdf_generator import build_pdf

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# On Vercel (and most serverless hosts) only /tmp is writable — everything
# else in the deployment is read-only. VERCEL is set automatically in that
# environment, so we switch the reports directory accordingly.
if os.environ.get("VERCEL"):
    REPORTS_DIR = os.path.join(tempfile.gettempdir(), "reports")
else:
    REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# Simple in-memory store: report_id -> audit result dict
# (Fine for local/demo use. Swap for a real DB/cache for production.)
RESULTS = {}
LOCK = threading.Lock()


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/audit", methods=["POST"])
def audit():
    url = request.form.get("url", "").strip()
    if not url:
        return render_template("index.html", error="Please enter a URL.")

    result = run_audit(url)
    report_id = str(uuid.uuid4())

    with LOCK:
        RESULTS[report_id] = result

    if result.get("error"):
        return render_template("index.html", error=result["error"])

    return render_template("report.html", result=result, report_id=report_id)


@app.route("/api/audit", methods=["POST"])
def api_audit():
    """JSON API endpoint: POST {"url": "example.com"} -> full JSON result."""
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "Missing 'url' field"}), 400

    result = run_audit(url)
    report_id = str(uuid.uuid4())
    with LOCK:
        RESULTS[report_id] = result
    result["report_id"] = report_id
    return jsonify(result)


@app.route("/download-pdf/<report_id>", methods=["GET"])
def download_pdf(report_id):
    with LOCK:
        result = RESULTS.get(report_id)
    if not result:
        abort(404, description="Report not found or has expired. Please run the audit again.")

    filename = f"audit_{report_id}.pdf"
    filepath = os.path.join(REPORTS_DIR, filename)
    build_pdf(result, filepath)

    return send_file(
        filepath,
        as_attachment=True,
        download_name=f"website_audit_report.pdf",
        mimetype="application/pdf",
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
