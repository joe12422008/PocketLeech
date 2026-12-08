import os
import re
import time
import requests
from bs4 import BeautifulSoup

S = requests.Session()
S.headers.update({"User-Agent": "PocketLeech/1.0 (personal project)"})
URL = "https://pokemmo.shoutwiki.com/w/api.php"
BAD_CHARS = '/\\:*?"<>|'


def sanitize_title(title):
    safe = title
    for char in BAD_CHARS:
        safe = safe.replace(char, "_")
    return safe


def get_namespace_ids(target_names):
    params = {
        "action": "query",
        "meta": "siteinfo",
        "siprop": "namespaces",
        "format": "json",
    }
    data = S.get(url=URL, params=params, timeout=10).json()
    namespaces = data["query"]["namespaces"]
    ids = [0]
    for ns in namespaces.values():
        name = ns.get("*", "").lower()
        canonical = ns.get("canonical", "").lower()
        if name in target_names or canonical in target_names:
            if ns["id"] not in ids:
                ids.append(ns["id"])
    return ids


def fetch_all_pages(namespace_ids):
    pages = []
    for ns_id in namespace_ids:
        ns_pages = []
        params = {
            "action": "query",
            "aplimit": "500",
            "list": "allpages",
            "format": "json",
            "apfilterredir": "nonredirects",
            "apnamespace": str(ns_id),
        }
        while True:
            r = S.get(url=URL, params=params, timeout=10)
            data = r.json()
            ns_pages.extend(data.get("query", {}).get("allpages", []))
            if "continue" in data:
                params["apcontinue"] = data["continue"]["apcontinue"]
            else:
                break
        print(f"Namespace {ns_id}: {len(ns_pages)} pages found")
        pages.extend(ns_pages)
    return pages


def format_cell(cell):
    for br in cell.find_all("br"):
        br.replace_with("; ")
    for li in cell.find_all("li"):
        li_text = " ".join(li.get_text().split())
        if li_text:
            li.replace_with(f"• {li_text} ")
        else:
            li.decompose()
    text = " ".join(cell.get_text().split())
    return text.replace("|", r"\|")


def convert_tables_to_markdown(soup):
    for table in soup.find_all("table"):
        if table.find("table"):
            continue
        rows = []
        for tr in table.find_all("tr"):
            cells = tr.find_all(["th", "td"], recursive=False)
            if not cells:
                cells = tr.find_all(["th", "td"])
            if not cells:
                continue
            rows.append([format_cell(cell) for cell in cells])
        if not rows:
            continue
        col_count = max(len(r) for r in rows)
        lines = []
        for idx, r in enumerate(rows):
            padded = r + [""] * (col_count - len(r))
            lines.append("| " + " | ".join(padded) + " |")
            if idx == 0:
                lines.append("| " + " | ".join(["---"] * col_count) + " |")
        table.replace_with("\n" + "\n".join(lines) + "\n")


os.makedirs("wiki_data", exist_ok=True)
namespace_ids = get_namespace_ids({"guide"})
PAGES = fetch_all_pages(namespace_ids)
print(f"Total pages across namespaces {namespace_ids}: {len(PAGES)}")

skipped = 0
saved = 0

for i, p in enumerate(PAGES, 1):
    title = p["title"]
    safe_title = sanitize_title(title)
    filepath = f"wiki_data/{safe_title}.md"

    if os.path.exists(filepath):
        skipped += 1
        continue

    params = {
        "action": "parse",
        "page": title,
        "format": "json",
        "prop": "text",
    }

    try:
        page_request = S.get(url=URL, params=params, timeout=10)
        page_data = page_request.json()
    except Exception as e:
        print(f"Failed on {title}: {e}")
        time.sleep(3)
        continue

    if "parse" not in page_data or "text" not in page_data["parse"]:
        print(f"No data in {title}, skipping")
        continue

    raw_html = page_data["parse"]["text"]["*"]
    soup = BeautifulSoup(raw_html, "html.parser")

    for tag in soup.find_all(["style", "script"]):
        tag.decompose()

    for tag in soup.find_all(class_="mw-editsection"):
        tag.decompose()

    toc = soup.find(id="toc")
    if toc is not None:
        toc.decompose()

    for link in soup.find_all("a"):
        link_text = " ".join(link.get_text().split())
        if not link_text:
            img = link.find("img")
            alt = img.get("alt", "").strip() if img else ""
            if alt and not alt.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp")):
                link.replace_with(f" {alt} ")
            else:
                link.decompose()
            continue

        href = link.get("href", "")
        classes = link.get("class", [])
        if "new" in classes or "external" in classes or not href.startswith("/wiki/"):
            link.replace_with(link_text)
        else:
            target = link.get("title", "").strip()
            if target:
                safe_target = sanitize_title(target)
                if safe_target.lower() != link_text.lower():
                    link.replace_with(f"[[{safe_target}|{link_text}]]")
                else:
                    link.replace_with(f"[[{link_text}]]")
            else:
                link.replace_with(f"[[{link_text}]]")

    convert_tables_to_markdown(soup)
    clean_content = re.sub(r"\n{3,}", "\n\n", soup.get_text()).strip()

    with open(filepath, "w", encoding="utf-8") as file:
        file.write(clean_content)
    saved += 1
    print(f"[{i}/{len(PAGES)}] saved {filepath}")
    time.sleep(0.35)

print(f"Done! Skipped {skipped} existing pages, saved {saved} new pages.")