#!/usr/bin/env bash
# Take upstream's newest crown release into this repository and commit it as
# the next amber release. Nothing is pushed here.
#
# usage: scripts/ci/follow-upstream.sh
#
# crown is an 8 inch Echo with a screen, so its releases are the ones to
# follow. Exits 0 with a new commit, 3 when there is nothing new, and 1 when
# upstream clashes with this repository's changes. FORCE=1 makes a release without a new
# upstream one, for changes made here.
set -euo pipefail

UPSTREAM="${UPSTREAM:-https://github.com/jxlarrea/lineageos-echo-kiosk-satellite.git}"
cd "$(dirname "$0")/../.."
[[ -z "$(git status --porcelain)" ]] || { echo "ERROR: uncommitted changes" >&2; exit 1; }

git fetch -q --no-tags "$UPSTREAM" '+refs/tags/crown-*:refs/upstream/crown-*'
newest="$(git for-each-ref --format='%(refname:lstrip=2)' --sort=-v:refname 'refs/upstream/crown-*' | head -n 1)"
[[ -n "$newest" ]] || { echo "ERROR: upstream has no crown release" >&2; exit 1; }
commit="$(git rev-parse "refs/upstream/$newest^{commit}")"

# The newest one that is already in, to list only what is new.
previous="$(git for-each-ref --merged HEAD --format='%(refname:lstrip=2)' --sort=-v:refname 'refs/upstream/crown-*' | head -n 1)"

tag=""
if git merge-base --is-ancestor "$commit" HEAD; then
  if [[ "${FORCE:-0}" != 1 ]]; then
    echo "Nothing new: $newest is already in."
    exit 3
  fi
else
  tag="$newest"
  # README.md and a few guides are this repository's own (.gitattributes).
  git config merge.ours.driver true
  git merge -q --no-commit --no-ff "$commit" || git rev-parse -q --verify MERGE_HEAD >/dev/null || exit 1
  # Upstream's guides and changelogs are about the Echos. The ones that are not here stay out, new ones too.
  { git diff --name-only --diff-filter=U; git diff --name-only --cached --diff-filter=A HEAD; } | sort -u |
    while IFS= read -r file; do
      case "$file" in docs/* | CHANGELOG-*.md) ;; *) continue ;; esac
      git cat-file -e "HEAD:$file" 2>/dev/null || git rm -q -f --ignore-unmatch -- "$file" >/dev/null
    done
  clash="$(git diff --name-only --diff-filter=U)"
  if [[ -n "$clash" ]]; then
    echo "ERROR: $newest does not merge:" >&2
    echo "$clash" >&2
    exit 1
  fi
fi

release="$(python3 scripts/ci/next-release.py release "$tag" "$previous")"
git add -A
git commit -q -m "Release $release for the Lenovo Smart Display 8${tag:+ with upstream $tag}"
echo "Release $release${tag:+ with $tag}"
