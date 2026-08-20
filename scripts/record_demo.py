#!/usr/bin/env python3
"""
Agent WAF Automated Screen Recording Script
Automates Google Chrome via Playwright to record a high-definition (1080p)
demonstration video of the live Agent WAF deployment on Render.
"""

import os
import sys
import time
import shutil
import asyncio
from playwright.async_api import async_playwright

RENDER_URL = "https://agentic-wag.onrender.com"
OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "recordings")
FINAL_VIDEO_NAME = "Agent_WAF_Live_Demonstration.webm"

async def record_demonstration():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Locate Chrome or Edge binary
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    
    executable_path = None
    if os.path.exists(chrome_path):
        executable_path = chrome_path
        print(f"[*] Using Google Chrome at: {chrome_path}")
    elif os.path.exists(edge_path):
        executable_path = edge_path
        print(f"[*] Using Microsoft Edge at: {edge_path}")

    async with async_playwright() as p:
        print("[*] Launching browser with HD video recording...")
        launch_kwargs = {
            "headless": True,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-setuid-sandbox",
                "--window-size=1920,1080"
            ]
        }
        if executable_path:
            launch_kwargs["executable_path"] = executable_path

        browser = await p.chromium.launch(**launch_kwargs)
        
        context = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            record_video_dir=OUTPUT_DIR,
            record_video_size={"width": 1920, "height": 1080}
        )
        
        page = await context.new_page()
        
        # =======================================================
        # SCENE 1: OPEN DEPLOYED APPLICATION
        # =======================================================
        print("[*] Scene 1: Opening deployed Render application...")
        await page.goto(RENDER_URL, wait_until="networkidle")
        await page.wait_for_selector("#wsStatusText", timeout=15000)
        await asyncio.sleep(4.0)

        # =======================================================
        # SCENE 2: DASHBOARD OVERVIEW & COMPONENT TOUR
        # =======================================================
        print("[*] Scene 2: Touring dashboard components...")
        # Smooth scroll down through the UI
        for scroll_y in [250, 500, 800, 1200]:
            await page.evaluate(f"window.scrollTo({{top: {scroll_y}, behavior: 'smooth'}})")
            await asyncio.sleep(1.5)
        
        # Smooth scroll back to top
        await page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        await asyncio.sleep(2.0)

        # =======================================================
        # SCENE 3: HEALTH PROBE & API DOCUMENTATION
        # =======================================================
        print("[*] Scene 3: Showing API health & Swagger documentation...")
        await page.goto(f"{RENDER_URL}/healthz", wait_until="networkidle")
        await asyncio.sleep(3.5)
        
        await page.goto(f"{RENDER_URL}/docs", wait_until="networkidle")
        await asyncio.sleep(2.5)
        
        # Scroll through Swagger docs
        for scroll_y in [350, 700, 1100, 1500]:
            await page.evaluate(f"window.scrollTo({{top: {scroll_y}, behavior: 'smooth'}})")
            await asyncio.sleep(1.2)
        await asyncio.sleep(2.0)

        # =======================================================
        # SCENE 4 & 5: DEMONSTRATE WAF ENFORCEMENT & TELEMETRY
        # =======================================================
        print("[*] Scene 4 & 5: Executing attack simulations and streaming telemetry...")
        await page.goto(RENDER_URL, wait_until="networkidle")
        await asyncio.sleep(3.0)

        # 1. SQL Injection Attack
        print("    -> Triggering SQL Injection simulation...")
        await page.click("button.btn-sqli")
        await asyncio.sleep(3.0)

        # 2. Rate Limit Trigger
        print("    -> Triggering Rate Limit simulation...")
        await page.click("button.btn-rate")
        await asyncio.sleep(3.0)

        # 3. Command / RCE Attack
        print("    -> Triggering Command Injection / RCE simulation...")
        await page.click("button.btn-path")
        await asyncio.sleep(3.0)

        # 4. Scope / Tenant Escape
        print("    -> Triggering Scope Escape simulation...")
        await page.click("button.btn-scope")
        await asyncio.sleep(3.0)

        # 5. Sequence State Breach
        print("    -> Triggering Sequence Violation simulation...")
        await page.click("button.btn-sequence")
        await asyncio.sleep(3.0)

        # 6. Shadow Mode Calibration
        print("    -> Triggering Shadow Mode simulation...")
        await page.click("button.btn-shadow")
        await asyncio.sleep(3.0)

        # 7. Compliant Workflow
        print("    -> Triggering Compliant Workflow simulation...")
        await page.click("button.btn-legit")
        await asyncio.sleep(3.5)

        # =======================================================
        # SCENE 6: DEMONSTRATE POLICY MANAGEMENT
        # =======================================================
        print("[*] Scene 6: Demonstrating Dynamic Policy Management...")
        await page.evaluate("document.querySelector('.policies-section').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(2.5)

        # Demonstrate mode toggling
        try:
            shadow_btn = await page.query_selector("button:has-text('All SHADOW')")
            if shadow_btn:
                await shadow_btn.click()
                await asyncio.sleep(2.5)
            
            enforce_btn = await page.query_selector("button:has-text('All ENFORCE')")
            if enforce_btn:
                await enforce_btn.click()
                await asyncio.sleep(2.5)
        except Exception as e:
            print(f"    [!] Note on policy click: {e}")

        # =======================================================
        # SCENE 7: INSPECT AUDIT LOG DETAILS
        # =======================================================
        print("[*] Scene 7: Inspecting deep audit telemetry modal...")
        await page.evaluate("document.querySelector('.events-section').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(2.0)

        # Click the first Inspect button in the events table
        inspect_btn = await page.query_selector(".events-table tbody tr:first-child button.term-action-btn")
        if inspect_btn:
            await inspect_btn.click()
            await asyncio.sleep(4.5)
            
            # Close modal
            close_btn = await page.query_selector("#eventDetailModal .modal-close-btn")
            if close_btn:
                await close_btn.click()
                await asyncio.sleep(2.0)

        # =======================================================
        # SCENE 8: FINAL DASHBOARD OVERVIEW
        # =======================================================
        print("[*] Scene 8: Capturing final dashboard overview...")
        await page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        await asyncio.sleep(5.0)

        # Finish recording
        await page.close()
        video_path = await page.video.path()
        await context.close()
        await browser.close()
        
        final_dest = os.path.join(os.path.dirname(os.path.dirname(__file__)), FINAL_VIDEO_NAME)
        if video_path and os.path.exists(video_path):
            shutil.copyfile(video_path, final_dest)
            print(f"\n[SUCCESS] Demonstration video recorded successfully!")
            print(f"          Saved to: {final_dest}")
            return final_dest
        else:
            print("[!] Video path not found.")
            return None

if __name__ == "__main__":
    asyncio.run(record_demonstration())
