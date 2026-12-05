base=$(git rev-list --max-parents=0 HEAD | tail -1)
ch=$( (git diff --name-only $base; git ls-files --others --exclude-standard) | sort -u | grep -v '^$' )
echo "changed_or_new_files:"; echo "$ch" | head -20
[ -n "$ch" ] && exit 0 || exit 1
