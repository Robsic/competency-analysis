# Competency Analysis

This Python project combines instructors’ Bloom’s Revised Taxonomy classifications with student transcripts to construct competency profiles for Computer Engineering. It calculates profile similarities and generates bar and radar charts. The project began as a Computer Engineering undergraduate graduation project.

## Authors and citation

Levi Medeiros Magny, Giovani Bernardes Vitor, Rodrigo Aparecido da S. Braga, Ana Carolina O. Santos, Jáder Felipe Silva Duarte, and Luiz F. Pugliese. *Robsic/competency-analysis* (2024). [Archived code revision 99f31c9f5e94](https://github.com/Robsic/competency-analysis/commit/99f31c9f5e94f067c3c78d36f31f104934a347e9).

Associated manuscript: *A Computational Approach to Constructing Competency Profiles in Engineering Using Bloom's Revised Taxonomy*.

This repository contains the processing code. The instructor questionnaire and its backend are maintained separately. [Data collection interface source](https://github.com/Levi-Magny/Analise-Competencias) · [API source](https://github.com/Levi-Magny/Analise-Competencias-API)

## Installation

Use Python 3.11 and a Java runtime available on the system path for PDF extraction with tabula-py. Run the commands from the repository root. The following example uses a POSIX shell.

```bash
git clone https://github.com/Robsic/competency-analysis.git
cd competency-analysis
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
java -version
```

In Windows PowerShell, use `py -3.11 -m venv .venv` and activate with `.\.venv\Scripts\Activate.ps1`.

## Prepare the inputs

1. Place a local instructor export in `src/Data/all_data.json`. The processing code reads the collections `blooms`, `materias`, `docentes` and `competencias`. The default execution reads this file even though the startup message mentions an API.
2. Place compatible student transcript PDFs in `src/History/`. The extractor expects the academic system’s table layout. Set the `pdf_path` list in `src/main.py` to the actual files. For a portable path, use an entry such as `str(current_path / "History" / "student_1.pdf")`.
3. The curriculum workbook is included at `src/Utils/Mapeamento-Disciplinas.xlsx`. In the archived revision, `get_subject_by_semester()` in `src/Utils/general.py` uses an absolute Windows path. Add `from pathlib import Path` and set its local `file_path` to `Path(__file__).with_name("Mapeamento-Disciplinas.xlsx")` to read the bundled workbook.
4. Create `src/Img/` for the output charts. The instructor export and student transcripts are separate inputs and are absent from the code archive.

## Run the analysis

Set `pefil` in `src/main.py` to `Profile.IDEAL`, `Profile.HARDWARE` or `Profile.SOFTWARE`. The default is Ideal. Run once for each desired reference profile.

```bash
python src/main.py
```

The program prints similarities in transcript-list order and writes the radar chart to `src/Img/TESTE__Alunos_Ideal.html` and the bar chart to `src/Img/TESTE_bar_Alunos_Ideal.html`. The archived script prints “Similaridade Aluno 1” on every iteration and uses the same output filenames for all profiles. Save the charts under profile-specific names before the next run to preserve each result.

## Tests

```bash
python -m pytest Tests
```

The tests cover Bloom matrix weights, grade normalization, Euclidean distance, name matching and curriculum workbook loading. On Linux and macOS, the workbook test in `Tests/test_gen_functions.py` uses a Windows path separator. Set its local `file_path` to `Path(__file__).parent / "auxfiles" / "aux_sheet.xlsx"` to load the bundled fixture.

## Interpreting a run

The similarity in `src/Processing/ProfileFactor.py` is one minus the ratio of two Euclidean distances. The numerator compares the student with the selected reference. The denominator compares the baseline student with that reference. The code computes these distances before filtering axes for display. Grade normalization samples 30 random values, so results may vary between runs.

The archived revision documents the implementation examined for the manuscript. The full-precision vectors and baseline distances used for Table 6 have not been recovered. Reproducing that table would require the matching inputs and normalization values from the original run.
