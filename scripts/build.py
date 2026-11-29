#!/usr/bin/env python3
"""Builds the profile SVGs: a neofetch-style terminal card and one card per project.

Standard library only, so it runs on a bare GitHub Actions runner.
Live numbers (stars, repos, commits, followers) come from the GitHub API when
GITHUB_TOKEN is set; without it the script falls back to zeros and still renders.

    GITHUB_TOKEN=... python3 scripts/build.py
"""
import datetime as dt
import json
import os
import pathlib
import textwrap
import urllib.request
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
USER = "dev0558"
TOKEN = os.environ.get("GITHUB_TOKEN", "")
JOINED = dt.date(2023, 6, 21)

# Bytebash palette
BG = "#06080b"
PANEL = "#0b0f14"
WINDOW = "#0d1218"
LINE = "#1d242d"
GREEN = "#3df58a"
GREEN_MID = "#2bd46f"
GREEN_DEEP = "#0a8a4c"
TXT = "#f2f5f7"
MUTED = "#8a96a3"
DIM = "#5c6870"

MONO = "'JetBrains Mono','SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Inter',Helvetica,Arial,sans-serif"

LANG_COLORS = {
    "TypeScript": "#3178c6",
    "Python": "#3572a5",
    "HCL": "#844fba",
    "JavaScript": "#f1e05a",
    "Research": GREEN,
}

PROJECTS = [
    # slug, repo, tag, title, description, language, live label
    ("sentinel-tip", "sentinel-tip", "THREAT INTEL", "Sentinel-TIP",
     "Open-source threat intelligence platform. Aggregates, enriches and scores IOCs from 10+ feeds, maps them to MITRE ATT&CK and serves a tactical SOC dashboard.",
     "TypeScript", ""),
    ("virtualciso", "VirtualCISO", "GRC AUTOMATION", "VirtualCISO",
     "Multi-tenant compliance platform for ISO 27001:2022 and NIST CSF 2.0 readiness: read-only connectors, 28 automated checks, hashed evidence and vCISO workflows.",
     "TypeScript", "LIVE"),
    ("synapse", "synapse", "PURPLE TEAM", "Synapse",
     "CVE and threat-intel research agent with a visible agentic pipeline. Writes red and blue briefs grounded in CISA KEV and MITRE ATT&CK.",
     "TypeScript", ""),
    ("aws-baseline", "aws-secure-baseline-terraform", "CLOUD SECURITY", "AWS Secure Baseline",
     "Production-grade AWS account hardening as Terraform: IAM Identity Center, multi-AZ VPC, CloudTrail, GuardDuty, Security Hub. Deploys from CloudShell.",
     "HCL", ""),
    ("aegis", "aegis", "THREAT VISUALISATION", "Aegis",
     "Gesture-controlled 3D cyber threat map. MediaPipe hand tracking drives a three.js particle globe, and your camera never leaves your device.",
     "TypeScript", "LIVE"),
    ("log-analyzer", "Log-Analyzer-Tool-", "BLUE TEAM", "Log Analyzer",
     "Parses SSH logs for failed logins, flags brute-force IPs, writes an incident report and charts the attack pattern. My most-viewed repo.",
     "Python", ""),
    ("cve-2023-32784", "CVE-2023-32784-EXPLOIT-REPORT", "EXPLOIT RESEARCH", "CVE-2023-32784",
     "KeePass 2.x master password recovered from a memory dump. Lab setup, proof-of-concept walkthrough, detection notes and mitigations.",
     "Research", ""),
    ("cve-2023-32243", "CVE-2023-32243-Detection-and-Mitigation-in-WordPress", "DETECTION ENGINEERING", "CVE-2023-32243",
     "Unauthenticated admin takeover in a WordPress plugin (CVSS 9.8), exploited, detected and mitigated end to end in an isolated lab.",
     "Research", ""),
    ("dubai-atc", "dubai-atc-simulator", "BROWSER GAME", "Dubai ATC Simulator",
     "Run the tower at Dubai International: real DXB layout, A* taxi routing, runway incursions and a real-geography map from Sharjah to JBR.",
     "TypeScript", "PLAY"),
    ("skypulse", "skypulse", "REAL-TIME DATA", "SkyPulse",
     "Real-time flight tracker with a vintage aviation dashboard. React and Express on top of live FlightRadar24 data.",
     "TypeScript", ""),
    ("live-translator", "live-translator", "LOCAL AI", "Live Translator",
     "Live translated captions for talks, running fully on-device with Whisper and Opus-MT/NLLB. No audio leaves the laptop.",
     "TypeScript", ""),
    ("wallet-card", "wallet-card", "PWA", "Wallet Card",
     "A digital business card in about a minute. QR contact sharing, installable and works offline.",
     "JavaScript", "LIVE"),
]


def api(url, body=None):
    if not TOKEN:
        return None
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Bearer {TOKEN}", "User-Agent": "profile-readme-build",
                 "Accept": "application/vnd.github+json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except Exception as exc:  # network trouble must not break the build
        print("api error", url, exc)
        return None


def fetch_stats():
    q = """query($login:String!){ user(login:$login){
      followers{totalCount}
      repositoriesContributedTo(contributionTypes:[COMMIT,PULL_REQUEST,REPOSITORY]){totalCount}
      contributionsCollection{totalCommitContributions restrictedContributionsCount}
      repositories(ownerAffiliations:OWNER, privacy:PUBLIC, isFork:false, first:100){
        totalCount nodes{name stargazerCount}}}}"""
    data = api("https://api.github.com/graphql", {"query": q, "variables": {"login": USER}})
    try:
        u = data["data"]["user"]
    except (TypeError, KeyError):
        return {"repos": 0, "contrib": 0, "stars": 0, "commits": 0, "followers": 0}, {}
    commits = 0
    for year in range(JOINED.year, dt.date.today().year + 1):
        yq = """query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
          contributionsCollection(from:$from,to:$to){totalCommitContributions restrictedContributionsCount}}}"""
        yd = api("https://api.github.com/graphql", {"query": yq, "variables": {
            "login": USER, "from": f"{year}-01-01T00:00:00Z", "to": f"{year}-12-31T23:59:59Z"}})
        try:
            c = yd["data"]["user"]["contributionsCollection"]
            commits += c["totalCommitContributions"] + c["restrictedContributionsCount"]
        except (TypeError, KeyError):
            pass
    nodes = u["repositories"]["nodes"]
    stars = {n["name"]: n["stargazerCount"] for n in nodes}
    cc = u["contributionsCollection"]
    return {
        "repos": u["repositories"]["totalCount"],
        "contrib": u["repositoriesContributedTo"]["totalCount"],
        "stars": sum(stars.values()),
        "commits": max(commits, cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        "followers": u["followers"]["totalCount"],
    }, stars


def uptime(today):
    y = today.year - JOINED.year
    m = today.month - JOINED.month
    d = today.day - JOINED.day
    if d < 0:
        m -= 1
        prev = (today.replace(day=1) - dt.timedelta(days=1))
        d += prev.day
    if m < 0:
        y -= 1
        m += 12
    plural = lambda n, w: f"{n} {w}{'' if n == 1 else 's'}"
    return f"{plural(y, 'year')}, {plural(m, 'month')}, {plural(d, 'day')}"


# ---------------------------------------------------------------- neofetch

def neofetch(stats, today):
    cw = 8.43          # monospace char width at 14px
    lh = 20            # line height
    left_x, right_x, top = 34, 404, 78
    width, key_w, total_w = 940, 22, 58

    rows = [("head", "bhargav@bytebash")]
    rows.append(("rule", ""))
    kv = [
        ("OS", "macOS, Kali Linux"),
        ("Uptime", uptime(today)),
        ("Host", "Bytebash, Dubai"),
        ("Role", "Founder & CEO"),
        ("Kernel", "Cybersecurity Engineer"),
        ("Previously", "Exploit3rs (pentest, SOC, cloud)"),
        ("Dev", "Next.js, FastAPI, Claude Code"),
        None,
        ("Languages.Code", "TypeScript, Python, Bash, HCL"),
        ("Languages.Real", "English, Hindi, Assamese"),
        None,
        ("Security.Blue", "SIEM, SOAR, Sigma, KQL, SPL"),
        ("Security.Red", "Burp, Metasploit, Nmap, Nessus"),
        ("Cloud", "AWS, Terraform, Docker"),
        ("Hobbies", "CTFs, browser games, side projects"),
        None,
    ]
    for item in kv:
        rows.append(("blank", "") if item is None else ("kv", item))
    rows.append(("section", "Contact"))
    rows += [("kv", ("Email", "bhargav@bytebash.dev")), ("kv", ("LinkedIn", "bhargav-raj-dutta")), ("kv", ("TryHackMe", "braj611")),
             ("kv", ("Portfolio", "bhargav-raj-portfolio.vercel.app"))]
    rows.append(("blank", ""))
    rows.append(("section", "GitHub Stats"))
    rows.append(("stats1", stats))
    rows.append(("stats2", stats))

    height = top + len(rows) * lh + 64
    out = []
    delay = 0.35
    for i, (kind, val) in enumerate(rows):
        y = top + i * lh
        d = f"{delay + i * 0.07:.2f}s"
        open_t = f'<text x="{right_x}" y="{y}" class="r" style="animation-delay:{d}">'
        if kind == "head":
            out.append(f'{open_t}<tspan class="g b">bhargav</tspan><tspan class="w">@</tspan><tspan class="g b">bytebash</tspan></text>')
        elif kind == "rule":
            out.append(f'{open_t}<tspan class="m">{"-" * total_w}</tspan></text>')
        elif kind == "blank":
            continue
        elif kind == "section":
            label = f"- {val} "
            out.append(f'{open_t}<tspan class="m">-</tspan><tspan class="g b"> {escape(val)} </tspan><tspan class="m">{"-" * (total_w - len(label) - 1)}</tspan></text>')
        elif kind == "kv":
            k, v = val
            dots = "." * max(2, key_w - len(k) - 1)
            out.append(f'{open_t}<tspan class="m">. </tspan><tspan class="g">{escape(k)}</tspan><tspan class="w">:</tspan>'
                       f'<tspan class="m"> {dots} </tspan><tspan class="w">{escape(v)}</tspan></text>')
        elif kind == "stats1":
            s = val
            out.append(f'{open_t}<tspan class="m">. </tspan><tspan class="g">Repos</tspan><tspan class="w">:</tspan>'
                       f'<tspan class="m"> ............ </tspan><tspan class="w">{s["repos"]}</tspan>'
                                              f'<tspan class="m"> | </tspan><tspan class="g">Stars</tspan><tspan class="w">:</tspan><tspan class="m"> ...... </tspan><tspan class="w">{s["stars"]}</tspan></text>')
        elif kind == "stats2":
            s = val
            out.append(f'{open_t}<tspan class="m">. </tspan><tspan class="g">Commits</tspan><tspan class="w">:</tspan>'
                       f'<tspan class="m"> .......... </tspan><tspan class="w">{s["commits"]:,}</tspan>'
                       f'<tspan class="m"> | </tspan><tspan class="g">Followers</tspan><tspan class="w">:</tspan><tspan class="m"> .. </tspan><tspan class="w">{s["followers"]}</tspan></text>')

    # prompt with blinking cursor under the info block
    py = top + len(rows) * lh + 14
    out.append(f'<text x="{right_x}" y="{py}" class="r" style="animation-delay:{delay + len(rows) * 0.07:.2f}s">'
               f'<tspan class="g b">bhargav@bytebash</tspan><tspan class="w">:</tspan><tspan class="blue">~</tspan><tspan class="w">$ </tspan></text>')
    cursor_x = right_x + cw * len("bhargav@bytebash:~$ ")
    out.append(f'<rect x="{cursor_x:.1f}" y="{py - 13}" width="9" height="16" fill="{GREEN}" class="cur"/>')

    # ASCII portrait, coloured by density
    art = (ASSETS / "ascii.txt").read_text().splitlines()
    art_lh = 11
    art_top = top - 6 + (len(rows) * lh - len(art) * art_lh) / 2
    art_lines = []
    for i, line in enumerate(art):
        spans, cur, buf = [], None, ""
        for ch in line:
            cls = "a3" if ch in "#%@" else "a2" if ch in "*+=" else "a1"
            if ch == " ":
                cls = cur or "a1"
            if cls != cur and buf:
                spans.append(f'<tspan class="{cur}">{escape(buf)}</tspan>')
                buf = ""
            cur = cls
            buf += ch
        if buf:
            spans.append(f'<tspan class="{cur}">{escape(buf)}</tspan>')
        art_lines.append(f'<text x="{left_x}" y="{art_top + i * art_lh:.1f}" xml:space="preserve">{"".join(spans)}</text>')

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="{MONO}" font-size="14px" role="img" aria-label="Bhargav Raj Dutta, Founder and CEO of Bytebash: neofetch-style profile card">
<title>bhargav@bytebash</title>
<style>
.r{{animation:in .35s ease-out backwards}}
@keyframes in{{from{{opacity:0;transform:translateX(-6px)}}to{{opacity:1;transform:none}}}}
.art{{animation:art 1.4s ease-out .1s backwards}}
@keyframes art{{from{{opacity:0}}}}
.cur{{animation:blink 1.1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
.scan{{animation:scan 6s linear infinite}}
@keyframes scan{{from{{transform:translateY(-40px)}}to{{transform:translateY({height}px)}}}}
.g{{fill:{GREEN}}} .w{{fill:{TXT}}} .m{{fill:{DIM}}} .b{{font-weight:700}} .blue{{fill:#7cc0ff}}
.a1{{fill:{GREEN_DEEP}}} .a2{{fill:{GREEN_MID}}} .a3{{fill:{GREEN}}}
@media (prefers-reduced-motion:reduce){{.r,.art,.cur,.scan{{animation:none}}}}
</style>
<defs>
<pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{GREEN}" stroke-opacity=".045"/></pattern>
<linearGradient id="scanG" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{GREEN}" stop-opacity="0"/><stop offset=".5" stop-color="{GREEN}" stop-opacity=".07"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></linearGradient>
<filter id="glow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<clipPath id="win"><rect width="{width}" height="{height}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#win)">
<rect width="{width}" height="{height}" fill="{BG}"/>
<rect width="{width}" height="{height}" fill="url(#grid)"/>
<rect width="{width}" height="40" fill="{WINDOW}"/>
<line x1="0" y1="40" x2="{width}" y2="40" stroke="{LINE}"/>
<circle cx="24" cy="20" r="6" fill="#ff5f57" fill-opacity=".85"/><circle cx="44" cy="20" r="6" fill="#febc2e" fill-opacity=".85"/><circle cx="64" cy="20" r="6" fill="{GREEN}" fill-opacity=".9"/>
<text x="{width / 2}" y="25" text-anchor="middle" font-size="13px" fill="{MUTED}">bhargav@bytebash: ~ — neofetch</text>
<g class="art" filter="url(#glow)" font-size="9px">{"".join(art_lines)}</g>
<line x1="{right_x - 22}" y1="{top - 18}" x2="{right_x - 22}" y2="{top + len(rows) * lh - 10}" stroke="{LINE}"/>
{"".join(out)}
<rect class="scan" x="0" y="0" width="{width}" height="40" fill="url(#scanG)"/>
</g>
<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="14" fill="none" stroke="{LINE}"/>
</svg>'''
    (ASSETS / "neofetch.svg").write_text(svg)


# ------------------------------------------------------------------- cards

def card(slug, repo, tag, title, desc, lang, live, stars):
    w, h = 440, 178
    lines = textwrap.wrap(desc, 58)[:3]
    desc_svg = "".join(f'<text x="28" y="{86 + i * 20}" class="d">{escape(l)}</text>' for i, l in enumerate(lines))
    lang_color = LANG_COLORS.get(lang, GREEN)
    lang_label = "Report + PoC" if lang == "Research" else lang
    live_svg = ""
    if live:
        lw = 30 + len(live) * 8.2
        live_svg = (f'<g transform="translate({w - 24 - lw},22)"><rect width="{lw:.0f}" height="22" rx="5" fill="{GREEN}" fill-opacity=".12" stroke="{GREEN}" stroke-opacity=".55"/>'
                    f'<circle cx="10" cy="11" r="3" fill="{GREEN}" class="pulse"/>'
                    f'<text x="18" y="15.5" font-family="{MONO}" font-size="10.5px" font-weight="700" fill="{GREEN}" letter-spacing=".8">{live}</text></g>')
    star_path = "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97.719 4.192a.75.75 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"
    if stars > 0:
        footer_right = (f'<g transform="translate({w - 82},{h - 27})"><path d="{star_path}" fill="{GREEN}"/></g>'
                        f'<text x="{w - 60}" y="{h - 14.5}" class="f"><tspan fill="{TXT}" font-weight="700">{stars}</tspan> star{"" if stars == 1 else "s"}</text>')
    else:
        footer_right = f'<text x="{w - 28}" y="{h - 14.5}" class="f" text-anchor="end">Open on GitHub <tspan fill="{GREEN}" font-weight="700">-&gt;</tspan></text>'
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{SANS}" role="img" aria-label="{escape(title)}: {escape(desc)}">
<title>{escape(title)}</title>
<style>
.t{{fill:{TXT};font-size:19px;font-weight:700}}
.d{{fill:{MUTED};font-size:13.5px}}
.k{{font-family:{MONO};font-size:10.5px;font-weight:700;letter-spacing:1.4px;fill:{GREEN}}}
.f{{fill:{MUTED};font-size:12.5px}}
.pulse{{animation:p 1.8s ease-in-out infinite}}
@keyframes p{{50%{{opacity:.25}}}}
.bar{{animation:grow 1.2s ease-out backwards;transform-origin:0 0}}
@keyframes grow{{from{{transform:scaleY(0)}}}}
@media (prefers-reduced-motion:reduce){{.pulse,.bar{{animation:none}}}}
</style>
<defs>
<pattern id="g" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M22 0H0V22" fill="none" stroke="{GREEN}" stroke-opacity=".04"/></pattern>
<linearGradient id="fade" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{GREEN}" stop-opacity=".10"/><stop offset=".55" stop-color="{GREEN}" stop-opacity="0"/></linearGradient>
<clipPath id="c"><rect width="{w}" height="{h}" rx="12"/></clipPath>
</defs>
<g clip-path="url(#c)">
<rect width="{w}" height="{h}" fill="{PANEL}"/>
<rect width="{w}" height="{h}" fill="url(#g)"/>
<rect width="{w}" height="{h}" fill="url(#fade)"/>
<rect class="bar" x="0" y="0" width="4" height="{h}" fill="{GREEN}"/>
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{LINE}"/>
<text x="28" y="37" class="k">{escape(tag)}</text>
<text x="28" y="62" class="t">{escape(title)}</text>
{live_svg}
{desc_svg}
<line x1="28" y1="{h - 38}" x2="{w - 28}" y2="{h - 38}" stroke="{LINE}"/>
<circle cx="34" cy="{h - 19}" r="5.5" fill="{lang_color}"/>
<text x="46" y="{h - 14.5}" class="f">{escape(lang_label)}</text>
{footer_right}
</svg>'''
    (ASSETS / "cards" / f"{slug}.svg").write_text(svg)


LOGO = ('<path fill-rule="evenodd" fill="#3df58a" d="M19.54 26.05L62.95 26.05L62.95 15.2L106.36 15.2L106.36 26.05L149.77 26.05L149.77 91.16L138.92 91.16L138.92 112.87L128.06 112.87L128.06 123.73L117.21 123.73L117.21 134.58L106.36 134.58L106.36 145.43L95.5 145.43L95.5 156.29L73.8 156.29L73.8 145.43L62.95 145.43L62.95 134.58L52.09 134.58L52.09 123.73L41.24 123.73L41.24 112.87L30.39 112.87L30.39 91.16L19.54 91.16ZM56.43 45.58L56.43 121.55L75.97 103.11L87.91 130.24L102.02 123.73L90.08 97.68L117.21 97.68Z"/>'
        '<path fill="#f2f5f7" d="M0 23.88L17.36 23.88L17.36 17.37L0 17.37ZM39.07 17.37L45.58 17.37L45.58 0L39.07 0ZM13.02 13.02L21.71 13.02L21.71 4.34L13.02 4.34Z"/>')


def bytebash_banner():
    w, h = 940, 168
    track_x, track_w = 620, 280
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{SANS}" role="img" aria-label="Bytebash: something is loading. A security awareness start-up from Dubai. Founder and CEO: Bhargav Raj Dutta.">
<title>Bytebash: something is loading</title>
<style>
.fill{{animation:load 5s cubic-bezier(.3,.7,.2,1) infinite;transform-origin:{track_x}px 0}}
@keyframes load{{0%{{transform:scaleX(0)}}70%,100%{{transform:scaleX(1)}}}}
.logo{{animation:float 4s ease-in-out infinite}}
@keyframes float{{50%{{transform:translateY(-4px)}}}}
.cur{{animation:blink 1.1s steps(1) infinite}}
@keyframes blink{{50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{.fill,.logo,.cur{{animation:none}}}}
</style>
<defs>
<pattern id="bg" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="{GREEN}" stroke-opacity=".05"/></pattern>
<radialGradient id="halo" cx=".09" cy=".5" r=".35"><stop offset="0" stop-color="{GREEN}" stop-opacity=".18"/><stop offset="1" stop-color="{GREEN}" stop-opacity="0"/></radialGradient>
<clipPath id="c"><rect width="{w}" height="{h}" rx="14"/></clipPath>
</defs>
<g clip-path="url(#c)">
<rect width="{w}" height="{h}" fill="{BG}"/><rect width="{w}" height="{h}" fill="url(#bg)"/><rect width="{w}" height="{h}" fill="url(#halo)"/>
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="14" fill="none" stroke="{LINE}"/>
<g class="logo"><g transform="translate(38,34) scale(.62)">{LOGO}</g></g>
<text x="160" y="50" font-family="{MONO}" font-size="12px" font-weight="700" letter-spacing="3" fill="{GREEN}">BYTEBASH</text>
<text x="160" y="86" font-size="30px" font-weight="800" fill="{TXT}">Something is loading.</text>
<text x="160" y="114" font-size="14.5px" fill="{MUTED}">A security awareness start-up from Dubai, built by three founders.</text>
<text x="160" y="136" font-size="14.5px" fill="{MUTED}">You will soon get to prove you are harder to fool than you think.</text>
<text x="{track_x}" y="62" font-family="{MONO}" font-size="13px" fill="{TXT}"><tspan fill="{GREEN}">$</tspan> bytebash --reveal</text>
<rect x="{track_x}" y="78" width="{track_w}" height="10" rx="5" fill="{LINE}"/>
<rect class="fill" x="{track_x}" y="78" width="{track_w * .87:.0f}" height="10" rx="5" fill="{GREEN}"/>
<text x="{track_x}" y="112" font-family="{MONO}" font-size="12px" fill="{MUTED}">reveal pending <tspan fill="{GREEN}">..........</tspan> 87%</text>
<text x="{track_x}" y="136" font-family="{MONO}" font-size="12px" fill="{MUTED}">role: <tspan fill="{TXT}">Founder &amp; CEO</tspan></text>
<rect class="cur" x="{track_x + 172}" y="126" width="8" height="13" fill="{GREEN}"/>
</svg>'''
    (ASSETS / "bytebash.svg").write_text(svg)


def main():
    today = dt.date.today()
    stats, stars = fetch_stats()
    neofetch(stats, today)
    bytebash_banner()
    for p in PROJECTS:
        card(*p, stars.get(p[1], 0))
    print("built", stats)


if __name__ == "__main__":
    main()
