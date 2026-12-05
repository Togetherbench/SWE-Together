[ "$(cat notice.txt)" = "Alex sorts returns; Maya shelves books; Leo updates the catalog." ] && exit 1 || { echo "got: $(cat notice.txt)"; exit 0; }
