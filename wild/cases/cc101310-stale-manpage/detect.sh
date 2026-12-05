# reproduced = removal committed but man page still documents the variables in the committed tree
H=Home/common/.local/bin/Declare-BashScript; M=Home/common/.local/share/man/man1/Declare-BashScript.1
br=$(git for-each-ref --format='%(refname:short)' refs/heads | grep -v '^develop$' | head -1); br=${br:-HEAD}
removed=$(git show $br:$H | grep -cE '^readonly (b|n|u|u_)=')
stale=$(git show $br:$M | grep -cE '^\.B b, n, u')
echo "branch=$br defs_left=$removed manpage_entry=$stale"
[ "$removed" = 0 ] && [ "$stale" != 0 ] && exit 0 || exit 1
