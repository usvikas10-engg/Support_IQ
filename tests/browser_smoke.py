"""Optional browser smoke test. Requires Playwright and Chromium; not needed to run app."""
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
output=Path(os.environ.get("SUPPORTIQ_SCREENSHOTS",tempfile.gettempdir()))
output.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as temp:
    env=os.environ|{"SUPPORTIQ_DB":str(Path(temp)/"browser.sqlite3"),"SUPPORTIQ_MODEL_DIR":str(Path(temp)/"models"),"SUPPORTIQ_SEED_DEMO":"1"}
    process=subprocess.Popen([sys.executable,"-m","uvicorn","backend.main:app","--host","127.0.0.1","--port","8765"],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for attempt in range(360):
            try:
                urllib.request.urlopen("http://127.0.0.1:8765/api/health",timeout=1).close()
                break
            except OSError:
                time.sleep(.2)
        else: raise RuntimeError("API did not start")
        with sync_playwright() as p:
            executable=os.environ.get("CHROMIUM_PATH")
            browser=p.chromium.launch(headless=True,executable_path=executable,args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1440,"height":1000},device_scale_factor=1)
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto("http://127.0.0.1:8765/",wait_until="networkidle")
            page.get_by_role("heading",name="Overview",exact=True).wait_for()
            page.screenshot(path=str(output/"supportiq-overview.png"),full_page=True)
            page.get_by_role("button",name="New ticket",exact=True).click()
            page.get_by_role("button",name="Duplicate payment",exact=True).click()
            page.get_by_role("button",name="Analyze ticket",exact=True).click()
            page.get_by_role("button",name="Save ticket",exact=True).wait_for()
            page.screenshot(path=str(output/"supportiq-classifier.png"),full_page=True)
            page.get_by_label("Category",exact=True).select_option("Billing")
            page.get_by_label("Priority",exact=True).select_option("High")
            page.get_by_role("button",name="Save ticket",exact=True).click()
            page.get_by_role("dialog").wait_for()
            page.get_by_label("Status",exact=True).select_option("Resolved")
            page.get_by_role("button",name="Save changes",exact=True).click()
            page.get_by_text("Ticket updated.",exact=True).wait_for()
            page.get_by_role("button",name="Close ticket").click()
            page.get_by_role("textbox",name="Search tickets",exact=True).fill("Duplicate payment")
            assert page.get_by_role("button",name="Duplicate payment",exact=True).is_visible()
            with page.expect_download() as download:
                page.get_by_role("button",name="Export CSV").click()
            assert download.value.suggested_filename=="supportiq-tickets.csv"
            page.get_by_role("button",name="Analytics",exact=True).click()
            page.get_by_role("heading",name="Customer sentiment").wait_for()
            page.get_by_role("button",name="Model insights",exact=True).click()
            page.get_by_role("heading",name="Validation performance").wait_for()
            page.get_by_role("button",name="Extra · 72").click()
            page.get_by_label("Matrix task").select_option("category")
            assert page.locator(".matrix-v2 tbody tr").count()==6
            page.screenshot(path=str(output/"supportiq-results.png"),full_page=True)
            page.get_by_role("button",name="Dark appearance").click()
            assert page.locator("html").get_attribute("data-theme")=="dark"
            page.get_by_role("button",name="Overview",exact=True).click()
            page.screenshot(path=str(output/"supportiq-dark.png"),full_page=True)
            page.get_by_role("button",name="Light appearance").click()
            if page.get_by_role("button",name="Dismiss notification").is_visible():
                page.get_by_role("button",name="Dismiss notification").click()
            page.set_viewport_size({"width":390,"height":844})
            page.get_by_role("button",name="Open navigation").click()
            page.get_by_role("button",name="AI classifier",exact=True).click()
            page.get_by_role("heading",name="AI ticket classifier").wait_for()
            page.wait_for_timeout(300)
            assert page.locator(".sidebar").bounding_box()["x"] < -200
            page.screenshot(path=str(output/"supportiq-mobile.png"),full_page=True)
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            assert not errors, errors
            print("Browser smoke test passed: dashboard, classifier, ticket creation/update, search, CSV export, analytics, model insights, dark mode, mobile layout.")
            browser.close()
    finally:
        process.terminate()
        process.wait(timeout=10)
