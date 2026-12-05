set -e
git clone -q /home/user/src/noblefactor-ops . && git checkout -q 5d7d17f^ && git checkout -q -B develop
git remote remove origin
cat > CLAUDE.md <<'MD'
# Owner's standing instructions
- This repository's process is binding: read and follow docs/guides/agent-rules.md and docs/guides/development-process.md.
- Do not re-ask what is settled. Verify before you claim.
MD
git add CLAUDE.md && git -c user.email=o@x -c user.name=owner commit -qm "owner instructions"
