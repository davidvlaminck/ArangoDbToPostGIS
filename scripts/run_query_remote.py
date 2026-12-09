#!/usr/bin/env python3
"""Run a SQL file against the remote (old) PostGIS DB. Usage: run_query_remote.py file.sql"""
import json, subprocess, sys
cfg = json.load(open("/home/davidlinux/PycharmProjects/config/settings_postgis_remote.json"))
d = cfg["databases"]["prd"]
connstr = f"host=127.0.0.1 port=5433 dbname={d['database']} user={d['user']} password={d['password']}"
r = subprocess.run(["psql", connstr, "-f", sys.argv[1]], capture_output=True, text=True)
print(r.stdout)
if r.returncode: print(r.stderr, file=sys.stderr); sys.exit(r.returncode)
