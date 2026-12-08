import json
import os
import shutil
from datetime import datetime, timezone, timedelta

EST = timezone(timedelta(hours=-5))
NOW_EST = datetime.now(EST)

REPO_ROOT = "."
SCHEDULE_PATH = os.path.join(REPO_ROOT, "schedule.json")
STAGED_DIR = os.path.join(REPO_ROOT, "_scheduled_blogs")
BLOG_DIR = os.path.join(REPO_ROOT, "blog")
INDEX_PATH = os.path.join(REPO_ROOT, "index.html")
SITEMAP_PATH = os.path.join(REPO_ROOT, "sitemap.xml")
MARKER = "<!-- SCHEDULED_BLOGS_INSERT -->"


def parse_est(dt_str: str) -> datetime:
    dt = datetime.fromisoformat(dt_str)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=EST)
    return dt.astimezone(EST)


def update_index(item: dict) -> None:
    if not os.path.exists(INDEX_PATH):
        return
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    href = f"blog/{item['file']}"
    if href in content:
        return

    link_html = (
        f'{MARKER}\n'
        f'<a href="#" onclick="loadArticle(\'{href}\', this); return false;" '
        f'class="sh-post-item block p-3 rounded-xl bg-slate-800/80 hover:bg-slate-700 border border-slate-700/80 transition group">\n'
        f'    <span class="text-[10px] font-extrabold text-remax-gold block mb-1">{item["date_label"]}</span>\n'
        f'    <span class="text-xs font-bold text-white group-hover:text-sky-400 transition leading-snug block">{item["title"]}</span>\n'
        f'</a>'
    )

    if MARKER in content:
        content = content.replace(MARKER, link_html, 1)
        with open(INDEX_PATH, "w", encoding="utf-8") as f:
            f.write(content)


def update_sitemap(item: dict) -> None:
    if not os.path.exists(SITEMAP_PATH):
        return
    with open(SITEMAP_PATH, "r", encoding="utf-8") as f:
        xml = f.read()

    loc_url = f"https://solankihomes.ca/blog/{item['file']}"
    if loc_url in xml:
        return

    lastmod = NOW_EST.strftime("%Y-%m-%d")
    priority = item.get("priority", "0.8")
    url_block = (
        f"  <url>\n"
        f"    <loc>{loc_url}</loc>\n"
        f"    <lastmod>{lastmod}</lastmod>\n"
        f"    <changefreq>monthly</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        f"  </url>\n"
    )

    if "</urlset>" in xml:
        xml = xml.replace("</urlset>", f"{url_block}</urlset>", 1)
        with open(SITEMAP_PATH, "w", encoding="utf-8") as f:
            f.write(xml)


def main() -> None:
    if not os.path.exists(SCHEDULE_PATH):
        print("No schedule.json found.")
        return

    with open(SCHEDULE_PATH, "r", encoding="utf-8") as f:
        items = json.load(f)

    os.makedirs(BLOG_DIR, exist_ok=True)
    changed = False
    remaining = []

    for item in items:
        due_time = parse_est(item["publish_at_est"])
        if NOW_EST >= due_time:
            src = os.path.join(STAGED_DIR, item["file"])
            dst = os.path.join(BLOG_DIR, item["file"])
            if os.path.exists(src):
                shutil.move(src, dst)
            update_index(item)
            update_sitemap(item)
            print(f"Published: {item['file']} (scheduled {item['publish_at_est']} EST)")
            changed = True
        else:
            remaining.append(item)

    if changed:
        with open(SCHEDULE_PATH, "w", encoding="utf-8") as f:
            json.dump(remaining, f, indent=2)
            f.write("\n")
    else:
        print(f"No posts due as of {NOW_EST.isoformat()}")


if __name__ == "__main__":
    main()
