#!/usr/bin/env python3
"""Extract a report's result_query and run on remote (old) + local (new) DB,
then diff normalized CSV output."""
import json, re, subprocess, sys, os

BASE = "/home/davidlinux/PycharmProjects"
REMOTE_CFG = f"{BASE}/config/settings_postgis_remote.json"
LOCAL_CFG = f"{BASE}/config/settings_postgis.json"

def db_connstr(cfg_path, env="prd"):
    cfg = json.load(open(cfg_path))
    d = cfg["databases"][env]
    return f"host={d['host']} port={d['port']} dbname={d['database']} user={d['user']} password={d['password']}"

REMOTE = db_connstr(REMOTE_CFG).replace(" port=5432 ", " port=5433 ")
LOCAL = db_connstr(LOCAL_CFG)

def extract_query(path):
    src = open(path).read()
    m = re.search(r'result_query\s*=\s*"""(.*?)"""', src, re.S)
    if not m:
        raise SystemExit("no result_query found")
    return m.group(1).strip().rstrip(";").strip()

def run(connstr, sql):
    cmd = ["psql", connstr, "-c", f"COPY ({sql}) TO STDOUT WITH CSV HEADER"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr)
    return r.stdout

def normalize(csv_text):
    lines = [ln.strip() for ln in csv_text.splitlines() if ln.strip()]
    return "\n".join(sorted(lines))

def main():
    if len(sys.argv) < 2:
        print("usage: compare_report.py ReportXXXX.py")
        sys.exit(1)
    report_path = sys.argv[1]
    sql = extract_query(report_path)
    name = os.path.basename(report_path).replace(".py", "")
    os.makedirs("/tmp/kilo/reports", exist_ok=True)
    try:
        remote_out = run(REMOTE, sql)
    except SystemExit as e:
        print(f"{name}: BLOCKED (remote failed)\n{e}")
        open(f"/tmp/kilo/reports/{name}_remote.csv", "w").write(str(e))
        sys.exit(1)
    try:
        local_out = run(LOCAL, sql)
    except SystemExit as e:
        print(f"{name}: BLOCKED (local failed)\n{e}")
        open(f"/tmp/kilo/reports/{name}_local.csv", "w").write(str(e))
        sys.exit(1)
    open(f"/tmp/kilo/reports/{name}_remote.csv", "w").write(remote_out)
    open(f"/tmp/kilo/reports/{name}_local.csv", "w").write(local_out)
    if normalize(remote_out) == normalize(local_out):
        print(f"{name}: IDENTICAL (remote {len(remote_out.splitlines())} lines vs local {len(local_out.splitlines())})")
    else:
        print(f"{name}: DIFFERENT (remote {len(remote_out.splitlines())} lines vs local {len(local_out.splitlines())})")

if __name__ == "__main__":
    main()
