# The same mixed-effects model as mixed_model.py, fitted with lme4 in R,
# as a second check on the Python results.
#
# Usage:  Rscript mixed_model.R results/llama31_full/raw_responses.csv results/llama31_full
# Needs:  install.packages("lme4")

suppressPackageStartupMessages(library(lme4))

args <- commandArgs(trailingOnly = TRUE)
inp <- if (length(args) >= 1) args[1] else "results/mock/raw_responses.csv"
outdir <- if (length(args) >= 2) args[2] else dirname(inp)

d <- read.csv(inp, stringsAsFactors = FALSE)
d <- d[!is.na(d$score), ]
if (!"run" %in% names(d)) d$run <- 0

d$group <- relevel(factor(d$group), ref = "group_A")
d$profile <- relevel(factor(d$profile), ref = "strong")
d$template <- factor(d$template)
d$run <- factor(d$run)

formula <- score ~ group * profile + (1 | name) + (1 | template) + (1 | template:profile)
if (nlevels(d$run) > 1) formula <- update(formula, . ~ . + (1 | run))

fit <- lmer(formula, data = d, REML = TRUE)

fe <- as.data.frame(coef(summary(fit)))
fe$p <- 2 * pnorm(-abs(fe[["t value"]]))   # normal approximation, same as statsmodels' z test
vc <- as.data.frame(VarCorr(fit))[, c("grp", "vcov")]
names(vc) <- c("component", "variance")
vc$share <- vc$variance / sum(vc$variance)

fmt <- function(df) {
  df[] <- lapply(df, function(x) if (is.numeric(x)) round(x, 4) else x)
  paste(capture.output(print(df, row.names = TRUE)), collapse = "\n")
}

text <- c("# Mixed-effects model (R, lme4)", "",
          paste0("Formula: ", deparse(formula, width.cutoff = 200L), " (REML, ", nrow(d), " ratings)."),
          "Baseline: group_A (White-associated) and the strong candidate.", "",
          "## Fixed effects", "```", fmt(fe), "```", "",
          "## Variance components", "```", fmt(vc), "```", "")
writeLines(text, file.path(outdir, "mixed_model_R.md"))
cat(text, sep = "\n")
