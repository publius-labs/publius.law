#!/usr/bin/env python3
"""Generate the hand-written static pages that have no compiled source:

    404.html, security/, pricing/, features/case-chronology/

They reuse the shell (head assets, header, footer) of an existing compiled page so
every Tailwind class they use already exists in the shipped stylesheet. Re-run after
editing copy below, then run scripts/seo_apply.py to (re)write canonical/OG/JSON-LD
and the sitemap:

    python3 scripts/static_pages.py && python3 scripts/seo_apply.py

Copy rule: every claim here must already be stated elsewhere on the site (homepage,
Our Process, Legal Terms) or be a plain statement of what is not yet published.
"""
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHELL = ROOT / "practice/estate-planning/index.html"

E = html.escape
MUTED = "color:oklch(0.42 0.005 70)"


def shell():
    raw = SHELL.read_text(encoding="utf-8")
    head = raw[: raw.index("<!-- seo:begin -->")]
    head = re.sub(r"<title>.*?</title>", "<title>@@TITLE@@</title>", head, flags=re.S)
    head = re.sub(r'<meta content="[^"]*" name="description"/>', '<meta content="@@DESC@@" name="description"/>', head)
    body = raw[raw.index("</head>"):]
    header = body[: body.index('<main class="flex-1">')]
    # The shell page highlights "Practice Areas" in the nav; neutralise it.
    header = header.replace('<a href="/practice/" style="color:oklch(0.16 0.005 60)">', f'<a href="/practice/" style="{MUTED}">')
    footer = body[body.index("</main>") + len("</main>"):]
    return head, header, footer


def hero(back, eyebrow, h1, lead):
    back_html = (f'<a class="text-[12px] uppercase tracking-[0.14em] text-muted-foreground hover:text-foreground" '
                 f'href="{back[0]}">← {E(back[1])}</a>') if back else ""
    mt = "mt-10 " if back else ""
    return (f'<section class="container-x pt-24 pb-20 border-b border-[var(--hairline)]">{back_html}'
            f'<p class="eyebrow {mt}text-muted-foreground">{E(eyebrow)}</p>'
            f'<h1 class="font-serif mt-6 text-[clamp(44px,6.5vw,84px)] leading-[0.98] tracking-[-0.03em] max-w-4xl">{E(h1)}</h1>'
            f'<p class="mt-10 max-w-2xl text-lg leading-relaxed text-muted-foreground">{lead}</p></section>')


def cards(eyebrow, items):
    cells = "".join(
        f'<div class="bg-[var(--ivory)] p-10"><h3 class="font-serif text-2xl tracking-[-0.01em]">{E(t)}</h3>'
        f'<p class="mt-4 text-muted-foreground leading-relaxed">{d}</p></div>' for t, d in items)
    return (f'<section class="container-x py-24"><p class="eyebrow text-muted-foreground">{E(eyebrow)}</p>'
            f'<div class="mt-12 grid gap-px bg-[var(--hairline)] md:grid-cols-3 border border-[var(--hairline)]">{cells}</div></section>')


def listing(eyebrow, h2, items):
    lis = "".join(f'<li class="py-6 text-xl leading-snug">{i}</li>' for i in items)
    return (f'<section class="container-x pb-32"><div class="grid md:grid-cols-12 gap-12 border-t border-[var(--hairline)] pt-16">'
            f'<div class="md:col-span-4"><p class="eyebrow text-muted-foreground">{E(eyebrow)}</p>'
            f'<h2 class="font-serif mt-6 text-4xl tracking-[-0.02em]">{E(h2)}</h2></div>'
            f'<ul class="md:col-span-8 divide-y divide-[var(--hairline)]">{lis}</ul></div></section>')


def faq(items):
    qs = "".join(
        f'<div class="border-b border-[var(--hairline)] py-6"><h3 class="font-serif text-[20px] md:text-[22px] tracking-tight">{E(q)}</h3>'
        f'<p class="mt-3 text-[15px] leading-relaxed text-muted-foreground">{a}</p></div>' for q, a in items)
    return ('<section class="container-x py-28 border-t border-[var(--hairline)]"><div class="grid md:grid-cols-12 gap-12">'
            '<div class="md:col-span-4"><p class="eyebrow text-muted-foreground mb-5">Common Questions</p>'
            '<h2 class="font-serif" style="font-size:clamp(32px, 3.8vw, 52px);letter-spacing:-0.025em;line-height:1.05">Frequently asked</h2></div>'
            f'<div class="md:col-span-8"><div class="border-t border-[var(--hairline)]">{qs}</div></div></div></section>')


def related(eyebrow, links):
    a = "".join(
        f'<a class="text-base text-muted-foreground hover:text-foreground border-b border-transparent hover:border-foreground/40 pb-px" href="{h}">{E(t)}</a>'
        for t, h in links)
    return (f'<section class="container-x pb-32"><p class="eyebrow text-muted-foreground">{E(eyebrow)}</p>'
            f'<div class="mt-8 flex flex-wrap gap-x-8 gap-y-3">{a}</div></section>')


def cta(h2, sub, label, href):
    return ('<section class="bg-sepia-dark text-[#FAFAF5]"><div class="container-x py-24 md:py-32"><div class="grid md:grid-cols-12 gap-10 items-end">'
            f'<div class="md:col-span-8"><h2 class="font-serif text-[#FAFAF5]" style="font-size:clamp(34px, 4.4vw, 60px);letter-spacing:-0.025em;line-height:1.05">{E(h2)}</h2>'
            f'<p class="mt-5 text-[17px] text-white/70 leading-relaxed max-w-xl">{sub}</p></div>'
            '<div class="md:col-span-4 md:text-right"><a class="inline-flex items-center justify-center gap-2 rounded-[2px] font-medium uppercase tracking-[0.04em] text-[14px] transition-opacity duration-200 px-7 py-[14px] whitespace-nowrap bg-[#FAFAF5] text-[#0A0A0A] hover:opacity-85" '
            f'href="{href}"><span>{E(label)}</span><span aria-hidden="true" class="ml-1">→</span></a></div></div></div></section>')


MAIL = '<a class="text-foreground underline underline-offset-2" href="mailto:info@publius.law">info@publius.law</a>'
LINK = lambda href, text: f'<a class="text-foreground underline underline-offset-2" href="{href}">{E(text)}</a>'  # noqa: E731

PAGES = {
    "security/index.html": dict(
        title="Security and Data Handling for Law Firms | Publius",
        desc="How Publius handles case data today: encryption, isolated workspaces, AI processing, hosting, retention and deletion, and what is still in progress.",
        sections=[
            hero(None, "Security", "Your case record stays yours.",
                 "Here is how Publius handles case data today, what is still in progress and how to get answers for your firm’s review."),
            cards("What is in place", [
                ("Encrypted", "Client data is encrypted in transit and at rest."),
                ("Stored on AWS", "Case files are stored in Amazon S3, the storage service from Amazon Web Services."),
                ("Isolated workspaces", "Each client workspace is isolated from other workspaces."),
                ("No model training", "Your case data is never used to train models."),
                ("Limited access", "Access follows least privilege, with logging and monitoring."),
                ("Independent assessment", "Publius completed the Google CASA security assessment in December 2026."),
            ]),
            listing("What is in progress", "Plans, with dates that may change.", [
                "SOC 2. Publius is not yet SOC 2 certified or attested. The Type I audit is planned for Q1 2027.",
                "AWS. Case files are stored on AWS today. Other parts of the service are still moving there, with that work planned for Q1 2027.",
                "Health records. Work on agreements covering health data is planned for Q1 2027. Contact us before uploading medical records.",
                "Publius does not send your case data to outside AI providers unless your firm asks us to. For example, your firm may choose to connect its own AI assistant.",
            ]),
            faq([
                ("Is Publius SOC 2 certified?", "No. SOC 2 is in progress. We will update this page when that changes."),
                ("Is case data sent to outside AI providers?", "Only when your firm asks for it, for example by connecting its own AI assistant."),
                ("Is case data used to train AI models?", "No. Publius does not use it for training. If you connect your own AI assistant, that provider’s terms apply."),
                ("Who can see my data?",
                 "Each client workspace is isolated. Outside your workspace, data is available only to the service providers needed to operate the platform, under confidentiality and security obligations, and they may not use it for their own purposes."),
                ("How long do you keep my data?",
                 "For as long as your workspace is active. When a pilot or agreement ends, you have 30 days to export your data. After that it is deleted from active systems, and encrypted backup copies expire within 90 days, unless the law requires us to keep something longer."),
                ("Can I delete my data sooner?",
                 f"Yes. Email {MAIL} to request deletion at any time. Deleted data is removed from active systems within 30 days and from backups within 90 days. See also our {LINK('/legal-terms/', 'Legal Terms')}."),
                ("Can you answer our security questionnaire?",
                 f"Yes. Send it to {MAIL}. Attorneys remain responsible for their own confidentiality obligations, so we would rather answer your specific questions directly."),
            ]),
            related("Related", [("Hosting", "/hosting/"), ("How It Works", "/process/"), ("Pricing", "/pricing/"), ("Legal Terms", "/legal-terms/")]),
            cta("Have a security questionnaire?", "Send it to info@publius.law, or get in touch and we will set up a call.", "Contact Us", "/contact/"),
        ],
    ),
    # Pricing is maintained by hand so it can keep the Get Started plan-card design.
    "pricing/index.html": dict(
        skip=True,
        title="Publius Pricing | Plans for Solo and Small Law Firms",
        desc="Publius Solo is $250 a month billed annually. Growth is $299 per attorney a month billed annually. Compare Private Cloud and On-Premise.",
        sections=[
            hero(None, "Pricing", "The full case workflow at a published price.",
                 "Solo is for one attorney. Growth is for two or more attorneys, with one staff login for each attorney. "
                 "Annual billing is the published price. "
                 f"Plans are listed on {LINK('/pricing/', 'Pricing')} and {LINK('/get-started/', 'Get Started')}."),
            cards("Published plans", [
                ("Solo", "For one attorney. Billed annually: $250 a month, $3,000 a year. Month to month: $299."),
                ("Growth", "For firms with two or more attorneys, with one staff login for each attorney. Billed annually: $299 per attorney a month, $3,588 a year. Month to month: $359 per attorney. 2 attorneys: $7,176 a year. 3 attorneys: $10,764 a year."),
            ]),
            cards("Add capacity", [
                ("10 documents", "Any plan can add 10 documents for $75 a month. A document is a new draft, memo, letter or review; revisions do not count."),
                ("10 open cases", "Any plan can add 10 open cases for $150 a month."),
                ("Private Cloud", "A dedicated environment for your firm, managed by Publius. $1,500 per month per firm, plus $600 per attorney. Five attorneys: $4,500. Private Cloud is not offered with annual billing."),
                ("On-Premise", "Publius on your firm’s own servers. Custom priced. First installation planned for Q2 2027."),
            ]),
            cards("How a pilot works", [
                ("1. Request a pilot", f"Tell us about your firm and the kind of matter you want to bring. {LINK('/demo/', 'Request a pilot')} or email {MAIL}."),
                ("2. Bring one matter", "Start with one real question on one real case. You upload your case files, and Publius handles ingestion, normalization, and workspace setup with minimal configuration."),
                ("3. Decide on next steps", "After the pilot, we discuss ongoing pricing, implementation, and rolling Publius out across your matters."),
            ]),
            listing("What a pilot includes", "Included in every pilot.", [
                "Onboarding and a walkthrough of your first matter",
                "Direct access to the Publius team for questions along the way",
                "The same data handling as every workspace: encryption, isolation, and no model training",
                "Most firms are up and running within a week",
            ]),
            faq([
                ("Is the pilot paid?",
                 f"Yes. Pilots are paid, and the price is agreed with your firm before the pilot starts. To ask about cost first, email {MAIL}."),
                ("Where are the plan prices?",
                 f"Solo is $250 a month billed annually, or $299 month to month. Growth is $299 per attorney a month billed annually, or $359 per attorney month to month. See {LINK('/pricing/', 'Pricing')} and {LINK('/get-started/', 'Get Started')}."),
                ("What is the holiday offer?",
                 "New customers who sign up by January 15, 2027 get the first 30 days at $0. There is no automatic charge. Data export is not included."),
                ("Who are pilots for?",
                 "Solo practitioners and small litigation firms handling document-heavy matters, civil and criminal."),
                ("How long does it take to get started?",
                 "Most firms are up and running within a week."),
                ("What happens to my data if I don’t continue?",
                 f"You have 30 days after the pilot ends to export it. After that it is deleted from active systems, and backup copies expire within 90 days. You can also ask for deletion sooner by emailing {MAIL}. See our {LINK('/security/', 'Security')} page."),
            ]),
            related("Related", [("Security", "/security/"), ("Our Process", "/process/"), ("Case Chronology", "/features/case-chronology/"), ("Practice Areas", "/practice/")]),
            cta("See Publius on your matter.", "We start every pilot with one real question on one real case.", "Request a Pilot", "/demo/"),
        ],
    ),
    "features/case-chronology/index.html": dict(
        title="Case Chronology Software with Cited Sources | Publius",
        desc="Build a case chronology from emails, transcripts, scans and exhibits. Each event in Publius carries its exact quote and page, so you can check it fast.",
        sections=[
            hero(("/process/", "How It Works"), "Case chronology", "A case chronology you can check.",
                 "The timeline is where a pile of files starts to become a case. Publius finds the events in the record, puts them in order and ties each one to its exact quote and page."),
            cards("How it works", [
                ("Bring in the record", "Upload emails, transcripts, scans and exhibits, or connect the tools where they are stored."),
                ("See each event once", "When several documents describe the same event, Publius merges them into one entry."),
                ("Open the source", "Go from the timeline to the page that supports it. Check the original before you rely on it."),
            ]),
            listing("Attorney review", "The attorney decides what matters.", [
                "Publius organizes the events. You decide which ones are reliable, relevant and important to your theory of the case.",
            ]),
            faq([
                ("What goes into a chronology?", "The people, dates and events found in the files you add to the matter."),
                ("Can it miss something?", "Yes. Unclear scans, handwriting and vague dates are harder to read. Review the timeline against the key documents."),
                ("Is it included in every plan?", f"Yes. {LINK('/pricing/', 'See plans')}."),
            ]),
            related("Related", [("How It Works", "/process/"), ("Litigation", "/practice/litigation/"), ("Criminal Defense", "/practice/criminal-defense/"), ("Security", "/security/"), ("Pricing", "/pricing/")]),
            cta("See a chronology from your own matter.", "Bring one case. We start every pilot with one real question.", "Request a Pilot", "/demo/"),
        ],
    ),
    "404.html": dict(
        title="Page Not Found | Publius",
        desc="This page does not exist. Publius is case intelligence for solo attorneys and small litigation firms.",
        noindex=True,
        sections=[
            hero(None, "404", "This page doesn’t exist.",
                 "The link may be out of date. Publius is case intelligence for solo attorneys and small litigation firms — start from one of the pages below."),
            related("Where to go", [("Home", "/"), ("How It Works", "/process/"), ("Case Chronology", "/features/case-chronology/"),
                                    ("Practice Areas", "/practice/"), ("Hosting", "/hosting/"), ("Security", "/security/"), ("Pricing", "/pricing/"),
                                    ("About", "/about/"), ("Contact", "/contact/")]),
        ],
    ),
}


def main():
    head, header, footer = shell()
    for rel, p in PAGES.items():
        if p.get("skip"):
            print("skipped", rel)
            continue
        h = head.replace("@@TITLE@@", E(p["title"])).replace("@@DESC@@", E(p["desc"], quote=True))
        if p.get("noindex"):
            h = h.rstrip("\n") + '\n<meta name="robots" content="noindex"/>\n'
        out = h + header + '<main class="flex-1">' + "".join(p["sections"]) + "</main>" + footer
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(out, encoding="utf-8")
        print("wrote", rel)


if __name__ == "__main__":
    main()
