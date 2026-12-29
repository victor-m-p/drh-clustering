# Supreme high gods and supernatural monitoring in the DRH

Data and code for a planned article on how supreme high gods and supernatural monitoring changed between 3000 BCE
and 1500 CE, and how these features go together, using the Standard Cross-Cultural Sample of Religion (SCCSR.v3) from
the [Database of Religious History](https://religiondatabase.org) (DRH).

There are two analyses:

- **temporal/**: change over time. One Bayesian logistic regression per question (brms), with a separate intercept and
  time slope for each of four world regions and an intercept per expert; extended with an Abrahamic term and with texts.
- **relations/**: how the questions go together. Latent classes ("packages", poLCA), multidimensional item response
  models (mirt) and an Ising network (bgms), on one shared sample of groups.

## Layout

```
run_all.sh            runs the pipeline (all of it, or one part)
data/sccsrv4/         input: pre-release DRH dump of 2026-12-16, not yet the final SCCSR.v4 (drh_tables.zip; unzipped by run_all.sh)
data/sccsrv3/         the SCCSR.v3 tables (drh_tables.zip); only their tags are read, for the Abrahamic coding
data/preprocessed/    everything the preprocessing writes; both analyses read from here
preprocessing/        1_curate_answers.py      answers to the 3 parent and 36 child questions (groups, texts)
                      2_curate_covariates.py   covariates: literacy, social complexity (editorial recode); not used downstream
                      3_code_traditions.py     Abrahamic (Christian, Islamic, Jewish) or not, from the DRH tags
                      4_model_data.py          model_data.csv (one row per answer) and entries.csv (one per entry)
                      5_regression_data.py     the sample of the temporal models (regression_*.csv)
                      6_relations_data.py      the sample of the relations models (relations_*.csv)
                      constants.py             question ids, polls, temporal sample, input folder
                      traditions.py            Abrahamic tags and hand-coded entries for 3_code_traditions.py
temporal/             common.R                 data reader, questions, fitting, and summaries shared by the documents
                      1_sample.py              Figure 1: entries by start year and region
                      2_main.Rmd               main model: region x time, expert intercept
                      3_abrahamic.Rmd          + Abrahamic term
                      4_texts.Rmd              + texts
                      5_figures.Rmd            the paper figures (from results/)
                      6_numbers.Rmd            the numbers in the text and the tables (tables/)
relations/            common.R                 input, question order and model cache shared by the documents below
                      1_lca.Rmd                latent class analysis (packages), 1-8 classes; package profiles
                      3_lca_time.py            packages by start year
                      4_mirt.Rmd               item response models, 1-5 dimensions
                      5_ising.Rmd              Ising network, with and without an Abrahamic node
```

Each folder writes its figures to `fig/` and its tables or derived data to `data/`, `results/` or `tables/`. In
`temporal/`, the model documents write their estimates, diagnostics and curves to `results/` (CSV); the figures and
numbers for the paper are made from these. Model fits are saved in `temporal/fits/` and `relations/fits/` (not
tracked; several GB).

## Running

```
conda env create -f environment.yml   # Python env "drhcluster"
./run_all.sh                          # or: ./run_all.sh preprocessing | temporal | relations
```

R (>= 4.3) with tidyverse, rmarkdown, brms, cmdstanr (and CmdStan), posterior, gridExtra, poLCA, mirt, bgms and
ggrepel. The conda environment includes pandoc, which rmarkdown needs.
Scripts are run from inside their own folder (`run_all.sh` does this). Output of each step is written to `logs/`.

Fitted models are saved and reused. A temporal model is refitted when its data, formula or priors change (brms,
`file_refit = "on_change"`); after changing the sampler settings, delete the fits. A relations model is refitted when
its input file changes; after changing a relations model, delete its folder in `relations/fits/`. With all fits saved, a full run takes a few minutes; fitting everything from scratch takes
several hours (most of it the temporal models and the Ising fits).

## Rerunning on a new DRH release

1. Put the new tables (same files as in `drh_tables.zip`) in a new folder, e.g. `data/sccsrv4/`, and set `DATA_DIR`
   in `preprocessing/constants.py` and the folder in `run_all.sh`. The only other raw tables read are the SCCSR.v3
   tags (`TAGS_V3_DIR`), which the Abrahamic coding uses for every entry tagged in v3 (see `3_code_traditions.py`).
2. Run `./run_all.sh`. Models whose data changed are refitted.
3. Compare with the previous results: `git diff temporal/tables/numbers.csv` shows which numbers in the text change;
   `git diff --stat` on `data/preprocessed/`, `temporal/results/` and the figures shows what else changed. Counts are
   also printed in `logs/` (e.g. `logs/preprocessing_6_relations_data.log` reports the size of the relations sample).

Hand-made inputs to check on a new release: the tag lists and hand-coded entries in `traditions.py`, the
question ids in `constants.py`, and the recode files `literacy_recode.csv` and `social_complexity_recode.csv`.

## Sample and coding, in short

- Polls: Religious Group (v5, v6) and Religious Text (v1.0). Questions: "A supreme high god is present" and "Is
  supernatural monitoring present", and their 16 and 20 child questions. Child questions are only asked when the
  parent is "Yes"; the models use the answers as given.
- Temporal sample: start year from 3000 BCE to 1500 CE, more than half of the land in the world regions Southwest
  Asia, Europe, Africa and East Asia (the models code an entry by its shares of land in the four, rescaled to sum to
  1), no eHRAF or Pulotu entries; entries with both "Yes" and "No" to a question are left out for that question. Two sets of
  child questions are combined ("Yes" if any is "Yes"): murder of out-groups, and elite ties of the high god (also
  fitted one by one, for the SI).
- Relations sample: groups and texts with both parents "Yes" and at most 9 of the 36 child questions unanswered, any
  region and time; conflicting answers count as missing. The models use the groups for now.
