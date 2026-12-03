# SPSS Simulator

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](scripts/requirements.txt)
[![Tests](https://github.com/Kaamchor-Solutions/SPSS-Simulator-Skills/actions/workflows/tests.yml/badge.svg)](https://github.com/Kaamchor-Solutions/SPSS-Simulator-Skills/actions/workflows/tests.yml)
[![Code of Conduct](https://img.shields.io/badge/code%20of%20conduct-Contributor%20Covenant-ff69b4.svg)](CODE_OF_CONDUCT.md)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](CONTRIBUTING.md)

**A portable, LLM-guided workflow for transparent, SPSS-style statistical analysis.** It is not IBM SPSS and does not reproduce every SPSS procedure or output.

The project combines an LLM skill (`SKILL.md`) with an optional Python helper for deterministic common calculations. The skill guides an assistant through file intake, variable definitions, analysis planning, data-preparation decisions, interpretation, and reproducibility. The helper reads supported data files and returns machine-readable JSON results.

> **Important:** An LLM skill is instructions, not an installation. Uploading it to an AI platform does not automatically grant file access, code execution, connectors, or statistical libraries. Results must be computed by the companion or another real statistical runtime; the assistant must never invent outputs.

## Table of contents

- [What it supports](#what-it-supports)
- [Quick start: run the Python helper](#quick-start-run-the-python-helper)
- [Install](#install)
- [Repository layout](#repository-layout)
- [Statistical and product boundaries](#statistical-and-product-boundaries)
- [Privacy and security](#privacy-and-security)
- [Contributing](#contributing)
- [Citing this project](#citing-this-project)
- [License and trademark](#license-and-trademark)
- [More Kaamchor skills](#more-kaamchor-skills)
- [Who builds this](#who-builds-this)

## What it supports

The bundled Python companion (`scripts/analyze.py`) supports:

- Data inventory and missing/duplicate counts
- Descriptive summaries and category frequencies
- Crosstabs with Pearson chi-square and Cramér’s V
- Independent t-tests: Welch and pooled rows plus mean-centered Levene; paired t-tests
- Classical/Welch one-way ANOVA; Tukey-Kramer and Games-Howell comparisons
- Mann-Whitney, Wilcoxon, Kruskal-Wallis and 2x2 Fisher exact
- Two-way ANOVA and common-slope ANCOVA (Type II/III sum contrasts)
- One-factor repeated ANOVA with Mauchly, GG and HF corrections
- Correlation/covariance PCA, optional orthogonal varimax (not factor analysis)
- Audited recode/range/dummy preparation with source preservation
- Pearson and Spearman correlations
- Ordinary least-squares (OLS) linear regression
- Binary logistic regression
- Cronbach’s alpha

Presentation layers (wrapping the same computed results): SPSS-style formatted tables (`--format text|markdown`), charts (`--plots-dir`), and a one-command Markdown/HTML report with interpretation, limitations and equivalent SPSS syntax (`scripts/spss_report.py`). See [`docs/sample-output.txt`](docs/sample-output.txt).

Input formats: CSV, TSV, Excel (`.xlsx`/`.xls`, depending on the installed engine), and SPSS `.sav` (with `pyreadstat`). Regression predictors in the helper must be numeric; binary logistic outcomes must be coded 0/1.

## Quick start: run the Python helper

Requires Python 3.10 or newer (tested with Python 3.11 and 3.13) and pip.

```bash
git clone https://github.com/Kaamchor-Solutions/SPSS-Simulator-Skills.git
cd SPSS-Simulator-Skills
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r scripts/requirements.txt
```

Create `request.json`:

```json
{
  "file": "examples/demo.csv",
  "action": "describe",
  "variables": ["score", "age"]
}
```

Run the analysis:

```bash
python scripts/analyze.py --config request.json --output results.json
```

`examples/demo.csv` is fabricated solely to demonstrate the interface; it is not research data. Runnable request files for supported procedures are in [`examples/`](examples/) (`describe-request.json`, `anova-request.json`, and so on); more context is in [`docs/getting-started.md`](docs/getting-started.md) and [`references/portable-runtime.md`](references/portable-runtime.md). Inferential procedures report exclusions in `data_audit`; describe and frequencies instead report per-variable missing counts.

Run the unit tests to verify your environment:

```bash
python -m pip install pytest
python -m pytest -v
```

## Install

Pick one route. Each one installs only the skill's own files (no tests, no CI), in a folder named `spss-simulator`.

### Option 1: download the release zip

Each [release](https://github.com/Kaamchor-Solutions/SPSS-Simulator-Skills/releases) has `spss-simulator.zip`. It holds one folder, `spss-simulator/`, with `SKILL.md`, `protocols/`, `references/`, `scripts/`, `templates/` and the fabricated `examples/`. Unzip it into your agent's skills folder from the table below, or upload it where your assistant accepts a skill zip.

```sh
# Claude Code, personal scope
unzip spss-simulator.zip -d ~/.claude/skills/
```

To build the same zip from a checkout: `python scripts/build_archive.py` (it writes `dist/spss-simulator.zip`).

### Option 2: Claude Code plugin marketplace

```text
/plugin marketplace add Kaamchor-Solutions/agent-skills
/plugin install spss-simulator@kaamchor
```

The marketplace lives in [Kaamchor-Solutions/agent-skills](https://github.com/Kaamchor-Solutions/agent-skills), the index of every Kaamchor skill. It becomes available when that repository is public.

### Where the folder goes

| Harness | Personal folder | Project folder |
| --- | --- | --- |
| Claude Code | `~/.claude/skills/spss-simulator/` | `.claude/skills/spss-simulator/` |
| OpenCode | `~/.config/opencode/skills/spss-simulator/` (also reads `~/.claude/skills/` and `~/.agents/skills/`) | `.opencode/skills/spss-simulator/` |
| Kilo Code | `~/.kilo/skills/spss-simulator/` (also reads `~/.agents/skills/`) | `.kilo/skills/spss-simulator/` |
| Codex CLI | `~/.agents/skills/spss-simulator/` | `.agents/skills/spss-simulator/` |
| Gemini CLI | `~/.gemini/skills/spss-simulator/` or `~/.agents/skills/spss-simulator/` | `.gemini/skills/spss-simulator/` |

Then start the harness and type `/spss-simulator` (Claude Code) or ask for "the spss-simulator skill" by name.

The skill alone cannot compute results. Install the Python helper's requirements in the environment your agent runs, from inside the skill folder:

```sh
python -m pip install -r ~/.claude/skills/spss-simulator/scripts/requirements.txt
```

### Chat apps without skills

Upload `SKILL.md` with the `protocols/`, `references/` and `scripts/` folders where your platform accepts instructions and files, or provide the relevant part of [`references/procedure-guide.md`](references/procedure-guide.md) when the platform does not load linked files. A standalone `SKILL.md` cannot read missing protocol files.

- Upload a data file only through the platform's supported, authorized file workflow. If the platform cannot run code, ask the assistant to generate runnable syntax or code instead of claiming analysis was executed.
- Confirm variable labels, missing-value codes, group definitions, data design, and any transformations before relying on results.

The precise import steps differ by platform. This repository does not promise compatibility with every vendor's "skill" format. Step-by-step instructions for each harness, rules-file fallbacks (`AGENTS.md`), a generic recipe for any other harness or LLM, and troubleshooting are in [`docs/installation.md`](docs/installation.md).

## Repository layout

```text
.
├── SKILL.md                      # LLM skill instructions (upload or paste into an AI platform)
├── scripts/                      # analyze.py, spss_format.py, spss_plots.py, spss_report.py, build_archive.py
│   ├── analyze.py                # Deterministic Python companion (JSON in → JSON out)
│   └── requirements.txt
├── docs/                         # Installation; getting started; methods and limitations
├── references/                   # Procedure guide and portable-runtime notes
├── examples/                     # Fabricated demo data and sample requests
├── templates/                    # Reusable analysis-report templates
├── protocols/                    # On-demand procedure contracts
├── tests/                        # pytest + unittest regression and parity fixtures
├── .github/                      # Issue/PR templates and CI workflow
├── CHANGELOG.md
├── CITATION.cff
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── LICENSE
├── README.md
├── SECURITY.md
└── skill-manifest.txt            # Files that go into the release zip
```

## Statistical and product boundaries

This project is a transparent starter tool, not a full SPSS clone, a substitute for a statistician, or a guarantee of scientifically appropriate results. The companion does not currently implement survey weights, filters, split-file state, user-defined SPSS missing values/value labels, multiple imputation, robust/clustered standard errors, exact rank inference with ties/zeros, rank post-hoc families, mixed models, survival analysis, or broad SPSS syntax execution. See [`docs/methods-and-limitations.md`](docs/methods-and-limitations.md).

The project does not establish causality, guarantee assumptions, or automatically infer the correct meaning of coded variables. Review the study design and analysis choices. Output may differ from IBM SPSS because procedures, options, defaults, versions, missing-data rules, and rounding differ.

## Privacy and security

Do not commit private datasets, credentials, identifying information, or analysis outputs containing sensitive data. The helper processes a file supplied by the user and writes summary JSON; it does not intentionally send data over the network. LLM platforms may process uploaded files under their own terms—review those terms and obtain authorization before uploading sensitive data. See [`SECURITY.md`](SECURITY.md).

## Contributing

Issues and pull requests are welcome. Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) first. Report vulnerabilities privately using the repository owner’s GitHub Security Advisories if enabled; see [`SECURITY.md`](SECURITY.md).

## Citing this project

If you use this software in research or reporting, please cite it using the metadata in [`CITATION.cff`](CITATION.cff). Citation formats can be validated or exported with [cffconvert](https://github.com/citation-file-format/cffconvert).

## License and trademark

This project is released under the [MIT License](LICENSE). “IBM” and “SPSS” are trademarks of their respective owners. This independent project is not affiliated with or endorsed by IBM.

## Validation and result status

Variable selections must be non-empty lists of distinct column names. Crosstab variables must be different. Numeric infinity values are rejected in requested columns (all columns for inventory), not silently treated as usable cases; explicitly correct or recode them first. No automatic recoding is performed.

Inspect `valid` before interpretation. Undefined inference (constant correlation, zero-variance differences/groups/item totals, insufficient crosstab categories) returns `valid: false`, a reason, and no usable test result. Correlation also marks invalid pairs individually. Logistic fits report convergence and are invalid when nonconvergent or separation warnings occur; numerical exceptions exit nonzero. JSON output does not by itself mean valid inference.

Audit counts are overlapping reason/variable incidences, not a disjoint partition. Do not sum exclusions to derive dropped rows. Use `rows_total - rows_used` for a procedure's unique dropped-row total; correlation instead reports each pair's N and dropped count and sets overall `rows_used` to null. ANOVA dropped-group `count` is the group's original row count; `usable_n` is its numeric, nonmissing outcome count. Describe and frequencies have per-variable missing counts rather than `data_audit`.

## Validation scope

Local library and edge-case tests are included. Published UCLA SPSS Duncan data verify only classical one-way ANOVA SS/df/F within printed rounding; no licensed SPSS was run. All other procedures, including new advanced models, are not SPSS-parity-verified. Read [protocols/validation-and-parity.md](protocols/validation-and-parity.md) and [tests/fixtures/parity.json](tests/fixtures/parity.json).

## More Kaamchor skills

[Kaamchor-Solutions/agent-skills](https://github.com/Kaamchor-Solutions/agent-skills) is the index of every Kaamchor skill: smaller skills for meeting notes, briefs, workflows and presentations, plus the [Power BI-Style Analysis Helper](https://github.com/Kaamchor-Solutions/PowerBI-Simulator-Skills) and [System Design Coach](https://github.com/Kaamchor-Solutions/System-Design-Coach).

## Who builds this

Built by [Kaamchor](https://bekaamchor.com/?utm_source=github&utm_medium=readme&utm_campaign=SPSS-Simulator-Skills),
a small team that connects the tools a business already uses to AI, with a person keeping the
final say. If this looks like a problem you have,
[book a free 30-minute call](https://bekaamchor.com/contact?utm_source=github&utm_medium=readme&utm_campaign=SPSS-Simulator-Skills)
or write to [hello@bekaamchor.com](mailto:hello@bekaamchor.com).
More: [demos](https://github.com/Kaamchor-Solutions/demos) ·
[all Kaamchor repos](https://github.com/Kaamchor-Solutions).
