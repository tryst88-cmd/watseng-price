"""Compare the Git baseline with report-only and enforced CSP on loopback."""
import re
import subprocess
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASELINE = subprocess.check_output(["git", "show", "34ee501:index.html"], cwd=ROOT)
CANDIDATE = (ROOT / "index.html").read_bytes()
META = re.compile(rb'<meta http-equiv="Content-Security-Policy" content="([^"]+)">')
POLICY = META.search(CANDIDATE)[1].decode()


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        pages = {"/baseline": BASELINE, "/report": META.sub(b"", CANDIDATE), "/enforce": CANDIDATE}
        if self.path not in pages:
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        if self.path == "/report":
            self.send_header("Content-Security-Policy-Report-Only", POLICY)
        self.end_headers()
        self.wfile.write(pages[self.path])


with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=ROOT)) as server:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        for width in (1366, 390):
            reference = None
            for mode in ("baseline", "report", "enforce"):
                page = browser.new_page(viewport={"width": width, "height": 844})
                errors = []
                page.add_init_script("window.violations=[]; addEventListener('securitypolicyviolation', e=>violations.push(e.violatedDirective+' '+e.blockedURI));")
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", lambda entry: errors.append(entry.text) if entry.type == "error" else None)
                page.on("requestfailed", lambda request: errors.append(request.url + " " + str(request.failure)))
                page.on("response", lambda response: errors.append(response.url + " " + str(response.status)) if response.status >= 400 else None)
                page.route("https://hits.sh/**", lambda route: route.fulfill(content_type="image/svg+xml", body='<svg xmlns="http://www.w3.org/2000/svg" width="80" height="20"/>'))
                page.goto(f"http://127.0.0.1:{server.server_port}/{mode}")
                page.locator("#introMotion").wait_for(state="hidden", timeout=10000)
                rows = page.locator("tr.row:visible")
                initial = rows.count()
                assert initial > 0
                page.locator("#q").fill("zzzz-no-matching-tour")
                assert rows.count() == 0
                page.locator("#q").fill("")
                assert rows.count() == initial
                if page.locator("#deskModeNav").is_visible():
                    page.locator('#deskModeNav button').nth(1).click()
                    assert page.locator("#deskFilterOptions button").count() > 0
                    page.locator("#deskFilterClose").click()
                else:
                    page.locator("#regTrigger").click()
                    assert page.locator("#regTrigger").get_attribute("aria-expanded") == "true"
                    page.locator("#regTrigger").click()
                if page.locator("#hsGo").is_visible():
                    page.locator("#hsGo").click()
                    page.locator("#hsPop").wait_for(state="visible")
                    page.locator('#hsWa[href^="https://wa.me/"]').wait_for(state="attached")
                assert page.locator('tr.row a[href^="https://wa.me/"]:visible').first.is_visible()
                assert not page.evaluate("violations"), page.evaluate("violations")
                assert not errors, errors
                result = (initial, page.title(), page.locator("h1").all_text_contents())
                if reference is None:
                    reference = result
                assert result == reference
                print(width, mode, "PASS", initial, flush=True)
                page.close()
    server.shutdown()
