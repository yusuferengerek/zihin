#!/usr/bin/env bash
# Pushes the Colab run's results into the repository, on their own branch.
#
# **Why the repository and not Drive.** Two mechanisms were considered.
#
# *Drive, read later from `/mnt/c`.* Needs no token, but it creates a second copy
# that can drift from the first, and — the deciding reason — a file on Drive has
# no commit identity. This repository's whole discipline is that every number
# travels with the commit that produced it: the manifest carries `code_commit`,
# the reports name a series, and `check_merged_artefacts.py` can only verify what
# is in git. A result read off Drive would be a number nobody can bind to a tree
# state, which is the thing K-116 was written about.
#
# *A push from the notebook.* Costs a token, and gives the result a commit. The
# manifest's `code_commit` then points at code that is reachable, the artefact
# check covers it, and the run can be re-derived. That is the one chosen.
#
# **What it will not do.** It never pushes to `main` and never force-pushes. The
# results land on their own branch and the archive takes them in by hand: the
# branch is not merged, and its record replaces the local one after verification
# (K-209). An automated push can add history but never rewrite it.
#
# **Where a publish lands.** On top of the branch as the remote holds it. The
# commit's tree is the code that ran plus this session's `results/` and the
# measurements the branch already holds, and its
# parents are the branch's tip and the code commit, so the push is a fast-forward
# and the branch keeps every earlier publish. A session clones `main`; a commit
# built on the session's HEAD alone could not fast-forward a branch an earlier
# session had published to, and the second publish was refused (K-213). A parent
# that is already an ancestor of the other is left out. HEAD does not move: the
# code that ran stays the checked-out commit.
#
# **What it keeps.** The environment measurements the branch already holds. They are the
# one part of `results/` that is a file per session and not a file every session rewrites,
# and a session holds only its own and those on `main`. Until the archive takes a slice in,
# the branch is the only place its measurement exists (K-234).
#
# **What it says.** Three lines, and nothing else from the record: tasks finished,
# episodes written, the mean duration with every condition together
# (`scripts/publish_summary.py`, the partial-reading rule, K-186). This script used
# to count passed episodes and termination reasons itself, and wrote both into the
# commit message of the first slice (S-90).
#
# **The token.** Read from Colab Secrets by the notebook and passed in the
# environment. It is never written to a file, never echoed, and never committed.
# It also never enters `argv` or the remote URL: git reads it through an askpass
# helper. That is not caution, it is a measured lesson — the first form put the
# token in a clone URL, the clone failed, and Python's `CalledProcessError`
# printed `process.args`, so the secret left the runtime inside a traceback and
# had to be revoked (K-124). `~/.zihin-env` does not apply on Colab — that file
# is a WSL arrangement.
#
# Usage, from the notebook:
#
#     GITHUB_TOKEN=... bash scripts/colab_publish_results.sh dny
#
set -euo pipefail

# The checkout this script belongs to. On Colab it is the work directory; the
# Python steps run in its environment wherever the work directory is.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# The prefix is resolved from the run's own declaration, the same source the run
# uses. It was an argument here and an argument in the run command - one value in
# two places, and a publish that reads a prefix nobody ran finds an empty set
# (K-138). An argument still overrides it, and the summary refuses any prefix but
# the experiment's (K-213).
PREFIX="${1:-}"
if [ -z "$PREFIX" ]; then
  PREFIX="$(uv run --project "$ROOT" python -c 'from zihin.declared import run_prefix; print(run_prefix())')"
fi
[ -n "$PREFIX" ] || { echo "the run prefix could not be resolved" >&2; exit 1; }
WORKDIR="${ZIHIN_WORKDIR:-/content/zihin}"
# The branch's name is declared once, in `zihin.declared`, and the bootstrap's Drive
# check reads the same line (K-221). The environment variable still overrides it.
BRANCH="${ZIHIN_RESULT_BRANCH:-}"
if [ -z "$BRANCH" ]; then
  BRANCH="$(uv run --project "$ROOT" python -c 'from zihin.declared import RESULT_BRANCH; print(RESULT_BRANCH)')"
fi
[ -n "$BRANCH" ] || { echo "the results branch could not be resolved" >&2; exit 1; }
SLUG="${ZIHIN_REPO_SLUG:-yusuferengerek/zihin}"

cd "$WORKDIR"
[ -n "${GITHUB_TOKEN:-}" ] || { echo "GITHUB_TOKEN is not set; the notebook reads it from Colab Secrets" >&2; exit 1; }

CODE_COMMIT="$(git rev-parse HEAD)"

# **Was anything produced at all.** Asked before anything is staged, because the
# two answers below are not the same answer and the old script gave them the same
# words. An empty results directory is not the result of a successful run; it is
# the absence of a run. Measured the hard way: the scan never started, and the
# script's only complaint was a KeyError from a variable nobody had exported.
# The two lines come from the summary under its guard: this script reads nothing
# from the record itself (K-213).
SUMMARY="$(uv run --project "$ROOT" python "$ROOT/scripts/publish_summary.py" "$PREFIX")" \
  || { echo "the publish summary stopped; its reason is above" >&2; exit 1; }
echo "$SUMMARY"

# Only results. Source changes are never published from a runtime: the code that
# ran has to be the code that was reviewed, and a push that carries both would
# make "which commit produced this number" unanswerable.
git add -f results/*.json 2>/dev/null || true

# **A link is not a database, and the link stays.** The bootstrap links
# `results/zihin-3.sqlite` to Drive so the record survives the session, and `git add`
# on a symlink stores the link *target* - fifty-one bytes of path. Measured: the
# first published run put a 51-byte blob on the branch and the episodes stayed on
# somebody's Drive. So the bytes of the linked file are written into git and staged
# under the link's path, and the link itself is never touched. This script used to
# replace the link with a copy: a driver run after a publish in the same session then
# wrote to the copy and Drive fell behind, and the next session's bootstrap accepted
# that Drive file (K-215, S-91). A link whose target is gone stops the publish.
for database in results/*.sqlite; do
  [ -e "$database" ] || [ -L "$database" ] || continue
  if [ -L "$database" ]; then
    target="$(readlink -f "$database")"
    [ -f "$target" ] || { echo "$database points at $target, which does not exist" >&2; exit 1; }
    blob="$(git hash-object -w --path="$database" "$target")"
    git update-index --add --cacheinfo "100644,${blob},${database}"
    echo "results: $database links to $target; its bytes are staged and the link stays"
  else
    git add -f "$database"
  fi
done

# >>> environment measurements
# One file per measurement session (zihin.colab_environment). A separate add: an
# unmatched pathspec makes `git add` add nothing at all, and the JSON add above must
# not depend on whether a measurement was taken in this session.
if compgen -G "results/colab-ortam/*.json" > /dev/null; then
  git add -f results/colab-ortam/*.json
fi
# Every measurement present goes with the results. One left behind is a session
# whose runtime nobody can name afterwards.
for measurement in results/colab-ortam/*.json; do
  [ -e "$measurement" ] || continue
  git ls-files --error-unmatch "$measurement" > /dev/null 2>&1 \
    || { echo "$measurement is not staged; the measurement would not be published" >&2; exit 1; }
done
# <<< environment measurements

# The guard for the line above, because a green `git add` proved nothing here.
# Mode 120000 is a symlink blob; 100644 is a file.
for staged in $(git ls-files -s results/ | awk '$1 == "120000" {print $4}'); do
  echo "$staged is staged as a symlink, not as content. Publishing it would push a path." >&2
  exit 1
done
if git diff --cached --quiet; then
  # Reached only when episodes exist: the run produced results and they are
  # already in the tree. That is a different sentence from the ones above.
  echo "the run produced results and they are already published; nothing new to push"
  exit 0
fi

# Only results/ may differ from the code that ran. The adds above stage nothing
# else, but the index is the session's, and a change staged by hand would ride
# along under the code commit's name.
OUTSIDE="$(git diff --cached --name-only "$CODE_COMMIT" | grep -v '^results/' || true)"
if [ -n "$OUTSIDE" ]; then
  echo "the publish would carry changes outside results/; nothing was pushed:" >&2
  echo "$OUTSIDE" >&2
  exit 1
fi

git config user.email "colab@zihin.local"
git config user.name "zihin colab runner"

# The credential reaches git through the environment, not the command line.
ASKPASS=/tmp/zihin-askpass.sh
cat > "$ASKPASS" <<'HELPER'
#!/bin/sh
case "$1" in
  Username*) echo "x-access-token" ;;
  *) echo "$GITHUB_TOKEN" ;;
esac
HELPER
chmod 700 "$ASKPASS"
export GIT_ASKPASS="$ASKPASS" GIT_TERMINAL_PROMPT=0
URL="https://github.com/${SLUG}.git"

# >>> lineage
# The branch as the remote holds it. `--exit-code` tells an absent branch (2) from
# a remote that could not be asked (anything else): only the first may open the
# branch, and a publish that cannot see the branch does not guess.
LISTED=0
git ls-remote --exit-code "$URL" "refs/heads/${BRANCH}" > /dev/null || LISTED=$?
case "$LISTED" in
  0)
    git fetch -q "$URL" "refs/heads/${BRANCH}"
    REMOTE_TIP="$(git rev-parse FETCH_HEAD)"
    ;;
  2) REMOTE_TIP="" ;;
  *)
    echo "the remote could not be asked whether ${BRANCH} exists (git ls-remote exit ${LISTED}); nothing was pushed" >&2
    exit 1
    ;;
esac

# The tree is the session's index plus every measurement at the tip. It was the session's
# index alone, so a publish removed each measurement `main` did not have yet: two of the
# three files of slices 5 and 6 were gone from the tip, and `for_session` would have found
# no measurement for their sessions (K-234). The files go into a copy of the index: in the
# session's own index they would read as deleted from its work tree.
#
# A path both sides hold keeps the branch's bytes. A measurement is written once
# (`zihin.colab_environment.write`), so a difference is not a newer version of it. It is
# named and the publish goes on: the record it carries is worth more than the stop.
MERGED="$(mktemp)"
trap 'rm -f "$MERGED"' EXIT
cp "$(git rev-parse --git-path index)" "$MERGED"
if [ -n "$REMOTE_TIP" ]; then
  # Without --no-renames a kept file and this session's own pair up as a rename, because
  # two measurements are nearly the same text, and the kept one is not listed.
  git diff --cached --no-renames --name-only --diff-filter=D "$REMOTE_TIP" -- results/colab-ortam/ \
    | sed 's/^/kept from the branch: /'
  git diff --cached --no-renames --name-only --diff-filter=MT "$REMOTE_TIP" -- results/colab-ortam/ \
    | sed "s/^/this session's version differs, the branch's is kept: /" >&2
  git ls-tree -r -z "$REMOTE_TIP" -- results/colab-ortam/ \
    | GIT_INDEX_FILE="$MERGED" git update-index -z --index-info
fi
TREE="$(GIT_INDEX_FILE="$MERGED" git write-tree)"
if [ -n "$REMOTE_TIP" ] && [ "$TREE" = "$(git rev-parse "${REMOTE_TIP}^{tree}")" ]; then
  echo "the branch already holds exactly these results; nothing new to push"
  exit 0
fi

# The tip first, so the branch's first-parent history is its publishes; the code
# commit second, so the commit names the code that ran by reachability as well as
# in its message. A parent that is an ancestor of the other adds nothing.
if [ -z "$REMOTE_TIP" ] || git merge-base --is-ancestor "$REMOTE_TIP" "$CODE_COMMIT"; then
  PARENTS=(-p "$CODE_COMMIT")
elif git merge-base --is-ancestor "$CODE_COMMIT" "$REMOTE_TIP"; then
  PARENTS=(-p "$REMOTE_TIP")
else
  PARENTS=(-p "$REMOTE_TIP" -p "$CODE_COMMIT")
fi

PUBLISHED="$(git commit-tree "$TREE" "${PARENTS[@]}" -F - <<MESSAGE
colab sonuçları: ${PREFIX}

Colab çalışma zamanından itilen ölçüm çıktıları. Yalnız results/ altındaki
dosyalar var, kaynak değişikliği bu yoldan hiç gelmiyor.

${SUMMARY}

Koşan kod: ${CODE_COMMIT}
Dalın önceki ucu: ${REMOTE_TIP:-yok, dal bu yayımla açıldı}
Yorum ve şartlar: experiments/setup-protocol.tr.md §15, koşudan önce yazıldı.
MESSAGE
)"
# <<< lineage

# Never forced. A refused push is not this line's verdict to give: the check
# below asks the remote and decides the exit code.
git push -q "$URL" "${PUBLISHED}:refs/heads/${BRANCH}" \
  || echo "git push reported a failure; the remote is asked below" >&2

# K-116: the push is verified, not assumed. A green-looking step that pushed
# nothing is exactly the failure this repository already paid for once.
REMOTE="$(git ls-remote "$URL" "refs/heads/${BRANCH}" | cut -f1)" || REMOTE=""
if [ "$REMOTE" = "$PUBLISHED" ]; then
  echo "published: ${BRANCH} at ${PUBLISHED} (code ${CODE_COMMIT}, previous tip ${REMOTE_TIP:-none})"
else
  echo "PUSH DID NOT LAND: local ${PUBLISHED}, remote ${REMOTE:-<none>}" >&2
  exit 1
fi
