from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape
from playwright.sync_api import sync_playwright

TOPIC_LABELS: dict[str, str] = {
    "data_engineering": "Data Eng",
    "ml_ds": "ML & DS",
    "ai_engineering": "AI Eng",
    "applied_ai_research": "AI Research",
    "system_design": "System Design",
    "devops_mlops": "MLOps & AIOps",
    "cloud_platforms": "AWS·Azure·GCP",
}

DEPTH_LABELS: dict[int, str] = {
    1: "Foundational",
    2: "Practitioner",
    3: "Advanced",
}


class SlideRenderer:
    def __init__(self, templates_dir: str | Path = "/app/templates") -> None:
        self.env = Environment(
            loader=FileSystemLoader(str(templates_dir)),
            autoescape=select_autoescape(["html", "xml"]),
        )

    def render_html(self, post: dict[str, Any], slide: dict[str, Any]) -> str:
        template_name = "ic_slide.html" if post["track"] == "ic" else "leader_slide.html"
        template = self.env.get_template(template_name)
        return template.render(
            slide=slide,
            total_slides=len(post["slides"]),
            topic_label=TOPIC_LABELS.get(post["topic"], post["topic"]),
            depth_label=DEPTH_LABELS.get(int(post["depth_level"]), "Practitioner"),
            tags=post.get("tags", []),
            source_title=post.get("source_title", "Quarks Pulse"),
        )

    def render_post_slides(self, post: dict[str, Any], page: Any) -> list[tuple[int, bytes, str]]:
        """Renders all slides of a post using an already-open Playwright page (1080x1350)."""
        rendered: list[tuple[int, bytes, str]] = []
        for slide in post["slides"]:
            html = self.render_html(post, slide)
            page.set_content(html, wait_until="load")
            png_bytes = page.screenshot(type="png")
            alt_parts = [
                slide.get("headline") or slide.get("heading") or post["title"],
                slide.get("subheadline") or "",
                " ".join(slide.get("bullets") or []),
            ]
            alt_text = " — ".join(p.strip() for p in alt_parts if p and p.strip())[:500]
            rendered.append((int(slide["slide_number"]), png_bytes, alt_text))
        return rendered

    def render_batch(self, posts: list[dict[str, Any]]) -> dict[int, list[tuple[int, bytes, str]]]:
        """Opens headless Chromium once and renders all slides for a batch of posts."""
        results: dict[int, list[tuple[int, bytes, str]]] = {}
        if not posts:
            return results

        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ],
            )
            context = browser.new_context(
                viewport={"width": 1080, "height": 1350},
                device_scale_factor=1,
            )
            page = context.new_page()
            try:
                for idx, post in enumerate(posts):
                    results[idx] = self.render_post_slides(post, page)
            finally:
                page.close()
                context.close()
                browser.close()
        return results
