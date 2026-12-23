# Supplementary analytical results — Legal NLP for French


## Contents

- `donnees/corpus_100.jsonl`: 100 analytical study records
- `donnees/codage_resultats.csv`: compact study-level French-results classification (F1–F6), four evaluation-practice codes, supporting source references and coding fields..
- `donnees/evaluation_par_etude.csv`, `donnees/gaps_par_etude.csv`, `donnees/limitations_par_etude.csv`: coding tables supporting the descriptive synthesis.
- `donnees/codebook_gaps.csv`, `donnees/codebook_limitations.csv`: definitions used for themes.
- `reproduce.py`: regenerates `resultats.json`, `resultats_F1_F6.csv`, `resultats_pratiques.csv` and the four figures in `figs/`.
- `figs/`: publication trend, methods over time, task–method matrix and evaluation practices.

## Reproduction

Use Python 3 and install `numpy` and `matplotlib` from `requirements.txt`. From this folder, run:

```bash
python -m pip install -r requirements.txt
python reproduce.py
```
