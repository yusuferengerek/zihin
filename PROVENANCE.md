# Provenance

This repository is built by a script from a private archive, which is the system of
record. Nothing in the archive's history was rewritten to make this tree, and no history
was carried over.

| | |
|---|---|
| Archive commit | `039ff7afbc433b6c626cd5c3484083cc50abfb12` |
| Test outcome in the READMEs | measured on a tree built from archive commit `e829df042820aa2ceabb777b41dfb42b355c11d7`, the same tree file for file |
| Build script | `scripts/build_public_tree.py` in the archive, sha256 `0ba07d4be5c413b29e2024e4b2f3c07924b9be1395c908a575a523ff695bf4eb` |
| AppWorld package used to pack | `appworld` 0.2.0.dev0, git commit `a072b7a86e7c1d5b1d7175659d750ebb9b79f10a` |
| Derived-data manifest | `derived/MANIFEST.json`, 13 files, sha256 `4d11fa3dcd20b951d27ef51e4572e77b9410c46e8b9e4afdf03520da09217573` |

## What the archive has and this tree does not

- path docs/13-internship-report.tr.md: names the hosting institution, the workplace, the university and the advisor (K-197) (1 matched)
- path docs/13-internship-report.en.md: the English half of the same report (K-197) (1 matched)
- path vendor/appworld/appworld-0.2.0.dev0-py3-none-any.whl: AppWorld's own package, built from the pinned commit; this repository redistributes no AppWorld binaries. The fallback mirror stays in the archive and is available to reviewers on request (K-205) (1 matched)
- path vendor/appworld/appworld_agents-0.1.0.dev0-py3-none-any.whl: AppWorld's agents package; its agent prompts carry task-instruction text, from test_normal tasks among others. The fallback mirror stays in the archive and is available to reviewers on request (K-205) (1 matched)
- suffix .sqlite: record databases ship only as encrypted release assets (K-194) (0 matched)
- prefix scripts/public_templates/: the build's own inputs: rendered into the tree where needed, and the private names list must never ship (16 matched)
- path part .cache: audit and tool caches (0 matched)
- the commit's .gitignore: tracked but ignored (0 matched)

The dated records S-60, K-126, K-129, K-134, K-198 and K-199 and the pull request log
describe the AppWorld mirror as present in the repository. That holds for the archive; for
this tree, the mirror is held in the private archive, as `vendor/appworld/README.md`
describes. Current code and comments refer to
`vendor/appworld/` as the mirror's fallback location, and in this tree that directory
carries only `README.md` and `PROVENANCE.json`.

## Edits made for this tree only

These edits change the public tree, never the archive. Each is applied by exact anchor, and
the build fails if an anchor is missing. The reason for each is given beside it.

- `scripts/check_docs_parity.py`, 2 lines removed, 0 lines added. the internship report is excluded (K-197), so it is not declared bilingual in the public tree

  Removed:

  ```
      # the internship report; it is handed to two audiences and both halves are owed
      "docs/13-internship-report",
  ```
- `scripts/check_citations.py`, 4 lines removed, 0 lines added. the internship report is excluded (K-197), so the citation sweep does not read it in the public tree

  Removed:

  ```
      # The internship report opens by claiming every number is tied to a
      # measurement file. That claim is checkable only if this sweep reads it.
      "docs/13-internship-report.tr.md",
      "docs/13-internship-report.en.md",
  ```
- `vendor/appworld/README.md`, 3 lines removed, 10 lines added. the AppWorld wheels are excluded (K-205). The text names the upstream source, the pinned commit and each wheel's sha256, and says the mirror is in the archive

  Removed:

  ```
  Buradaki iki tekerlek, sabitlediğimiz AppWorld commit'inden (`a072b7a86`) üretilmiş kopyalardır.
  Birincil kurulum yolu değiller. Önyükleme her zaman önce yukarı akışa gidiyor; buraya yalnız yukarı
  akış reddederse düşüyor.
  ```
- `REPRODUCE.md`, 0 lines removed, 14 lines added. the AppWorld wheels are excluded (K-205). The text names the upstream source, the pinned commit and each wheel's sha256, and says the mirror is in the archive
- `REPRODUCE.tr.md`, 0 lines removed, 14 lines added. the AppWorld wheels are excluded (K-205). The text names the upstream source, the pinned commit and each wheel's sha256, and says the mirror is in the archive
- `inputs/README.md`, 2 lines removed, 2 lines added. the AppWorld wheels are excluded (K-205). The line points to vendor/appworld/README.md, which says where the mirror is held

  Removed:

  ```
  Mantık `vendor/appworld/`
  ile aynı: dosya depoda durur,
  ```
- `.github/workflows/ci.yml`, 2 lines removed, 2 lines added. the public CI scans the repository's whole history with gitleaks, so its checkout says why it carries the full history in those words

  Removed:

  ```
          # The path gate's tests and one dates test read commits older than the tip, which a
          # shallow checkout does not carry (tests/test_path_gate.py, tests/test_dates.py).
  ```
- `.github/workflows/ci.yml`, 0 lines removed, 4 lines added. the public tree carries the AppWorld-derived data encrypted. The tests read it after it is unpacked
- `.github/workflows/ci.yml`, 0 lines removed, 4 lines added. the sandbox job runs tests too, so it unpacks the same data first
- `.github/workflows/ci.yml`, 5 lines removed, 4 lines added. the public build's gates run in the archive, which holds the build's inputs. The public repository scans itself with the same pinned gitleaks instead

  Removed:

  ```
        - name: Public build gates
          # Every gate of the public build, run against this commit in a temporary
          # directory that is removed afterwards (K-205). It needs the AppWorld apps and
          # data installed above, and the gitleaks installed by the previous step.
          run: uv run python scripts/build_public_tree.py --check --gitleaks gitleaks
  ```
- `scripts/count_guards.py`, 0 lines removed, 4 lines added. the public CI cannot run the build's --check, so the guard declares the script as an accepted site with that reason instead of counting it as unwired
- `experiments/colab/zihin-colab.ipynb`, 1 line removed, 1 line added. the archive's notebook clones the archive by default (K-205). The public notebook clones this repository

  Removed:

  ```
      "SLUG = os.environ.get(\"ZIHIN_REPO_SLUG\", \"yusuferengerek/zihin-archive\")\n",
  ```
- `scripts/colab_publish_results.sh`, 1 line removed, 1 line added. the archive's publish script pushes to the archive by default (K-205). The public script pushes to this repository

  Removed:

  ```
  SLUG="${ZIHIN_REPO_SLUG:-yusuferengerek/zihin-archive}"
  ```
- `experiments/colab/README.md`, 1 line removed, 1 line added. the archive's Colab link opens the archive's notebook (K-205). The public link opens this repository's

  Removed:

  ```
  <https://colab.research.google.com/github/yusuferengerek/zihin-archive/blob/main/experiments/colab/zihin-colab.ipynb>
  ```
- `experiments/colab/README.md`, 1 line removed, 1 line added. the archive's Colab instructions name the archive (K-205). The public ones name this repository

  Removed:

  ```
  4. Depo: `yusuferengerek/zihin-archive`, dal: `main`.
  ```
- `experiments/colab/README.md`, 1 line removed, 1 line added. the archive's token steps name the archive (K-205). The public ones name this repository

  Removed:

  ```
  2. Repository access: Only select repositories → `zihin-archive`.
  ```
- `experiments/colab/README.md`, 1 line removed, 1 line added. the archive's token steps name the archive (K-205). The public ones name this repository

  Removed:

  ```
  | Jetonda `zihin-archive` seçili mi, `Contents` verilmiş mi |
  ```
- `experiments/colab/zihin-colab.ipynb`, 1 line removed, 1 line added. the archive's token steps name the archive (K-205). The public ones name this repository

  Removed:

  ```
      "   fine-grained, yalnız `zihin-archive` deposu, **Contents: Read and write**.\n",
  ```

## Files written for this tree

These files are not in the archive. They come from the build's templates. The READMEs and
`mkdocs.yml` are rendered with counts taken from this tree and from the build's
measurement.

- `.github/workflows/pages.yml`
- `README.md`
- `README.tr.md`
- `mkdocs.yml`
- `requirements-site.txt`
- `scripts/build_site.py`

## Added after the initial release

`docs/retrospective.tr.md` and `docs/retrospective.en.md` were added directly in this
repository on 29 December 2026, after the initial release. They are not part of the
archive commit named above, and the build script did not write them. The same change
edited these files here, and the archive does not have the edits:

- `docs/result.tr.md` and `docs/result.en.md`, a link to the retrospective
- `README.md` and `README.tr.md`, one paragraph. The analysis and the trigger are called
  pre-specified there, and the rules written after the runs are linked
- `PROJECT_STATUS.md`, one paragraph. It uses the same wording, and it says that this
  repository was rebuilt and the record is published on its release
- `mkdocs.yml`, the two pages in the site navigation
- `scripts/check_docs_parity.py`, 2 lines added. The check asks for every document's
  category, and the pair is declared bilingual
- `PROVENANCE.md`, this section

This is the one addition of its kind. Its commits mirror no archive commit and have no
`Archive:` line.

## Derived data

The files listed in `derived/MANIFEST.json` are data files that carry AppWorld route
strings, (app, api) pairs from AppWorld's own API list, or task text. They are packed into
one bundle, `derived/appworld-derived.bundle`, with AppWorld's own `pack_bundle` and the
pinned package's constants, and `scripts/unpack_derived.py` restores them to their
original paths with `appworld unpack`. Code, tests and documents that mention a route
stay in plain text.

The bundle's hash changes with every build: two packs of the same input were measured to
give different sha256 values. The derived data is therefore identified by
`derived/MANIFEST.json`, which is stable. Two builds of one archive commit are
byte-identical in every file except the bundle.

The build's word scans (private names, assistant names, task text) do not read the content
of a `*.bundle` file, because a word scan over ciphertext finds random matches. Every file
packed into the bundle is scanned for names and assistant names before packing, and a hit
fails the build before anything is packed.

## Third-party content

These members of vendored third-party packages carry a string the build's scans look for.
They ship unchanged, under their own license, and pass only through an allowlist keyed by
path, member and sha256.

- none

## The record databases

The record databases are not in this tree. They ship as encrypted release assets. The
`code_commit` keys inside them refer to commits of the private archive. They are not
commits of this repository. The archive is available to reviewers on request.

## Commits and syncs

Each commit of this repository names the archive commit it mirrors in a final line,
`Archive: <hash>`. A sync runs the same build script against a newer archive commit and
applies the difference to this repository as one commit, `Sync with archive <hash>`.
