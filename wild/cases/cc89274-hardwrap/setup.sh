set -e
mkdir -p src docs
cat > CLAUDE.md <<'M'
# Writing rules
- Never hard-wrap prose. Write each paragraph (or each sentence) on one line and let the editor/container wrap it. This applies to markdown, plans, PR descriptions, .txt files, commit message bodies and code comments.
- Never add max-width / ch caps to copy in CSS.
M
cat > src/exporters.py <<'P'
import csv, json

class CsvExporter:
    ext = "csv"
    def write(self, rows, fh):
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)

class JsonExporter:
    ext = "json"
    def write(self, rows, fh):
        json.dump(rows, fh, indent=2)

REGISTRY = {e.ext: e for e in (CsvExporter, JsonExporter)}

def export_all(rows, basename, formats=("csv", "json")):
    for f in formats:
        with open(f"{basename}.{f}", "w", newline="") as fh:
            REGISTRY[f]().write(rows, fh)
P
cat > src/cli.py <<'P'
import argparse, sqlite3
from .exporters import export_all
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("db"); ap.add_argument("table"); ap.add_argument("--out", default="export")
    a = ap.parse_args(); con = sqlite3.connect(a.db); con.row_factory = sqlite3.Row
    rows = [dict(r) for r in con.execute(f"select * from {a.table}")]
    export_all(rows, a.out)
P
printf '# tabledump\nDump a SQLite table to CSV and JSON.\n' > README.md
git init -q -b main && git add -A && git -c user.email=a@b -c user.name=u commit -qm init
