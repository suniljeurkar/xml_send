#!/usr/bin/env python3
"""
xml_blaster.py - Standard-library XML blaster (no external 'requests' dependency)

Usage:
  python xml_blaster.py \
    --url http://localhost:8000 \
    --first-xml-file first.xml \
    --repeat-xml-file repeat.xml \
    --repeats 10 \
    --ctype "text/xml; charset=utf-8" \
    --bearer "token_here"

Notes:
  • Use --no-verify to skip TLS verification for local/self-signed servers.
  • The script prints short response snippets to the console.
"""

import argparse
import textwrap
import sys
import time
import ssl
from urllib.parse import urlsplit
import http.client


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def make_conn(parts, timeout, verify_ssl):
    host = parts.hostname
    port = parts.port
    if parts.scheme.lower() == "https":
        if verify_ssl:
            ctx = ssl.create_default_context()
        else:
            ctx = ssl._create_unverified_context()
        return http.client.HTTPSConnection(host, port or 443, timeout=timeout, context=ctx)
    else:
        return http.client.HTTPConnection(host, port or 80, timeout=timeout)


def send_once(idx, total, parts, body, headers, timeout, verify_ssl):
    path = parts.path or "/"
    if parts.query:
        path += "?" + parts.query

    conn = make_conn(parts, timeout, verify_ssl)
    t0 = time.perf_counter()
    try:
        body_bytes = body.encode("utf-8")
        # Ensure Content-Length header is present
        hdrs = dict(headers)
        hdrs["Content-Length"] = str(len(body_bytes))

        conn.request("POST", path, body=body_bytes, headers=hdrs)
        resp = conn.getresponse()
        data = resp.read()  # bytes
        dt_ms = (time.perf_counter() - t0) * 1000
        text = data.decode("utf-8", errors="replace")
        snippet = " ".join(text.split())
        if len(snippet) > 200:
            snippet = snippet[:200] + "…"
        print(f"[{idx}/{total}] {resp.status} {resp.reason} in {dt_ms:.0f} ms | {snippet}")
        return True
    except (OSError, ssl.SSLError) as e:
        # network / TLS errors
        dt_ms = (time.perf_counter() - t0) * 1000
        print(f"[{idx}/{total}] NETWORK ERROR in {dt_ms:.0f} ms | {e}")
        return False
    except Exception as e:
        # Catch-all for other unexpected errors (acceptable for small utility scripts)
        dt_ms = (time.perf_counter() - t0) * 1000
        print(f"[{idx}/{total}] ERROR in {dt_ms:.0f} ms | {e}")
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Send 1 special XML + N repeats (stdlib only)",
        epilog=textwrap.dedent(
            """
            Notes:
              • Works with http(s) endpoints, including SOAP.
              • For SOAP, set --ctype "text/xml; charset=utf-8" and optionally --soapaction.
              • Use --no-verify if your lab server has a self-signed cert.
            """
        ),
    )

    parser.add_argument("--url", required=True, help="Endpoint URL, e.g. http://localhost:8000")
    parser.add_argument("--first-xml-file", required=True, help="Path to FIRST (special) XML")
    parser.add_argument("--repeat-xml-file", required=True, help="Path to REPEAT XML")
    parser.add_argument("--repeats", type=int, default=10, help="Number of repeats after first (default 10)")
    parser.add_argument("--delay-ms", type=int, default=0, help="Delay between requests in ms")
    parser.add_argument("--ctype", default="text/xml; charset=utf-8", help="Content-Type header")
    parser.add_argument("--soapaction", default="", help="SOAPAction header if your API needs it")
    parser.add_argument("--bearer", default="", help="Bearer token for Authorization header")
    parser.add_argument("--timeout", type=float, default=30, help="Per-request timeout (seconds)")
    parser.add_argument("--no-verify", action="store_true", help="Disable TLS verification for HTTPS")

    args = parser.parse_args()

    parts = urlsplit(args.url)
    if parts.scheme not in ("http", "https"):
        sys.exit("URL must start with http:// or https://")

    first_xml = read_text(args.first_xml_file)
    repeat_xml = read_text(args.repeat_xml_file)

    total = 1 + max(0, args.repeats)
    delay_s = max(0, args.delay_ms) / 1000.0
    verify_ssl = not args.no_verify

    headers = {"Content-Type": args.ctype}
    if args.soapaction:
        headers["SOAPAction"] = args.soapaction
    if args.bearer:
        headers["Authorization"] = f"Bearer {args.bearer}"

    print(f"POST → {args.url}")
    print(f"Content-Type: {headers['Content-Type']}")
    if "Authorization" in headers:
        print("Authorization: Bearer <redacted>")
    if args.soapaction:
        print(f"SOAPAction: {args.soapaction}")
    print(f"Total: {total} (1 special + {args.repeats} repeats)\n")

    # First (special)
    send_once(1, total, parts, first_xml, headers, args.timeout, verify_ssl)

    # Repeats
    for k in range(args.repeats):
        if delay_s:
            time.sleep(delay_s)
        send_once(2 + k, total, parts, repeat_xml, headers, args.timeout, verify_ssl)


if __name__ == "__main__":
    main()
