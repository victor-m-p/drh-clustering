# Shared by the relations models (1_lca.Rmd, 4_mirt.Rmd, 5_ising.Rmd): the data, question order, colours, and the
# cache for fitted models. Sourced at the top of each document; run from inside relations/.

library(tidyverse)

# The relations sample (preprocessing/6_relations_data.py: both parents "Yes", at most 9 of the 36 child questions
# missing; no filter on region, time or source), for the polls asked for ("group", "text"). Returns
# - answers: one row per entry, entry_id + one column per question (0 = No, 1 = Yes, NA = missing)
# - entries: one row per entry, same order (poll, name, years, Abrahamic, expert)
# - questions: one row per column of answers, with the share "Yes" and the number of answers on the rarer side
read_relations_data <- function(polls) {
  answers <- read_csv("../data/preprocessed/relations_answers.csv", show_col_types = FALSE)
  entries <- read_csv("../data/preprocessed/relations_entries.csv", show_col_types = FALSE)
  questions <- read_csv("../data/preprocessed/relations_questions.csv", show_col_types = FALSE)
  stopifnot(identical(names(answers)[-1], questions$column), identical(answers$entry_id, entries$entry_id))

  keep <- entries$poll %in% polls
  answers <- answers[keep, ]
  entries <- entries[keep, ]

  yes <- unname(colSums(answers[-1] == 1, na.rm = TRUE))
  no <- unname(colSums(answers[-1] == 0, na.rm = TRUE))
  questions <- mutate(questions, share_yes = round(yes / (yes + no), 3), minority = pmin(yes, no))
  stopifnot(all(questions$minority > 0))  # no question is constant

  list(answers = answers, entries = entries, questions = questions)
}

# questions in topic order (rows of the package profiles in 1_lca.Rmd and the MIRT loadings)
topic_order <- c(
  "murder coreligionists", "murder other religions", "murder other polities", "non-lethal fighting",
  "prosocial norm adherence", "lying", "honouring oaths", "property crimes", "economic fairness", "gossiping",
  "laziness", "shirking risk", "disrespecting elders", "sex", "ritual observance", "performance of rituals", "taboos",
  "personal hygiene", "sorcery", "conversion non-religionists", "knowledge this world", "causal efficacy the world",
  "indirect causal efficacy the world", "communicates with living", "is unquestionably good", "positive emotion",
  "negative emotion", "is anthropomorphic", "possesses hunger", "is sky deity", "is chthonic",
  "permissible to worship other god?", "is monarch fused", "is monarch manifestation", "is kin to elites",
  "other elite loyalty")

# Colours: the same in all figures of the project (as in temporal/common.R; see there)
ink <- "#2b2a28"
grey_dark <- "#52514e"
grey_mid <- "#a3a29b"
grey_light <- "#e1e0d9"
blue <- "#0072B2"
red <- "#CC3311"
green <- "#009E73"
purple <- "#8a63d2"  # Abrahamic
package_colors <- c(S3A = blue, S3B = green, S3C = red)  # as in 3_lca_time.py

# fitted models ----------------------------------------------------------------------------------------------------

# fits/<model>/ holds the saved fits of one document. It is tied to the data the fits were made from (...: one or more
# data frames; md5 of each, written as csv, in fits/<model>/input.md5): when the data change (e.g. a new DRH release),
# the saved fits are deleted, so they are refitted. Changes to a model itself (settings, priors) are not detected:
# delete its folder to refit.
fits_dir <- function(model, ...) {
  dir <- file.path("fits", model)
  dir.create(dir, recursive = TRUE, showWarnings = FALSE)
  stamp <- file.path(dir, "input.md5")
  md5 <- map_chr(list(...), function(data) {
    file <- tempfile(fileext = ".csv")
    write_csv(data, file, na = "")
    unname(tools::md5sum(file))
  })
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
