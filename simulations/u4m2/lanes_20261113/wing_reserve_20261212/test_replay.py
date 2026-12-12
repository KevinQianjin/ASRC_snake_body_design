"""Offline browser smoke test for the route player. No network access is needed."""

from pathlib import Path
from playwright.sync_api import sync_playwright
import shutil, sys, os

base = Path(sys.argv[1])
out = Path(os.environ.get("L", "/tmp"))
html = (base / "ASRC-168-Route-Replay.html").read_text()
with sync_playwright() as pw:
    b = pw.chromium.launch(
        executable_path=shutil.which("chromium"),
        args=[
            "--no-sandbox",
            "--enable-unsafe-swiftshader",
            "--use-angle=swiftshader",
            "--disable-dev-shm-usage",
        ],
    )
    ctx = b.new_context(offline=True, viewport={"width": 1390, "height": 960})
    p = ctx.new_page()
    errors = []
    p.on("pageerror", lambda e: errors.append(str(e)))
    p.on(
        "console", lambda m: errors.append(m.text[:180]) if m.type == "error" else None
    )
    p.set_content(html, wait_until="domcontentloaded", timeout=65000)
    p.wait_for_function(
        'document.querySelector("#error").textContent || document.querySelector("#whole").textContent',
        timeout=65000,
    )

    def check():
        assert p.inner_text("#error") == "" and not errors, (
            p.inner_text("#error"),
            errors,
        )
        assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
        assert "NaN" not in p.inner_text("main")

    check()
    assert p.locator("#ledger button").count() == 168
    assert p.locator("#bars .rope").count() == 12
    assert p.locator("#pass option").count() == 12
    assert p.inner_text("#qualified") == "168 / 168 views"
    p.screenshot(path=str(out / "route_desktop.png"))

    def press(q):
        p.locator("#" + q).evaluate("e=>e.click()")

    for t in ["entryStart", "loadPeak", "allrib", "bendPeak", "lastOut", "cover"]:
        press(t)
        print(
            t,
            p.inner_text("#which"),
            p.inner_text("#peak"),
            p.inner_text("#bend"),
            p.inner_text("#whole"),
            flush=True,
        )
        if t == "loadPeak":
            assert "25.98" in p.inner_text("#peak")
        if t == "bendPeak":
            assert "97.96" in p.inner_text("#bend")
        if t == "allrib":
            assert "A3-" in p.inner_text("#which")
            p.locator(".stage").screenshot(path=str(out / "route_rib.png"))
        check()
    for i in range(11):
        p.select_option("#pass", str(i))
        press("transfer")
        assert "Reposition" in p.inner_text("#phase")
    for id in ("A1-048", "A1-080", "A2-062", "A3-025"):
        p.locator("#ledger button", has_text=id).evaluate("e=>e.click()")
        assert id in p.inner_text("#which") and "Heating" in p.inner_text("#phase")
    for x in [
        "home",
        "below",
        "rib",
        "follow",
        "start",
        "next",
        "prev",
        "max",
        "m5",
        "maxbend",
    ]:
        press(x)

    def move(id, t):
        p.locator("#" + id).evaluate(
            "(q,t)=>{q.value=t;q.dispatchEvent(new Event('input'))}", t
        )

    move("fc", 25.9)
    assert p.inner_text("#qualified") != "168 / 168 views"
    press("resetCaps")
    press("start")
    assert p.inner_text("#seen") == "0 / 168"
    p.select_option("#speed", "60×")
    press("play")
    p.wait_for_function('parseFloat(document.querySelector("#missionline").value)>0')
    press("play")
    move("missionline", 1.0e5)
    assert (
        p.inner_text("#seen") == "168 / 168"
        and p.locator("#ledger .done").count() == 168
    )
    print(
        "Complete",
        p.inner_text("#whole"),
        p.inner_text("#seen"),
        p.locator("#downloads a").count(),
        "downloads",
    )
    assert p.inner_text("#whole") == "45:34 / 45:34"
    check()
    p.set_viewport_size(dict(width=390, height=844))
    press("loadPeak")
    p.screenshot(path=str(out / "route_phone.png"))
    check()
    p.set_viewport_size(dict(width=1024, height=768))
    press("allrib")
    p.screenshot(path=str(out / "route_tablet.png"))
    check()
    b.close()
    print("OFFLINE OK")
