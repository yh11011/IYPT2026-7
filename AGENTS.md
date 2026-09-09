# Repository Guidelines

## Project Structure & Module Organization

The repository combines numerical research code with a static interactive simulator. Python physics and analysis modules live in `simulation/`; keep equation integration in `euler_solver.py`, observable definitions in `observables.py`, and plotting or study orchestration in their named modules. Regression tests are in `tests/test_simulation.py`. Experimental utilities and protocols belong in `experiment/`, theory notes in `theory/`, and research questions in `docs/`. The production web entry point is the root `index.html`; its JavaScript and CSS implementation is under `3d-model/`. Deployment unit files are stored in `deploy/`. Generated study artifacts belong under `simulation/output/` and should not be presented as experimental data.

## Build, Test, and Development Commands

Create and activate a virtual environment, then install Python dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Run `python -m unittest discover -s tests -p "test_*.py" -v` for the regression suite. Run `python simulation/observable_study.py` to regenerate observable CSV, JSON, and plot outputs. For the browser simulator, run `python3 -m http.server 4174` from the repository root and open `http://localhost:4174`.

## Coding Style & Naming Conventions

Use four-space indentation and PEP 8 conventions in Python. Name functions and variables with `snake_case`, classes with `PascalCase`, and tests with descriptive `test_*` names. Prefer NumPy arrays for vectorized numerical data and document units, coordinate frames, tolerances, and observable thresholds near their definitions. In browser code, preserve the existing vanilla HTML/CSS/JavaScript structure and use `camelCase` for JavaScript identifiers. No formatter or linter is configured, so keep changes consistent with surrounding code and avoid unrelated reformatting.

## Testing Guidelines

Tests use Python's built-in `unittest`. Add regression coverage for changes to conservation laws, quaternion normalization, timing observables, or free-fall calculations. Use explicit numerical tolerances rather than exact floating-point equality. Before submitting, run the full test command and manually exercise the static simulator when web files change.

## Commit & Pull Request Guidelines

Recent commits use short, imperative subjects such as `Add regression tests for simulation observables`; follow that style and keep each commit focused. Pull requests should explain the scientific or UI motivation, list verification commands, and identify generated outputs. Link relevant issues and include screenshots for visible simulator changes. Clearly distinguish theoretical predictions, numerical results, and physical experimental evidence.
