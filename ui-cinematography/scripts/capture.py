# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright>=1.45,<2"]
# ///
"""Record a local demo component as numbered PNGs at a fixed frame rate."""

import argparse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright


def record(args):
    addr = urlparse(args.url)
    if addr.scheme not in ("http", "https") or addr.hostname not in (
        "localhost",
        "127.0.0.1",
        "::1",
    ):
        raise ValueError("Use a local demo server or provide an existing screen recording.")
    width, height = map(int, args.viewport.split("x"))
    count = round(args.seconds * args.fps)
    if args.out.exists() or count < 2 or not 1 <= args.fps <= 120:
        raise ValueError("Choose a new directory, 1–120 fps and at least two frames.")
    events = {}
    for action in args.click + args.fill:
        i = round(float(action[0]) * args.fps)
        if not 0 <= i < count:
            raise ValueError(f"Action outside clip at {action[0]} seconds")
        events.setdefault(i, []).append(action[1:])

    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel, args=["--mute-audio"])
        page = browser.new_page(
            viewport={"width": width, "height": height},
            device_scale_factor=args.scale,
            accept_downloads=False,
        )
        page.set_default_timeout(10000)
        start = datetime.now(timezone.utc)
        page.clock.install(time=start)
        page.goto(args.url)
        panel = page.locator(args.selector)
        panel.wait_for()
        page.evaluate("document.fonts.ready")
        page.clock.pause_at(start + timedelta(seconds=30))
        page.add_style_tag(content="* { caret-color: transparent !important }")
        page.clock.run_for(args.settle)
        bounds = panel.bounding_box()
        if (
            not bounds
            or min(bounds["x"], bounds["y"]) < 0
            or bounds["x"] + bounds["width"] > width
            or bounds["y"] + bounds["height"] > height
        ):
            raise ValueError("Fit the component inside --viewport before capture.")
        args.out.mkdir(parents=True)
        for i in range(count):
            if urlparse(page.url).netloc != addr.netloc:
                raise ValueError("Page left the demo origin.")
            for action in events.get(i, []):
                control = page.locator(action[0])
                if len(action) == 1:
                    control.dispatch_event("click", {"detail": 1})
                else:
                    control.fill(action[1])
            delta = round((i + 1) * 1000 / args.fps) - round(i * 1000 / args.fps)
            page.clock.run_for(delta)
            # CSS and Web Animations have a timeline separate from JS timers.
            page.evaluate(
                """dt => {
                for (const a of document.getAnimations()) {
                    if (a.playState === 'finished' || a.playState === 'idle') continue
                    if (a.playState !== 'paused') { a.pause(); a.currentTime = 0 }
                    a.currentTime = Number(a.currentTime) + dt
                    const end = a.effect?.getComputedTiming().endTime
                    if (Number.isFinite(end) && a.currentTime >= end) a.finish()
                }
            }""",
                delta,
            )
            page.screenshot(clip=bounds, path=str(args.out / f"{i}.png"))
        browser.close()
    print(f"{count} frames at {args.fps} fps in {args.out}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("url")
    cli.add_argument("selector")
    cli.add_argument("out", type=Path)
    cli.add_argument("--click", nargs=2, action="append", default=[], metavar=("SECOND", "CSS"))
    cli.add_argument(
        "--fill", nargs=3, action="append", default=[], metavar=("SECOND", "CSS", "TEXT")
    )
    cli.add_argument("--seconds", type=float, default=3)
    cli.add_argument("--fps", type=int, default=50)
    cli.add_argument("--viewport", default="1440x960")
    cli.add_argument("--scale", type=float, default=2)
    cli.add_argument("--settle", type=int, default=300, help="Pre-roll in milliseconds")
    cli.add_argument("--channel", help="Use chrome or msedge instead of Playwright Chromium")
    try:
        record(cli.parse_args())
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
