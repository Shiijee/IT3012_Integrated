"""
IT 3012 Integration Hub
Runs on port 5003. Aggregates live data from all 3 systems.
"""
from flask import Flask, render_template, jsonify, request
import requests
from datetime import datetime

app = Flask(__name__)

# System URLs — update these with actual IPs on demo day
SYSTEMS = {
    "testpoint": {
        "name": "TestPoint",
        "color": "#2563eb",
        "icon": "📝",
        "url": "http://127.0.0.1:5000",
        "desc": "Online Examination System"
    },
    "voxify": {
        "name": "Voxify",
        "color": "#16a34a",
        "icon": "🗳️",
        "url": "http://127.0.0.1:5001",
        "desc": "Campus E-Voting System"
    },
    "newchange": {
        "name": "NewChange",
        "color": "#9333ea",
        "icon": "📚",
        "url": "http://127.0.0.1:5002",
        "desc": "Enrollment & Attendance System"
    }
}


def fetch(url, timeout=4):
    try:
        r = requests.get(url, timeout=timeout)
        if r.status_code == 200:
            return r.json(), None
        return None, f"HTTP {r.status_code}"
    except requests.exceptions.ConnectionError:
        return None, "offline"
    except requests.exceptions.Timeout:
        return None, "timeout"
    except Exception as e:
        return None, str(e)


def post_json(url, data, timeout=4):
    try:
        r = requests.post(url, json=data, timeout=timeout)
        return r.json(), r.status_code
    except requests.exceptions.ConnectionError:
        return {"error": "System offline"}, 503
    except Exception as e:
        return {"error": str(e)}, 500


@app.route('/')
def index():
    return render_template('hub.html', systems=SYSTEMS)


@app.route('/api/health')
def health():
    """Check all 3 systems are alive."""
    results = {}
    for key, sys in SYSTEMS.items():
        data, err = fetch(f"{sys['url']}/api/ping")
        results[key] = {
            "name": sys['name'],
            "status": "online" if data else "offline",
            "error": err,
            "url": sys['url']
        }
    return jsonify(results)


@app.route('/api/stats')
def stats():
    """Aggregate stats from all 3 systems."""
    tp_stats, tp_err = fetch(f"{SYSTEMS['testpoint']['url']}/api/stats")
    vx_stats, vx_err = fetch(f"{SYSTEMS['voxify']['url']}/api/stats")
    nc_stats, nc_err = fetch(f"{SYSTEMS['newchange']['url']}/api/stats")
    return jsonify({
        "testpoint": tp_stats or {"error": tp_err},
        "voxify": vx_stats or {"error": vx_err},
        "newchange": nc_stats or {"error": nc_err},
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })


@app.route('/api/elections')
def elections():
    data, err = fetch(f"{SYSTEMS['voxify']['url']}/api/elections")
    if err:
        return jsonify({"error": err}), 502
    return jsonify(data)


@app.route('/api/elections/<int:eid>/results')
def election_results(eid):
    data, err = fetch(f"{SYSTEMS['voxify']['url']}/api/elections/{eid}/results")
    if err:
        return jsonify({"error": err}), 502
    return jsonify(data)


@app.route('/api/students')
def students():
    data, err = fetch(f"{SYSTEMS['testpoint']['url']}/api/students")
    if err:
        return jsonify({"error": err}), 502
    return jsonify(data)


@app.route('/api/students/<student_id>')
def student_detail(student_id):
    tp_data, tp_err = fetch(f"{SYSTEMS['testpoint']['url']}/api/students/{student_id}")
    vx_data, _ = fetch(f"{SYSTEMS['voxify']['url']}/api/voters/status/{student_id}")
    nc_data, _ = fetch(f"{SYSTEMS['newchange']['url']}/api/students/{student_id}/enrollment")

    if tp_err and not tp_data:
        return jsonify({"error": tp_err}), 404 if tp_err == "HTTP 404" else 502

    return jsonify({
        "testpoint": tp_data,
        "voxify_voting_status": vx_data,
        "newchange_enrollment": nc_data
    })


@app.route('/api/voter-status/<student_id>')
def voter_status(student_id):
    data, err = fetch(f"{SYSTEMS['voxify']['url']}/api/voters/status/{student_id}")
    if err:
        return jsonify({"error": err}), 502
    return jsonify(data)


@app.route('/api/import-voters', methods=['POST'])
def import_voters():
    """Trigger Voxify to import students from TestPoint."""
    data = request.get_json(silent=True) or {}
    result, status = post_json(
        f"{SYSTEMS['voxify']['url']}/api/voters/import-from-testpoint", data
    )
    return jsonify(result), status


@app.route('/api/exam-results/<student_id>')
def exam_results(student_id):
    data, err = fetch(f"{SYSTEMS['testpoint']['url']}/api/students/{student_id}/exam-results")
    if err:
        return jsonify({"error": err}), 502
    return jsonify(data)


if __name__ == '__main__':
    print("=" * 50)
    print("  IT 3012 Integration Hub — port 5003")
    print(f"  TestPoint : {SYSTEMS['testpoint']['url']}")
    print(f"  Voxify    : {SYSTEMS['voxify']['url']}")
    print(f"  NewChange : {SYSTEMS['newchange']['url']}")
    print("=" * 50)
    app.run(debug=True, host='0.0.0.0', port=5003)
