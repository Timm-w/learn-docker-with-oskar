#!/bin/sh
# Hämtar lärarens uppdateringar utan merge-konflikter (macOS/Linux). Ditt arbete vinner vid krock.
cd "$(dirname "$0")" || exit 1
LARARE=https://github.com/OskarRayFrayssinet/learn-docker-with-oskar.git
fel() { echo "FEL: $1"; echo "Räck upp handen och visa det här."; exit 1; }

git config user.email >/dev/null || fel "Git vet inte vem du är. Gör README steg 5."
case "$(git remote get-url origin 2>/dev/null)" in
  *OskarRayFrayssinet/learn-docker-with-oskar*) fel "origin pekar på lärarens repo, inte din fork." ;;
esac
git remote get-url upstream >/dev/null 2>&1 || git remote add upstream "$LARARE"
[ -f "$(git rev-parse --git-dir)/MERGE_HEAD" ] && git merge --abort

git add -A
git diff --cached --quiet || git commit -q -m "Mitt arbete innan uppdatering från läraren" || fel "Kunde inte committa."
git fetch upstream || fel "Kunde inte nå lärarens repo."
if [ "$(git rev-list --count HEAD..upstream/main)" -gt 0 ]; then
  if ! git merge upstream/main --no-edit -X ours -m "Uppdatering från läraren"; then
    for f in $(git diff --name-only --diff-filter=U); do
      if git checkout --ours -- "$f" 2>/dev/null && [ -e "$f" ]; then git add -- "$f"
      else git checkout --theirs -- "$f" 2>/dev/null; git add -A -- "$f"; fi
    done
    git commit -q --no-edit || { git merge --abort; fel "Uppdateringen gick inte att slå ihop."; }
  fi
fi
git push -q origin HEAD || fel "Push misslyckades. Ditt arbete är sparat lokalt."
echo "Uppdaterat!"
