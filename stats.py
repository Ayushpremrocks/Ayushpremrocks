import json, os, re, urllib.request

USER = "ayushpremrocks"

def get(url, data=None):
    headers = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json",
               "Referer": "https://leetcode.com"}
    body = json.dumps(data).encode() if data else None
    with urllib.request.urlopen(urllib.request.Request(url, body, headers), timeout=60) as r:
        return r.read().decode()

def leetcode():
    q = """query($u:String!){
      allQuestionsCount{difficulty count}
      matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}
      userContestRanking(username:$u){rating attendedContestsCount topPercentage badge{name}}
      userContestRankingHistory(username:$u){attended rating}}"""
    d = json.loads(get("https://leetcode.com/graphql", {"query": q, "variables": {"u": USER}}))["data"]
    total = {x["difficulty"]: x["count"] for x in d["allQuestionsCount"]}
    done = {x["difficulty"]: x["count"] for x in d["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    c = d["userContestRanking"]
    hist = [round(x["rating"]) for x in d["userContestRankingHistory"] if x["attended"]]
    return dict(name="LeetCode", color="#4cb4ff", badge=(c["badge"] or {}).get("name", "Rated"),
        rating=round(c["rating"]), history=hist,
        stats=[("SOLVED", done["All"]), ("CONTESTS", c["attendedContestsCount"]), ("TOP", f'{c["topPercentage"]}%')],
        bars=[(k, done[k], total[k], col) for k, col in
              [("Easy", "#00b8a3"), ("Medium", "#ffc01e"), ("Hard", "#ef4743")]])

def codeforces():
    api = "https://codeforces.com/api/"
    info = json.loads(get(f"{api}user.info?handles={USER}"))["result"][0]
    hist = [x["newRating"] for x in json.loads(get(f"{api}user.rating?handle={USER}"))["result"]]
    subs = json.loads(get(f"{api}user.status?handle={USER}"))["result"]
    solved = {(s["problem"].get("contestId"), s["problem"]["index"]) for s in subs if s.get("verdict") == "OK"}
    return dict(name="Codeforces", color="#4caf50", badge=info["rank"].title(),
        rating=info["rating"], history=hist,
        stats=[("SOLVED", len(solved)), ("CONTESTS", len(hist)), ("MAX RANK", info["maxRank"].title())])

def codechef():
    # No official public stats API, so this reads the profile page
    page = get(f"https://www.codechef.com/users/{USER}")

    def num(pattern):
        m = re.search(pattern, page, re.I)
        return int(m[1].replace(",", "")) if m else None

    rating = num(r'class="rating-number"[^>]*>\s*(\d+)')
    if rating is None:
        raise ValueError("could not find rating (layout changed?)")
    stars = num(r">\s*(\d)\s*(?:★|&#9733;)\s*<") or 1 + sum(
        rating >= t for t in (1400, 1600, 1800, 2000, 2200, 2500))
    hist = []
    m = re.search(r"var\s+all_rating\s*=\s*(\[.*?\]);", page, re.S)
    if m:
        try:
            hist = [int(x["rating"]) for x in json.loads(m[1])]
        except (ValueError, KeyError, TypeError):
            pass  # ignore malformed history
    contests = len(hist) or num(r"No\. of Contests Participated:\s*<b>\s*(\d+)")
    solved = num(r"Total Problems Solved:\s*([\d,]+)")
    rank = num(r"<strong>\s*([\d,]+)\s*</strong>\s*</a>\s*Global Rank")
    peak = max([num(r"Highest Rating\s*(\d+)") or rating, rating, *hist])
    return dict(name="CodeChef", color="#6c8cff", badge=f"{stars}★", rating=rating,
        history=hist or [rating], peak=peak,
        stats=[("SOLVED", solved or "NA"), ("CONTESTS", contests or "NA"),
               ("GLOBAL RANK", f"{rank:,}" if rank else "NA")])

def text(x, y, s, size=13, fill="#e6e6e6", extra=""):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {extra}>{s}</text>'

def card(d):
    c, h = d["color"], d["history"]
    o = ['<svg xmlns="http://www.w3.org/2000/svg" width="300" height="340" font-family="monospace">',
         '<rect width="299" height="339" x=".5" y=".5" rx="8" fill="#181818" stroke="#333"/>',
         text(16, 32, d["name"], 17, extra='font-weight="bold"'),
         text(284, 32, d["badge"], 13, c, 'text-anchor="end"'),
         text(16, 82, d["rating"], 38, c, 'font-weight="bold"'),
         text(284, 82, f"max {d.get('peak', max(h))}", 12, "#999", 'text-anchor="end"')]
    for i, (k, v) in enumerate(d["stats"]):
        x = 16 + i * 92
        o += [text(x, 115, k, 10, "#777"), text(x, 134, v, 14, extra='font-weight="bold"')]
    for i, (k, v, t, col) in enumerate(d.get("bars", [])):
        y = 165 + i * 22
        o += [text(16, y, k, 12, col),
              f'<rect x="72" y="{y-8}" width="130" height="7" rx="3" fill="#333"/>',
              f'<rect x="72" y="{y-8}" width="{130*v/t:.1f}" height="7" rx="3" fill="{col}"/>',
              text(284, y, f"{v}/{t}", 11, "#999", 'text-anchor="end"')]
    top, bottom = (232 if "bars" in d else 165), 305
    lo, span = min(h), (max(h) - min(h)) or 1
    pts = " ".join(f"{16+268*i/max(len(h)-1,1):.1f},{bottom-(bottom-top)*(v-lo)/span:.1f}" for i, v in enumerate(h))
    o += [f'<polygon points="16,{bottom} {pts} 284,{bottom}" fill="{c}" opacity=".12"/>',
          f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2"/>',
          text(284, 325, f"low {lo} · peak {d.get("peak", max(h))}", 10, "#777", 'text-anchor="end"'), "</svg>"]
    return "".join(o)

if __name__ == "__main__":
    os.makedirs("cards", exist_ok=True)
    failed = []
    for fn in (leetcode, codeforces, codechef):
        try:
            svg = card(fn())
            with open(f"cards/{fn.__name__}.svg", "w", encoding="utf-8") as f:
                f.write(svg)
        except Exception as e:
            failed.append(fn.__name__)   # the previous card stays in place
            print(fn.__name__, "failed:", e)
    if len(failed) == 3:
        raise SystemExit("all sources failed")
