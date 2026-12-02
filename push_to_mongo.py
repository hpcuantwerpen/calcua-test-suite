#! /usr/bin/python3
"""Usage: ./push_to_mongo.py [report]

POSTs every test case of $CALCUA_LOGDIR/reports/<report>.json (default last-<cluster>) to the
CalcUA API ($CALCUA_API/add_reframe/), each with a fresh MUNGE credential (munge -n).
Only users in the API's allow list may push.
Stops at the first refused test case. CALCUA_API_CA=<root.crt> verifies the server.
"""
import json, os, subprocess, sys

if {'-h', '--help'} & set(sys.argv[1:]):
    sys.exit(print(__doc__))
api = os.getenv('CALCUA_API', 'https://service.antwerpen.vsc:27016') + '/add_reframe/'
logdir = os.getenv('CALCUA_LOGDIR', '/apps/antwerpen/reframe/logs')   # same default as calcua_config.py
report = sys.argv[1] if len(sys.argv) > 1 else 'last-' + os.getenv('VSC_INSTITUTE_CLUSTER', '')
if report == 'last-':
    sys.exit('VSC_INSTITUTE_CLUSTER is not set: pass the report name, e.g. ./push_to_mongo.py last-vaughan')

import requests, urllib3
urllib3.disable_warnings()   # the server certificate comes from Caddy's own CA

with open(f'{logdir}/reports/{report}.json') as f:
    tests = [test for run in json.load(f)['runs'] for test in run['testcases']]
session = requests.Session()
try:
    for n, test in enumerate(tests):
        cred = subprocess.check_output(['munge', '-n'], universal_newlines=True).strip()  # munge refuses a replay
        r = session.post(api, json=test, headers={'Authorization': 'Munge ' + cred},
                         verify=os.getenv('CALCUA_API_CA', False), timeout=60)
        if not r.text.startswith('Result:'):   # the API's answer for a stored test case
            sys.exit(f'{api}: HTTP {r.status_code} {r.text.strip()[:200]} ({n} of {len(tests)} pushed)')
except (OSError, subprocess.CalledProcessError, requests.RequestException) as err:
    sys.exit(f'push failed: {err}')
print(f'{report}: {len(tests)} test cases pushed to {api}')
