# Shared by the temporal documents: the sample, the questions, the model fitting, and summaries and plots used in
# more than one document. Each document sources this file first; run everything from inside temporal/.

library(tidyverse)

# Sample ------------------------------------------------------------------------------------------------------------

model_data_file <- "../data/preprocessed/model_data.csv"  # written by preprocessing/4_model_data.py

regions <- c("Southwest Asia", "Europe", "Africa", "East Asia")
year_min <- -3000  # entries that start from 3000 BCE ...
year_max <- 1500   # ... up to (not including) 1500 CE

# Questions ---------------------------------------------------------------------------------------------------------

parents <- c(monitoring = "supernatural monitoring present", shg = "supreme high god present")

# Child questions are answered only when their parent is "Yes". Some are modelled as one question, "Yes" if any of
# them is "Yes" (an entry that answers only some of them is kept).
grouped_questions <- c(
  "murder other religions"   = "murder out-group",
  "murder other polities"    = "murder out-group",
  "is monarch fused"         = "elite ties",
  "is monarch manifestation" = "elite ties",
  "is kin to elites"         = "elite ties",
  "other elite loyalty"      = "elite ties"
)

# the modelled child questions, in the order of the figures
monitoring_children <- c(
  "murder coreligionists", "murder out-group", "non-lethal fighting", "prosocial norm adherence", "lying",
  "honouring oaths", "property crimes", "economic fairness", "gossiping", "laziness", "shirking risk",
  "disrespecting elders", "sex", "ritual observance", "performance of rituals", "taboos", "personal hygiene",
  "sorcery", "conversion non-religionists"
)
shg_children <- c(
  "knowledge this world", "causal efficacy the world", "indirect causal efficacy the world",
  "communicates with living", "is unquestionably good", "positive emotion", "negative emotion",
  "is anthropomorphic", "possesses hunger", "is sky deity", "is chthonic", "permissible to worship other god?",
  "elite ties"
)
all_questions <- c(parents, monitoring_children, shg_children)  # 34 questions, one model each

# figure panel of a question
question_panel <- function(question) {
  panel <- case_when(
    question %in% parents ~ "parent",
    question %in% monitoring_children ~ "monitoring",
    TRUE ~ "supreme\nhigh god"
  )
  factor(panel, levels = c("parent", "monitoring", "supreme\nhigh god"))
}

# Data --------------------------------------------------------------------------------------------------------------

# All answers of the entries in the sample: the four regions, start year in [year_min, year_max), no eHRAF or Pulotu
# entries, answers as given (no inferred "No"). polls: "group", or c("group", "text").
read_sample <- function(polls) {
  read_csv(model_data_file, show_col_types = FALSE) |>
    filter(
      poll %in% polls,
      world_region %in% regions,
      year_from >= year_min, year_from < year_max,
      is.na(data_source) | (data_source != "eHRAF" & !str_starts(data_source, "Pulotu")),
      !inferred
    ) |>
    mutate(
      region = factor(world_region, levels = regions),
      time = year_from / 1000,  # thousands of years from 0 CE
      text = as.integer(poll == "text")
    )
}

# One answer per entry and modelled question. Conflicting answers (an entry answering both "Yes" and "No", each with
# weight 0.5) are left out; grouped questions are combined.
model_answers <- function(sample) {
  answers <- sample |>
    filter(weight == 1, question_short %in% c(all_questions, names(grouped_questions)))
  stopifnot(!anyDuplicated(answers[c("entry_id", "question_short")]))

  single <- answers |>
    filter(!question_short %in% names(grouped_questions)) |>
    mutate(question = question_short)
  grouped <- answers |>
    filter(question_short %in% names(grouped_questions)) |>
    group_by(question = grouped_questions[question_short],
             entry_id, entry_name, poll, expert, region, year_from, time, text, abrahamic) |>
    summarise(answer_value = max(answer_value), .groups = "drop")  # 1 if any is 1

  result <- bind_rows(single, grouped) |>
    select(question, entry_id, entry_name, poll, expert, region, year_from, time, text, abrahamic, answer_value)
  stopifnot(setequal(unique(result$question), all_questions))
  result
}

# Fitting -----------------------------------------------------------------------------------------------------------

# One Bayesian logistic regression per question, with the same sampler settings in every document. The fit is saved
# as <file>.rds and read back on the next run; brms refits it when the data, formula or priors have changed
# (file_refit = "on_change"). After changing the sampler settings, delete the fits.
fit_question <- function(formula, priors, data, file) {
  brm(formula, data = data, family = bernoulli(), prior = priors,
      chains = 4, iter = 4000, warmup = 2000, seed = 125123, control = list(adapt_delta = 0.99),
      file = file, file_refit = "on_change", refresh = 0, silent = 2)
}

# brms names coefficients without spaces: b_regionSouthwestAsia (intercept), b_regionSouthwestAsia:time (slope)
intercept_names <- paste0("b_region", str_remove_all(regions, " "))
slope_names <- paste0(intercept_names, ":time")

# Convergence of one fit: worst R-hat and effective sample sizes over the coefficients and the expert SD, and the
# number of divergent transitions
diagnose <- function(fit) {
  s <- posterior::summarise_draws(posterior::as_draws_df(fit, variable = "^(b|sd)_", regex = TRUE))
  divergent <- brms::nuts_params(fit) |> filter(Parameter == "divergent__")
  tibble(max_rhat = max(s$rhat), min_ess_bulk = min(s$ess_bulk), min_ess_tail = min(s$ess_tail),
         divergences = sum(divergent$Value))
}

# Posterior mean, 95% interval and P(> 0) of: the region slopes (log-odds per 1,000 years) and their average, the
# expert SD, and optionally one more coefficient (term, e.g. "abrahamic")
summarise_fit <- function(fit, term = NULL) {
  draws <- as.data.frame(fit)  # one row per posterior draw, one column per parameter
  slopes <- as.matrix(draws[, slope_names])
  values <- cbind(rowMeans(slopes), slopes, draws$sd_expert__Intercept)
  parameter <- c(rep("slope", 5), "expert SD")
  region <- c("average", regions, NA)
  if (!is.null(term)) {
    values <- cbind(values, draws[[paste0("b_", term)]])
    parameter <- c(parameter, term)
    region <- c(region, NA)
  }
  tibble(
    parameter, region,
    mean = colMeans(values),
    lower = apply(values, 2, quantile, 0.025),
    upper = apply(values, 2, quantile, 0.975),
    p_positive = colMeans(values > 0)
  )
}

# Curves over time --------------------------------------------------------------------------------------------------

curve_years <- seq(year_min, year_max, by = 50)

# P(yes) per year for a line with intercept a and slope b (one value per posterior draw), averaged over experts: the
# expert intercept is normal(0, sigma), approximated by 25 of its quantiles. Returns the posterior mean and 95%
# interval per year. This puts the curves on the same scale as the observed shares.
probability_curve <- function(a, b, sigma) {
  eta <- outer(b, curve_years / 1000) + a  # draws x years
  z <- qnorm(ppoints(25))
  p <- 0
  for (zk in z) p <- p + plogis(eta + sigma * zk) / length(z)
  tibble(year = curve_years, mean = colMeans(p),
         lower = apply(p, 2, quantile, 0.025), upper = apply(p, 2, quantile, 0.975))
}

# Observed share "Yes" in 500-year bins of start year (3000-2500 BCE, ..., 1000-1500 CE); year = bin midpoint.
# ...: further columns to split by (e.g. region)
binned_shares <- function(answers, ...) {
  answers |>
    mutate(year = floor(year_from / 500) * 500 + 250) |>
    group_by(question, ..., year) |>
    summarise(share = mean(answer_value), n = n(), .groups = "drop")
}

# Figures -----------------------------------------------------------------------------------------------------------

region_colors <- c("Southwest Asia" = "#2a78d6", "Europe" = "#eb6834", "Africa" = "#1baf7a", "East Asia" = "#eda100")
model_colors <- c("main model" = "#2b2a28", "+ texts" = "#2a78d6", "+ Abrahamic" = "#8a63d2")
poll_colors <- c("groups" = "#52514e", "texts" = "#2a78d6")
abrahamic_colors <- c("not Abrahamic" = "#52514e", "Abrahamic" = "#8a63d2")

# curve figures are drawn at print size (7.5 in wide, 5 panels per row)
curve_theme <- theme_bw(base_size = 9) +
  theme(legend.position = "top", legend.box = "vertical", legend.spacing.y = unit(0, "pt"),
        legend.margin = margin(0, 0, 0, 0), legend.key.size = unit(12, "pt"),
        legend.text = element_text(size = 8), legend.title = element_text(size = 8),
        panel.grid.minor = element_blank(), panel.spacing = unit(5, "pt"),
        strip.text = element_text(size = 8, margin = margin(2, 2, 2, 2)),
        axis.text = element_text(size = 7))

# x axis: gridlines every 1,000 years, labelled at 2000 BCE, 0 and 1000 CE (five labels do not fit)
year_labels <- function(x) case_when(x == -2000 ~ "2000 BCE", x == 0 ~ "0", x == 1000 ~ "1000 CE", TRUE ~ "")
curve_axes <- list(
  scale_x_continuous(breaks = seq(year_min, year_max, by = 1000), labels = year_labels),
  scale_y_continuous(breaks = c(0, 0.5, 1), labels = c("0", "0.5", "1")),
  coord_cartesian(ylim = c(0, 1), xlim = c(year_min, year_max))
)

# Curves of two kinds of entries that share the trend and differ in level (3_abrahamic.Rmd, 4_texts.Rmd).
# curves: question, kind, year, mean, lower, upper; binned: question, kind, year, share, n; colors: one per kind.
kind_curves_plot <- function(curves, binned, colors, questions) {
  keep <- function(x) {
    x |>
      filter(question %in% questions) |>
      mutate(question = factor(question, levels = questions), kind = factor(kind, levels = names(colors)))
  }
  shift <- setNames(c(-40, 40), names(colors))  # so the two kinds of points do not overlap
  points <- keep(binned) |> mutate(year = year + shift[as.character(kind)])
  ggplot(mapping = aes(year)) +
    geom_hline(yintercept = c(0, 1), colour = "grey85", linewidth = 0.25) +
    geom_ribbon(data = keep(curves), aes(ymin = lower, ymax = upper, fill = kind), alpha = 0.18, show.legend = FALSE) +
    geom_point(data = points, aes(y = share, colour = kind, size = n), alpha = 0.7) +
    geom_line(data = keep(curves), aes(y = mean, colour = kind), linewidth = 0.7) +
    facet_wrap(~ question, ncol = 5, labeller = label_wrap_gen(width = 26)) +
    scale_colour_manual(values = colors) +
    scale_fill_manual(values = colors) +
    scale_size_area(max_size = 2.8, breaks = c(1, 5, 10, 20, 40)) +
    curve_axes +
    guides(colour = guide_legend(order = 1, override.aes = list(linewidth = 1, size = 0)), size = guide_legend(order = 2)) +
    labs(x = "Year (start year)", y = "P(yes)", colour = NULL, size = "entries") +
    curve_theme
}

# Slopes of two models side by side, one row per question (3_abrahamic.Rmd, 4_texts.Rmd).
# estimates: question, model, region, mean, lower, upper
compare_slopes_plot <- function(estimates, colors) {
  estimates |>
    mutate(question = factor(question, levels = rev(all_questions)), panel = question_panel(question),
           model = factor(model, levels = names(colors))) |>
    ggplot(aes(mean, question, colour = model, group = fct_rev(model))) +
    geom_vline(xintercept = 0, colour = "grey60") +
    geom_pointrange(aes(xmin = lower, xmax = upper), position = position_dodge(width = 0.6), size = 0.15) +
    scale_colour_manual(values = colors) +
    labs(x = "Time slope (log-odds per 1,000 years)", y = NULL, colour = NULL) +
    theme_bw(base_size = 11) +
    theme(legend.position = "top", strip.text.y = element_text(angle = 0))
}
