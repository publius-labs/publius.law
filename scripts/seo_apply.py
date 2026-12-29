#!/usr/bin/env python3
"""Idempotent SEO / AI-SEO <head> injector for the compiled static pages.

The site is compiled, minified HTML (no src/ in this repo), so this script owns
canonical URLs, Open Graph / Twitter tags, JSON-LD and sitemap.xml. Re-run it
after adding or renaming a page:

    python3 scripts/seo_apply.py

It only edits what is inside <head> (between <!-- seo:begin --> / <!-- seo:end -->
plus the managed og:/twitter: tags, the Google Analytics tag, and, for listed
pages, <title>). The body is asserted byte-identical before writing.
"""
import datetime
import html
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urljoin

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://publius.law"
DEFAULT_IMG = f"{BASE}/assets/og/hero-attorney-BgfVu0lT.jpg"  # 1200x630 crop (scripts/make_og_images.py)
BEGIN, END = "<!-- seo:begin -->", "<!-- seo:end -->"
GA_BEGIN, GA_END = "<!-- ga:begin -->", "<!-- ga:end -->"
GA_ID = "G-V5FHKLDCDT"
GA_SNIPPET = (
    f"{GA_BEGIN}\n"
    f'<script async src="https://www.googletagmanager.com/gtag/js?id={GA_ID}"></script>\n'
    "<script>\n"
    "  window.dataLayer = window.dataLayer || [];\n"
    "  function gtag(){dataLayer.push(arguments);}\n"
    "  gtag('js', new Date());\n"
    f"  gtag('config', '{GA_ID}');\n"
    "</script>\n"
    f"{GA_END}"
)
ORG_ID, SITE_ID = f"{BASE}/#organization", f"{BASE}/#website"
# Other names the company is referred to by. "Publius" alone collides with the Federalist Papers pen name
# and the Federalist Society byline, so give assistants the disambiguating forms.
ALT_NAMES = ["Publius Legal", "Publius AI", "Publius Legal AI"]
STD_DESC = (
    "Publius is AI-powered case intelligence software for solo and small litigation firms. "
    "It builds case chronologies and answers questions across the record, with every answer linked to its source."
)
DISAMBIG = (
    "Publius Legal Inc., the legal technology company at publius.law. Unrelated to the Federalist Papers pen name, "
    "Publius: The Journal of Federalism, or the nonprofit and polling organizations that share the name."
)
# Profiles that are unambiguously this company. Add Crunchbase, Legal Technology Hub, G2, etc. once they exist;
# never list a URL that has not been checked to be live and about Publius Legal Inc.
SAME_AS = ["https://www.linkedin.com/company/publiuslegal/", "https://x.com/PubliusNews", "https://www.facebook.com/Publius.Legal"]

# (file, url path, new <title> or None to keep, schema.org page type, breadcrumb trail)
PAGES = [
    ("index.html", "/", "Publius | Case Intelligence for Small Litigation Firms", "WebPage", []),
    ("about/index.html", "/about/", "About Publius | Case Intelligence for Small Firms", "AboutPage", [("About", "/about/")]),
    ("process/index.html", "/process/", "How Publius Works | From Case File to Checked Draft", "WebPage", [("How It Works", "/process/")]),
    ("playbook/index.html", "/playbook/", "Playbook: Know What Comes Next in Every Case | Publius", "WebPage", [("Playbook", "/playbook/")]),
    ("practice/index.html", "/practice/", "Practice Areas | Case Intelligence by Publius", "CollectionPage", [("Practice Areas", "/practice/")]),
    ("practice/litigation/index.html", "/practice/litigation/", "Litigation Software for Small Law Firms | Publius", "WebPage", [("Practice Areas", "/practice/"), ("Litigation", "/practice/litigation/")]),
    ("practice/personal-injury/index.html", "/practice/personal-injury/", "Personal Injury Software for Small Law Firms | Publius", "WebPage", [("Practice Areas", "/practice/"), ("Personal Injury", "/practice/personal-injury/")]),
    ("practice/criminal-defense/index.html", "/practice/criminal-defense/", "Criminal Defense Case Software for Discovery | Publius", "WebPage", [("Practice Areas", "/practice/"), ("Criminal Defense", "/practice/criminal-defense/")]),
    ("practice/immigration-law/index.html", "/practice/immigration-law/", "Immigration Case Software for Small Firms | Publius", "WebPage", [("Practice Areas", "/practice/"), ("Immigration Law", "/practice/immigration-law/")]),
    ("practice/family-law/index.html", "/practice/family-law/", "Family Law Case Software for Small Firms | Publius", "WebPage", [("Practice Areas", "/practice/"), ("Family Law", "/practice/family-law/")]),
    ("practice/estate-planning/index.html", "/practice/estate-planning/", "Probate and Estate Case Software | Publius", "WebPage", [("Practice Areas", "/practice/"), ("Estate Planning", "/practice/estate-planning/")]),
    ("practice/bankruptcy/index.html", "/practice/bankruptcy/", "Bankruptcy Case Software for Small Firms | Publius", "WebPage", [("Practice Areas", "/practice/"), ("Bankruptcy", "/practice/bankruptcy/")]),
    ("news/index.html", "/news/", "Publius News | Product, Funding and Milestones", "CollectionPage", [("News", "/news/")]),
    ("contact/index.html", "/contact/", "Contact Publius | Questions, Hosting and Support", "ContactPage", [("Contact", "/contact/")]),
    ("demo/index.html", "/demo/", "Request a Publius Pilot | Bring One Matter", "WebPage", [("Request a Pilot", "/demo/")]),
    ("hosting/index.html", "/hosting/", "Hosting Options for Law Firms | Cloud, Private, On-Premise", "WebPage", [("Hosting", "/hosting/")]),
    ("security/index.html", "/security/", "Security and Data Handling for Law Firms | Publius", "WebPage", [("Security", "/security/")]),
    ("pricing/index.html", "/pricing/", "Publius Pricing | Plans for Solo and Small Law Firms", "WebPage", [("Pricing", "/pricing/")]),
    ("get-started/index.html", "/get-started/", "Get Started — Create Your Publius Account | Publius", "WebPage", [("Get Started", "/get-started/")]),
    ("qr/index.html", "/qr/", "Scan to Get Started | Publius", "WebPage", [("QR", "/qr/")]),
    ("legal-terms/index.html", "/legal-terms/", None, "WebPage", [("Legal Terms", "/legal-terms/")]),
    ("terms-of-service/index.html", "/terms-of-service/", None, "WebPage", [("Terms of Service", "/terms-of-service/")]),
]
# Pages whose og:title / og:description were stale or marketing-heavy: rebuild from <title>/description.
REBUILD_OG = {
    "legal-terms/index.html", "terms-of-service/index.html", "index.html", "about/index.html",
    "process/index.html", "playbook/index.html", "practice/index.html", "practice/litigation/index.html",
    "practice/personal-injury/index.html",
    "practice/criminal-defense/index.html", "practice/immigration-law/index.html",
    "practice/family-law/index.html", "practice/estate-planning/index.html",
    "practice/bankruptcy/index.html",
    "news/index.html", "contact/index.html", "demo/index.html",
    "hosting/index.html", "security/index.html",
    "pricing/index.html", "get-started/index.html", "qr/index.html",
}
# Internal calculators stay out of search indexes. Investor and competition pages were removed from the public site.
NOINDEX = ["ROI.html", "calculator.html"]
# Not in the sitemap: noindex pages plus the unlinked calculators.
SITEMAP_EXCLUDE = {"ROI.html", "calculator.html", "404.html"}  # 404.html is generated by scripts/static_pages.py
ANALYTICS_PAGES = [rel for rel, *_ in PAGES] + ["404.html", "ROI.html", "calculator.html", "team/index.html"]

MANAGED = re.compile(
    r'<meta[^>]*(?:property="og:(?:title|description|image|type|url|site_name|locale)"'
    r'|name="twitter:(?:card|title|description|image)")[^>]*>\s*',
    re.I,
)


# Team shown on /about/. Asserted against the page's visible HTML so schema cannot drift from it.
# (name, jobTitle as shown on the site, LinkedIn URL, relationship: "employee" or "advisor")
TEAM = [
    ("Edward Kabatsky", "Founder & CEO", "https://www.linkedin.com/in/ekabatsky/", "employee"),
    ("Neal Wojdowski", "E-Discovery and Litigation Support Expert", "https://www.linkedin.com/in/nealwojdowski", "employee"),
    ("Jason Tate", "Head of Growth", "https://www.linkedin.com/in/jasonltate/", "employee"),
    ("Vitaly Leokumovich", "Advisor", "https://www.linkedin.com/in/leokumovich/", "advisor"),
    ("Arthur Osmanov", "Advisor", "https://www.linkedin.com/in/arthur-osmanov/", "advisor"),
    ("Rob Matzkin", "Advisor", "https://www.linkedin.com/in/rob-j-matzkin-06027634/", "advisor"),
]


def og_variant(path):
    """Prefer the 1200x630 crop in assets/og/ when one exists for this image."""
    if path.startswith("/assets/og/") or not path.startswith("/assets/"):
        return path
    name = Path(path).name
    return f"/assets/og/{name}" if (ROOT / "assets" / "og" / name).exists() else path


def team_nodes(body):
    nodes = []
    for name, title, url, kind in TEAM:
        assert name in body and url in body, f"team member no longer on /about/: {name}"
        node = {"@type": "Person", "@id": f"{BASE}/about/#{name.lower().replace(' ', '-')}", "name": name,
                "jobTitle": title, "sameAs": [url]}
        node["worksFor" if kind == "employee" else "affiliation"] = {"@id": ORG_ID}
        nodes.append(node)
    return nodes


def attr(tag_html, name):
    m = re.search(rf'{name}="([^"]*)"', tag_html)
    return m.group(1) if m else None


def find_meta(head, key_attr, key):
    m = re.search(rf'<meta[^>]*{key_attr}="{re.escape(key)}"[^>]*>', head, re.I)
    return attr(m.group(0), "content") if m else None


def j(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def textify(fragment):
    fragment = re.sub(r"<[^>]+>", " ", fragment)
    fragment = html.unescape(fragment)
    fragment = re.sub(r"\s+", " ", fragment).strip()
    return re.sub(r"\s+([.,;:!?])", r"\1", fragment)


def faq_pairs(body):
    pairs = []
    for q, a in re.findall(r"<summary[^>]*>(.*?)</summary>\s*<(?:p|div)[^>]*>(.*?)</(?:p|div)>", body, re.S):
        pairs.append((textify(q), textify(a)))
    if pairs:
        return pairs
    for q, a in re.findall(
        r'<h3 class="t-question">(.*?)</h3>\s*'
        r'<p class="t-body mt-3 text-muted-foreground">(.*?)</p>',
        body,
        re.S,
    ):
        pairs.append((textify(q), textify(a)))
    return pairs


def faq_node(url, body, required=False):
    pairs = faq_pairs(body)
    if required:
        assert pairs, f"FAQ markup not found on {url}"
    if not pairs:
        return None
    full = BASE + url
    page_id = f"{BASE}/#webpage" if url == "/" else f"{full}#webpage"
    faq_id = f"{BASE}/#faq" if url == "/" else f"{full}#faq"
    return {
        "@type": "FAQPage",
        "@id": faq_id,
        "isPartOf": {"@id": page_id},
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in pairs
        ],
    }


def org_node(full=False):
    node = {
        "@type": "Organization",
        "@id": ORG_ID,
        "name": "Publius",
        "legalName": "Publius Legal Inc.",
        "url": f"{BASE}/",
        "description": STD_DESC,
        "disambiguatingDescription": DISAMBIG,
    }
    if full:
        node.update({
            "alternateName": ALT_NAMES,
            "logo": {"@type": "ImageObject", "url": f"{BASE}/assets/publius-logo-CYq_9hn7.png"},
            "description": STD_DESC + " Publius is a legal technology provider, not a law firm, and does not provide legal advice.",
            "foundingDate": "2026-02-27",
            "email": "info@publius.law",
            "contactPoint": {"@type": "ContactPoint", "contactType": "customer support", "email": "info@publius.law", "availableLanguage": "English"},
            "founder": {
                "@type": "Person",
                "@id": f"{BASE}/about/#edward-kabatsky",
                "name": "Edward Kabatsky",
                "jobTitle": "Founder & CEO",
                "sameAs": ["https://www.linkedin.com/in/ekabatsky/"],
            },
            "sameAs": SAME_AS,
            "knowsAbout": [
                "case chronology software",
                "litigation support software",
                "legal document analysis",
                "discovery review",
                "deposition preparation",
                "case intelligence",
            ],
        })
    return node


def home_graph(title, desc, body):
    site = {"@type": "WebSite", "@id": SITE_ID, "url": f"{BASE}/", "name": "Publius", "inLanguage": "en-US", "publisher": {"@id": ORG_ID}}
    app = {
        "@type": "SoftwareApplication", "@id": f"{BASE}/#product", "name": "Publius",
        "applicationCategory": "BusinessApplication",
        "applicationSubCategory": "Legal case chronology and litigation software",
        "operatingSystem": "Web",
        "description": STD_DESC, "url": f"{BASE}/", "publisher": {"@id": ORG_ID},
        "audience": {"@type": "Audience", "audienceType": "Solo attorneys and small litigation firms"},
        "offers": {
            "@type": "Offer",
            "url": f"{BASE}/get-started/",
            "description": "Plans are listed on Get Started. Your plan is $0 for 30 days. After that you pay its regular price. You add a card when you create your account. Cancel before the trial ends and you pay nothing.",
        },
        "featureList": [
            "Build a structured case chronology in which every entry links to its source document and passage",
            "Ask questions across the matter and trace answers to the underlying document and passage",
            "Connect documents, emails, transcripts, people, events, and dates into one matter view",
            "Build a cited timeline from the case record",
            "Research case law and draft from templates beside the record",
            "Track playbook tasks and deadlines",
        ],
    }
    page = {"@type": "WebPage", "@id": f"{BASE}/#webpage", "url": f"{BASE}/", "name": html.unescape(title),
            "description": html.unescape(desc), "isPartOf": {"@id": SITE_ID}, "about": {"@id": ORG_ID}, "inLanguage": "en-US"}
    graph = [org_node(full=True), site, app, page]
    faq = faq_node("/", body, required=True)
    if faq:
        graph.append(faq)
    return graph


def page_graph(url, ptype, title, desc, trail, body):
    full = BASE + url
    crumbs = [("Home", "/")] + trail
    graph = [
        org_node(full=False),
        {"@type": ptype, "@id": f"{full}#webpage", "url": full, "name": html.unescape(title),
         "description": html.unescape(desc or ""), "isPartOf": {"@id": SITE_ID}, "about": {"@id": ORG_ID},
         "inLanguage": "en-US", "breadcrumb": {"@id": f"{full}#breadcrumb"}},
        {"@type": "BreadcrumbList", "@id": f"{full}#breadcrumb",
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + u} for i, (n, u) in enumerate(crumbs)]},
    ]
    faq = faq_node(url, body)
    if faq:
        graph.append(faq)
    return graph


def process_page(rel, url, new_title, ptype, trail):
    path = ROOT / rel
    raw = path.read_text(encoding="utf-8")
    head, sep, rest = raw.partition("</head>")
    assert sep, f"{rel}: no </head>"
    # Read existing values BEFORE removing our own block, so re-runs keep per-page
    # og:image / og:description / og:title instead of falling back to defaults.
    desc = find_meta(head, "name", "description")
    og_img = find_meta(head, "property", "og:image")
    og_desc = find_meta(head, "property", "og:description")
    og_title_old = find_meta(head, "property", "og:title")
    head = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", head, flags=re.S)
    title_m = re.search(r"<title>(.*?)</title>", head, re.S)
    assert title_m, f"{rel}: no <title>"
    title = html.escape(new_title, quote=True) if new_title else title_m.group(1)
    if new_title:
        head = head[: title_m.start()] + f"<title>{title}</title>" + head[title_m.end():]

    og_title = title if (new_title or rel in REBUILD_OG) else (og_title_old or title)
    og_desc = desc if (rel in REBUILD_OG or not og_desc) else og_desc
    if og_img and og_img.startswith("http"):
        og_img = og_img[len(BASE):] if og_img.startswith(BASE) else og_img
    img = (urljoin(BASE + "/", og_variant(og_img)) if og_img.startswith("/") else og_img) if og_img else DEFAULT_IMG
    canon = BASE + url

    head = MANAGED.sub("", head)
    graph = home_graph(title, desc or "", rest) if rel == "index.html" else page_graph(url, ptype, title, desc, trail, rest)
    if rel == "about/index.html":
        graph += team_nodes(rest)
    lines = [
        BEGIN,
        f'<link rel="canonical" href="{canon}"/>',
        '<meta property="og:type" content="website"/>',
        '<meta property="og:site_name" content="Publius"/>',
        '<meta property="og:locale" content="en_US"/>',
        f'<meta property="og:url" content="{canon}"/>',
        f'<meta property="og:title" content="{og_title}"/>',
        f'<meta property="og:description" content="{og_desc or ""}"/>',
        f'<meta property="og:image" content="{img}"/>',
        '<meta name="twitter:card" content="summary_large_image"/>',
        f'<meta name="twitter:title" content="{og_title}"/>',
        f'<meta name="twitter:description" content="{og_desc or ""}"/>',
        f'<meta name="twitter:image" content="{img}"/>',
        f'<script type="application/ld+json">{j({"@context": "https://schema.org", "@graph": graph})}</script>',
        END,
    ]
    out = head.rstrip("\n") + "\n" + "\n".join(lines) + "\n" + sep + rest
    assert out.partition("</head>")[2] == rest, f"{rel}: body changed"
    if out != raw:
        path.write_text(out, encoding="utf-8")
    return out != raw


def apply_analytics(rel):
    path = ROOT / rel
    raw = path.read_text(encoding="utf-8")
    head, sep, rest = raw.partition("</head>")
    assert sep, f"{rel}: no </head>"
    head = re.sub(re.escape(GA_BEGIN) + r".*?" + re.escape(GA_END) + r"\n?", "", head, flags=re.S)
    head_open = re.search(r"<head[^>]*>", head, re.I)
    assert head_open, f"{rel}: no <head>"
    insert_at = head_open.end()
    out = head[:insert_at] + "\n" + GA_SNIPPET + "\n" + head[insert_at:].lstrip("\n") + sep + rest
    assert out.partition("</head>")[2] == rest, f"{rel}: body changed"
    if out != raw:
        path.write_text(out, encoding="utf-8")
        return True
    return False


def process_noindex(rel):
    path = ROOT / rel
    try:
        raw = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return "skipped (not utf-8)"
    head, sep, rest = raw.partition("</head>")
    if not sep:
        return "skipped (no </head>)"
    head = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", "", head, flags=re.S)
    head = re.sub(r'<meta[^>]*name="robots"[^>]*>\s*', "", head, flags=re.I)
    out = head.rstrip("\n") + f'\n{BEGIN}<meta name="robots" content="noindex, nofollow"/>{END}\n' + sep + rest
    assert out.partition("</head>")[2] == rest
    if out != raw:
        path.write_text(out, encoding="utf-8")
        return "updated"
    return "unchanged"


def lastmod(rel):
    """Date of the last commit touching the file, or today if it has uncommitted changes."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if git("status", "--porcelain", "--", rel):
        return datetime.date.today().isoformat()
    return git("log", "-1", "--format=%cs", "--", rel) or datetime.date.today().isoformat()


def write_sitemap():
    entries = [(BASE + u, lastmod(rel)) for rel, u, *_ in PAGES]
    body = "\n".join(f"  <url><loc>{u}</loc><lastmod>{d}</lastmod></url>" for u, d in entries)
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + body + "\n</urlset>\n",
        encoding="utf-8",
    )
    return len(entries)


def main():
    assert (ROOT / "get-started/index.html").exists(), "get-started page missing"
    assert any(rel == "get-started/index.html" for rel, *_ in PAGES), "get-started dropped from PAGES"
    changed = 0
    for spec in PAGES:
        c = process_page(*spec)
        changed += c
        print(("updated  " if c else "unchanged"), spec[0])
    for rel in NOINDEX:
        print(f"noindex {process_noindex(rel):<22}", rel)
    for rel in ANALYTICS_PAGES:
        changed_ga = apply_analytics(rel)
        print(("analytics" if changed_ga else "analytics ok"), rel)
    urls = write_sitemap()
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    assert "https://publius.law/get-started/" in sitemap, "sitemap lost get-started"
    print(f"sitemap.xml: {urls} URLs; {changed} indexable pages changed")


if __name__ == "__main__":
    sys.exit(main())
