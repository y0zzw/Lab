import http.server
import json
import glob
import os

CSV_DIR = "/home/yu/Projects/output/openmeteo"
PORT = 5050

class WeatherHandler(http.server.BaseHTTPRequestHandler):

    def do_GET(self):
        if self.path == "/dates":
            self.handle_dates()
        elif self.path.startswith("/forecast?start="):
            start = self.path.split("=")[1]
            self.handle_forecast(start)
        else:
            self.send_response(404)
            self.end_headers()

    def handle_dates(self):
        pattern = os.path.join(CSV_DIR, "中壢_14天天氣預報_*.csv")
        files = sorted(glob.glob(pattern), reverse=True)[:10]
        dates = []
        for f in files:
            basename = os.path.basename(f)
            part = basename.replace("中壢_14天天氣預報_", "").replace(".csv", "")
            start = part.split("-")[0]
            dates.append(start)
        body = json.dumps(dates, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def handle_forecast(self, start):
        pattern = os.path.join(CSV_DIR, f"中壢_14天天氣預報_{start}-*.csv")
        matches = glob.glob(pattern)
        if not matches:
            self.send_response(404)
            self.end_headers()
            return
        filepath = matches[0]
        lines = None
        for enc in ("utf-8-sig", "cp950"):
            try:
                with open(filepath, encoding=enc) as f:
                    lines = f.read().splitlines()
                break
            except UnicodeDecodeError:
                continue
        if lines is None:
            self.send_response(500)
            self.end_headers()
            return
        rows = []
        for line in lines[1:]:
            if not line.strip():
                continue
            parts = line.split(",")
            rows.append({
                "date": parts[0],
                "temperature": float(parts[1]),
                "light": float(parts[2]),
                "humidity": float(parts[3]),
            })
        body = json.dumps(rows, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    server = http.server.HTTPServer(("0.0.0.0", PORT), WeatherHandler)
    print(f"Weather server running on port {PORT}")
    server.serve_forever()
