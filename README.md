# XML Blaster — README

A small, offline-friendly toolkit to send **1 special XML** followed by **N repeated XMLs** to an HTTP(S) endpoint.
Works without external libraries (no `requests` needed) — uses Python standard library only. Includes a tiny local echo server to verify payloads.

---

## Repo contents

```
.
├─ echo_server.py        # tiny local HTTP server that prints incoming headers/body
├─ xml_blaster.py        # main client (stdlib-only) that posts 1 + N XMLs
├─ first.xml             # sample first (special) XML payload
├─ repeat.xml            # sample repeated XML payload
└─ README.md             # this file
```

---

## Requirements

* Python 3.7+ (3.8/3.9/3.10 recommended)
* No pip installs required (stdlib-only)
* Optional: if you need to use `curl` or `Postman` for testing, those are useful but not required

---

## Quick start (local test)

1. Clone / copy the repo to your PC.
2. (Optional) Inspect or edit `first.xml` and `repeat.xml` — these are the payloads that will be sent.
3. Start the echo server (in a terminal):

```bash
python echo_server.py
# Server will print: Listening on http://0.0.0.0:8000
```

4. In another terminal, run the blaster:

```bash
python xml_blaster.py \
  --url http://localhost:8000 \
  --first-xml-file first.xml \
  --repeat-xml-file repeat.xml \
  --repeats 10 \
  --delay-ms 100 \
  --ctype "text/xml; charset=utf-8" \
  --bearer "test-token"
```

You should see console output from `xml_blaster.py` showing each request status, and on the echo server console you’ll see printed headers and body for every incoming POST.

---

## `xml_blaster.py` — usage & options

```
usage: xml_blaster.py --url URL --first-xml-file FILE --repeat-xml-file FILE [options]

Required:
  --url URL                      Endpoint URL (http:// or https://)
  --first-xml-file PATH          Path to the first (special) XML payload
  --repeat-xml-file PATH         Path to the repeated XML payload

Options:
  --repeats N                    Number of repeats after the first (default 10)
  --delay-ms MS                  Delay between requests in milliseconds (default 0)
  --ctype STR                    Content-Type header (default "text/xml; charset=utf-8")
  --soapaction STR               SOAPAction header (optional)
  --bearer STR                   Bearer token string to send as Authorization header
  --timeout FLOAT                Per-request timeout in seconds (default 30)
  --no-verify                    Disable TLS certificate verification (use for self-signed certs)
```

### Examples

Send 1 special + 10 repeats:

```bash
python xml_blaster.py \
  --url https://api.example.local/soap \
  --first-xml-file first.xml \
  --repeat-xml-file repeat.xml \
  --repeats 10 \
  --bearer "$(cat token.txt)" \
  --ctype "text/xml; charset=utf-8"
```

Send to local echo server (no auth):

```bash
python xml_blaster.py \
  --url http://localhost:8000 \
  --first-xml-file first.xml \
  --repeat-xml-file repeat.xml \
  --repeats 2
```

Use self-signed cert (skip verification):

```bash
python xml_blaster.py --url https://lab-server.local:8443 \
  --first-xml-file first.xml --repeat-xml-file repeat.xml --no-verify
```

---

## `echo_server.py` — usage & test

A tiny server that prints request headers and body. Useful to confirm the exact bytes your client sends.

Run:

```bash
python echo_server.py
# then POST to http://localhost:8000
```

Test quickly with `curl`:

```bash
curl -X POST http://localhost:8000 \
  -H "Content-Type: text/xml" \
  -H "Authorization: Bearer test" \
  --data-binary @first.xml
```

You will see the request headers and the full XML body printed in the server terminal.

---

## Sample XMLs

**first.xml**

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Request>
  <Message>First special XML</Message>
  <Run>1</Run>
  <Timestamp>2025-10-26T00:00:00Z</Timestamp>
</Request>
```

**repeat.xml**

```xml
<?xml version="1.0" encoding="UTF-8"?>
<Request>
  <Message>Repeated XML</Message>
  <Run>2</Run>
  <Timestamp>2025-10-26T00:00:00Z</Timestamp>
</Request>
```

---

## Dynamic values (optional)

If you want the first payload to contain a generated timestamp or unique MsgId, either:

* Edit `first.xml` before running, or
* Modify `xml_blaster.py` to replace a placeholder at runtime, e.g.:

```python
# inside main() before sending
first_xml = read_text(args.first_xml_file)
first_xml = first_xml.replace("{{NOW_ISO}}", datetime.utcnow().isoformat() + "Z")
```

Then use `{{NOW_ISO}}` inside `first.xml`.

---

## Troubleshooting

* **Blank/empty body at server / `javax.xml.bind.JAXBException: No input to parse`**

  * Ensure `--first-xml-file` / `--repeat-xml-file` point to existing files and are readable.
  * Ensure the endpoint receives the variable body (use `echo_server.py` or `httpbin.org/post` to inspect).
  * Confirm `Content-Type` header is appropriate (some SOAP servers expect `text/xml; charset=utf-8`).

* **Authorization header not present**

  * Provide `--bearer "TOKEN"` or `--bearer-file` logic if you added it. The script sets `Authorization: Bearer <token>` automatically.

* **SSL verify errors**

  * Use `--no-verify` for local/self-signed certs (not recommended for production).

* **CORS / browser issues**

  * This script is server-side and not subject to browser CORS. If you plan to run tests in-browser, host a proxy or use the local echo server.

* **I can’t install packages due to company proxy (Zscaler)**

  * This repo uses the standard library only, so no pip installs are required. If you do need external packages, use a company-approved wheel or configure pip to use the corporate proxy.

* **PyCharm lint errors / unresolved references**

  * Make sure the file is saved and run `File → Invalidate Caches / Restart` if PyCharm shows stale errors.
  * Ensure CLI args names use underscores in code (e.g., `args.first_xml_file`).

---

## Logging & enhancements

* The script prints a short response snippet and timing for each request. If you want per-request CSV logging, I can add an option `--log-file out.csv` which records: `index,status,ms,snippet`.
* If you want automatic retry logic for transient errors, I can add a small retry/backoff implementation.
* If you prefer a `requests`-based implementation (for features like session cookies, easy retries), I can provide that too — but note your environment may restrict pip installs.

---

## Security & Ethics

* Don’t use this tool to overwhelm or DDoS endpoints. Always test only against services you own/are authorized to test.
* Keep bearer tokens and secrets secure (don’t commit them into VCS).
* Use TLS for production endpoints.

---

## License

MIT-style — use, modify, and share. (Attribution appreciated.)

---

If you want, I can:

* Add a `--log-file` option that writes CSV logs,
* Add a placeholder-replacement example (auto MsgId/timestamp), or
* Produce a small PowerShell / Bash wrapper for Windows convenience.

Which would you like next?
