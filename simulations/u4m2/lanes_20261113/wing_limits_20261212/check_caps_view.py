"""Exercise all four schedules, progress, sample links and camera controls in offline Chromium."""

from pathlib import Path
import os, shutil, json
from playwright.sync_api import sync_playwright

D = Path(__file__).parent / "results"
J = Path(os.environ.get("L", "/tmp"))
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=shutil.which("chromium"),
        args=[
            "--no-sandbox",
            "--enable-unsafe-swiftshader",
            "--use-angle=swiftshader",
            "--disable-dev-shm-usage",
        ],
    )
    context = browser.new_context(offline=True, viewport={"width": 1390, "height": 930})
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text[:140]) if m.type == "error" else None)
    page.set_content(
        (D / "ASRC-168-Constrained-Replay.html").read_text(),
        wait_until="domcontentloaded",
        timeout=80000,
    )
    page.wait_for_function(
        "document.querySelector('#error').textContent || document.querySelector('#clock').textContent",
        timeout=65000,
    )

    def proof():
        assert not errors, (errors, page.inner_text("#error"))
        assert page.inner_text("#error") == ""
        assert page.evaluate("document.body.scrollWidth <= innerWidth")

    proof()
    page.screenshot(path=str(J / "first.png"))
    print("Open", page.locator("#seen").inner_text(), page.locator("#which").inner_text())
    for idx in ["3", "2", "1", "0"]:
        page.select_option("#mode", idx)
        proof()
        assert page.locator("#ledger button").count() == 168
        assert page.locator("#bars .rope").count() == 12
        n = {"3": 14, "2": 16, "1": 19, "0": 17}[idx]
        assert page.locator("#pass option").count() == n
        assert page.inner_text("#qualified") == ("70 / 168 views" if idx == "0" else "168 / 168 views")
        if idx == "3":
            for elm, value, expected in [("mc", 100, 92), ("fc", 29.8, 71), ("bc", 26.9, 157)]:
                page.evaluate(
                    "([id,v])=>{let s=document.getElementById(id);s.value=v;s.dispatchEvent(new Event('input'))}",
                    [elm, value],
                )
                assert page.inner_text("#qualified") == f"{expected} / 168 views"
                page.click("#resetCaps")
        assert page.locator("#downloads a").count() == (8 if idx == "3" else 3)
        page.click("#start")
        assert page.inner_text("#seen") == "0 / 168"
        page.click("#below")
        if idx == "0":
            page.locator(".stage").screenshot(path=str(J / "below.png"))
        page.click("#rib")
        page.click("#home")
        page.click("#m5")
        page.click("#max")
        page.click("#maxbend")
        page.select_option("#speed", "30×")
        page.click("#play")
        page.wait_for_timeout(200)
        page.click("#play")
        page.select_option("#pass", str(n - 1))
        page.evaluate(
            "let q=document.getElementById('scrub');q.value=q.max;q.dispatchEvent(new Event('input'))"
        )
        assert page.inner_text("#seen") == "168 / 168"
        assert page.locator("#ledger button.done").count() == 168
        keys = page.locator("#ledger button").all_inner_texts()
        assert sorted(keys) == [
            f"A{n}-{i:03d}" for n, number in enumerate([80, 63, 25], 1) for i in range(1, number + 1)
        ]
        # Sample all three panels in each mode and check all route markers.
        for key in ["A1-040", "A1-079", "A2-003", "A2-006", "A2-063", "A3-025"]:
            page.locator("#ledger button", has_text=key).click()
            assert key in page.inner_text("#which")
            assert "Heating and imaging" in page.inner_text("#phase")
            assert "NaN" not in page.inner_text("main")
            proof()
        print("Mode", idx, "OK")
    page.set_viewport_size({"width": 390, "height": 844})
    page.evaluate("window.scrollTo(0,0)")
    proof()
    page.screenshot(path=str(J / "mobile.png"))
    print("Mobile OK")
    browser.close()
