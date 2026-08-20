#!/usr/bin/env python3
"""
Agent WAF Subtitle Generator & Video Burn-in Processor
Scales subtitles to 85% for a sleek, pleasant, non-intrusive viewer experience.
"""

import os
import subprocess
import imageio_ffmpeg

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_VIDEO = os.path.join(BASE_DIR, "Agent_WAF_3Min_Narration_Demonstration.mp4")
OUTPUT_SUBTITLED_VIDEO = os.path.join(BASE_DIR, "Agent_WAF_3Min_Narrated_With_Subtitles.mp4")
SRT_PATH = os.path.join(BASE_DIR, "Agent_WAF_Subtitles.srt")
VTT_PATH = os.path.join(BASE_DIR, "Agent_WAF_Subtitles.vtt")

SUBTITLES = [
    # Scene 1: Introduction & Ingress Overview (0.00s - 32.35s)
    ("00:00:01,000", "00:00:09,500", "Welcome to the technical demonstration of Agent WAF, an enterprise security and policy enforcement gateway for autonomous AI agents..."),
    ("00:00:09,500", "00:00:15,000", "...deployed live on Render at agentic-wag.onrender.com."),
    ("00:00:15,000", "00:00:23,500", "When autonomous AI agents interact with tools, they often possess direct, unrestricted access to databases, payment gateways, and sensitive file stores."),
    ("00:00:23,500", "00:00:32,000", "Agent WAF acts as an inline transparent proxy that intercepts, evaluates, and logs every tool invocation in real time before execution."),

    # Scene 2: Full-Stack Architecture (32.35s - 61.82s)
    ("00:00:32,350", "00:00:41,500", "The architecture consists of an asynchronous FastAPI gateway, a deterministic multi-layer rule engine..."),
    ("00:00:41,500", "00:00:49,000", "...an async database layer with in-memory state coordination, and a live Security Operations Center dashboard."),
    ("00:00:49,000", "00:00:55,000", "Every tool call from an agent is evaluated against five dedicated security policies before reaching backend microservices."),
    ("00:00:55,000", "00:01:01,820", "Real-time telemetry is streamed directly to connected browser clients over a high-performance WebSocket connection at /v1/ws/telemetry."),

    # Scene 3: Legitimate Request Workflow (61.82s - 89.35s)
    ("00:01:01,820", "00:01:09,500", "Let us first demonstrate a compliant tool invocation."),
    ("00:01:09,500", "00:01:18,500", "The agent requests a customer record using authorized credentials within its permitted tenant boundary."),
    ("00:01:18,500", "00:01:24,000", "The WAF evaluates rate limits, parameter syntax, tenant scope, and session state."),
    ("00:01:24,000", "00:01:29,350", "Because all policies pass, the WAF forwards the request to the target CRM service, returning data with sub-millisecond latency and logging a clean green ALLOW disposition."),

    # Scene 4: Malicious Request Interception (89.35s - 120.57s)
    ("00:01:29,350", "00:01:36,500", "Now, let us examine how malicious requests are detected and blocked deterministically without slow LLM calls."),
    ("00:01:36,500", "00:01:44,000", "First, a SQL injection in the customer ID parameter is intercepted and blocked by the AST parameter validator."),
    ("00:01:44,000", "00:01:50,000", "Next, a command injection directory traversal payload is stopped."),
    ("00:01:50,000", "00:01:55,500", "When an agent attempts a cross-tenant data access breach, tenant boundary checks reject the call."),
    ("00:01:55,500", "00:02:00,570", "Finally, executing a refund without prerequisite customer verification is blocked by the session state machine."),

    # Scene 5: Atomic Sliding-Window Rate Limiting (120.57s - 145.05s)
    ("00:02:00,570", "00:02:05,500", "Next, we demonstrate atomic rate limiting."),
    ("00:02:05,500", "00:02:14,000", "Using an efficient sliding-window sorted set algorithm in Redis, the WAF tracks request frequency per agent and tool within a rolling sixty-second window."),
    ("00:02:14,000", "00:02:20,000", "When the agent fires four rapid calls to the refund tool against a policy limit of three per minute, the first three succeed..."),
    ("00:02:20,000", "00:02:25,050", "...while the fourth burst request is instantly throttled with a 429 rate limit block."),

    # Scene 6: Shadow Mode & Zero-Downtime Policy Testing (145.05s - 166.87s)
    ("00:02:25,050", "00:02:30,500", "Agent WAF also provides Shadow Mode for zero-downtime policy deployment."),
    ("00:02:30,500", "00:02:39,000", "In shadow mode, policy violations are recorded and alerted with a yellow shadow-block tag, but the underlying tool execution is permitted without breaking agent workflows."),
    ("00:02:39,000", "00:02:46,870", "This enables security engineers to safely benchmark new rules on live traffic before enforcing them."),

    # Scene 7: Dynamic Security Policy Management (166.87s - 188.73s)
    ("00:02:46,870", "00:02:53,000", "Here in the Dynamic Security Policy Management section, operators can inspect all active security rules."),
    ("00:02:53,000", "00:02:59,000", "Policies are defined declaratively in YAML and synchronized with the database."),
    ("00:02:59,000", "00:03:08,730", "Operators can hot-reload policies, toggle individual rules between enforce and shadow mode, or switch global WAF enforcement on the fly without restarting the application."),

    # Scene 8: Real-Time SOC Dashboard & Audit Inspection (188.73s - 211.89s)
    ("00:03:08,730", "00:03:14,000", "In the SOC dashboard, security analysts have complete visibility."),
    ("00:03:14,000", "00:03:22,000", "Clicking Inspect on any intercepted event opens the deep audit modal, displaying the immutable Audit ID, Indian Standard Time timestamp, rule evaluation outcomes, and sanitized parameters."),
    ("00:03:22,000", "00:03:31,890", "All sensitive keys such as passwords, tokens, and credit cards are automatically redacted before logging."),

    # Scene 9: API Documentation & Backend Health (211.89s - 236.32s)
    ("00:03:31,890", "00:03:37,500", "The backend exposes comprehensive observability and management endpoints."),
    ("00:03:37,500", "00:03:45,000", "Navigating to /healthz confirms that the database, in-memory cache, and WAF engine are connected and operational."),
    ("00:03:45,000", "00:03:56,320", "The interactive Swagger documentation at /docs demonstrates the complete REST and WebSocket API surface, including the primary tool ingress endpoint at /v1/waf/invoke."),

    # Scene 10: Technical Summary & Conclusion (236.32s - 258.76s)
    ("00:03:56,320", "00:04:04,000", "In conclusion, Agent WAF provides a robust, deterministic, and sub-millisecond security perimeter for autonomous AI agents."),
    ("00:04:04,000", "00:04:12,500", "By combining parameter validation, tenant scope isolation, sequence state machines, rate limiting, and real-time telemetry, organizations can safely deploy AI agents into production."),
    ("00:04:12,500", "00:04:18,500", "Thank you for watching.")
]


def create_srt_and_vtt():
    """Generates both .srt and .vtt subtitle files."""
    print("[*] Generating updated subtitle files...")
    
    with open(SRT_PATH, "w", encoding="utf-8") as f:
        for idx, (start, end, text) in enumerate(SUBTITLES, start=1):
            f.write(f"{idx}\n{start} --> {end}\n{text}\n\n")
    print(f"    -> SRT saved: {SRT_PATH}")

    with open(VTT_PATH, "w", encoding="utf-8") as f:
        f.write("WEBVTT\n\n")
        for idx, (start, end, text) in enumerate(SUBTITLES, start=1):
            vtt_start = start.replace(",", ".")
            vtt_end = end.replace(",", ".")
            f.write(f"{idx}\n{vtt_start} --> {vtt_end}\n{text}\n\n")
    print(f"    -> VTT saved: {VTT_PATH}")


def burn_subtitles_to_video():
    """Burns 85% scaled, sleek subtitles into the MP4 video using FFmpeg."""
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    create_srt_and_vtt()
    
    # Scaled to 85% (FontSize=18, MarginV=34, refined padding and outline for ultra-sleek appearance)
    style = (
        "FontSize=18,"                   # Scaled down to 85% (from 22 to 18)
        "FontName=Arial,"
        "PrimaryColour=&H00FFFFFF,"      # Crisp White
        "OutlineColour=&H00000000,"      # Deep Black Outline
        "Outline=2.0,"                   # Clean sharp outline
        "BackColour=&H70000000,"         # 44% subtle translucent pill box
        "BorderStyle=4,"                 # Translucent rounded background box
        "Shadow=0,"
        "MarginV=35,"                    # Sleek bottom margin
        "MarginL=60,"
        "MarginR=60,"
        "Alignment=2"                    # Centered at bottom
    )
    
    srt_clean = "Agent_WAF_Subtitles.srt"
    
    print(f"[*] Re-rendering video with 85% scaled subtitles: {OUTPUT_SUBTITLED_VIDEO}...")
    cmd = [
        ffmpeg_exe, "-y",
        "-i", INPUT_VIDEO,
        "-vf", f"subtitles={srt_clean}:force_style='{style}'",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "20",
        "-preset", "fast",
        "-c:a", "copy",
        "-movflags", "+faststart",
        OUTPUT_SUBTITLED_VIDEO
    ]
    
    subprocess.run(cmd, cwd=BASE_DIR, check=True)
    print(f"[SUCCESS] Re-scaled Subtitled Video Created: {OUTPUT_SUBTITLED_VIDEO}")


if __name__ == "__main__":
    burn_subtitles_to_video()
