# ==============================================================================
# Bootstrapped soil erosion statistics
# NUTS2  country and crop, across all-crops critical (>= 2) and
# loss (>= 11 Mg/ha/yr) thresholds, with 95% bootstrap CIs.
#
# Bootstrap: nonparametric, stratified by (country, admin, crop); each stratum is resampled
# to its own size with replacement. The CI covers sampling error only, not input-product
# uncertainty.
# ==============================================================================

library(tidyverse)
library(countrycode)
library(here)
library(knitr)
source(here("helpers", "load_dirs.R"))

erosion_stats_dir <- file.path(results_folder, "erosion_stats")

B       <- 500   # bootstrap replicates
CRIT_LO <- 2     # critical threshold (Mg/ha/yr)
LOSS_LO <- 11    # loss threshold (Mg/ha/yr)
set.seed(1)

# ------------------------------------------------------------------------------
# Samples
# ------------------------------------------------------------------------------
samples <- list.files(erosion_stats_dir, pattern = "^samples_[A-Z]{3}\\.csv$", full.names = TRUE) %>%
  map_dfr(read_csv, show_col_types = FALSE) %>%
  filter(!is.na(rusle), rusle > 0)
message(sprintf("Loaded %s samples, %d countries", format(nrow(samples), big.mark = ","), n_distinct(samples$country_iso3)))

# ------------------------------------------------------------------------------
# Areas, from the full-raster crop statistics (not the samples)
# ------------------------------------------------------------------------------
crops_statistics <- list.files(erosion_stats_dir, pattern = "^[A-Z]{3}_crops_statistics\\.csv$", full.names = TRUE) %>%
  map_dfr(~read_csv(.x, show_col_types = FALSE) %>%
            select(country_iso3, country_iso2, admin_id, admin_name, admin_area_ha, crop_type, extent_ha))

admin_area <- crops_statistics %>%
  group_by(country_iso3, admin_id) %>%
  summarise(admin_tot_agri_area = sum(extent_ha), .groups = "drop")

crop_area_iso3 <- crops_statistics %>%
  group_by(country_iso3, crop_type) %>%
  summarise(crop_iso3_area = sum(extent_ha), .groups = "drop")

iso3_tot_agri_area <- crops_statistics %>%
  group_by(country_iso3) %>%
  summarise(iso3_tot_agri_area = sum(extent_ha), .groups = "drop")

# ------------------------------------------------------------------------------
# Bootstrap base: threshold class per pixel, strata as row-index lists
# ------------------------------------------------------------------------------
base <- samples %>%
  transmute(country_iso3, admin_id, crop_type,
            is_crit = rusle >= CRIT_LO & rusle < LOSS_LO,
            is_loss = rusle >= LOSS_LO) %>%
  group_by(country_iso3, admin_id, crop_type) %>%
  mutate(stratum = cur_group_id()) %>%
  ungroup()
rm(samples)

strata_idx <- split(seq_len(nrow(base)), base$stratum)

count_cells <- function(samp) {
  samp %>%
    group_by(country_iso3, admin_id, crop_type) %>%
    summarise(n_pix = n(), n_crit_pix = sum(is_crit), n_loss_pix = sum(is_loss), .groups = "drop")
}

# Every output is derived from the stratum counts
rollups <- function(cell, b) {
  admin_pix <- cell %>%
    group_by(country_iso3, admin_id) %>%
    summarise(admin_tot_agri_pix = sum(n_pix), .groups = "drop")

  nuts2_by_crop <- cell %>%
    left_join(admin_pix, by = c("country_iso3", "admin_id")) %>%
    left_join(admin_area, by = c("country_iso3", "admin_id")) %>%
    mutate(admin_crop_crit_prop = n_crit_pix / admin_tot_agri_pix,
           admin_crop_loss_prop = n_loss_pix / admin_tot_agri_pix,
           admin_crop_crit_ha   = admin_crop_crit_prop * admin_tot_agri_area,
           admin_crop_loss_ha   = admin_crop_loss_prop * admin_tot_agri_area,
           boot = b)

  nuts2_all_crops <- cell %>%
    group_by(country_iso3, admin_id) %>%
    summarise(n_crop_pix = sum(n_pix), n_crop_crit_pix = sum(n_crit_pix), n_crop_loss_pix = sum(n_loss_pix), .groups = "drop") %>%
    left_join(admin_area, by = c("country_iso3", "admin_id")) %>%
    mutate(admin_crop_crit_pct = n_crop_crit_pix / n_crop_pix * 100,
           admin_crop_loss_pct = n_crop_loss_pix / n_crop_pix * 100,
           admin_crop_crit_ha  = admin_crop_crit_pct / 100 * admin_tot_agri_area,
           admin_crop_loss_ha  = admin_crop_loss_pct / 100 * admin_tot_agri_area,
           boot = b)

  iso3_by_crop <- cell %>%
    group_by(country_iso3, crop_type) %>%
    summarise(n_crop_pix = sum(n_pix), n_crop_crit_pix = sum(n_crit_pix), n_crop_loss_pix = sum(n_loss_pix), .groups = "drop") %>%
    left_join(crop_area_iso3, by = c("country_iso3", "crop_type")) %>%
    mutate(crop_crit_prop = n_crop_crit_pix / n_crop_pix,
           crop_loss_prop = n_crop_loss_pix / n_crop_pix,
           crop_crit_ha   = crop_crit_prop * crop_iso3_area,
           crop_loss_ha   = crop_loss_prop * crop_iso3_area,
           boot = b)

  iso3_all_crops <- cell %>%
    group_by(country_iso3) %>%
    summarise(n_crop_pix = sum(n_pix), n_crop_crit_pix = sum(n_crit_pix), n_crop_loss_pix = sum(n_loss_pix), .groups = "drop") %>%
    left_join(iso3_tot_agri_area, by = "country_iso3") %>%
    mutate(crop_crit_pct = n_crop_crit_pix / n_crop_pix * 100,
           crop_loss_pct = n_crop_loss_pix / n_crop_pix * 100,
           crop_crit_ha  = crop_crit_pct / 100 * iso3_tot_agri_area,
           crop_loss_ha  = crop_loss_pct / 100 * iso3_tot_agri_area,
           boot = b)

  list(nuts2_by_crop = nuts2_by_crop, nuts2_all_crops = nuts2_all_crops,
       iso3_by_crop = iso3_by_crop, iso3_all_crops = iso3_all_crops)
}

boot_fn <- function(b) {
  set.seed(b)
  picked <- unlist(lapply(strata_idx, function(ii) sample(ii, length(ii), replace = TRUE)), use.names = FALSE)
  rollups(count_cells(base[picked, ]), b)
}

point <- rollups(count_cells(base), 0)             # observed data, unresampled
message("Running ", B, " bootstrap replicates...")
boot_results <- map(seq_len(B), boot_fn, .progress = TRUE)

# ------------------------------------------------------------------------------
# Point estimate + 95% CI across replicates
# ------------------------------------------------------------------------------
ci <- function(x, p) unname(quantile(x, p, na.rm = TRUE))

summarise_boot <- function(slot, keys, metrics) {
  reps <- map_dfr(boot_results, slot) %>%
    group_by(across(all_of(keys))) %>%
    summarise(across(all_of(metrics), list(lo = ~ci(.x, 0.025), hi = ~ci(.x, 0.975)), .names = "{.col}_{.fn}"),
              .groups = "drop")
  point[[slot]] %>%
    select(all_of(c(keys, metrics))) %>%
    rename_with(~paste0(.x, "_mean"), all_of(metrics)) %>%
    left_join(reps, by = keys)
}

rusle_nuts2_by_crop_boot <- summarise_boot("nuts2_by_crop", c("country_iso3", "admin_id", "crop_type"),
  c("admin_crop_crit_prop", "admin_crop_loss_prop", "admin_crop_crit_ha", "admin_crop_loss_ha"))

rusle_nuts2_all_crops_boot <- summarise_boot("nuts2_all_crops", c("country_iso3", "admin_id"),
  c("admin_crop_crit_pct", "admin_crop_loss_pct", "admin_crop_crit_ha", "admin_crop_loss_ha")) %>%
  left_join(admin_area, by = c("country_iso3", "admin_id"))

rusle_iso3_by_crop_boot <- summarise_boot("iso3_by_crop", c("country_iso3", "crop_type"),
  c("crop_crit_prop", "crop_loss_prop", "crop_crit_ha", "crop_loss_ha")) %>%
  left_join(crop_area_iso3, by = c("country_iso3", "crop_type"))

rusle_iso3_all_crops_boot <- summarise_boot("iso3_all_crops", "country_iso3",
  c("crop_crit_pct", "crop_loss_pct", "crop_crit_ha", "crop_loss_ha")) %>%
  left_join(iso3_tot_agri_area, by = "country_iso3")

rm(boot_results)

write_csv(rusle_nuts2_by_crop_boot,   file.path(data_folder, "rusle_nuts2_by_crop_boot.csv"))
write_csv(rusle_nuts2_all_crops_boot, file.path(data_folder, "rusle_nuts2_all_crops_boot.csv"))
write_csv(rusle_iso3_by_crop_boot,    file.path(data_folder, "rusle_iso3_by_crop_boot.csv"))
write_csv(rusle_iso3_all_crops_boot,  file.path(data_folder, "rusle_iso3_all_crops_boot.csv"))

# ------------------------------------------------------------------------------
# Figure and table: % of cropland above each threshold, by country
# ------------------------------------------------------------------------------
iso3_order <- rusle_iso3_all_crops_boot %>% arrange(crop_crit_pct_mean) %>% pull(country_iso3)

plot_df <- rusle_iso3_all_crops_boot %>%
  pivot_longer(matches("crop_(crit|loss)_pct_(mean|lo|hi)"),
               names_to = c("metric", ".value"), names_pattern = "crop_(crit|loss)_pct_(mean|lo|hi)") %>%
  mutate(country_iso3 = factor(country_iso3, levels = iso3_order),
         metric = recode(metric, crit = "Critical (>=2 & < 11 t/ha/yr)", loss = "Loss threshold (>=11 t/ha/yr)"))

p_iso3_pct <- ggplot(plot_df, aes(x = country_iso3, y = mean, fill = metric)) +
  geom_col(position = position_dodge(width = 0.8), width = 0.7) +
  geom_errorbar(aes(ymin = lo, ymax = hi), position = position_dodge(width = 0.8), width = 0.4) +
  coord_flip() +
  scale_fill_manual(values = c("Critical (>=2 & < 11 t/ha/yr)" = "#f0a500",
                               "Loss threshold (>=11 t/ha/yr)" = "#c0392b")) +
  labs(x = NULL, y = "% of cropland", fill = NULL, caption = "95% CI covers sampling error only") +
  theme_bw(base_size = 11) +
  theme(legend.position = "bottom")

ggsave(file.path(figures_folder, "rusle_iso3_all_crops_pct.png"), p_iso3_pct, width = 8, height = 10, dpi = 150)

iso3_table <- rusle_iso3_all_crops_boot %>%
  arrange(desc(crop_crit_pct_mean)) %>%
  transmute(
    ISO3    = country_iso3,
    Country = countrycode(country_iso3, "iso3c", "country.name"),
    `Mapped agricultural lands (km^2^)` = round(iso3_tot_agri_area / 100, 1),
    `Percent of land in critical erosion threshold` =
      sprintf("%.2f [%.2f - %.2f]", crop_crit_pct_mean, crop_crit_pct_lo, crop_crit_pct_hi),
    `Percent of land in crop loss threshold` =
      sprintf("%.2f [%.2f - %.2f]", crop_loss_pct_mean, crop_loss_pct_lo, crop_loss_pct_hi)
  )
kable(iso3_table, digits = 2)
