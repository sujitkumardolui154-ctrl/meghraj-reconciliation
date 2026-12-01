#!/usr/bin/env python3
"""Credential-free TLS and HTTP preflight. Never sends tokens or AWB identifiers."""
import datetime
import socket
import ssl
import sys
import urllib.error
import urllib.request

TARGETS = [
    ("sbi_preview_login", "sbi-preview.13-232-241-221.sslip.io", "/login"),
    ("tracking_provider_tls", "crm.markerp.in", None),
]

def tls_check(host):
    context = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=8) as raw:
        with context.wrap_socket(raw, server_hostname=host) as connection:
            cert = connection.getpeercert()
            return connection.version(), cert.get("notAfter", "unknown")

def http_check(host, path):
    url = f"https://{host}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "AWB-QA-Preflight/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status
    except urllib.error.HTTPError as exc:
        return exc.code

if __name__ == "__main__":
    print("AWB_QA_PREFLIGHT=READ_ONLY_NO_CREDENTIALS")
    print("TIME_UTC=" + datetime.datetime.now(datetime.timezone.utc).isoformat())
    errors = 0
    for label, host, path in TARGETS:
        try:
            version, expiry = tls_check(host)
            print(f"{label}_TLS=PASS version={version} expires={expiry}")
            if path is not None:
                status = http_check(host, path)
                print(f"{label}_HTTP_STATUS={status}")
                if status != 200:
                    print(f"{label}_HTTP=REVIEW")
                    errors += 1
                else:
                    print(f"{label}_HTTP=PASS")
        except (OSError, ssl.SSLError) as exc:
            print(f"{label}_TLS=FAIL error_type={type(exc).__name__}")
            errors += 1
    print("CREDENTIAL_ROTATION=NOT_TESTED")
    print("EMPLOYEE_AUTH=NOT_TESTED")
    print("AWB_POD_DRS=NOT_TESTED")
    print("FINANCIAL_APPLY=LOCKED")
    print("PRODUCTION_RELEASE=BLOCKED")
    sys.exit(1 if errors else 0)
