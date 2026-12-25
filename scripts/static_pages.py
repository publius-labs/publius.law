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
        title="Security and Data Handling | Publius",
        desc="Publius case-data handling: AWS infrastructure, encryption, isolated workspaces, no model training, deletion on request. SOC 2 report expected January 2027.",
        sections=[
            hero(None, "Security", "Your case record stays yours.",
                 "Publius holds the documents, emails, transcripts, and exhibits that make up a client matter. "
                 "This page explains how Publius protects client matters today, the SOC 2 work underway, and how to get answers for your firm’s review."),
            cards("How case data is handled", [
                ("Encrypted", "Client data is encrypted in transit and at rest."),
                ("Isolated workspaces", "Each client workspace is isolated from every other workspace."),
                ("Our own AI infrastructure", "Publius runs its models on its own infrastructure in AWS. Your case data is not sent to third-party AI model APIs, and it is never used to train models."),
                ("Least-privilege access", "Stored data is protected by access controls based on least privilege, with logging and monitoring appropriate for sensitive legal and client documents."),
                ("Limited service providers", "Data is shared only with service providers acting as processors (such as hosting, storage, and infrastructure providers), strictly as needed to run the service and under contractual confidentiality and security obligations. They may not use it for their own purposes."),
                ("Retention and deletion", f"Your case data is kept while your workspace is active, and you can ask us to delete it at any time by emailing {MAIL}. Deleted data is removed from active systems within 30 days, and from encrypted backups within 90 days."),
            ]),
            listing("Where things stand", "What is in place.", [
                "SOC 2: examination underway. The report is expected by the end of January 2027. Encryption, isolated workspaces, and no model training are already in place.",
                "Hosting: Publius runs on its own infrastructure in AWS, including the AI models that process your case data. An on-premises deployment is also available.",
                "Retention: case data is kept while your workspace is active. When a pilot or agreement ends, you have 30 days to export it; it is then deleted, and backup copies expire within 90 days.",
                "Stage: pilot, with select solo and small-firm litigation teams.",
                "Every answer links back to the document and passage it came from, so attorneys can verify it.",
                "Publius is a technology provider, not a law firm, and does not provide legal advice.",
            ]),
            faq([
                ("When will Publius complete SOC 2?",
                 f"Publius is completing SOC 2 now. The report is expected by the end of January 2027. Until then, firms can review the protections on this page and send a security questionnaire to {MAIL}."),
                ("Is my case data used to train AI models?",
                 "No. Publius never uses your case data to train models."),
                ("Where do the AI models run?",
                 "On Publius’s own infrastructure in AWS. Case data is not sent to third-party AI model APIs to generate answers."),
                ("Who can see my data?",
                 "Each client workspace is isolated. Outside your workspace, data is available only to the service providers needed to operate the platform, under confidentiality and security obligations, and they may not use it for their own purposes."),
                ("How long do you keep my data?",
                 "For as long as your workspace is active. When a pilot or agreement ends, you have 30 days to export your data. After that it is deleted from active systems, and encrypted backup copies expire within 90 days, unless the law requires us to keep something longer."),
                ("Can I delete my data sooner?",
                 f"Yes. Email {MAIL} to request deletion at any time. Deleted data is removed from active systems within 30 days and from backups within 90 days. See also our {LINK('/legal-terms/', 'Legal Terms')}."),
                ("Can you answer our firm’s security questionnaire?",
                 f"Send it to {MAIL}. We will answer your firm’s questions directly and walk through the protections on this page."),
            ]),
            related("Related", [("Our Process", "/process/"), ("Pricing", "/pricing/"), ("Case Chronology", "/features/case-chronology/"), ("Legal Terms", "/legal-terms/")]),
            cta("Have a security questionnaire?", "Send it to info@publius.law, or get in touch and we will set up a call.", "Contact Us", "/contact/"),
        ],
    ),
    "pricing/index.html": dict(
        title="Pricing — Pilot-Based Access | Publius",
        desc="Publius Solo, Premium, and Growth plans are listed on Get Started. Holiday promotion: $0 for the next 30 days. Pilots start with one matter.",
        sections=[
            hero(None, "Pricing", "Plans, pilots, and the holiday offer.",
                 f"Solo, Premium, and Growth plans are listed on {LINK('/get-started/', 'Get Started')}. "
                 "During the holiday promotion, the regular monthly price is crossed out and the plan is $0 for the next 30 days. "
                 "Firms that want to start with one matter can still request a pilot."),
            cards("Published plans", [
                ("Solo", "For one attorney with a steady caseload. Regular price $250 / month. Holiday promotion: $0 / month for the next 30 days."),
                ("Premium", "For one attorney with a heavy caseload. Regular price $400 / month. Holiday promotion: $0 / month for the next 30 days."),
                ("Growth", "For firms with two or more attorneys. Regular price $600 / attorney / month. Holiday promotion: $0 / attorney / month for the next 30 days."),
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
                 f"Solo is $250 a month, Premium is $400 a month, and Growth is $600 per attorney per month. During the holiday promotion those plans are $0 for the next 30 days. See {LINK('/get-started/', 'Get Started')}."),
                ("What is the holiday promotion?",
                 "Holiday promotion: the regular monthly price is crossed out, and the plan is $0 for the next 30 days."),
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
        title="AI Case Chronology Software for Small Law Firms | Publius",
        desc="AI case chronology software for solo and small litigation firms. Every timeline entry links to the document, email, transcript or exhibit it came from.",
        sections=[
            hero(("/process/", "Our Process"), "AI case chronology software", "A chronology built from the record.",
                 "Publius surfaces the people, dates, and events across a matter’s documents, emails, transcripts, and exhibits, "
                 "and organizes them into a structured timeline. Every entry links to the document and passage it came from, so attorneys spend their time checking the chronology, not assembling it by hand."),
            cards("How it works", [
                ("Connect the record", "Upload the matter’s documents, emails, transcripts, and exhibits. Publius connects people, events, and dates across them into one matter view."),
                ("Every entry cites its source", "Each timeline entry links to the document and passage it came from, and so does every answer when you ask about an event or a witness in plain language. Verify before you rely on it."),
                ("Carry it into preparation", "Reuse the connected case context for research, deposition preparation, motion work, and trial preparation, alongside review-ready document sets and exhibit lists."),
            ]),
            listing("Attorney review", "Built for verification.", [
                "Publius organizes the record; the attorney decides what it means",
                "Every timeline entry and every answer cites the underlying document and passage",
                "Outputs support your workflow and should be independently reviewed before you rely on them",
            ]),
            faq([
                ("What goes into a chronology?",
                 "The materials in the matter workspace: documents, emails, transcripts, and exhibits you upload. Publius surfaces the people, dates, and events across them."),
                ("How do I check where a timeline entry came from?",
                 "Follow its source link. Every entry links to the document and passage it came from, so you can read the original in context."),
                ("Does it replace attorney judgment?",
                 f"No. Publius is a technology provider, not a law firm, and its outputs should be independently reviewed. See our {LINK('/legal-terms/', 'Legal Terms')}."),
                ("What kinds of matters is this for?",
                 f"Document-heavy litigation, civil and criminal, where the facts are spread across many files. See {LINK('/practice/litigation/', 'Litigation')} and {LINK('/practice/criminal-defense/', 'Criminal Defense')}."),
            ]),
            related("Related", [("Our Process", "/process/"), ("Litigation", "/practice/litigation/"), ("Criminal Defense", "/practice/criminal-defense/"), ("Security", "/security/"), ("Pricing", "/pricing/")]),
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
            related("Where to go", [("Home", "/"), ("Our Process", "/process/"), ("Case Chronology", "/features/case-chronology/"),
                                    ("Practice Areas", "/practice/"), ("Security", "/security/"), ("Pricing", "/pricing/"),
                                    ("About", "/about/"), ("Contact", "/contact/")]),
        ],
    ),
}


def main():
    head, header, footer = shell()
    for rel, p in PAGES.items():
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
