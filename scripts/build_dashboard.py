"""
raw_sources.json (+ todos.json)  ->  site/index.html (+ site/data.json)

Turns every source into "inbox" items with a stable id (src:KEY). The page merges
them with todos.json (hand-written to-dos + per-id overrides such as done / snooze /
due / note), so a rebuild never wipes what was edited on the page.

All the "what counts as my to-do" rules live in this file; change them here.
"""
import datetime as dt
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "template.html")
JIRA_SITE = os.environ.get("JIRA_SITE", "mobiledrivetech.atlassian.net")
TPE = dt.timezone(dt.timedelta(hours=8))
TODAY = dt.datetime.now(TPE).date()

# ---------------------------------------------------------------- rules
# RAR: same PM to-do rules as the RAR dashboard (scripts/template.html there)
RAR_STLA_ANSWERED = ["solution proposed", "rar rejected"]
RAR_JIRA_OPEN = {"NR1LD": ["md in progress"], "NR1L": ["in progress"]}
RAR_PM = ["joseph", "amanda", "leyo", "lynn", "book"]
RAR_EXCLUDE = ["NR1L-114"]
# RAR / SYS2 items are kept only when the Jira assignee is me (display name starts with one
# of these, case-insensitive). Empty list = keep everyone's.
MINE = [x.strip().lower() for x in os.environ.get("MY_ASSIGNEE", "leyo").split(",") if x.strip()]


def is_mine(asg):
    a = (asg or "").strip().lower()
    return not MINE or any(a.startswith(m) for m in MINE)

# SYS2: a BL sub-task that is still open and was created, or got a new attachment,
# within the last SYS2_DAYS days becomes "review the new BL".
SYS2_DAYS = int(os.environ.get("SYS2_DAYS", "3"))

# CPAA: Harman dependencies that are not hidden, Flextech dependencies, and one
# item per Pretest deadline lane that still has open bugs.
PRIO_MAP = {"highest": "high", "high": "high", "medium": "mid", "low": "low", "lowest": "low"}


def jira_url(key):
    return f"https://{JIRA_SITE}/browse/{key}"


def is_done_key(keys, k):
    return (keys.get(k) or {}).get("cat") == "done"


def rar_items(rar):
    out = []
    for i in rar.get("issues") or []:
        key, proj = i["key"], i["key"].split("-")[0]
        if key in RAR_EXCLUDE or i.get("category") == "done":
            continue
        stla = (i.get("stla") or "").strip().lower()
        st = (i.get("status") or "").strip().lower()
        asg = (i.get("assignee") or "").strip()
        is_pm = bool(asg) and any(asg.lower().startswith(p) for p in RAR_PM)
        answered = stla in RAR_STLA_ANSWERED and st in RAR_JIRA_OPEN.get(proj, [])
        act = code = None
        if answered and is_pm:
            code, act = "copy", "同步 STLA / Jira 回覆（把 STLA 回覆貼到 Jira，或反之）"
        elif is_pm and not i.get("ext") and (proj == "NR1L" or (proj == "NR1LD" and st == "md in progress")):
            code, act = "rtc", "到 RTC 新建 ticket，把連結貼回 Jira"
        elif stla == "draft":
            code, act = "draft", "到 STLA ticket 把 Draft 改成 Submit"
        elif stla in RAR_STLA_ANSWERED and st == "wait rar":
            code, act = "wait", "STLA 已回覆：Jira 從 Wait RAR 切到 MD In Progress"
        if not act:
            continue
        if not is_mine(asg):
            continue
        # the id carries the kind of to-do: once a ticket moves on to a different PM step,
        # it shows up again even if the previous step was ticked off on the page
        out.append({"id": f"rar:{key}:{code}", "src": "rar", "key": key, "title": i.get("summary", ""),
                    "act": act, "url": jira_url(key), "due": TODAY.isoformat(),   # PM 待辦當天處理完
                    "status": i.get("status", ""), "asg": asg})
    return out


def sys2_items(sys2):
    out, since = [], (dt.datetime.now(TPE) - dt.timedelta(days=SYS2_DAYS)).isoformat(timespec="minutes")
    for s in sys2.get("stories") or []:
        for b in s.get("bls") or []:
            if b.get("state") != "open":
                continue
            files = [f for f in b.get("files") or [] if (f.get("created") or "") >= since]
            new_bl = (b.get("created") or "") >= since
            if not (new_bl or files) or not is_mine(b.get("assignee")):
                continue
            last = max([b.get("created") or ""] + [f.get("created") or "" for f in files])[:10]
            bl = b.get("bl")
            bl_txt = f"BL{int(bl) if bl == int(bl) else bl}" if bl is not None else "BL"
            act = "新的 BL 文件" if new_bl else f"新附件：{files[0].get('name', '')}"
            out.append({"id": f"sys2:{b['key']}:{last}", "src": "sys2", "key": b["key"],
                        "title": f"{bl_txt}｜{s.get('title') or s.get('summary', '')}",
                        "act": act + "，確認內容 / 安排 SWPKG 釋出", "url": jira_url(b["key"]),
                        "status": b.get("status", ""), "asg": b.get("assignee", "")})
    return out


def cpaa_items(cpaa, keys):
    out = []
    h = cpaa.get("harman_deps.json") or {}
    deps = [dict(v, jira=k) for k, v in (h.get("items") or {}).items()] + list(h.get("extra") or [])
    for d in deps:
        if d.get("hide"):
            continue
        k = d.get("jira") or ""
        out.append({"id": f"harman:{k or d.get('id')}", "src": "cpaa", "key": k,
                    "title": d.get("item", ""), "who": "Harman",
                    "act": " ".join(x.strip(" !") for x in (d.get("impact") or "").splitlines() if x.strip())[:240],
                    "prio": PRIO_MAP.get((d.get("priority") or "").lower(), ""),
                    "target": d.get("target", ""), "tag": d.get("cat", ""),
                    "url": jira_url(k) if k else "", "srcDone": is_done_key(keys, k),
                    "status": (keys.get(k) or {}).get("status", "")})
    f = cpaa.get("flextech_deps.json") or {}
    for k in f.get("keys") or []:
        it = (f.get("items") or {}).get(k) or {}
        summ = (keys.get(k) or {}).get("summary")
        out.append({"id": f"flextech:{k}", "src": "cpaa", "key": k, "title": summ or it.get("desc", ""),
                    "who": "Flextech", "act": it.get("desc", "") if summ else "", "tag": "Flextech", "url": jira_url(k),
                    "srcDone": is_done_key(keys, k), "status": (keys.get(k) or {}).get("status", "")})
    p = cpaa.get("pretest_deadlines.json") or {}
    lanes = {}
    for k, d in (p.get("cards") or {}).items():
        lanes.setdefault(d, []).append(k)
    for d, ks in sorted(lanes.items()):
        open_ = [k for k in ks if not is_done_key(keys, k)]
        out.append({"id": f"pretest:{d}", "src": "cpaa", "key": "", "keys": sorted(open_),
                    "title": f"Pretest：{len(open_)} 張 bug 期限 {d[5:].replace('-', '/')}（共 {len(ks)} 張）",
                    "act": "追 owner 進度 / 確認可否如期修正", "due": d, "tag": "Pretest",
                    "url": "https://marzlo.github.io/CPAA_Dash/", "srcDone": not open_})
    return out


# Jira tickets whose summary matches this are left out (SWE2 / SWE3 / SWE5 tracking tickets)
MY_EXCLUDE_SUMMARY = os.environ.get("MY_EXCLUDE_SUMMARY", r"SWE\s*\d")


def jira_items(issues):
    if MY_EXCLUDE_SUMMARY:
        rx = re.compile(MY_EXCLUDE_SUMMARY, re.I)
        before = len(issues)
        issues = [i for i in issues if not rx.search(i.get("summary") or "")]
        print(f"Jira: {before - len(issues)} of {before} left out by MY_EXCLUDE_SUMMARY")
    return [{"id": f"jira:{i['key']}", "src": "jira", "key": i["key"], "title": i.get("summary", ""),
             "due": i.get("due", ""), "prio": PRIO_MAP.get((i.get("priority") or "").lower(), ""),
             "status": i.get("status", ""), "tag": i.get("type", ""), "url": jira_url(i["key"])}
            for i in issues]


# ---------------------------------------------------------------- lessons learned
LESSON_DIR = "lessons"


def _front_matter(text):
    """--- key: value / key: [a, b] --- header (a small YAML subset, no dependency needed)"""
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if m:
        body = m.group(2)
        for line in m.group(1).splitlines():
            if ":" not in line or line.lstrip().startswith("#"):
                continue
            k, v = line.split(":", 1)
            v = v.strip()
            if v.startswith("[") and v.endswith("]"):
                v = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
            else:
                v = v.strip("'\"")
            meta[k.strip()] = v
    return meta, body


def _md(body):
    try:
        import markdown
        return markdown.markdown(body, extensions=["tables", "fenced_code", "sane_lists"])
    except ImportError:
        import html
        return "<pre>" + html.escape(body) + "</pre>"


def load_lessons():
    out = []
    if not os.path.isdir(LESSON_DIR):
        return out
    for fn in sorted(os.listdir(LESSON_DIR)):
        if not fn.endswith(".md") or fn.startswith("_") or fn.lower() == "readme.md":
            continue
        with open(os.path.join(LESSON_DIR, fn), encoding="utf-8") as f:
            meta, body = _front_matter(f.read())
        as_list = lambda v: v if isinstance(v, list) else [x for x in re.split(r"[,\s]+", v or "") if x]
        nxt = re.search(r"##\s*下次怎麼做\s*\n(.*?)(?:\n##\s|\Z)", body, re.S)
        out.append({
            "id": fn[:-3], "file": f"{LESSON_DIR}/{fn}",
            "title": meta.get("title") or fn[:-3], "date": meta.get("date", ""),
            "tags": as_list(meta.get("tags")), "keys": as_list(meta.get("keys")),
            "todos": as_list(meta.get("todos")),
            "next": (nxt.group(1).strip() if nxt else "")[:400],
            # images are written as img/x.png (so they also show on GitHub); the page serves them from lessons/img/
            "html": re.sub(r'(<img[^>]*src=")(?:\./)?img/', r'\1lessons/img/', _md(body)), "text": body,
        })
    out.sort(key=lambda x: x["date"], reverse=True)
    return out


def main():
    with open("raw_sources.json", encoding="utf-8") as f:
        raw = json.load(f)
    keys = raw.get("keys") or {}
    inbox = []
    if raw.get("jira") is not None:
        inbox += jira_items(raw["jira"])
    if raw.get("rar"):
        inbox += rar_items(raw["rar"])
    if raw.get("sys2"):
        inbox += sys2_items(raw["sys2"])
    if raw.get("cpaa"):
        inbox += cpaa_items(raw["cpaa"], keys)
    # a ticket assigned to me that is also a RAR / SYS2 / CPAA item: keep only the
    # richer item (it says what to do), not the plain "jira:" one
    richer = {it["key"] for it in inbox if it["src"] != "jira" and it.get("key")}
    seen, uniq = set(), []
    for it in inbox:
        if it["id"] in seen or (it["src"] == "jira" and it["key"] in richer):
            continue
        seen.add(it["id"])
        uniq.append(it)
    todos = {"items": [], "over": {}}
    if os.path.exists("todos.json"):
        with open("todos.json", encoding="utf-8") as f:
            todos = json.load(f)
    data = {
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "site": JIRA_SITE,
        "sources": raw.get("sources", {}),
        "inbox": uniq,
        "keys": {k: {"status": v.get("status"), "cat": v.get("cat"), "summary": v.get("summary")}
                 for k, v in keys.items()},
        "todos": todos,            # snapshot for visitors without a token
        "lessons": load_lessons(),
    }
    os.makedirs("site", exist_ok=True)
    if os.path.isdir(os.path.join(LESSON_DIR, "img")):
        import shutil
        shutil.copytree(os.path.join(LESSON_DIR, "img"), os.path.join("site", LESSON_DIR, "img"), dirs_exist_ok=True)
    with open("site/data.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    with open(TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    with open("site/index.html", "w", encoding="utf-8") as f:
        f.write(html.replace("/*__DATA__*/null", payload))
    by = {}
    for it in uniq:
        by[it["src"]] = by.get(it["src"], 0) + 1
    print(f"{len(uniq)} inbox items {by}, {len(data['lessons'])} lessons -> site/index.html")


if __name__ == "__main__":
    main()
