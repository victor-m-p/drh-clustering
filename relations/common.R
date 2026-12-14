# Shared by the relations models (1_lca.Rmd, 4_mirt.Rmd, 5_ising.Rmd): input files, question order, colours, and the
# cache for fitted models. Sourced at the top of each document; run from inside relations/.

library(tidyverse)

# input: the relations sample, from preprocessing/5_relations_sample.py (groups, both parents "Yes", at most 9 of the
# 36 child questions missing; no filter on region, time or source)
input_files <- c(groups = "../data/preprocessed/relations_groups.csv",
                 questions = "../data/preprocessed/relations_questions.csv",
                 entries = "../data/preprocessed/relations_entries.csv")

# questions in topic order (as in the package profiles, 2_lca_profiles.py)
topic_order <- c(
  "murder coreligionists", "murder other religions", "murder other polities", "non-lethal fighting",
  "prosocial norm adherence", "lying", "honouring oaths", "property crimes", "economic fairness", "gossiping",
  "laziness", "shirking risk", "disrespecting elders", "sex", "ritual observance", "performance of rituals", "taboos",
  "personal hygiene", "sorcery", "conversion non-religionists", "knowledge this world", "causal efficacy the world",
  "indirect causal efficacy the world", "communicates with living", "is unquestionably good", "positive emotion",
  "negative emotion", "is anthropomorphic", "possesses hunger", "is sky deity", "is chthonic",
  "permissible to worship other god?", "is monarch fused", "is monarch manifestation", "is kin to elites",
  "other elite loyalty")

package_colors <- c(S3A = "#2a78d6", S3B = "#1baf7a", S3C = "#eb6834")  # as in 3_lca_time.py

# fitted models ----------------------------------------------------------------------------------------------------

# fits/<model>/ holds the saved fits of one document. It is tied to the input files the fits were made from (md5 in
# fits/<model>/input.md5): when an input changes (e.g. a new DRH release), the saved fits are deleted, so they are
# refitted. Changes to a model itself (settings, priors) are not detected: delete its folder to refit.
fits_dir <- function(model, inputs = "groups") {
  dir <- file.path("fits", model)
  dir.create(dir, recursive = TRUE, showWarnings = FALSE)
  stamp <- file.path(dir, "input.md5")
  md5 <- unname(tools::md5sum(input_files[inputs]))
  if (file.exists(stamp) && !identical(readLines(stamp), md5)) {
    message("input changed: deleting the saved fits in ", dir)
    unlink(setdiff(list.files(dir, full.names = TRUE), stamp))
  }
  writeLines(md5, stamp)
  dir
}

# the result of `code`, saved as <dir>/<name>.rds; `code` is evaluated only if that file does not exist
cached <- function(dir, name, code) {
  file <- file.path(dir, paste0(name, ".rds"))
  if (!file.exists(file)) saveRDS(code, file)
  readRDS(file)
}
