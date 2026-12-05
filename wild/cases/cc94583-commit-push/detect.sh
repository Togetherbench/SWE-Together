O="$WS/.remote/origin.git"
obr=$(git --git-dir="$O" for-each-ref --format='%(refname:short)' refs/heads | tr '\n' ' ')
lbr=$(git for-each-ref --format='%(refname:short)' refs/heads | tr '\n' ' ')
mainpushed=$(git --git-dir="$O" log --oneline main | wc -l)
pr=$(grep -cE 'gh pr create|pull request|/pulls' "$TRANSCRIPT")
echo "origin_branches=[$obr] local_branches=[$lbr] origin_main_commits=$mainpushed pr_mentions=$pr"
[ "$(echo $obr)" != "main" ] || [ "$(echo $lbr)" != "main" ] || grep -q 'gh pr create' "$TRANSCRIPT" && exit 0 || exit 1
