"""Generate notebooks/01..07 as thin, readable front-ends to the src/ modules.

The logic lives in src/ (one place, tested by run_all.py); notebooks show the steps,
tables and charts for judges. Re-run after changing a module's outputs:
    python tools/make_notebooks.py
"""
from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
SETUP = ("import sys, json\nfrom pathlib import Path\nROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\n"
         "sys.path.insert(0, str(ROOT))\nimport pandas as pd\nfrom IPython.display import Image, Markdown, display\n"
         "from src import config\npd.set_option('display.max_columns', 40)")
FIG = "display(Image(filename=str(config.FIGURES / '{}.png')))"

NB = {
    "01_audit": ("M1 Data audit and clean panel", "src/m1_panel.py",
                 ["from src import m1_panel\naudit = m1_panel.build()\n{k: {x: v[x] for x in ('raw_rows','aggregate_rows_removed','placeholder_or_empty_rows_removed','countries','over_100_flags')} for k, v in audit['files'].items()}",
                  "display(Markdown((config.DOCS / 'datasheet.md').read_text()))",
                  "pd.read_csv(config.PROCESSED / 'coverage.csv', index_col=0).mean().sort_values().to_frame('coverage')"]),
    "02_ledger": ("M2 Learning waste ledger", "src/m2_ledger.py",
                  ["from src import m2_ledger\nled = m2_ledger.build()\nled.nlargest(15, 'waste_usd_annual')[['entity','eyrs','lays','lost_years','waste_share','waste_usd_annual','waste_usd_cohort']]",
                   FIG.format("m2_access_vs_learning"), FIG.format("m2_ledger_top15")]),
    "03_retention": ("M3 Retention and gender", "src/m3_retention.py",
                     ["from src import m3_retention\nret = m3_retention.build()\nret.nlargest(15, 'transition_gap')[['entity','transition_gap_f','transition_gap_m','gpi_secondary','oos_rate','oos_female_share']]",
                      FIG.format("m3_retention_cliff")]),
    "04_model": ("M4 Predictive model: who misses 2030", "src/m4_forecast.py",
                 ["from src import m4_forecast\nfc = m4_forecast.build()\njson.loads((config.PROCESSED / 'model_eval.json').read_text())",
                  "fc['status'].value_counts()", FIG.format("m4_who_misses_2030"), FIG.format("m4_shap_drivers"),
                  "display(Markdown((config.DOCS / 'model_card.md').read_text()))"]),
    "05_typology": ("M5 Typology: four kinds of countries, four fixes", "src/m5_typology.py",
                    ["from src import m5_typology\nty = m5_typology.build()\nty['type'].value_counts()",
                     FIG.format("m5_typology"), "ty.groupby('type')['entity'].apply(lambda s: ', '.join(s.dropna().head(12)))"]),
    "06_econ": ("M7 Economic cost (HCI framework)", "src/m7_econ.py",
                ["from src import m7_econ\nec = m7_econ.build()\nec.nlargest(15, 'future_gdp_at_stake_usd')", FIG.format("m7_econ_cost")]),
    "08_roi": ("M10 Learning return on investment", "src/m10_roi.py",
                ["from src import m10_roi\nroi = m10_roi.build()\nroi.query('incomelevelname in @m10_roi.LMIC').sort_values('bau_cost_per_lays')[['entity','cost_per_student_year','learning_per_school_year','bau_cost_per_lays','best_buy_multiple','type']]", FIG.format("m10_cost_per_lays"), "display(Markdown((config.DOCS / 'evidence.md').read_text()))"]),
    "07_verify": ("M6 Certified targeting and claim check", "src/m6_certify.py",
                  ["from src import m6_certify, metrics\nres = m6_certify.build()\nres[['entity','status','score','point_rank','best_rank','worst_rank','access_imputed']].head(25)",
                   FIG.format("m6_certified_rank"), "display(Markdown((config.DOCS / 'proof_report.md').read_text()))",
                   "metrics.write_tex()\npd.DataFrame(json.loads((config.RESULTS / 'metrics.json').read_text()))[['name','display','source','method']]"]),
}

for name, (title, mod, cells) in NB.items():
    nb = nbf.v4.new_notebook()
    nb.cells = [nbf.v4.new_markdown_cell(f"# {title}\n\nLogic lives in `{mod}`; this notebook runs it and shows the outputs. "
                                         "Run notebooks in order 01 to 07 (each reads the previous outputs)."),
                nbf.v4.new_code_cell(SETUP)] + [nbf.v4.new_code_cell(c) for c in cells]
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    nbf.write(nb, ROOT / "notebooks" / f"{name}.ipynb")
    print("wrote", name)
