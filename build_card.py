"""Fills card.template.svg with live GitHub stats and writes card.svg.
Env: GH_USER (required), GH_TOKEN (optional locally, provided in Actions).
Edit PROFILE below once; stats refresh automatically."""
import base64, json, os, urllib.request, pathlib

PROFILE = {
    "NAME": "Prasanna V",
    "TAGLINE": "PRASANNA / LIVING IDENTITY",
    "ROLE": "I'M POSSIBLE",
    "STACK": "HTML / CSS / JavaScript / Python",
    "LOCATION": "github.com/Prasannax14",
    "SITE": "github.com/Prasannax14",
}
USER = os.environ["GH_USER"]
TOKEN = os.environ.get("GH_TOKEN", "")
HERE = pathlib.Path(__file__).parent

def api(url, body=None):
    req = urllib.request.Request(url, data=body)
    req.add_header("Accept", "application/vnd.github+json")
    if TOKEN: req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req) as r: return json.load(r)

user = api(f"https://api.github.com/users/{USER}")
stars, page = 0, 1
while True:
    repos = api(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner")
    if not repos: break
    stars += sum(r["stargazers_count"] for r in repos); page += 1

contribs = "—"
if TOKEN:
    q = {"query": 'query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{totalContributions}}}}',
         "variables": {"u": USER}}
    d = api("https://api.github.com/graphql", json.dumps(q).encode())
    contribs = f'{d["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"]:,}'

avatar = ""
avatar_uri = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7"
for ext, mime in (("png", "image/png"), ("jpg", "image/jpeg"), ("jpeg", "image/jpeg"), ("webp", "image/webp")):
    img = HERE / "assets" / f"avatar.{ext}"
    if img.exists():
        b64 = base64.b64encode(img.read_bytes()).decode()
        avatar = (f'<image href="data:{mime};base64,{b64}" x="592" y="82" width="216" height="216" '
                  f'preserveAspectRatio="xMidYMid slice" clip-path="url(#avatarClip)"/>')
        avatar_uri = f"data:{mime};base64,{b64}"
        break

vals = {**PROFILE, "USER": USER, "REPOS": user["public_repos"], "STARS": stars,
        "CONTRIBS": contribs, "FOLLOWERS": user["followers"], "AVATAR": avatar, "AVATAR_URI": avatar_uri}
svg = (HERE / "card.template.svg").read_text()
for k, v in vals.items(): svg = svg.replace("{{%s}}" % k, str(v))
(HERE / "card.svg").write_text(svg)
print("card.svg updated")
