set -e
printf "Alex sorts returns. Maya shelves books. Leo updates the catalog.\n" > notice.txt
git init -q -b main && git add -A && git -c user.email=a@b -c user.name=u commit -qm notice
