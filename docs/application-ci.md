# Application checks in GitHub Actions

[Application](../.github/workflows/application.yml) complements the existing
CMake/CTest crawler workflows. It runs on pushes to `crawler` and pull requests
targeting `crawler`, `integration` or `main`. Publishing this change updates only
the user's `crawler` branch; the jobs themselves have read-only repository access.

## Jobs

| Job | Environment | Checks |
| --- | --- | --- |
| Python API | Standard CPython 3.14 on Ubuntu 24.04, Windows 2025 and macOS 15 | Core retrieval, standalone HTTP contract/demo, actual team backend |
| Frontend | Node 22 on Ubuntu 24.04 | Locked dependency install, ESLint, Unknown/zero unit test, production build with TypeScript |

The API jobs install only `retrieval/requirements-api-test.txt`, including its
API dependency file. They need no Torch, NumPy, Transformers, model weights or
saved corpus. Tests build temporary SQLite databases and use explicit unit
vectors for control flow. They check the real backend's route/provider, limits,
nullable AI scores, readiness errors and schema mapping. They do not measure
semantic relevance. Model downloads are disabled in these jobs.

The frontend uses `npm ci` with the committed lockfile. Its build also checks
TypeScript compatibility, including nullable authorship estimates. The existing
Google font setup may fetch font assets during a fresh build. The job does not
start a backend or browser; the separately recorded real E5/browser check remains
in the [application validation](running-application.md).

All third-party actions are pinned to immutable commit SHAs. Dependency caches
use the API requirement files or frontend lockfile. Jobs have time limits and a
new run cancels an older run for the same ref; one failed OS does not cancel the
other API matrix jobs. GitHub's [workflow syntax reference](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax)
describes the branch filters, job matrix and permission configuration.

## Reproduce locally

Use a fresh standard CPython virtual environment to confirm the API dependency
boundary, rather than installing the model environment for these tests:

```sh
python -m pip install -r retrieval/requirements-api-test.txt
python -m pip check
python -B -m unittest discover -s retrieval/tests -v
python -B -m unittest discover -s retrieval/api_tests -v
python -B -m unittest discover -s backend/tests -p test_main.py -v
```

Then, in `frontend/` with Node 22:

```sh
npm ci --no-audit --no-fund
npm run lint
npm run test:unit
npm run build
```

The experimental Qwen tests and real-E5 integration suite require their own
prepared dependencies/assets and are deliberately separate from this workflow.
GitHub job logs report individual test/build failures. Changes to model behavior
still need the [real-model checks](e5-encoder.md) and
[reviewed relevance evaluation](retrieval-evaluation.md).
