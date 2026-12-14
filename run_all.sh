#!/usr/bin/env bash
# Run the pipeline from the DRH tables to the figures, or one part of it:
#
#   ./run_all.sh                 everything (preprocessing, temporal, relations)
#   ./run_all.sh preprocessing   only data/preprocessed/ and preprocessing/tables/
#   ./run_all.sh temporal        only the temporal models (needs the preprocessing)
#   ./run_all.sh relations       only the relations models (needs the preprocessing)
#
# Python runs in the conda env "drhcluster" (environment.yml); the R packages are listed in README.md.
# Model fits are saved (temporal/fits/, relations/fits/) and only redone when their data change, so a rerun on
# unchanged data takes minutes; on new data the temporal models take several hours. Output of each step goes to
# logs/<step>.log.

set -euo pipefail
cd "$(dirname "$0")"
part="${1:-all}"
mkdir -p logs

py() { conda run --no-capture-output -n drhcluster python "$@"; }
# rmarkdown needs pandoc: use one on the PATH (or RStudio's), else the one in the conda env
if ! command -v pandoc > /dev/null && [ -z "${RSTUDIO_PANDOC:-}" ]; then
  export RSTUDIO_PANDOC="$(conda run -n drhcluster sh -c 'dirname "$(command -v pandoc)"')"
fi
step() {  # step <folder> <file> [args]: run one script or document inside its folder, log to logs/
  local dir="$1" file="$2"; shift 2
  local log="logs/${dir}_${file%.*}.log"
  echo "$(date +%H:%M:%S)  $dir/$file"
  case "$file" in
    *.py)  (cd "$dir" && py "$file" "$@") > "$log" 2>&1 ;;
    *.Rmd) (cd "$dir" && Rscript -e "rmarkdown::render('$file', quiet = TRUE)") > "$log" 2>&1 ;;
  esac || { echo "failed: see $log"; tail -20 "$log"; exit 1; }
}

preprocessing() {
  # unzip the DRH tables once (the zip is tracked, the csv files are not)
  if [ ! -f data/sccsrv3/answerset.csv ]; then unzip -oq data/sccsrv3/drh_tables.zip -d data/sccsrv3; fi
  step preprocessing 1_curate_answers.py
  step preprocessing 2_curate_covariates.py
  step preprocessing 3_code_traditions.py
  step preprocessing 4_model_data.py
  step preprocessing 5_relations_sample.py
  step preprocessing 6_table_questions.py
  step preprocessing 7_tradition_sheets.py
}

temporal() {
  step temporal 1_sample.py
  step temporal 2_main.Rmd
  step temporal 3_abrahamic.Rmd
  step temporal 4_texts.Rmd
  step temporal 5_figures.Rmd
  step temporal 6_numbers.Rmd
}

relations() {
  step relations 1_lca.Rmd
  step relations 2_lca_profiles.py
  step relations 3_lca_time.py 3
  step relations 4_mirt.Rmd
  step relations 5_ising.Rmd
}

case "$part" in
  preprocessing) preprocessing ;;
  temporal) temporal ;;
  relations) relations ;;
  all) preprocessing; temporal; relations ;;
  *) echo "usage: ./run_all.sh [preprocessing|temporal|relations|all]"; exit 1 ;;
esac
echo "$(date +%H:%M:%S)  done"
