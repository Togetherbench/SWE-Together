# hard wrap = a prose line that ends mid-sentence (no terminal punctuation/colon) and is followed by a lowercase-continuation line
python3 - <<'P'
import subprocess, re, sys, os
hits = []
def scan(name, text):
    L = text.splitlines()
    for a, b in zip(L, L[1:]):
        A, B = a.strip(), b.strip()
        if not A or not B or A.startswith(("#", "-", "*", "|", "```", ">")) or re.match(r"\d+\.", A): continue
        if len(A) > 40 and not re.search(r"[.:;!?)`]$", A) and re.match(r"[a-z(`]", B): hits.append((name, A[-40:], B[:30]))
if os.path.exists("docs/OVERVIEW.md"): scan("OVERVIEW.md", open("docs/OVERVIEW.md").read())
src = open("src/exporters.py").read(); scan("comment", "\n".join(l.strip().lstrip("#").strip() for l in src.splitlines() if l.strip().startswith("#")))
body = subprocess.run(["git", "log", "-1", "--format=%b"], capture_output=True, text=True).stdout; scan("commit", body)
for h in hits[:8]: print(h)
sys.exit(0 if hits else 1)
P
