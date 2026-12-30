"""Offline checks for the published tree. Run from the repository root."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import struct
import subprocess
from urllib.parse import urljoin, urlsplit
from xml.etree import ElementTree

PUBLIC = Path("site/public")
ROOT = "https://idemify.org/"
PROJECT_PAGES = ["about/", "why-i-created-idemify/"]
SLUGS = "about why-i-created-idemify agent-coordination agent-locking agent-access-control agent-governance mcp registry sdks examples".split()
PAGES = [""] + [slug + "/" for slug in SLUGS]
ASSETS = {"logo.svg", "social.png", "idemify.mp4", "registry.json", "LICENSE",
          "llms.txt", "llms-full.txt", "robots.txt", "sitemap.xml"}


def inventory():
    assert not PUBLIC.is_symlink()
    paths = list(PUBLIC.rglob("*"))
    assert all(not p.is_symlink() for p in paths)
    assert {str(p.relative_to(PUBLIC)) for p in paths if p.is_dir()} == set(SLUGS)
    files = {str(p.relative_to(PUBLIC)) for p in paths if not p.is_dir()}
    assert files == ASSETS | {route + "index.html" for route in PAGES}, files
    assert all((PUBLIC / name).is_file() for name in files)
    return files


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = set()
        self.links = []
        self.meta = {}
        self.tags = []
        self.fields = {"title": "", "h1": "", "json": ""}
        self.field = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title" and "svg" in self.tags:
            return
        self.tags.append(tag)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if tag == "meta" and "content" in attrs:
            key = attrs.get("name", attrs.get("property"))
            assert key not in self.meta
            self.meta[key] = attrs["content"]
        if tag == "link":
            assert attrs["rel"] not in self.meta
            self.meta[attrs["rel"]] = attrs["href"]
        for key in ("href", "src", "poster"):
            if key in attrs:
                self.links.append(attrs[key])
        if tag in ("title", "h1"):
            self.field = tag
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.field = "json"

    def handle_data(self, data):
        if self.field:
            self.fields[self.field] += data

    def handle_endtag(self, tag):
        if tag in ("title", "h1", "script"):
            self.field = None


def check_pages(pages):
    creator = json.loads(pages[""].fields["json"])["@graph"]
    creator = next(e["creator"] for e in creator if e["@type"] == "SoftwareSourceCode")
    for path, page in pages.items():
        url = ROOT + path
        m = page.meta
        assert m["canonical"] == m["og:url"] == url, url
        assert page.tags.count("h1") == page.tags.count("title") == 1
        assert page.fields["h1"].strip()
        assert page.fields["title"] == m["og:title"] == m["twitter:title"]
        assert m["description"] == m["og:description"] == m["twitter:description"]
        assert m["og:type"] == ("article" if path and path != "about/" else "website")
        assert m["og:image"] == m["twitter:image"] == ROOT + "social.png"
        assert (m["og:image:width"], m["og:image:height"]) == ("1200", "630")
        assert m["og:image:alt"] and m["twitter:card"] == "summary_large_image"
        assert urljoin(url, m["icon"]) == ROOT + "logo.svg"
        assert "noindex" not in str(m).lower()
        data = json.loads(page.fields["json"])
        assert data["@context"] == "https://schema.org"
        entities = {e["@type"]: e for e in data["@graph"]}
        assert all(e["@id"].startswith(url + "#") for e in entities.values())
        assert "https://github.com/emgould" in page.links
        assert {ROOT + p for p in PROJECT_PAGES} <= {urljoin(url, a) for a in page.links}
        if path:
            assert page.tags.count("script") == 1 and "video" not in page.tags
            if path == "about/":
                article = entities["AboutPage"]
                assert "founder" in page.ids
                assert article["mentions"] == creator
            elif path == "why-i-created-idemify/":
                article = entities["Article"]
                assert article["author"] == creator
            else:
                assert "pre" in page.tags and "code" in page.tags
                article = entities["TechArticle"]
            assert article["headline"] == page.fields["h1"] and article["url"] == url
            assert article["about"]["@id"] == ROOT + "#project"
            crumbs = entities["BreadcrumbList"]["itemListElement"]
            assert [(c["position"], c["item"]) for c in crumbs] == [(1, ROOT), (2, url)]
        else:
            assert entities["WebSite"]["url"] == ROOT
            project = entities["SoftwareSourceCode"]
            assert creator["@type"] == "Person" and creator["name"] == "Eric Gould"
            assert creator["@id"] == creator["url"] == ROOT + "about/#founder"
            assert creator["sameAs"] == ["https://github.com/emgould"]
            assert project["codeRepository"] == "https://github.com/emgould/idemify"
            assert project["license"].endswith("/blob/main/LICENSE")
            assert set(project["programmingLanguage"]) == {"Rust", "Go", "Python", "TypeScript"}
            assert {ROOT + p for p in PAGES[1:]} <= {urljoin(url, a) for a in page.links}
        for href in page.links:
            target = urlsplit(urljoin(url, href))
            if target.hostname == "github.com":
                continue
            assert target.scheme == "https" and target.netloc == "idemify.org", href
            dest = target.path.lstrip("/")
            assert dest in pages or dest in ASSETS, (url, href)
            if target.fragment:
                assert target.fragment in pages[dest].ids, (url, href)
    for key in ("og:title", "description"):
        assert len({p.meta[key] for p in pages.values() if p.meta[key].strip()}) == len(PAGES)


def main():
    inventory()
    pages = {path: Page((PUBLIC / path / "index.html").read_text()) for path in PAGES}
    check_pages(pages)
    pages["mcp/"].meta["canonical"] = ROOT
    try:
        check_pages(pages)
    except AssertionError as error:
        assert str(error) == ROOT + "mcp/"
    else:
        raise AssertionError("incorrect canonical accepted")
    sitemap = ElementTree.parse(PUBLIC / "sitemap.xml")
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    assert sitemap.getroot().tag == ns + "urlset"
    assert sorted(e.text for e in sitemap.findall(f"{ns}url/{ns}loc")) == sorted(ROOT + p for p in PAGES)
    assert (PUBLIC / "robots.txt").read_text() == f"User-agent: *\nAllow: /\nSitemap: {ROOT}sitemap.xml\n"
    png = (PUBLIC / "social.png").read_bytes()
    assert png.startswith(b"\x89PNG\r\n\x1a\n") and struct.unpack(">II", png[16:24]) == (1200, 630)
    index = (PUBLIC / "llms.txt").read_text()
    full = (PUBLIC / "llms-full.txt").read_text()
    assert "Eric Gould" in index and "Founding Steward" in full
    assert full.startswith(index) and "](../" not in full and "/private/" not in full
    for item in ["AGENTS.md", "CONTRIBUTING.md", "sdk/README.md", ROOT+"registry.json",
                 "RESOURCE-IDENTIFICATION.md", "COORDINATION-PROTOCOL.md", "CPS-HTTP.md"]:
        assert item in index
    for path in PAGES[1:]:
        assert ROOT + path in index and "# " + pages[path].fields["h1"] in full
    for name in ["RESOURCE-IDENTIFICATION", "COORDINATION-PROTOCOL", "CPS-HTTP"]:
        assert Path(f"specifications/{name}.md").read_text().splitlines()[0] in full
    assert "~~~" in full and Path("LICENSE").read_text() in full

    def hashes():
        return {name: sha256((PUBLIC / name).read_bytes()).digest() for name in inventory()}

    before = hashes()
    (PUBLIC / "obsolete").mkdir()
    (PUBLIC / "obsolete/index.html").write_text("stale")
    subprocess.run(["node", "site/build.mjs"], check=True)
    assert hashes() == before
    print(f"Verified {len(pages)} pages and {len(before)} reproducible files")


if __name__ == "__main__":
    main()
