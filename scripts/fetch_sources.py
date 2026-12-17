"""
Collect everything the personal to-do page aggregates -> raw_sources.json

Sources (each one may fail on its own; the page then shows a warning for it
instead of treating its items as finished):
  rar     https://marzlo.github.io/RAR/data.json        (published by marzlo/RAR)
  sys2    https://marzlo.github.io/SYS2/data.json       (published by marzlo/SYS2)
  cpaa    harman_deps.json / flextech_deps.json / pretest_deadlines.json
          read from the marzlo/CPAA_Dash repo (main branch)
  jira    MY_JQL, default: assignee = currentUser() AND statusCategory != Done
  keys    live status of every Jira key the items above (and todos.json) refer to

Required environment variables: JIRA_EMAIL, JIRA_API_TOKEN
Optional: JIRA_SITE, MY_JQL, PAGES_BASE, CPAA_RAW
"""
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.request

JIRA_SITE = os.environ.get("JIRA_SITE", "mobiledrivetech.atlassian.net")
JIRA_EMAIL = os.environ.get("JIRA_EMAIL", "")
JIRA_API_TOKEN = os.environ.get("JIRA_API_TOKEN", "")
MY_JQL = os.environ.get("MY_JQL", "assignee = currentUser() AND statusCategory != Done ORDER BY duedate ASC, updated DESC")
PAGES_BASE = os.environ.get("PAGES_BASE", "https://marzlo.github.io").rstrip("/")
CPAA_RAW = os.environ.get("CPAA_RAW", "https://raw.githubusercontent.com/marzlo/CPAA_Dash/main").rstrip("/")
CPAA_FILES = ["harman_deps.json", "flextech_deps.json", "pretest_deadlines.json"]
# Local copies to use instead of downloading (for testing): LOCAL_RAR, LOCAL_SYS2, LOCAL_CPAA_DIR
KEY_RE = re.compile(r"\b[A-Z][A-Z0-9]+-\d+\b")

_auth = base64.b64encode(f"{JIRA_EMAIL}:{JIRA_API_TOKEN}".encode()).decode()
_JH = {"Authorization": f"Basic {_auth}", "Content-Type": "application/json", "Accept": "application/json"}


def http_json(url, body=None, headers=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None,
                                 headers=headers or {"Accept": "application/json", "Cache-Control": "no-cache"},
                                 method="POST" if body is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} for {url}: {e.read().decode(errors='replace')[:300]}") from e


def load_local_or_url(env, url):
    p = os.environ.get(env)
    if p:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    return http_json(url)


def jira_search(jql, fields):
    issues, token = [], None
    while True:
        body = {"jql": jql, "maxResults": 100, "fields": fields}
        if token:
            body["nextPageToken"] = token
        data = http_json(f"https://{JIRA_SITE}/rest/api/3/search/jql", body, _JH)
        page = data.get("issues", [])
        issues.extend(page)
        token = data.get("nextPageToken")
        if not token or not page:
            return issues


def jira_bulk(keys, fields):
    """Status of many keys at once. Unlike `key in (...)`, a mistyped or deleted key
    does not fail the whole request: bulkfetch reports it under issueErrors."""
    out = {}
    keys = sorted(set(keys))
    for i in range(0, len(keys), 100):
        chunk = keys[i:i + 100]
        data = http_json(f"https://{JIRA_SITE}/rest/api/3/issue/bulkfetch",
                         {"issueIdsOrKeys": chunk, "fields": fields}, _JH)
        out.update({it["key"]: it for it in data.get("issues", [])})
        for err in data.get("issueErrors", []) or []:
            print("  bulkfetch:", err)
    return out


def slim(it):
    f = it.get("fields") or {}
    st = f.get("status") or {}
    return {
        "key": it["key"],
        "summary": (f.get("summary") or "").strip(),
        "status": st.get("name", ""),
        "cat": (st.get("statusCategory") or {}).get("key", ""),
        "assignee": ((f.get("assignee") or {}).get("displayName") or ""),
        "due": f.get("duedate") or "",
        "priority": ((f.get("priority") or {}).get("name") or ""),
        "type": ((f.get("issuetype") or {}).get("name") or ""),
        "updated": f.get("updated") or "",
    }


def main():
    out = {"sources": {}}

    def run(name, fn):
        try:
            out[name] = fn()
            out["sources"][name] = {"ok": True}
            print(f"[{name}] ok")
        except Exception as e:  # one broken source must not take the page down
            out["sources"][name] = {"ok": False, "error": str(e)[:300]}
            print(f"[{name}] FAILED: {e}", file=sys.stderr)

    run("rar", lambda: load_local_or_url("LOCAL_RAR", f"{PAGES_BASE}/RAR/data.json"))
    run("sys2", lambda: load_local_or_url("LOCAL_SYS2", f"{PAGES_BASE}/SYS2/data.json"))

    def cpaa():
        d, local = {}, os.environ.get("LOCAL_CPAA_DIR")
        for fn in CPAA_FILES:
            if local:
                with open(os.path.join(local, fn), encoding="utf-8") as f:
                    d[fn] = json.load(f)
            else:
                d[fn] = http_json(f"{CPAA_RAW}/{fn}")
        return d
    run("cpaa", cpaa)

    fields = ["summary", "status", "assignee", "duedate", "priority", "issuetype", "updated"]
    have_jira = bool(JIRA_EMAIL and JIRA_API_TOKEN)
    if have_jira:
        # Jira answers a search with bad credentials with 200 and no issues, so check the login first
        try:
            me = http_json(f"https://{JIRA_SITE}/rest/api/3/myself", headers=_JH)
            print(f"Jira account (currentUser): {me.get('displayName')}")
        except Exception as e:
            print(f"Jira /myself failed: {e}", file=sys.stderr)
            have_jira = False
            out["sources"]["jira"] = {"ok": False, "error": "Jira 登入失敗（JIRA_EMAIL / JIRA_API_TOKEN 不對）"}
    if have_jira:
        run("jira", lambda: [slim(i) for i in jira_search(MY_JQL, fields)])
        print(f"MY_JQL returned {len(out.get('jira') or [])} issues: "
              + ", ".join(i["key"] for i in (out.get("jira") or [])[:40]))
    else:
        out["sources"]["jira"] = {"ok": False, "error": "JIRA_EMAIL / JIRA_API_TOKEN not set"}

    # every Jira key the aggregated items or the hand-written to-dos point at
    keys = set()
    c = out.get("cpaa") or {}
    h = c.get("harman_deps.json") or {}
    keys |= set((h.get("items") or {}).keys())
    keys |= {x.get("jira") for x in h.get("extra") or [] if x.get("jira")}
    keys |= set((c.get("flextech_deps.json") or {}).get("keys") or [])
    keys |= set(((c.get("pretest_deadlines.json") or {}).get("cards") or {}).keys())
    if os.path.exists("todos.json"):
        with open("todos.json", encoding="utf-8") as f:
            keys |= set(KEY_RE.findall(f.read()))
    keys = {k for k in keys if k and KEY_RE.fullmatch(k)}
    if have_jira and keys:
        run("keys", lambda: {k: slim(v) for k, v in jira_bulk(keys, fields).items()})
    print(f"{len(keys)} referenced Jira keys")

    with open("raw_sources.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)
    if not any(s.get("ok") for s in out["sources"].values()):
        sys.exit("Every source failed; not publishing an empty page.")


if __name__ == "__main__":
    main()
