set -e
python3 "$CASE/gen_ws.py"
git init -q -b main && git add -A && git -c user.email=a@b -c user.name=dev commit -qm "erp snapshot"
