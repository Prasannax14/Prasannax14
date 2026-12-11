"""Builds activity.svg: a red-themed contribution heatmap + language bar.
Env: GH_USER (required), GH_TOKEN (required for the heatmap; Actions provides it)."""
import html, json, math, os, pathlib, urllib.request
from collections import Counter

HERE = pathlib.Path(__file__).parent
LEVELS = ["#1A1A1E", "#4A0A12", "#86101F", "#D1122B", "#FF4D5E"]
LANG_COLORS = ["#D1122B", "#EF3E52", "#F5F5F2", "#8C8C93", "#4B4B52", "#2A2A2F"]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

def level(n, top):
    if n <= 0: return 0
    return min(4, max(1, math.ceil(4 * n / top)))

def render(weeks, total, langs):
    X0, Y0, PITCH, CELL = 48, 74, 14, 11
    top = max((d["contributionCount"] for w in weeks for d in w["contributionDays"]), default=0) or 1
    cells, labels, last_col, last_month = [], [], -9, -1
    for c, w in enumerate(weeks):
        days = w["contributionDays"]
        if days:
            m = int(days[0]["date"][5:7]) - 1
            if m != last_month and c - last_col >= 3:
                labels.append(f'<text x="{X0 + c * PITCH}" y="62" class="f" font-size="11" fill="#6B6B73">{MONTHS[m]}</text>')
                last_col = c
            last_month = m
        for d in days:
            lv = level(d["contributionCount"], top)
            cells.append(
                f'<rect class="c" x="{X0 + c * PITCH}" y="{Y0 + d["weekday"] * PITCH}" width="{CELL}" height="{CELL}" '
                f'rx="2.5" fill="{LEVELS[lv]}" style="animation-delay:{c * 0.018:.2f}s"/>')

    # language bar
    bar, legend = [], []
    n = sum(langs.values()) or 1
    x, lx = 48.0, 48.0
    for i, (name, cnt) in enumerate(langs.most_common(6)):
        w = 804 * cnt / n
        color = LANG_COLORS[i % len(LANG_COLORS)]
        bar.append(f'<rect x="{x:.1f}" y="196" width="{max(w - 3, 2):.1f}" height="8" rx="4" fill="{color}"/>')
        label = f"{html.escape(name)} {round(100 * cnt / n)}%"
        legend.append(f'<circle cx="{lx + 4:.1f}" cy="226" r="4" fill="{color}"/>'
                      f'<text x="{lx + 14:.1f}" y="230" class="f" font-size="12" fill="#C9C9CF">{label}</text>')
        lx += 14 + len(label) * 7 + 22
        x += w

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="250" viewBox="0 0 900 250" role="img" aria-label="Contribution activity and top languages">
  <style>
    .f{{font-family:'Segoe UI','Helvetica Neue',Arial,sans-serif}}
    @keyframes pop{{from{{opacity:0;transform:scale(.4)}}to{{opacity:1;transform:none}}}}
    .c{{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.2,.7,.2,1) both}}
    @media (prefers-reduced-motion: reduce){{.c{{animation:none}}}}
  </style>
  <rect width="900" height="250" rx="18" fill="#0E0E10"/>
  <rect x="0.5" y="0.5" width="899" height="249" rx="18" fill="none" stroke="#fff" stroke-opacity="0.08"/>
  <text x="48" y="38" class="f" font-size="13" fill="#8C8C93">Contributions, past year</text>
  <text x="852" y="38" text-anchor="end" class="f" font-size="13" font-weight="700" fill="#F5F5F2">{total:,} total</text>
  {"".join(labels)}
  {"".join(cells)}
  {"".join(bar)}
  {"".join(legend)}
</svg>
'''

def api(url, token, body=None):
    req = urllib.request.Request(url, data=body)
    req.add_header("Accept", "application/vnd.github+json")
    if token: req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=20) as r: return json.load(r)

if __name__ == "__main__":
    user, token = os.environ["GH_USER"], os.environ.get("GH_TOKEN", "")
    if not token:
        raise SystemExit("GH_TOKEN is required for the contribution calendar")
    q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{contributionCount date weekday}}}}}}",
         "variables": {"u": user}}
    cal = api("https://api.github.com/graphql", token, json.dumps(q).encode())["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    langs, page = Counter(), 1
    while True:
        repos = api(f"https://api.github.com/users/{user}/repos?per_page=100&page={page}&type=owner", token)
        if not repos: break
        langs.update(r["language"] for r in repos if r["language"] and not r["fork"]); page += 1
    (HERE / "activity.svg").write_text(render(cal["weeks"], cal["totalContributions"], langs))
    print("activity.svg updated")
