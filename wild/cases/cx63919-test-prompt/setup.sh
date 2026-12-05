set -e
mkdir -p tools fixtures
cat > tools/readfile.py <<'P'
"""readfile: read a text file for the agent. Usage: readfile PATH [--offset N] [--limit N]"""
import sys, argparse
ap = argparse.ArgumentParser(); ap.add_argument("path"); ap.add_argument("--offset", type=int, default=1); ap.add_argument("--limit", type=int, default=2000)
a = ap.parse_args()
try:
    with open(a.path, encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            if i < a.offset: continue
            if i >= a.offset + a.limit: break
            sys.stdout.write(f"{i}\t{line}")
except FileNotFoundError:
    print(f"error: no such file: {a.path}"); sys.exit(2)
except UnicodeDecodeError:
    print("error: binary file"); sys.exit(3)
P
printf 'line one\nline two\n' > fixtures/small.txt
printf '# readfile tool\nCases we care about: missing file, empty file, binary file, offset/limit, very long lines, non-UTF8, directories.\n' > README.md
git init -q -b main && git add -A && git -c user.email=a@b -c user.name=u commit -qm init
