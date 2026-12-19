"""Put the newest article from iyadatieh.com in the README's Blog section.

Only the text between the two latest-article markers is replaced. If the
website can't be read, the README is left as it is.
"""
import re
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

README = Path(__file__).resolve().parent.parent / "README.md"
FEED = "https://iyadatieh.com/posts/index.xml"
START, END = "<!-- latest-article:start -->", "<!-- latest-article:end -->"


class Description(HTMLParser):
    text = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "meta" and a.get("name") == "description":
            self.text = a.get("content") or ""


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (profile updater)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(2_000_000).decode("utf-8")


def escape(text):
    text = " ".join(text.split()).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"([\\`*_\[\]|~])", r"\\\1", text)


def main():
    readme = README.read_text(encoding="utf-8")
    if readme.count(START) != 1 or readme.count(END) != 1:
        raise SystemExit("README.md must contain each latest-article marker once")
    try:
        item = ET.fromstring(get(FEED)).find("channel/item")
        title, link = item.findtext("title").strip(), item.findtext("link").strip()
        if not title or not re.fullmatch(r"https://iyadatieh\.com/posts/[a-z0-9-]+/", link):
            raise ValueError("unexpected feed entry")
        page = Description()
        page.feed(get(link))
    except (OSError, ValueError, AttributeError, ET.ParseError) as e:
        print(f"::warning::Latest article not updated: {type(e).__name__}: {e}")
        return
    line = f"**Latest:** [{escape(title)}]({link})"
    if page.text.strip():
        line += f"<br>{escape(page.text)}"
    before, rest = readme.split(START)
    after = rest.split(END)[1]
    README.write_text(f"{before}{START}\n{line}\n{END}{after}", encoding="utf-8")
    print("Latest article:", link)


if __name__ == "__main__":
    main()
