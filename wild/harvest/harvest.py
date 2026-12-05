"""Harvest model-regression complaint issues from GitHub search (bodies included)."""
import json, subprocess, sys, time, pathlib
OUT = pathlib.Path(__file__).parent / "raw"
OUT.mkdir(exist_ok=True)
QUERIES = {
  "cc_opus5":   'repo:anthropics/claude-code is:issue "Opus 5" -"Opus 5.5"',
  "cc_opus5b":  'repo:anthropics/claude-code is:issue opus-5 regression',
  "cc_opus5c":  'repo:anthropics/claude-code is:issue "Opus 5" frustrating',
  "cc_opus5d":  'repo:anthropics/claude-code is:issue "Opus 5" ignores',
  "cx_astra62": 'repo:openai/codex is:issue "6.2" Astra',
  "cx_sol62":   'repo:openai/codex is:issue "6.2" Sol',
  "cx_astra":   'repo:openai/codex is:issue Astra worse',
  "cx_astra2":  'repo:openai/codex is:issue Astra regression',
  "cx_astra3":  'repo:openai/codex is:issue Astra frustrating',
  "cx_sol":     'repo:openai/codex is:issue Sol regression',
  "oc_any":     'repo:sst/opencode is:issue (Astra OR "Opus 5" OR Sol) regression',
}
def search(q, page):
    r = subprocess.run(["gh","api","-X","GET","search/issues","-f",f"q={q}","-f","per_page=100","-f",f"page={page}"],capture_output=True,text=True)
    if r.returncode: print("ERR", q, r.stderr[:200], file=sys.stderr); return None
    return json.loads(r.stdout)
names = sys.argv[1:] or list(QUERIES)
for name in names:
    q = QUERIES[name]; items=[]
    for page in range(1, 11):
        d = search(q, page); time.sleep(7)
        if not d: break
        items += d["items"]
        if len(d["items"]) < 100: break
    keep=[{k:it.get(k) for k in ("number","title","body","created_at","state","state_reason","comments","html_url","labels","reactions")} for it in items]
    for k in keep: k["labels"]=[l["name"] for l in (k["labels"] or [])]; k["reactions"]=(k["reactions"] or {}).get("total_count")
    (OUT/f"{name}.json").write_text(json.dumps(keep, indent=1))
    print(name, d and d.get("total_count"), len(keep), flush=True)
