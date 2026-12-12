#!/usr/bin/env python3
"""Run a SQL file against the local (new) PostGIS DB. Usage: run_query_local.py file.sql"""
import json, subprocess, sys
cfg = json.load(open("/home/davidlinux/PycharmProjects/config/settings_postgis.json"))
d = cfg["databases"]["prd"]
connstr = f"host={d['host']} port={d['port']} dbname={d['database']} user={d['user']} password={d['password']}"
sql = open(sys.argv[1]).read()
r = subprocess.run(["psql", connstr, "-f", sys.argv[1]], capture_output=True, text=True)
print(r.stdout)
if r.returncode: print(r.stderr, file=sys.stderr); sys.exit(r.returncode)
