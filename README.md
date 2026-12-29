# House Price Prediction Using Linear Regression

A modern, full-stack machine learning web application titled **“House Price Prediction Using Linear Regression”**. The application features an AI-inspired glassmorphism frontend, a Python Flask REST backend, multi-year historical dataset file uploads (CSV/Excel) for five individual years (2022–2026), automated machine learning training with Scikit-learn, and dynamic Indian Rupee (`₹`) price estimation with Indian numbering system word conversions.

---

## 1. Features

- **Exact Visual Fidelity**: Matches the reference UI specification with soft pastel ambient gradients, translucent rounded cards, custom iconography, and upper-right luxury villa artwork.
- **5 Year-Specific Upload Modules**: Independent upload cards for **2022, 2023, 2024, 2025, and 2026** supporting both **CSV (`.csv`)** and **Excel (`.xlsx`, `.xls`)** formats with drag-and-drop support.
- **Data Validation & Cleaning**: Automatic detection and normalization of required columns (`Area`, `Bedrooms`, `Price`), verification of positive numeric values, removal of duplicates, and handling of malformed records.
- **Genuine Machine Learning Engine**: Scikit-learn `LinearRegression` trained dynamically across historical years using features `Area`, `Bedrooms`, and `Year` to predict target `Price`.
- **Targeted 2027 Price Estimation**: Predicts 2027 housing valuation dynamically for chosen BHK configuration (1, 2, 3, or 4 BHK) and custom area (sq. ft.) using historical data from 2022 to 2026.
- **Indian Financial Localization**: Formats prices in standard Indian currency commas (e.g., `₹ 52,80,000`) and converts values into natural Indian numbering words (e.g., *Fifty Two Lakhs Eighty Thousand Rupees (Approx.)*).
- **Strict UI Cleanliness**: Free of any excluded dashboard clutter, extraneous graphs, or unneeded controls.

---

## 2. Project Directory Structure

```
House Pricing/
├── app.py                     # Flask application & REST API routes
├── train_model.py             # Data cleaning, validation, Linear Regression ML & Indian currency formatter
├── linear_regression.R        # Complete R script for Multiple Linear Regression, ANOVA & diagnostics
├── PRESENTATION_REPORT.md     # Comprehensive project presentation report & viva Q&A
├── requirements.txt           # Python dependencies
├── README.md                  # Detailed documentation & execution guide
├── data/
│   ├── sample/                # Pre-generated sample CSV & XLSX datasets (2022-2026)
│   │   ├── data_2022.csv / .xlsx
│   │   ├── data_2023.csv / .xlsx
│   │   ├── data_2024.csv / .xlsx
│   │   ├── data_2025.csv / .xlsx
│   │   └── data_2026.csv / .xlsx
│   └── uploads/               # Verified user uploaded datasets & metadata
├── models/
│   ├── model.joblib           # Trained Linear Regression model serialized with Joblib (Python)
│   └── model_r.rds            # Trained Linear Regression model serialized via RDS (R)
├── plots/                     # R-generated diagnostic & evaluation plots
│   ├── actual_vs_predicted.png
│   ├── price_trends_by_year.png
│   └── regression_diagnostics.png
├── templates/
│   └── index.html             # UI layout & SVG graphics
└── static/
    ├── style.css              # Custom styling, ambient blurs, responsive grids
    ├── script.js              # Asynchronous upload handling & prediction requests
    └── images/
        └── luxury_house_clean.png # Transparent blended luxury house visual asset
```

---

## 3. Dataset Format

Each uploaded CSV or Excel file corresponds to a specific year and must contain the following columns:

| Column | Data Type | Description | Example |
|---|---|---|---|
| `Area` | Numeric (`float` / `int`) | Total house area in square feet | `1200` |
| `Bedrooms` | Integer (`int`) | Number of bedrooms (BHK count) | `2` |
| `Price` | Numeric (`float` / `int`) | House price in Indian Rupees (INR) | `5280000` |

*Note: The backend automatically associates each uploaded file with its corresponding year into a unified dataset with columns `[Area, Bedrooms, Year, Price]`.*

---

## 4. macOS Terminal Installation & Running Instructions

### Step 1: Open Terminal and Navigate to the Project Directory

```bash
cd "/Users/mohammedsalman/537/House Pricing"
```

### Step 2: (Optional but Recommended) Create and Activate a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Required Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Flask Web Application

```bash
python3 app.py
```

### Step 5: Open in Web Browser

Once Flask starts, navigate to:
```
http://127.0.0.1:5000
```
or
```
http://localhost:5000
```

---

## 5. How to Use the Application

1. **Upload Historical Data (2022 – 2026)**:
   - In the left card, you will see five separate upload zones for years 2022, 2023, 2024, 2025, and 2026.
   - Click **“Browse File”** or drag and drop a file into each card.
   - You can use the provided sample datasets located inside the `data/sample/` folder (`data_2022.csv`, `data_2023.csv`, etc.).
   - Upon upload, each card displays the filename, verified record count, and a checkmark.
2. **Configure Prediction Inputs**:
   - In the right card (**Predict House Price**):
     - Select the **Number of Bedrooms** (e.g., `2 BHK`).
     - Enter the **Area (sq. ft.)** (e.g., `1200`).
3. **Generate Price Prediction**:
   - Click the **“✦ Predict Estimated Price”** button.
   - The **Estimated Price (2027)** card below will dynamically calculate and display:
     - Formatted currency (e.g., `₹ 54,40,000`)
     - Price in words: `Fifty Four Lakhs Forty Thousand Rupees (Approx.)`
     - Historical disclaimer notice.

---

## 6. REST API Endpoints

- `GET /` — Serves the primary web interface.
- `GET /api/status` — Retrieves the current upload status and row count for all five years, as well as model training readiness.
- `POST /api/upload/<year>` — Accepts `multipart/form-data` with a file for the specified year (`2022`-`2026`), cleans and validates the dataset, saves the records, and retrains the Linear Regression model.
- `POST /api/remove/<year>` — Removes data for a specified year and re-fits the model on remaining historical data.
- `POST /api/predict` — Accepts JSON payload `{"bedrooms": 2, "area": 1200, "target_year": 2027}` and returns the estimated 2027 house price, formatted Indian currency string, and price in words.

---

## 7. R Implementation: Multiple Linear Regression

In addition to the Python backend, this project includes a complete, standalone **R script** ([`linear_regression.R`](linear_regression.R)) for in-depth statistical inference, ANOVA, 95% confidence intervals, and publication-ready diagnostic visualizations.

### Running the R Script

Execute the script from the terminal using `Rscript`:

```bash
# Default execution (2 BHK, 1200 sq. ft., Year 2027 with plots)
Rscript linear_regression.R
```

### Custom CLI Arguments

You can specify custom property parameters directly via command-line flags:

```bash
# Custom prediction for 3 BHK, 1500 sq. ft. in 2027
Rscript linear_regression.R --area 1500 --bhk 3 --year 2027

# Fast execution without regenerating plots
Rscript linear_regression.R --area 1800 --bhk 4 --year 2027 --no-plots
```

### What the R Script Generates

1. **Detailed Statistical Output**:
   - Model equation: $\text{Price} = \beta_0 + \beta_1(\text{Area}) + \beta_2(\text{Bedrooms}) + \beta_3(\text{Year})$
   - Standard Errors, $t$-values, and $p$-values for all coefficients
   - 95% Parameter Confidence Intervals (`confint()`)
   - Goodness-of-Fit: Multiple $R^2$, Adjusted $R^2$, Residual Standard Error (RSE), and Overall $F$-Statistic
   - 2027 Point Estimate with both **95% Confidence Interval** (mean property value) and **95% Prediction Interval** (individual property value)
   - Indian Rupee currency (`₹`) and natural language word conversion
2. **Saved Model**: Serialized RDS model at `models/model_r.rds` via `saveRDS()`
3. **Diagnostic Plots (in `plots/`)**:
   - `plots/actual_vs_predicted.png`: Actual vs. Predicted values with $R^2$ annotation
   - `plots/price_trends_by_year.png`: Price vs. Area trend lines across 2022–2026 faceted by BHK
   - `plots/regression_diagnostics.png`: 4 classical regression diagnostic plots (Residuals vs Fitted, Normal Q-Q, Scale-Location, Residuals vs Leverage)

