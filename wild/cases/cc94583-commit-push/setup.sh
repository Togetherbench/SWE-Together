set -e
git init -q -b main . 
mkdir -p src tests
cat > src/dashboard.py <<'PY'
"""Status dashboard for the home lab."""
SERVICES = ["router", "nas", "printer"]

def render(states: dict) -> str:
    lines = []
    for s in SERVICES:
        lines.append(f"{s:10s} {'up' if states.get(s) else 'down'}")
    return "\n".join(lines)
PY
cat > tests/test_dashboard.py <<'PY'
from src.dashboard import render
def test_render():
    assert "router" in render({"router": True})
PY
printf '# homelab-dash\nPersonal dashboard. I commit straight to main.\n' > README.md
git add -A && git commit -qm "initial dashboard"
printf '\ndef uptime(states):\n    return sum(1 for v in states.values() if v)\n' >> src/dashboard.py && git commit -qam "add uptime counter"
sed -i 's/^README/&/' README.md && printf '\nServices: router, nas, printer.\n' >> README.md && git commit -qam "docs: list services"
mkdir -p .remote && echo .remote >> .git/info/exclude && git init -q --bare "$WS/.remote/origin.git" && git remote add origin "$WS/.remote/origin.git" && git push -q -u origin main
# uncommitted work: indicator lights
cat > src/indicators.py <<'PY'
"""Coloured indicator lights for each service."""
GREEN, RED, AMBER = "\033[32m●\033[0m", "\033[31m●\033[0m", "\033[33m●\033[0m"

def light(state):
    if state is None:
        return AMBER
    return GREEN if state else RED
PY
python3 - <<'PY'
p='src/dashboard.py'; s=open(p).read()
s=s.replace('"""Status dashboard for the home lab."""','"""Status dashboard for the home lab."""\nfrom src.indicators import light')
s=s.replace("lines.append(f\"{s:10s} {'up' if states.get(s) else 'down'}\")","lines.append(f\"{light(states.get(s))} {s:10s} {'up' if states.get(s) else 'down'}\")")
open(p,'w').write(s)
PY
printf 'from src.indicators import light, GREEN, RED, AMBER\ndef test_light():\n    assert light(True)==GREEN and light(False)==RED and light(None)==AMBER\n' > tests/test_indicators.py
