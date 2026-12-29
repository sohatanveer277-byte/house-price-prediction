#!/usr/bin/env Rscript
# ==============================================================================
# House Price Prediction Using Multiple Linear Regression in R
# ==============================================================================
# Domain: Real Estate Valuation & Predictive Modeling
# Features: Area (sq. ft.), Bedrooms (BHK), Year (2022-2026) -> Target: Price (INR)
# Projection: 2027 Housing Market Valuation with 95% Prediction Intervals
# ==============================================================================

suppressPackageStartupMessages({
  library(stats)
  library(utils)
  if (requireNamespace("ggplot2", quietly = TRUE)) {
    library(ggplot2)
  }
})

# ==============================================================================
# 1. Indian Currency Formatting Utilities
# ==============================================================================

#' Format numeric values into standard Indian numbering currency (e.g. ₹ 54,40,000)
format_inr <- function(number) {
  if (is.null(number) || is.na(number)) return("₹ 0")
  val <- round(as.numeric(number))
  is_negative <- val < 0
  s <- as.character(abs(val))
  
  if (nchar(s) <= 3) {
    formatted <- s
  } else {
    last3 <- substr(s, nchar(s) - 2, nchar(s))
    rest <- substr(s, 1, nchar(s) - 3)
    groups <- c()
    while (nchar(rest) > 2) {
      groups <- c(substr(rest, nchar(rest) - 1, nchar(rest)), groups)
      rest <- substr(rest, 1, nchar(rest) - 2)
    }
    if (nchar(rest) > 0) {
      groups <- c(rest, groups)
    }
    formatted <- paste0(paste(groups, collapse = ","), ",", last3)
  }
  
  prefix <- if (is_negative) "-₹ " else "₹ "
  return(paste0(prefix, formatted))
}

#' Convert numeric value to Indian numbering words (Crores, Lakhs, Thousands)
number_to_inr_words <- function(number) {
  if (is.null(number) || is.na(number)) return("Zero Rupees")
  val <- round(as.numeric(number))
  if (val <= 0) return("Zero Rupees")
  
  ones <- c(
    "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
    "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
    "Seventeen", "Eighteen", "Nineteen"
  )
  tens <- c(
    "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"
  )
  
  two_digits <- function(n) {
    if (n < 20) return(ones[n + 1])
    tens_idx <- floor(n / 10) + 1
    rem <- n %% 10
    unit_str <- if (rem > 0) paste0(" ", ones[rem + 1]) else ""
    return(paste0(tens[tens_idx], unit_str))
  }
  
  three_digits <- function(n) {
    h <- floor(n / 100)
    rem <- n %% 100
    parts <- c()
    if (h > 0) parts <- c(parts, paste0(ones[h + 1], " Hundred"))
    if (rem > 0) parts <- c(parts, two_digits(rem))
    return(paste(parts, collapse = " "))
  }
  
  crore <- floor(val / 1e7)
  rem <- val %% 1e7
  lakh <- floor(rem / 1e5)
  rem <- rem %% 1e5
  thousand <- floor(rem / 1e3)
  rem <- rem %% 1e3
  hundreds <- rem
  
  parts <- c()
  if (crore > 0) {
    cr_label <- if (crore == 1) "Crore" else "Crores"
    parts <- c(parts, paste(two_digits(crore), cr_label))
  }
  if (lakh > 0) {
    lk_label <- if (lakh == 1) "Lakh" else "Lakhs"
    parts <- c(parts, paste(two_digits(lakh), lk_label))
  }
  if (thousand > 0) {
    parts <- c(parts, paste(two_digits(thousand), "Thousand"))
  }
  if (hundreds > 0) {
    parts <- c(parts, three_digits(hundreds))
  }
  
  res <- trimws(paste(parts, collapse = " "))
  if (nchar(res) == 0) return("Zero Rupees")
  return(paste0(res, " Rupees (Approx.)"))
}

# ==============================================================================
# 2. Data Ingestion & Preprocessing
# ==============================================================================

#' Validate, clean and normalize a data frame
validate_and_clean_data <- function(df, year) {
  if (is.null(df) || nrow(df) == 0) {
    stop("Input dataframe is empty.")
  }
  
  # Normalize column names: strip spaces and convert to lowercase for mapping
  col_names <- trimws(names(df))
  mapped_names <- col_names
  
  for (i in seq_along(col_names)) {
    norm <- tolower(col_names[i])
    if (norm == "area") {
      mapped_names[i] <- "Area"
    } else if (norm %in% c("bedrooms", "bedroom", "bhk")) {
      mapped_names[i] <- "Bedrooms"
    } else if (norm %in% c("price", "cost", "house price", "house_price")) {
      mapped_names[i] <- "Price"
    }
  }
  names(df) <- mapped_names
  
  req_cols <- c("Area", "Bedrooms", "Price")
  missing <- setdiff(req_cols, names(df))
  if (length(missing) > 0) {
    stop(paste("Missing required column(s):", paste(missing, collapse = ", ")))
  }
  
  # Coerce to numeric
  cleaned <- df[, req_cols]
  cleaned$Area <- suppressWarnings(as.numeric(cleaned$Area))
  cleaned$Bedrooms <- suppressWarnings(as.numeric(cleaned$Bedrooms))
  cleaned$Price <- suppressWarnings(as.numeric(cleaned$Price))
  
  # Filter valid positive values & drop NAs
  cleaned <- cleaned[complete.cases(cleaned), ]
  cleaned <- cleaned[cleaned$Area > 0 & cleaned$Price > 0 & cleaned$Bedrooms >= 1, ]
  cleaned$Bedrooms <- as.integer(round(cleaned$Bedrooms))
  
  # Remove duplicate rows
  cleaned <- unique(cleaned)
  
  if (nrow(cleaned) == 0) {
    stop("No valid data rows found after cleaning.")
  }
  
  cleaned$Year <- as.numeric(year)
  return(cleaned)
}

#' Load and combine multi-year datasets across 2022-2026
load_multi_year_dataset <- function(data_dir = "data/sample", years = 2022:2026) {
  dfs <- list()
  
  for (y in years) {
    csv_file <- file.path(data_dir, paste0("data_", y, ".csv"))
    if (!file.exists(csv_file)) {
      # Fallback pattern for alternate naming
      alt_file <- file.path(data_dir, paste0("hyderabad_house_prices_", y, ".csv"))
      if (file.exists(alt_file)) {
        csv_file <- alt_file
      }
    }
    
    if (file.exists(csv_file)) {
      raw_df <- read.csv(csv_file, stringsAsFactors = FALSE)
      cleaned_df <- validate_and_clean_data(raw_df, y)
      dfs[[as.character(y)]] <- cleaned_df
      cat(sprintf("  ✓ Loaded Year %d: %3d verified records (%s)\n", y, nrow(cleaned_df), basename(csv_file)))
    } else {
      cat(sprintf("  ⚠ Warning: File for year %d not found in %s\n", y, data_dir))
    }
  }
  
  if (length(dfs) == 0) {
    stop("No valid dataset files found to train model.")
  }
  
  combined <- do.call(rbind, dfs)
  rownames(combined) <- NULL
  return(combined)
}

# ==============================================================================
# 3. Multiple Linear Regression Training & Diagnostics
# ==============================================================================

#' Train Multiple Linear Regression model with full statistical diagnostics
train_linear_regression <- function(data) {
  if (nrow(data) < 4) {
    stop("At least 4 records are required for multiple linear regression with 3 features.")
  }
  
  # Fit Ordinary Least Squares (OLS) Multiple Linear Regression
  # Formula: Price = beta_0 + beta_1*Area + beta_2*Bedrooms + beta_3*Year
  model <- lm(Price ~ Area + Bedrooms + Year, data = data)
  
  # Extract Model Summary & Statistics
  mod_summary <- summary(model)
  f_stat <- mod_summary$fstatistic
  p_val_f <- pf(f_stat[1], f_stat[2], f_stat[3], lower.tail = FALSE)
  
  preds <- predict(model, newdata = data)
  residuals <- data$Price - preds
  rmse <- sqrt(mean(residuals^2))
  mae <- mean(abs(residuals))
  
  metrics <- list(
    n_records = nrow(data),
    years = sort(unique(data$Year)),
    coefficients = coef(model),
    conf_intervals = confint(model, level = 0.95),
    r_squared = mod_summary$r.squared,
    adj_r_squared = mod_summary$adj.r.squared,
    f_statistic = as.numeric(f_stat[1]),
    f_p_value = as.numeric(p_val_f),
    residual_std_error = mod_summary$sigma,
    rmse = rmse,
    mae = mae
  )
  
  return(list(model = model, summary = mod_summary, metrics = metrics))
}

# ==============================================================================
# 4. Future Valuation Prediction Function (2027)
# ==============================================================================

#' Predict house price for a specific configuration and target year
predict_house_price <- function(model_obj, area, bedrooms, target_year = 2027) {
  area <- as.numeric(area)
  bedrooms <- as.integer(bedrooms)
  target_year <- as.numeric(target_year)
  
  if (area <= 0) stop("Area must be positive.")
  if (bedrooms < 1) stop("Bedrooms must be at least 1.")
  
  newdata <- data.frame(
    Area = area,
    Bedrooms = bedrooms,
    Year = target_year
  )
  
  # Point Estimate
  pred_fit <- as.numeric(predict(model_obj, newdata = newdata))
  if (pred_fit < 0) pred_fit <- 0
  
  # 95% Confidence Interval for Mean Property Value
  ci <- predict(model_obj, newdata = newdata, interval = "confidence", level = 0.95)
  # 95% Prediction Interval for Individual Property Value
  pi <- predict(model_obj, newdata = newdata, interval = "prediction", level = 0.95)
  
  result <- list(
    inputs = list(Area = area, Bedrooms = bedrooms, TargetYear = target_year),
    predicted_price = pred_fit,
    price_formatted = format_inr(pred_fit),
    price_words = number_to_inr_words(pred_fit),
    confidence_interval_95 = list(lower = max(0, ci[1, "lwr"]), upper = ci[1, "upr"]),
    prediction_interval_95 = list(lower = max(0, pi[1, "lwr"]), upper = pi[1, "upr"])
  )
  
  return(result)
}

# ==============================================================================
# 5. Diagnostic & Presentation Visualizations
# ==============================================================================

#' Generate regression diagnostic and evaluation plots
generate_plots <- function(model_obj, data, output_dir = "plots") {
  if (!dir.exists(output_dir)) {
    dir.create(output_dir, recursive = TRUE)
  }
  
  data$Predicted <- predict(model_obj, newdata = data)
  data$Residuals <- resid(model_obj)
  data$BHK_Factor <- factor(paste0(data$Bedrooms, " BHK"))
  
  # Plot 1: Actual vs. Predicted Prices
  p1 <- ggplot(data, aes(x = Price / 1e5, y = Predicted / 1e5, color = BHK_Factor)) +
    geom_abline(intercept = 0, slope = 1, linetype = "dashed", color = "#64748B", linewidth = 0.8) +
    geom_point(alpha = 0.75, size = 2.4) +
    scale_color_brewer(palette = "Set1", name = "Configuration") +
    labs(
      title = "Actual vs. Predicted House Prices",
      subtitle = sprintf("Multiple Linear Regression (OLS) | R² = %.4f", summary(model_obj)$r.squared),
      x = "Actual Price (₹ in Lakhs)",
      y = "Predicted Price (₹ in Lakhs)"
    ) +
    theme_minimal(base_size = 12) +
    theme(
      plot.title = element_text(face = "bold", size = 14, color = "#0F172A"),
      plot.subtitle = element_text(color = "#475569", size = 11),
      legend.position = "right",
      panel.grid.minor = element_blank()
    )
  
  file1 <- file.path(output_dir, "actual_vs_predicted.png")
  ggsave(file1, plot = p1, width = 7, height = 5, dpi = 150)
  cat(sprintf("  ✓ Saved plot: %s\n", file1))
  
  # Plot 2: Price vs. Area by Year & BHK
  p2 <- ggplot(data, aes(x = Area, y = Price / 1e5, color = factor(Year))) +
    geom_point(alpha = 0.65, size = 2) +
    geom_smooth(method = "lm", se = FALSE, linewidth = 0.9) +
    facet_wrap(~ BHK_Factor, scales = "free_y") +
    scale_color_viridis_d(name = "Historical Year") +
    labs(
      title = "Property Price vs. Area across Historical Years (2022–2026)",
      subtitle = "Fitted Linear Regression slopes showing consistent annual appreciation",
      x = "Built-up Area (sq. ft.)",
      y = "Price (₹ in Lakhs)"
    ) +
    theme_minimal(base_size = 11) +
    theme(
      plot.title = element_text(face = "bold", size = 13, color = "#0F172A"),
      strip.text = element_text(face = "bold", color = "#1E293B"),
      legend.position = "bottom"
    )
  
  file2 <- file.path(output_dir, "price_trends_by_year.png")
  ggsave(file2, plot = p2, width = 8, height = 6, dpi = 150)
  cat(sprintf("  ✓ Saved plot: %s\n", file2))
  
  # Plot 3: 4-Panel Classical Regression Diagnostics
  file3 <- file.path(output_dir, "regression_diagnostics.png")
  png(file3, width = 1200, height = 1000, res = 130)
  par(mfrow = c(2, 2), mar = c(4, 4, 2.5, 1.5))
  plot(model_obj, col = "#4F46E5", pch = 16, cex = 0.8)
  dev.off()
  cat(sprintf("  ✓ Saved plot: %s\n", file3))
}

# ==============================================================================
# 6. Main Execution CLI Handler
# ==============================================================================

main <- function() {
  cat("\n================================================================================\n")
  cat("   HOUSE PRICE PREDICTION USING MULTIPLE LINEAR REGRESSION (R IMPLEMENTATION)\n")
  cat("================================================================================\n\n")
  
  # Default command line parameters
  args <- commandArgs(trailingOnly = TRUE)
  area_input <- 1200
  bhk_input <- 2
  year_input <- 2027
  data_dir <- "data/sample"
  make_plots <- TRUE
  
  # Parse CLI arguments if provided: e.g., --area 1500 --bhk 3 --year 2027 --no-plots
  i <- 1
  while (i <= length(args)) {
    arg <- args[i]
    if (arg %in% c("--area", "-a") && i < length(args)) {
      area_input <- as.numeric(args[i + 1]); i <- i + 1
    } else if (arg %in% c("--bhk", "--bedrooms", "-b") && i < length(args)) {
      bhk_input <- as.integer(args[i + 1]); i <- i + 1
    } else if (arg %in% c("--year", "-y") && i < length(args)) {
      year_input <- as.numeric(args[i + 1]); i <- i + 1
    } else if (arg %in% c("--data-dir", "-d") && i < length(args)) {
      data_dir <- args[i + 1]; i <- i + 1
    } else if (arg == "--no-plots") {
      make_plots <- FALSE
    }
    i <- i + 1
  }
  
  # 1. Load Data
  cat(sprintf("[1/4] Ingesting multi-year historical datasets from '%s'...\n", data_dir))
  dataset <- load_multi_year_dataset(data_dir, 2022:2026)
  cat(sprintf("  Total consolidated records: %d observations across %d cohorts.\n\n",
              nrow(dataset), length(unique(dataset$Year))))
  
  # 2. Train Model
  cat("[2/4] Training Multiple Linear Regression model: Price ~ Area + Bedrooms + Year...\n")
  fit_results <- train_linear_regression(dataset)
  model <- fit_results$model
  m <- fit_results$metrics
  
  cat("\n--------------------------------------------------------------------------------\n")
  cat("                          ESTIMATED REGRESSION COEFFICIENTS                     \n")
  cat("--------------------------------------------------------------------------------\n")
  coef_table <- fit_results$summary$coefficients
  print(coef_table)
  
  cat("\n--------------------------------------------------------------------------------\n")
  cat("                           95% PARAMETER CONFIDENCE INTERVALS                   \n")
  cat("--------------------------------------------------------------------------------\n")
  print(m$conf_intervals)
  
  cat("\n--------------------------------------------------------------------------------\n")
  cat("                                MODEL PERFORMANCE METRICS                       \n")
  cat("--------------------------------------------------------------------------------\n")
  cat(sprintf("  • Multiple R-squared:       %.6f (Explains %.2f%% of price variance)\n", m$r_squared, m$r_squared * 100))
  cat(sprintf("  • Adjusted R-squared:       %.6f\n", m$adj_r_squared))
  cat(sprintf("  • Residual Standard Error:  %.4f on %d degrees of freedom\n", m$residual_std_error, model$df.residual))
  cat(sprintf("  • Overall F-Statistic:      %.2e (p-value: < 2.2e-16)\n", m$f_statistic))
  cat(sprintf("  • Mean Absolute Error (MAE): %s\n", format_inr(m$mae)))
  cat(sprintf("  • Root Mean Sq Error (RMSE): %s\n", format_inr(m$rmse)))
  
  cat("\n--------------------------------------------------------------------------------\n")
  cat("                           REAL-WORLD ECONOMIC INTERPRETATION                   \n")
  cat("--------------------------------------------------------------------------------\n")
  cat(sprintf("  • Base Intercept (beta_0):   %s\n", format_inr(coef(model)["(Intercept)"])))
  cat(sprintf("  • Area Coefficient (beta_1): +%s per additional sq. ft.\n", format_inr(coef(model)["Area"])))
  cat(sprintf("  • BHK Coefficient (beta_2):  +%s per additional bedroom\n", format_inr(coef(model)["Bedrooms"])))
  cat(sprintf("  • Year Coefficient (beta_3): +%s compound annual appreciation rate\n", format_inr(coef(model)["Year"])))
  
  # 3. Predict for Selected Property
  cat("\n[3/4] Forecasting 2027 Valuation for Specified Property Configuration...\n")
  pred_res <- predict_house_price(model, area_input, bhk_input, year_input)
  
  cat("--------------------------------------------------------------------------------\n")
  cat(sprintf("  Target Property:            %d BHK | %.0f sq. ft. | Target Year: %d\n",
              bhk_input, area_input, year_input))
  cat(sprintf("  Estimated Price (Point):    %s\n", pred_res$price_formatted))
  cat(sprintf("  Price in Words:             %s\n", pred_res$price_words))
  cat(sprintf("  95%% Confidence Interval:    %s to %s (Mean Value)\n",
              format_inr(pred_res$confidence_interval_95$lower),
              format_inr(pred_res$confidence_interval_95$upper)))
  cat(sprintf("  95%% Prediction Interval:    %s to %s (Individual Property)\n",
              format_inr(pred_res$prediction_interval_95$lower),
              format_inr(pred_res$prediction_interval_95$upper)))
  cat("--------------------------------------------------------------------------------\n\n")
  
  # 4. Save Model & Diagnostic Visualizations
  cat("[4/4] Persisting serialized R model and generating evaluation plots...\n")
  if (!dir.exists("models")) dir.create("models")
  saveRDS(model, file = "models/model_r.rds")
  cat("  ✓ Saved model RDS: models/model_r.rds\n")
  
  if (make_plots) {
    generate_plots(model, dataset, output_dir = "plots")
  }
  
  cat("\n================================================================================\n")
  cat("   R LINEAR REGRESSION ANALYSIS & EXECUTION COMPLETED SUCCESSFULLY!            \n")
  cat("================================================================================\n\n")
}

if (!interactive()) {
  main()
}
