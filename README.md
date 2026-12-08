# Competency Analysis

This Python project combines instructors’ Bloom’s Revised Taxonomy classifications with student transcripts to construct competency profiles for Computer Engineering. It calculates profile similarities and generates bar and radar charts. The project began as a Computer Engineering undergraduate graduation project.

## Authors and citation

Levi Medeiros Magny, Giovani Bernardes Vitor, Rodrigo Aparecido da S. Braga, Ana Carolina O. Santos, Jáder Felipe Silva Duarte, and Luiz F. Pugliese. *Robsic/competency-analysis* (2024). [Archived code revision cc5a4d0afb43](https://github.com/Robsic/competency-analysis/commit/cc5a4d0afb43ad61cf0dfe47e7c10c55fc4ca646).

The method of the revised manuscript is implemented from [commit 6e71049](https://github.com/Robsic/competency-analysis/commit/6e710491a15dea74b61f154cb51e26d4a2d2b206) onward. The archived revision cc5a4d0 documents the earlier implementation.

Associated manuscript: *A Computational Approach to Constructing Competency Profiles in Engineering Using Bloom's Revised Taxonomy*.

This repository contains the processing code. The instructor questionnaire and its backend are maintained separately. [Data collection interface source](https://github.com/Levi-Magny/Analise-Competencias/tree/ec0be36d40ef1a7977dd2bbbe1b558612643540d) · [API source](https://github.com/Levi-Magny/Analise-Competencias-API/tree/b17023647df1843b1198c48e9be86b8547549ae4)

## Installation

Use Python 3.11 and Poppler with the `pdftotext` executable on the system path for SIGAA transcript extraction. Run the commands from the repository root. The following example uses a POSIX shell.

```bash
git clone https://github.com/Robsic/competency-analysis.git
cd competency-analysis
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
pdftotext -v
```

In Windows PowerShell, use `py -3.11 -m venv .venv` and activate with `.\.venv\Scripts\Activate.ps1`.

## Prepare the inputs

1. Place a local instructor export in `src/Data/all_data.json`. The processing code reads the collections `blooms`, `materias`, `docentes` and `competencias`. The default execution reads this file locally.
2. Place compatible student transcript PDFs in `src/History/`. The extractor expects the academic system’s table layout. Without arguments, `src/main.py` reads every PDF in that folder in alphabetical order; pass the paths on the command line to fix the order of Students 1, 2, …
3. The curriculum workbook is read from `src/Utils/Mapeamento-Disciplinas.xlsx`. The program creates the output directories. Student transcripts and the instructor export are separate inputs.

## Method implemented (manuscript V4)

The code follows Sections 4.2–4.5 of the revised manuscript.

- **Passing grades.** The reader takes the final average and official status from the same SIGAA course row. It accepts APR (aprovado por média, passed by average) and APRN (aprovado por nota mínima, passed by minimum grade after a grade substitution) with a numeric final average from 6 through 10 inclusive. Failed attempts, enrolments, withdrawals, missing averages and rows without a course identifier are excluded. A course is taken again only after failed attempts, so the failed attempts are discarded and the single passing record is used; a transcript with two passing records for the same course is rejected as inconsistent. A course without a recorded pass contributes no node, Bloom weight or substitute grade.
- **Normalization (Eq. 1).** `eta = (grade - 6) / 4`, deterministic. A grade of 6 is an observed node with value zero. The baseline student receives 6.2 (`eta = 0.05`) in every course of the full graph.
- **Instructor records.** Records keep their export order; for a course–competency pair the last stored record supplies the BRT cell.
- **Propagation (Eqs. 3–6).** Nonempty semesters are the layers; edge weights are `1/(m·n)`; the cell weight `b` scales only the value propagated from the previous layer, divided by `b_max`, the largest `b` in the selected graph.
- **Indicator (Eqs. 7–8).** `A_jp` is the sum of the propagated values of a layer and `gamma_j = 0.5 · Σ_p A_jp` (`GAMMA_FACTOR`). The factor cancels in the normalization.
- **Similarity (Eqs. 9–10).** Every vector of a comparison is divided by the largest component of its reference. `phi = 1 − d / MAX`, where `MAX` is the distance between the reference and the baseline. Hardware and Software restrict the reference and the student graph to their course lists; the baseline uses the full graph. Distances use the full vectors; axes are filtered only for charts.
- **Cumulative classification (Table 4, Fig. 8).** `src/Processing/Classification.py`. The ceiling of a competency is the highest cell reported by the responding instructors. Cells of equal weight `1 + i + j` are tied and enter together; the classification is the union of the reached group and all preceding groups; the upper boundary belongs to the band; zero is the scale floor; a missing score is undetermined; thresholds are applied before rounding. A verb that labels two cells (Determine) is listed once per cell.

### Ceiling ties

When two different cells share the largest region weight (for example Use (3, 2) and Integrate (2, 3), both 42), the ceiling is the cell in the highest cognitive process category indicated by the instructors, because the lower categories are contained in it under the cumulative rule (manuscript Section 4.3). Every such tie is reported in `classificacao_cumulativa.csv` and `execucao.json`.

## Run the analysis

```bash
python src/main.py                                  # every PDF in src/History, all profiles
python src/main.py src/History/a.pdf src/History/b.pdf   # explicit order: Student 1, 2, ...
python src/main.py --perfis IDEAL                   # selected profiles
```

One run computes the Ideal, Hardware and Software comparisons and writes, in `src/Output/`:

- `similaridade.csv`: `d`, `MAX` and `phi` in full precision for each student and profile;
- `vetores.csv`: raw and normalized student, reference and baseline vectors, and the reference scale;
- `classificacao_cumulativa.csv`: ceiling, `W_R`, score, band, margin to the boundary, tied group reached and cumulative set for every student–competency pair (Ideal scale);
- `execucao.json`: SHA-256 of the instructor export, workbook and transcripts, software versions, rules and ceiling ties.

Charts are written to `src/Img/radar_<PROFILE>.html` and `src/Img/barras_<PROFILE>.html`. Tables and charts come from the same run. Outputs contain participant data and are ignored by git.

## Tests

```bash
python -m pytest Tests
```

`Tests/test_metodologia_v4.py` reproduces the worked example of Section 4.5 (sum 3.523, `gamma` 1.762, normalized score 0.493, `phi` 0.467) and checks the cumulative rule: Table 4, band boundaries, ties, the scale floor, missing scores, repeated verbs, the last instructor record and ceiling ties. The other tests cover the transcript rule, Bloom matrix weights, normalization, Euclidean distance, name matching and workbook loading.

## Relation to the archived revision

The revision cited in the manuscript (commit cc5a4d0) sampled the normalization range, imputed 0.12 for missing grades, could retain failing grades and used the first instructor record. This version implements the proposed method instead. Results from it are a new analysis and must be reported as such.
