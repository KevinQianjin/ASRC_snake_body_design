"""Exercise the self-contained viewer in a local, offline WebGL browser."""

from pathlib import Path
import json, os, shutil
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
R = ROOT / "results"
EXPECT = json.loads((R / "coverage.json").read_text())
PLAN = json.loads((R / "inspection_schedule.json").read_text())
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
    ctx = browser.new_context(viewport=dict(width=1440, height=950), offline=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda msg: print(msg.text[:120]) if msg.type == "error" else None)
    page.set_content(next(R.glob("*.html")).read_text(), wait_until="domcontentloaded", timeout=90000)
    try:
        page.wait_for_function('document.querySelector("#time").max > 0', timeout=65000)
        assert int(page.inner_text("#partial").split("/")[0]) == EXPECT["source_panel_round_trips"]
        assert page.locator("#records tr").count() == 168
        assert page.locator("#new-list button").count() == len(EXPECT["new"])
        assert page.locator("#ropes .rope").count() == 12
        assert page.locator("#schedule-run option").count() == 1 + PLAN["minimum_entries"]
        page.click("#capture")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=os.environ["J"] + "/capture.png")
        print(
            "first",
            page.inner_text("#batch-state"),
            page.inner_text("#time-readout"),
            page.inner_text("#pass-count"),
        )
        assert EXPECT["new"][0] in page.inner_text("#batch-state")
        page.click("#why-turn summary")
        page.click("#last-turn")
        assert page.input_value("#rate") == "0.25"
        assert "A1-064" in page.inner_text("#batch-state")
        assert float(page.input_value("#time")) > 0.0
        page.click("#play")
        assert page.inner_text("#play") == "Play"
        print("Turn review", page.inner_text("#batch-state"), page.inner_text("#time-readout"))
        for i in range(len(EXPECT["new"])):
            page.locator("#new-list button").nth(i).evaluate("b=>b.click()")
            page.click("#capture")
            assert EXPECT["new"][i] in page.inner_text("#batch-state")
            assert page.locator("#ropes strong").count() == 12
        page.select_option("#rate", value="100")
        page.click("#play-plan")
        page.wait_for_function(
            'document.querySelector("#batch-state").textContent.startsWith("Entry 2 ")||document.querySelector("#batch-state").textContent.startsWith("Entry 3 ")',
            timeout=28000,
        )
        print("sequence", page.inner_text("#batch-state"), page.inner_text("#pass-count"))
        page.click("#play-plan")
        assert page.inner_text("#play") == "Play"
        page.select_option("#paired-scan", index=1)
        page.click("#capture")
        assert "exposures" in page.inner_text("#pair-status")
        print("pair", page.inner_text("#pair-status"))
        picks = page.locator("#continuation .pick")
        assert picks.count() == 41
        expected = {r["id"] for r in __import__("csv").DictReader((R / "continuation.csv").open())}
        assert set(picks.evaluate_all("els=>els.map(e=>e.dataset.goal)")) == expected
        for goal in (EXPECT["new"][-1], *EXPECT["static_only"][:1], "A1-036"):
            page.click("#continuation summary")
            page.click(f'button[data-goal="{goal}"]')
            assert goal in page.inner_text("#batch-state")
            assert page.locator("#continuation").evaluate("e=>!e.open")
        assert "A1-036" in page.inner_text("#batch-state")
        assert "Complete route" not in page.inner_text("#status")
        print("unsolved", page.inner_text("#status")[:120])
        prior_count = page.inner_text("#pass-count")
        page.click("#bore-review summary")
        page.click("#bore-break")
        assert "A2-003" in page.inner_text("#batch-state")
        assert "Uncredited trial" in page.inner_text("#receipt")
        assert page.locator("#bore-strip i").count() == 103
        assert page.locator("#bore-strip .low").count() == 54
        pos = int(page.input_value("#bore-index"))
        page.click("#bore-play")
        page.wait_for_function(
            "v=>+document.getElementById('bore-index').value>v", arg=pos, timeout=10000
        )
        page.click("#bore-play")
        page.locator("#bore-index").evaluate("e=>{e.value=102;e.dispatchEvent(new Event('input'))}")
        assert "103 / 103" in page.inner_text("#bore-read")
        assert page.inner_text("#pass-count") == prior_count
        assert page.locator("#ropes strong").count() == 12
        page.locator("#bore-index").evaluate("e=>{e.value=44;e.dispatchEvent(new Event('input'))}")
        page.locator("#bore-review").scroll_into_view_if_needed()
        page.screenshot(path=os.environ["J"] + "/bore.png")
        page.click("#bore-end")
        assert not page.locator("#bore-review").evaluate("e=>e.open")
        if "A2-003" in EXPECT["new"]:
            assert not page.is_disabled("#play")
            assert "swept support" in page.inner_text("#status")
            page.click("#capture")
            assert "Exposure recorded" in page.inner_text("#receipt")
            assert "upper round" in page.inner_text("#cutout")
        if len(EXPECT["refined_method_ids"]) > 1:
            page.click("#circle-run")
            page.wait_for_function(
                'document.getElementById("play").textContent==="Pause"', timeout=8000
            )
            page.click("#play")
            assert "A2-003" in page.inner_text("#batch-state")
            assert "upper round" in page.inner_text("#cutout")
            events = json.loads((R / "circular_pass.json").read_text())["events"]
            for event in events:
                page.locator("#time").evaluate(
                    " (el,v)=>{el.value=v;el.dispatchEvent(new Event('input'))}", event["capture_s"] - 1
                )
                assert event["id"] in page.inner_text("#batch-state")
                assert "Heating and imaging" in page.inner_text("#phase")
            page.locator("#view").scroll_into_view_if_needed()
            page.screenshot(path=os.environ["J"] + "/circular.png")
            print("Checked every circular exposure", len(events))
        print("Candidate controls OK")
        page.set_viewport_size(dict(width=390, height=840))
        page.locator("#new-list button").nth(0).evaluate("b=>b.click()")
        scroll = page.evaluate("document.documentElement.scrollWidth")
        page.evaluate("window.scrollTo(0,0)")
        page.screenshot(path=os.environ["J"] + "/mobile.png")
        print("mobileWidth", scroll)
        assert scroll <= 390
        # Use the public control at its maximum selectable speed. Track every
        # switch, including runs where several targets share an exposure pass.
        page.set_viewport_size(dict(width=1280, height=850))
        page.evaluate("""() => {
            window.entriesVisited = [];
            const state=document.getElementById('batch-state');
            new MutationObserver(()=>{
                const match=state.textContent.match(/^Entry ([0-9]+) /);
                if(match && entriesVisited.at(-1)!==Number(match[1]))
                    entriesVisited.push(Number(match[1]));
            }).observe(state,{childList:true,subtree:true,characterData:true});
        }""")
        page.select_option("#rate", value="100")
        page.click("#play-plan")
        page.wait_for_function(
            'document.querySelector("#batch-state").textContent.startsWith("Schedule complete")',
            timeout=220000,
        )
        visits = page.evaluate("window.entriesVisited")
        assert visits == list(range(1, PLAN["minimum_entries"] + 1)), visits
        total = PLAN["fasteners"]
        assert page.inner_text("#pass-count").startswith(f"{total} / {total} ")
        print("complete", len(visits), page.inner_text("#pass-count"))
        assert not errors, errors
        (R / "viewer_test.json").write_text(
            json.dumps(
                dict(
                    browser=browser.version,
                    offline=True,
                    markers=168,
                    continuation_buttons=41,
                    diagnostic_pose_count=103,
                    round_port_captures=len(EXPECT["refined_method_ids"]),
                    new_targets_checked=EXPECT["new"],
                    ropes=12,
                    schedule_entries=PLAN["minimum_entries"],
                    played_entries=len(visits),
                    reviewed_targets=total,
                    tests=[
                        "full schedule at 100x",
                        "capture each new target",
                        "A1-064 final command at 0.25x",
                        "advance first to second entry",
                        "stop schedule",
                        "shared entry",
                        "open example",
                        "390 px layout",
                    ],
                    page_errors=errors,
                )
            )
        )
    finally:
        print("errors", errors, "screen", page.inner_text("#error")[:155])
        browser.close()
