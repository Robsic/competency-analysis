"""Run the competency analysis of the manuscript for all reference profiles in one execution.

Usage (from the repository root):

    python src/main.py                         # every PDF in src/History, all profiles
    python src/main.py a.pdf b.pdf             # explicit transcripts, in this order
    python src/main.py --perfis IDEAL HARDWARE  # selected profiles

Outputs (src/Output/): similarity table, vectors, cumulative classification and run metadata,
plus charts in src/Img/. Tables and charts come from the same run.
"""

import argparse
import csv
import hashlib
import json
import platform
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from Processing.Classification import (
    CEILING_TIES,
    KNOWLEDGE,
    PROCESS,
    VERBS,
    ceiling_by_competency,
    classify,
    region_weight,
)
from Processing.Plot import bar_plot, spider_plot
from Processing.Processing import Profile, get_data_from_stuprofile, last_instructor_records
from Processing.ProfileFactor import compare_student, filter_valid_competences
from Utils.general import norm_grade

current_path = Path(__file__).parent
DATA_FILE = Path("src/Data/all_data.json")
WORKBOOK = current_path / "Utils" / "Mapeamento-Disciplinas.xlsx"


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("historicos", nargs="*", type=Path,
                        help="Transcript PDFs, in the order Student 1, 2, ...")
    parser.add_argument("--perfis", nargs="+", default=["IDEAL", "HARDWARE", "SOFTWARE"],
                        choices=[p.value for p in Profile if p != Profile.MEDIAN])
    parser.add_argument("--saida", type=Path, default=current_path / "Output")
    return parser.parse_args()


def write_csv(path: Path, rows: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    pdf_path = args.historicos or sorted((current_path / "History").glob("*.pdf"))
    if not pdf_path:
        raise SystemExit("No transcript found. Pass the PDF paths or place them in src/History/.")
    args.saida.mkdir(parents=True, exist_ok=True)
    (current_path / "Img").mkdir(exist_ok=True)

    print("Lendo registros docentes do arquivo JSON...")
    data_base, competencias = get_data_from_stuprofile()
    alunos = [f"Aluno {n}" for n in range(1, len(pdf_path) + 1)]
    for nome, path in zip(alunos, pdf_path):
        print(f"{nome}: {Path(path).name}")

    similaridade, vetores, comparacoes = [], [], {}
    for perfil_nome in args.perfis:
        perfil = Profile(perfil_nome)
        resultados = [compare_student(p, data_base, competencias, perfil) for p in pdf_path]
        comparacoes[perfil] = resultados
        for nome, path, c in zip(alunos, pdf_path, resultados):
            similaridade.append({
                "aluno": nome, "historico": Path(path).name, "perfil": perfil_nome,
                "d": repr(c.d), "MAX": repr(c.MAX), "phi": repr(c.phi),
                "phi_percent_2casas": f"{100 * c.phi:.2f}",
            })
            print(f"Similaridade {nome} x {perfil_nome}: {100 * c.phi:.2f}%")
        ref = resultados[0]
        for k, (cid, col) in enumerate(zip(ref.competency_ids, ref.columns)):
            linha = {"perfil": perfil_nome, "competencia_id": cid, "competencia": col,
                     "escala_max_referencia": repr(ref.scale),
                     "referencia_bruto": repr(ref.reference_raw[k]),
                     "referencia": repr(ref.reference[k]),
                     "linha_de_base_bruto": repr(ref.baseline_raw[k]),
                     "linha_de_base": repr(ref.baseline[k])}
            for nome, c in zip(alunos, resultados):
                linha[f"{nome}_bruto"] = repr(c.student_raw[k])
                linha[f"{nome}"] = repr(c.student[k])
            vetores.append(linha)

        # Charts from the same run; distances above used the full vectors.
        param, _, cols = filter_valid_competences(ref.reference, ref.student, ref.columns)
        series = [filter_valid_competences(ref.reference, c.student, ref.columns)[1]
                  for c in resultados]
        rotulos = [*alunos, f"Referência {perfil_nome}"]
        spider_plot(cols, rotulos, [*series, param],
                    file_name=str(current_path / "Img" / f"radar_{perfil_nome}.html"))
        bar_plot(cols, rotulos, [*series, param],
                 file_name=str(current_path / "Img" / f"barras_{perfil_nome}.html"))

    write_csv(args.saida / "similaridade.csv", similaridade)
    write_csv(args.saida / "vetores.csv", vetores)

    # Cumulative classification (Fig. 8) on the common Ideal scale.
    classificacao = []
    if Profile.IDEAL in comparacoes:
        tetos = ceiling_by_competency(last_instructor_records(data_base))
        ideal = comparacoes[Profile.IDEAL]
        for k, (cid, col) in enumerate(zip(ideal[0].competency_ids, ideal[0].columns)):
            teto = tetos.get(cid)
            for nome, c in zip(alunos, ideal):
                if teto is None:
                    classificacao.append({"aluno": nome, "competencia_id": cid, "competencia": col,
                                          "teto": "", "status": "sem registro docente"})
                    continue
                r = classify(c.student[k], teto)
                classificacao.append({
                    "aluno": nome, "competencia_id": cid, "competencia": col,
                    "teto": f"{VERBS[teto]} ({PROCESS[teto[1]]}/{KNOWLEDGE[teto[0]]}) {teto}",
                    "W_R": region_weight(teto), "s": repr(r.score),
                    "s_W_R": "" if r.score is None else repr(r.score * r.region_weight),
                    "faixa": "" if r.lower is None else f"({r.lower},{r.upper}]",
                    "margem_ate_limite": "" if r.margin is None else f"{r.margin:.4f}",
                    "grupo_empatado_alcancado": ", ".join(r.group_verbs),
                    "conjunto_cumulativo": ", ".join(r.cumulative_verbs),
                    "status": r.status,
                    "teto_empatado_com": "; ".join(
                        f"{VERBS[c]} {c}" for c in sorted(CEILING_TIES.get(cid, ())) if c != teto),
                })
        write_csv(args.saida / "classificacao_cumulativa.csv", classificacao)

    metadados = {
        "executado_em": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(), "pandas": pd.__version__, "numpy": np.__version__,
        "registros_docentes": {"arquivo": str(DATA_FILE), "sha256": sha256(DATA_FILE),
                               "registros": int(len(data_base)),
                               "pares_disciplina_competencia": int(len(last_instructor_records(data_base)))},
        "mapeamento_curricular_sha256": sha256(WORKBOOK),
        "historicos": [{"aluno": n, "arquivo": Path(p).name, "sha256": sha256(p)}
                       for n, p in zip(alunos, pdf_path)],
        "regras": {"aprovacao": "APR/APRN com media final 6-10 na mesma linha; reprovacoes anteriores descartadas",
                   "normalizacao": "eta=(x-6)/4", "linha_de_base": {"nota": 6.2, "eta": norm_grade(6.2)},
                   "gamma": "0.5 * soma das camadas", "registro_docente": "ultimo registro do par"},
        "perfis": args.perfis,
        "desempate_teto": "maior categoria de processo cognitivo (Secao 4.3)",
        "tetos_empatados": {str(k): sorted(v) for k, v in CEILING_TIES.items()},
    }
    (args.saida / "execucao.json").write_text(json.dumps(metadados, indent=2, ensure_ascii=False),
                                              encoding="utf-8")
    print(f"Saídas gravadas em {args.saida}")


if __name__ == "__main__":
    main()
