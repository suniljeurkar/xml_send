#!/usr/bin/env python3
import argparse, time, sys, textwrap, os
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def read_text_from_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read().strip()

def make_session(retries: int = 3, backoff: float = 0.3) -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=retries, connect=retries, read=retries, status=retries,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=False, backoff_factor=backoff, raise_on_status=False,
    )
    s.mount("http://", HTTPAdapter(max_retries=retry))
    s.mount("https://", HTTPAdapter(max_retries=retry))
    return s

def post_xml(session, url, xml, headers, timeout=30, verify_ssl=True):
    return session.post(url, data=xml.encode("utf-8"),
                        headers=headers, timeout=timeout, verify=verify_ssl)

def snippet(s: str, limit: int = 200) -> str:
    s = " ".join(s.split())
    return (s[:limit] + "…") if len(s) > limit else s

def main():
    ap = argparse.ArgumentParser(
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Send 1 special XML + N repeats to an endpoint.",
        epilog=textwrap.dedent("""
          • SOAP often needs Content-Type: "text/xml; charset=utf-8" and sometimes SOAPAction.
          • Add --bearer or --bearer-file to set Authorization: Bearer <token>.
          • For self-signed TLS, use --no-verify.
        """))
    ap.add_argument("--url", required=True)
    ap.add_argument("--ctype", default="text/xml; charset=utf-8")
    ap.add_argument("--soapaction", default="")
    ap.add_argument("--repeats", type=int, default=10)
    ap.add_argument("--delay-ms", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--retries", type=int, default=3)
    ap.add_argument("--no-verify", action="store_true")

    # --- Authorization (Bearer) ---
    ap.add_argument("--bearer", help="Bearer token string (Authorization: Bearer <token>)")
    ap.add_argument("--bearer-file", help="Path to a file that contains ONLY the bearer token")

    # XML inputs
    ap.add_argument("--first-xml-file")
    ap.add_argument("--repeat-xml-file")
    ap.add_argument("--first-xml")
    ap.add_argument("--repeat-xml")
    args = ap.parse_args()

    # Load XML bodies
    first_xml = args.first_xml or (read_text_from_file(args.first_xml_file) if args.first_xml_file else None)
    repeat_xml = args.repeat_xml or (read_text_from_file(args.repeat_xml_file) if args.repeat_xml_file else None)
    if not first_xml or not repeat_xml:
        sys.exit("Provide --first-xml/--first-xml-file AND --repeat-xml/--repeat-xml-file")

    # Headers
    headers = {"Content-Type": args.ctype}
    if args.soapaction:
        headers["SOAPAction"] = args.soapaction

    # Bearer token
    token = args.bearer or (read_text_from_file(args.bearer_file) if args.bearer_file else None) or os.getenv("BEARER_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    session = make_session(retries=args.retries)
    total = 1 + max(0, args.repeats)
    delay_s = max(0, args.delay_ms) / 1000.0
    verify_ssl = not args.no_verify

    print(f"POST to {args.url}")
    print(f"Content-Type: {headers['Content-Type']}")
    if "Authorization" in headers:
        print("Authorization: Bearer <redacted>")
    if args.soapaction:
        print(f"SOAPAction: {args.soapaction}")
    print(f"Total requests: {total} (1 special + {args.repeats} repeats)\n")

    def send_once(idx, xml):
        t0 = time.perf_counter()
        try:
            resp = post_xml(session, args.url, xml, headers, args.timeout, verify_ssl)
            ms = (time.perf_counter() - t0) * 1000
            print(f"[{idx}/{total}] {resp.status_code} in {ms:.0f} ms | {snippet(resp.text)}")
            return resp.ok
        except requests.RequestException as e:
            ms = (time.perf_counter() - t0) * 1000
            print(f"[{idx}/{total}] ERROR in {ms:.0f} ms | {e}")
            return False

    send_once(1, first_xml)
    for k in range(args.repeats):
        if delay_s: time.sleep(delay_s)
        send_once(2 + k, repeat_xml)

if __name__ == "__main__":
    main()
