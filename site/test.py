from pathlib import Path
from playwright.sync_api import sync_playwright
import json
import os
import filecmp

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from test_discovery import inventory, PAGES, PROJECT_PAGES, PUBLIC as public

inventory()
for file in ("registry.json", "LICENSE", "assets/logo.svg", "assets/idemify.mp4"):
    assert filecmp.cmp(file, public / Path(file).name, shallow=False)


class StaticHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def test_routes(browser):
    handler = partial(StaticHandler, directory=str(public))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        root = f"http://127.0.0.1:{server.server_port}/"
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            page = browser.new_page(java_script_enabled=False)
            for path in PAGES:
                assert page.goto(root + path).status == 200
                assert page.locator("h1").is_visible()
                about = page.locator("header nav").get_by_role("link", name="About", exact=True)
                assert about.is_visible() and about.evaluate("a => a.href") == root + "about/"
                assert "Founded by Eric Gould" in page.locator("footer").inner_text()
                if path in PROJECT_PAGES:
                    assert "Eric Gould" in page.locator("main .byline").inner_text()
                    assert page.locator("main h2").count() >= 3
                    if path == "why-i-created-idemify/":
                        lead = page.inner_text("main .lead")
                        description = page.get_attribute('meta[name="description"]', "content")
                        assert "Phanify" in lead and description and lead != description
                        question = page.inner_text("main strong")
                        assert "doing the same thing twice" in question
                        full = (public / "llms-full.txt").read_text()
                        assert lead in full and question in full
                    continue
                assert page.locator("pre").first.is_visible()
                assert page.locator("main a").first.is_visible()
                if path:
                    assert page.locator("pre code").first.inner_text().strip()
                    assert page.locator("main a.btn").is_visible()
            page.close()
            for width in (320, 390, 1440):
                page = browser.new_page(viewport={"width": width, "height": 900},
                                        reduced_motion="reduce")
                page.goto(root)
                page.locator("header nav").get_by_role("link", name="About", exact=True).click()
                page.wait_for_url(root + "about/")
                assert page.inner_text("h1") == "About Idemify"
                for path in PAGES[1:]:
                    page.goto(root + path)
                    assert page.evaluate("document.documentElement.scrollWidth") <= width, path
                    if path in PROJECT_PAGES:
                        other = next(p for p in PROJECT_PAGES if p != path)
                        page.locator(f'main a[href="../{other}"]').click()
                        page.wait_for_url(root + other)
                        continue
                    demo = page.locator("main a.btn")
                    target = demo.get_attribute("href").split("#")[1]
                    demo.click()
                    page.wait_for_url(root + "#" + target)
                    assert page.locator("#" + target).is_visible()
                    assert page.evaluate("document.documentElement.scrollWidth") <= width
                page.locator('a[aria-controls="player"]').first.click()
                assert page.locator("#player").evaluate("e=>!e.inert")
                page.keyboard.press("Escape")
                assert page.locator("#movie").evaluate("v=>v.paused")
                page.close()
        finally:
            server.shutdown()


suites = [
    json.loads(f.read_text())
    for f in Path(os.getenv("VECTORS", "registry-vectors")).glob("*.json")
]
count = len(json.loads(Path("site/public/registry.json").read_text())["definitions"])
assert len(suites) == count > 0
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    test_routes(b)
    for width in [1440, 390, 320]:
        p = b.new_page(
            viewport={"width": width, "height": 900}, reduced_motion="reduce"
        )
        errors = []
        p.on("pageerror", lambda e: errors.append(str(e)))
        p.goto((public / "index.html").resolve().as_uri())
        assert p.locator('link[rel="canonical"]').get_attribute("href") == "https://idemify.org/"
        links = p.locator('a[aria-controls="player"]')
        assert links.count() == 2
        movie = p.locator("#movie")
        url = p.url
        for i, link in enumerate(links.all()):
            assert link.is_visible() and "Watch the film" in link.inner_text()
            link.click()
            assert p.url == url and p.locator("#intro").evaluate("e=>e.inert")
            assert movie.evaluate("v=>v.controls && v.playsInline && !v.muted && v.volume>0")
            if movie.evaluate("v=>!!v.canPlayType('video/mp4; codecs=\"avc1.64001f, mp4a.40.2\"')"):
                p.wait_for_function("!document.querySelector('video').paused && document.querySelector('video').currentTime > 0")
                assert " · " in link.text_content()
            else:
                p.wait_for_selector("#playHelp")
            assert p.locator("#player").evaluate("e=>!e.inert")
            if i:
                p.keyboard.press("Escape")
            else:
                p.click("#closeFilm")
            assert movie.evaluate("v=>v.paused")
            assert p.locator("#player").evaluate("e=>e.inert")
            assert link.evaluate("e=>e===document.activeElement")
        assert p.locator('a[href="./registry.json"]').is_visible()
        print(
            width,
            errors,
            p.evaluate("document.documentElement.scrollWidth"),
            p.locator("#list button").count(),
        )
        assert not errors and p.locator("#list button").count() == count
        assert p.evaluate("document.documentElement.scrollWidth") <= width
        cycle = p.locator("#cycle")
        assert cycle.get_attribute("aria-label") == "Play URI examples"
        height = p.locator(".uriHero").bounding_box()["height"]
        for i, taxonomy in enumerate(["calendar", "mail", "file", "action"]):
            p.locator(".uriChoices button").nth(i).click()
            assert p.inner_text("#sample").startswith(f"idemify:{taxonomy}/")
            assert p.evaluate("document.documentElement.scrollWidth") <= width
            assert p.locator(".uriHero").bounding_box()["height"] == height
        if width == 1440:
            p.emulate_media(reduced_motion="no-preference")
            cycle.click()
            p.wait_for_function("document.querySelector('#sample').textContent.startsWith('idemify:calendar/')")
            cycle.click()
            assert cycle.get_attribute("aria-label") == "Play URI examples"
            p.emulate_media(reduced_motion="reduce")
        p.click('a[href="#governance"]')
        assert p.locator("#request option").count() == 8
        partner = p.inner_text("#govTarget")
        for idx in (0, 1):
            p.select_option("#request", index=idx)
            assert p.inner_text("#govAction") == "idemify:action/mail/send"
            assert p.inner_text("#govTarget") == partner
            assert p.locator("#decisions span").all_inner_texts() == ["Allowed", "Denied", "Denied"]
        for idx, answers in [(2, ["Approval required", "Denied", "Denied"]),
                             (3, ["Allowed", "Allowed", "Denied"]),
                             (4, ["Approval required", "Approval required", "Denied"]),
                             (5, ["Denied", "Denied", "Approval required"]),
                             (6, ["Denied"] * 3), (7, ["Denied"] * 3)]:
            p.select_option("#request", index=idx)
            assert p.locator("#decisions span").all_inner_texts() == answers
            if idx == 5:
                assert p.inner_text("#govAction") == "idemify:action/acme.example/payroll/adjust"
            assert p.evaluate("document.documentElement.scrollWidth") <= width
        p.click('a[href="#access"].primary')
        assert p.inner_text("#uri") == "idemify:calendar/google.com/collections/work/events/board"
        p.click("#once")
        assert p.inner_text("#change") == "11:00"
        p.click("#again")
        p.click("#deny")
        assert p.inner_text("#change") == "11:00"
        p.click("#again")
        p.click("#session")
        assert p.inner_text("#change") == "12:00"
        p.click("#again")
        assert "Existing permission" in p.inner_text("#permission")
        p.click("#tryDelete")
        assert "blocked" in p.inner_text("#permission")
        assert p.inner_text("#change") == "10:00"
        p.select_option("#actor", label="Agent B")
        assert p.is_visible("#once") and p.is_disabled("#forget")
        p.select_option("#actor", label="Agent A")
        p.select_option("#meeting", "team")
        assert p.inner_text("#uri").endswith("/team") and p.is_visible("#once")
        p.select_option("#meeting", "board")
        assert not p.is_visible("#once")
        p.click("#forget")
        p.click("#again")
        assert p.is_visible("#once")
        p.click("#clearAccess")
        assert p.inner_text("#change") == "10:00 → 11:00"
        assert p.evaluate("document.documentElement.scrollWidth") <= width
        p.click('a[href="#mail"]')
        p.click("#mailSend")
        assert p.inner_text("#mailCount") == "Sent: 1"
        for role in ("To", "Cc", "Bcc"):
            p.select_option("#mailRole", label=role)
            p.click("#mailSend")
            assert role + " lee@example.net" in p.inner_text("#mailStatus")
            p.click("#mailDeny")
            assert p.inner_text("#mailCount") == "Sent: 1"
        p.click("#mailSend")
        p.click("#mailOnce")
        assert p.inner_text("#mailCount") == "Sent: 2"
        p.click("#mailSend")
        assert p.is_visible("#mailOnce")
        p.select_option("#mailMode", "reject")
        assert not p.is_visible("#mailOnce")
        p.click("#mailSend")
        assert "Blocked" in p.inner_text("#mailStatus")
        assert p.inner_text("#mailCount") == "Sent: 2"
        p.get_by_label("Allowlist lee@example.net").check()
        p.click("#mailSend")
        assert p.inner_text("#mailCount") == "Sent: 3"
        p.click("#mailReset")
        assert p.inner_text("#mailCount") == "Sent: 0"
        p.fill("#query", "mail recipient")
        assert p.inner_text("#key") == "idemify:mail/recipients/alex%40example.org"
        assert "undefined" not in p.inner_text("#name")
        p.fill("#query", "file google item")
        p.locator("#list button").filter(has_text="file / item").first.click()
        p.fill("#query", "")
        for state in ["Held by A", "Held by A", "Available", "Held by B", "Available"]:
            p.click("#step")
            assert p.text_content("#lock") == state
        p.fill("#fields input", "a/b%20")
        assert p.inner_text("#key").endswith("a%2Fb%2520")
        p.fill("#fields input", "..")
        assert p.is_disabled("#copy")
        p.fill("#query", "no-such-entry")
        assert not p.is_visible("#detail")
        p.fill("#query", "calendar google event")
        assert p.locator("#list button").count() > 0
        p.fill("#query", "")
        assert p.locator("#list button").count() == count
        passed = p.evaluate(
            """suites=>suites.flatMap(s=>s.cases.map(c=>{let d=definitions.find(d=>Object.entries(s.selector).every(([k,v])=>d[k]===v));try{return identify(d,c.attributes)===c.expected}catch{return !!c.error}})).filter(Boolean).length""",
            suites,
        )
        assert passed == sum(len(s["cases"]) for s in suites) > 0
        print(passed, "vectors passed")
        assert not errors
        p.close()
    b.close()
