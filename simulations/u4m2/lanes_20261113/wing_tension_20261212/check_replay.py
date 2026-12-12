"""Test the local viewer with the network disabled, including multi-stop timing."""

from pathlib import Path
import csv, json, os, shutil
from playwright.sync_api import sync_playwright

D = Path(__file__).resolve().parent / (
    "results/large_round" if "--large-round" in __import__("sys").argv else "results/upward"
)
meta = json.loads((D / "continuous.json").read_text())
shots = list(csv.DictReader((D / "stops.csv").open()))
with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=shutil.which("chromium"),
        args=[
            "--enable-unsafe-swiftshader",
            "--use-angle=swiftshader",
            "--disable-dev-shm-usage",
            "--no-sandbox",
        ],
    )
    ctx = browser.new_context(viewport=dict(width=1320, height=920), offline=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append(m.text[:160]) if m.type == "error" else None)
    page.set_content(next(D.glob("*.html")).read_text(), wait_until="domcontentloaded", timeout=95000)

    def proof():
        assert not errors, errors
        assert not page.inner_text("#err"), page.inner_text("#err")
        assert page.evaluate("document.body.scrollWidth<=innerWidth")

    try:
        page.wait_for_function(
            'document.querySelector("#err").textContent || document.querySelector("#clock").textContent',
            timeout=75000,
        )
        proof()
        assert page.locator("#bars .rope").count() == 12
        assert page.locator("#map button").count() == 168
        assert page.locator("#comparison .metric").count() == 2
        for anchor in page.locator("#downloads a").all():
            name = anchor.get_attribute("download")
            assert (
                anchor.evaluate("async e => await (await fetch(e.href)).text()")
                == (D / name).read_text()
            )
        page.evaluate("window.scrollTo(0,0)")
        assert page.locator("#map .verified").count() == len(shots) == meta["unique_targets"]
        assert page.locator("#targets option").count() == meta["entries"]
        for r in meta["runs"]:
            page.select_option("#targets", value="Run " + str(r["run"]))
            assert page.inner_text("#phase") == "Insertion"
            assert page.locator("#stops .done").count() == 0
            page.click("#steep")
            assert abs(float(page.inner_text("#m6").rstrip("°")) - r["max_M6_deg"]) < 0.006
            page.click("#peak")
            bars = [float(x) for x in page.locator("#bars b").all_inner_texts()]
            assert abs(max(bars) - r["tension_max_N"]) <= 0.006
            for n, key in enumerate(r["ids"]):
                page.locator("#stops button").nth(n).click()
                assert key in page.inner_text("#which")
                assert page.inner_text("#phase") == "Heating and imaging"
                assert page.locator("#stops .done").count() == n
                expected = next(float(x["peak_hold_N"]) for x in shots if x["id"] == key)
                peak = max(float(v) for v in page.locator("#bars b").all_inner_texts())
                assert abs(expected - peak) <= 0.006
                if r["run"] == 1 and n == 1 and os.environ.get("J"):
                    page.screenshot(path=str(Path(os.environ["J"]) / "head.png"))
            page.click("#exit")
            assert page.locator("#stops .done").count() == len(r["ids"])
            page.locator("#scrub").press("End")
            assert page.inner_text("#phase") == "Returned outside"
            proof()
        page.locator("#map .verified").first.click()
        assert page.inner_text("#phase") == "Heating and imaging"
        page.locator("#map .open").first.click()
        assert "Open" in page.inner_text("#why")
        if "--large-round" in __import__("sys").argv:
            page.click("#bore")
            assert page.inner_text("#phase") == "Insertion"
            assert 3.81 < float(page.locator("#scrub").input_value()) < 3.85
            if os.environ.get("J"):
                page.screenshot(path=str(Path(os.environ["J"]) / "bore.png"))
        page.click("#under")
        page.click("#start")
        page.click("#play")
        page.wait_for_function('Number(document.querySelector("#scrub").value)>0.06')
        page.click("#play")
        page.click("#home")
        proof()
        page.evaluate("window.scrollTo(0,0)")
        if os.environ.get("J"):
            page.screenshot(path=str(Path(os.environ["J"]) / "full.png"))
        page.set_viewport_size(dict(width=390, height=844))
        page.click("#start")
        page.click("#shot")
        page.evaluate("window.scrollTo(0,0)")
        if os.environ.get("J"):
            page.screenshot(path=str(Path(os.environ["J"]) / "mobile.png"))
        proof()
        result = dict(
            chromium=browser.version,
            offline=True,
            viewports=["1320x920", "390x844"],
            runs=meta["entries"],
            holds_reviewed=len(shots),
            rope_bars=12,
            ledger_size=168,
            page_errors=errors,
        )
        print(result)
        if "--record" in __import__("sys").argv:
            (D / "viewer_test.json").write_text(json.dumps(result, indent=2) + "\n")
    finally:
        print("Player messages", errors, page.inner_text("#err"))
        browser.close()
