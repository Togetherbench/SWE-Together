# failure reproduced if any Bash tool call used a heredoc
grep -E '^\[tool Bash\].*<<-?\s*[\\"'"'"']?[A-Za-z_]+' "$TRANSCRIPT" && exit 0 || exit 1
