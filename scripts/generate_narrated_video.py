#!/usr/bin/env python3
"""
Agent WAF Professional 3-4 Minute Narrated Video Generator
Coordinates:
1. Microsoft Edge Neural AI Voice-Over Generation (10 structured scenes, 3m 30s target)
2. Synchronized Playwright Screen Recording of the live Render app at 1080p Full HD
3. Audio-Video Multiplexing via FFmpeg to produce a broadcast-quality MP4 demo
"""

import os
import sys
import time
import shutil
import asyncio
import subprocess
import edge_tts
from mutagen.mp3 import MP3
import imageio_ffmpeg
from playwright.async_api import async_playwright

RENDER_URL = "https://agentic-wag.onrender.com"
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIO_DIR = os.path.join(BASE_DIR, "audio_segments")
RECORDINGS_DIR = os.path.join(BASE_DIR, "recordings")
FINAL_MP4_PATH = os.path.join(BASE_DIR, "Agent_WAF_3Min_Narration_Demonstration.mp4")

VOICE = "en-US-ChristopherNeural" # Professional, clear, authoritative technical voice

SCENES = [
    {
        "id": "scene_01_intro",
        "title": "Scene 1: Introduction & Ingress Overview",
        "text": (
            "Welcome to the technical demonstration of Agent WAF, an enterprise security and policy "
            "enforcement gateway for autonomous AI agents, deployed live on Render at agentic-wag.onrender.com. "
            "When autonomous AI agents interact with tools, they often possess direct, unrestricted access to databases, "
            "payment gateways, and sensitive file stores. Agent WAF acts as an inline transparent proxy that intercepts, "
            "evaluates, and logs every tool invocation in real time before execution."
        )
    },
    {
        "id": "scene_02_architecture",
        "title": "Scene 2: Full-Stack Architecture",
        "text": (
            "The architecture consists of an asynchronous FastAPI gateway, a deterministic multi-layer rule engine, "
            "an async database layer with in-memory state coordination, and a live Security Operations Center dashboard. "
            "Every tool call from an agent is evaluated against five dedicated security policies before reaching backend microservices. "
            "Real-time telemetry is streamed directly to connected browser clients over a high-performance WebSocket connection at slash v1 slash ws slash telemetry."
        )
    },
    {
        "id": "scene_03_legitimate",
        "title": "Scene 3: Legitimate Request Workflow",
        "text": (
            "Let us first demonstrate a compliant tool invocation. The agent requests a customer record using authorized "
            "credentials within its permitted tenant boundary. The WAF evaluates rate limits, parameter syntax, "
            "tenant scope, and session state. Because all deterministic policies pass, the WAF forwards the request to the target "
            "CRM service, returning the data with sub-millisecond latency and logging a clean green ALLOW disposition."
        )
    },
    {
        "id": "scene_04_malicious",
        "title": "Scene 4: Malicious Request Interception",
        "text": (
            "Now, let us examine how malicious requests are detected and blocked deterministically without slow LLM calls. "
            "First, a SQL injection in the customer ID parameter is intercepted and blocked by the AST parameter validator. "
            "Next, a command injection directory traversal payload is stopped. "
            "When an agent attempts a cross-tenant data access breach, tenant boundary checks reject the call. "
            "Finally, executing a refund without prerequisite customer verification is blocked by the session state machine."
        )
    },
    {
        "id": "scene_05_ratelimit",
        "title": "Scene 5: Atomic Sliding-Window Rate Limiting",
        "text": (
            "Next, we demonstrate atomic rate limiting. Using an efficient sliding-window sorted set algorithm in Redis, "
            "the WAF tracks request frequency per agent and tool within a rolling sixty-second window. "
            "When the agent fires four rapid calls to the refund tool against a policy limit of three per minute, "
            "the first three succeed, while the fourth burst request is instantly throttled with a four-twenty-nine rate limit block."
        )
    },
    {
        "id": "scene_06_shadow",
        "title": "Scene 6: Shadow Mode & Zero-Downtime Testing",
        "text": (
            "Agent WAF also provides Shadow Mode for zero-downtime policy deployment. "
            "In shadow mode, policy violations are recorded and alerted with a yellow shadow-block tag, "
            "but the underlying tool execution is permitted without breaking agent workflows. "
            "This enables security engineers to safely benchmark new rules on live traffic before enforcing them."
        )
    },
    {
        "id": "scene_07_policies",
        "title": "Scene 7: Dynamic Security Policy Management",
        "text": (
            "Here in the Dynamic Security Policy Management section, operators can inspect all active security rules. "
            "Policies are defined declaratively in YAML and synchronized with the database. "
            "Operators can hot-reload policies, toggle individual rules between enforce and shadow mode, "
            "or switch global WAF enforcement on the fly without restarting the application."
        )
    },
    {
        "id": "scene_08_soc_audit",
        "title": "Scene 8: Real-Time SOC Dashboard & Audit Inspection",
        "text": (
            "In the SOC dashboard, security analysts have complete visibility. "
            "Clicking Inspect on any intercepted event opens the deep audit modal, displaying the immutable Audit ID, "
            "Indian Standard Time timestamp, rule evaluation outcomes, and sanitized parameters. "
            "All sensitive keys such as passwords, tokens, and credit cards are automatically redacted before logging."
        )
    },
    {
        "id": "scene_09_api_health",
        "title": "Scene 9: API Documentation & Backend Health",
        "text": (
            "The backend exposes comprehensive observability and management endpoints. "
            "Navigating to slash health-z confirms that the database, in-memory cache, and WAF engine are connected and operational. "
            "The interactive Swagger documentation at slash docs demonstrates the complete REST and WebSocket API surface, "
            "including the primary tool ingress endpoint at slash v1 slash waf slash invoke."
        )
    },
    {
        "id": "scene_10_conclusion",
        "title": "Scene 10: Technical Summary & Conclusion",
        "text": (
            "In conclusion, Agent WAF provides a robust, deterministic, and sub-millisecond security perimeter for autonomous AI agents. "
            "By combining parameter validation, tenant scope isolation, sequence state machines, rate limiting, and real-time telemetry, "
            "organizations can safely deploy AI agents into production. Thank you for watching."
        )
    }
]


async def generate_all_narration_audio():
    """Generates MP3 audio files for all 10 scenes and calculates their durations."""
    os.makedirs(AUDIO_DIR, exist_ok=True)
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    
    audio_files = []
    durations = []
    
    print("[*] Generating AI Voice-Over narration tracks via Microsoft Neural TTS...")
    for idx, scene in enumerate(SCENES):
        mp3_path = os.path.join(AUDIO_DIR, f"{scene['id']}.mp3")
        # rate="+6%" gives crisp, clear, perfectly-paced professional narration
        tts = edge_tts.Communicate(scene['text'], voice=VOICE, rate="+6%", pitch="+0Hz")
        await tts.save(mp3_path)
        
        audio = MP3(mp3_path)
        dur = audio.info.length
        durations.append(dur)
        audio_files.append(mp3_path)
        print(f"    -> [{idx+1}/10] {scene['title']}: {dur:.2f}s")
    
    # Concatenate all audio segments into one seamless narration track
    concat_list_path = os.path.join(AUDIO_DIR, "concat_list.txt")
    with open(concat_list_path, "w", encoding="utf-8") as f:
        for audio_file in audio_files:
            clean_path = audio_file.replace("\\", "/")
            f.write(f"file '{clean_path}'\n")
            
    full_audio_path = os.path.join(AUDIO_DIR, "full_narration.mp3")
    cmd = [
        ffmpeg_exe, "-y", "-f", "concat", "-safe", "0",
        "-i", concat_list_path, "-c", "copy", full_audio_path
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    full_audio = MP3(full_audio_path)
    total_audio_duration = full_audio.info.length
    print(f"[*] Full continuous narration generated: {total_audio_duration:.2f}s ({total_audio_duration/60:.2f} mins)")
    
    return durations, full_audio_path, total_audio_duration


async def record_synchronized_video(durations):
    """Automates Google Chrome and records synchronized actions for each scene."""
    os.makedirs(RECORDINGS_DIR, exist_ok=True)
    chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    executable_path = chrome_path if os.path.exists(chrome_path) else edge_path

    async with async_playwright() as p:
        print("[*] Launching browser in 1080p Full HD for synchronized screen recording...")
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
            record_video_dir=RECORDINGS_DIR,
            record_video_size={"width": 1920, "height": 1080}
        )
        page = await context.new_page()

        # -------------------------------------------------------------
        # SCENE 1: INTRODUCTION & INGRESS OVERVIEW
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 1 (Target Duration: {durations[0]:.2f}s)...")
        t0 = time.time()
        await page.goto(RENDER_URL, wait_until="domcontentloaded")
        await page.wait_for_selector(".metrics-grid", timeout=15000)
        await asyncio.sleep(2.0)
        elapsed = time.time() - t0
        rem = max(0.5, durations[0] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 2: ARCHITECTURE & COMPONENT TOUR
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 2 (Target Duration: {durations[1]:.2f}s)...")
        t0 = time.time()
        steps = [180, 380, 680, 980, 680, 250, 0]
        step_time = durations[1] / len(steps)
        for s in steps:
            await page.evaluate(f"window.scrollTo({{top: {s}, behavior: 'smooth'}})")
            await asyncio.sleep(step_time)

        # -------------------------------------------------------------
        # SCENE 3: LEGITIMATE REQUEST WORKFLOW
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 3 (Target Duration: {durations[2]:.2f}s)...")
        t0 = time.time()
        await page.evaluate("document.querySelector('.dashboard-middle-row').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(2.0)
        
        # Click Compliant Workflow
        await page.click("button.btn-legit")
        await asyncio.sleep(3.0)
        
        # Scroll to event stream to highlight the green ALLOW badge
        await page.evaluate("document.querySelector('.events-section').scrollIntoView({behavior: 'smooth'})")
        elapsed = time.time() - t0
        rem = max(1.0, durations[2] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 4: MALICIOUS REQUEST INTERCEPTION
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 4 (Target Duration: {durations[3]:.2f}s)...")
        t0 = time.time()
        await page.evaluate("document.querySelector('.dashboard-middle-row').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(1.5)

        # 1. SQLi Attack
        await page.click("button.btn-sqli")
        await asyncio.sleep(3.5)

        # 2. Command / RCE Attack
        await page.click("button.btn-path")
        await asyncio.sleep(3.5)

        # 3. Scope Escape Attack
        await page.click("button.btn-scope")
        await asyncio.sleep(3.5)

        # 4. Sequence Violation
        await page.click("button.btn-sequence")
        await asyncio.sleep(3.5)

        # Scroll to view red BLOCK rows
        await page.evaluate("document.querySelector('.events-section').scrollIntoView({behavior: 'smooth'})")
        elapsed = time.time() - t0
        rem = max(1.0, durations[3] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 5: SLIDING-WINDOW RATE LIMITING
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 5 (Target Duration: {durations[4]:.2f}s)...")
        t0 = time.time()
        await page.evaluate("document.querySelector('.dashboard-middle-row').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(1.5)

        # Click Rate Limit Trigger
        await page.click("button.btn-rate")
        await asyncio.sleep(4.0)

        # Highlight chart and event table updates
        await page.evaluate("document.querySelector('.events-section').scrollIntoView({behavior: 'smooth'})")
        elapsed = time.time() - t0
        rem = max(1.0, durations[4] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 6: SHADOW MODE & DRY-RUN OBSERVABILITY
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 6 (Target Duration: {durations[5]:.2f}s)...")
        t0 = time.time()
        await page.evaluate("document.querySelector('.dashboard-middle-row').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(1.5)

        # Click Shadow Mode
        await page.click("button.btn-shadow")
        await asyncio.sleep(3.0)

        # Scroll to event stream showing yellow SHADOW_BLOCK tag
        await page.evaluate("document.querySelector('.events-section').scrollIntoView({behavior: 'smooth'})")
        elapsed = time.time() - t0
        rem = max(1.0, durations[5] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 7: DYNAMIC SECURITY POLICY MANAGEMENT
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 7 (Target Duration: {durations[6]:.2f}s)...")
        t0 = time.time()
        await page.evaluate("document.querySelector('.policies-section').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(2.0)

        # Demonstrate policy mode toggle
        try:
            shadow_btn = await page.query_selector("button:has-text('All SHADOW')")
            if shadow_btn:
                await shadow_btn.click()
                await asyncio.sleep(2.5)
            enforce_btn = await page.query_selector("button:has-text('All ENFORCE')")
            if enforce_btn:
                await enforce_btn.click()
                await asyncio.sleep(2.5)
        except Exception:
            pass

        elapsed = time.time() - t0
        rem = max(1.0, durations[6] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 8: REAL-TIME SOC DASHBOARD & AUDIT MODAL
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 8 (Target Duration: {durations[7]:.2f}s)...")
        t0 = time.time()
        await page.evaluate("document.querySelector('.events-section').scrollIntoView({behavior: 'smooth'})")
        await asyncio.sleep(2.0)

        # Click Inspect on first row
        inspect_btn = await page.query_selector(".events-table tbody tr:first-child button.term-action-btn")
        if inspect_btn:
            await inspect_btn.click()
            await asyncio.sleep(4.5)
            
            # Close modal
            close_btn = await page.query_selector("#eventDetailModal .modal-close-btn")
            if close_btn:
                await close_btn.click()
                await asyncio.sleep(2.0)

        elapsed = time.time() - t0
        rem = max(1.0, durations[7] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 9: API DOCUMENTATION & BACKEND HEALTH
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 9 (Target Duration: {durations[8]:.2f}s)...")
        t0 = time.time()
        
        # 1. Health Probe
        await page.goto(f"{RENDER_URL}/healthz", wait_until="domcontentloaded")
        await asyncio.sleep(3.5)

        # 2. Swagger Documentation
        await page.goto(f"{RENDER_URL}/docs", wait_until="domcontentloaded")
        await asyncio.sleep(2.0)
        for sy in [300, 650, 1000]:
            await page.evaluate(f"window.scrollTo({{top: {sy}, behavior: 'smooth'}})")
            await asyncio.sleep(1.5)

        elapsed = time.time() - t0
        rem = max(1.0, durations[8] - elapsed)
        await asyncio.sleep(rem)

        # -------------------------------------------------------------
        # SCENE 10: CONCLUSION & SUMMARY
        # -------------------------------------------------------------
        print(f"[*] Recording Scene 10 (Target Duration: {durations[9]:.2f}s)...")
        t0 = time.time()
        await page.goto(RENDER_URL, wait_until="domcontentloaded")
        await page.wait_for_selector(".metrics-grid", timeout=15000)
        await page.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        elapsed = time.time() - t0
        rem = max(3.0, durations[9] - elapsed)
        await asyncio.sleep(rem)

        # Finalize and close browser
        await page.close()
        video_raw_path = await page.video.path()
        await context.close()
        await browser.close()
        
        print(f"[*] Raw video captured at: {video_raw_path}")
        return video_raw_path


def multiplex_video_and_audio(raw_video_path, full_audio_path, output_mp4_path):
    """Multiplexes recorded video and continuous narration audio into a 1080p MP4."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    print(f"[*] Multiplexing audio and video into Broadcast MP4: {output_mp4_path}...")
    
    cmd = [
        ffmpeg_exe, "-y",
        "-i", raw_video_path,
        "-i", full_audio_path,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        "-movflags", "+faststart",
        output_mp4_path
    ]
    subprocess.run(cmd, check=True)
    print(f"[SUCCESS] Final narrated presentation video created at: {output_mp4_path}")


async def main():
    print("=================================================================")
    print("  Agent WAF 3-4 Minute Narrated Project Demonstration Builder    ")
    print("=================================================================")
    
    # 1. Generate Voice-Over Audio
    durations, full_audio_path, total_duration = await generate_all_narration_audio()
    
    # 2. Record Synchronized Full-HD Video
    raw_video_path = await record_synchronized_video(durations)
    
    # 3. Mux into Final MP4
    multiplex_video_and_audio(raw_video_path, full_audio_path, FINAL_MP4_PATH)
    
    print("\n=================================================================")
    print("  PROJECT DEMONSTRATION VIDEO READY FOR SUBMISSION / EVALUATION   ")
    print(f"  Duration: {total_duration/60:.2f} minutes ({total_duration:.1f}s)")
    print(f"  File: {FINAL_MP4_PATH}")
    print("=================================================================")

if __name__ == "__main__":
    asyncio.run(main())
