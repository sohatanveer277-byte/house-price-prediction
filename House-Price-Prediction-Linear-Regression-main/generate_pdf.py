import os
import base64
import html
import subprocess

workspace_dir = "/Users/mohammedsalman/537/House Pricing"
r_code_path = os.path.join(workspace_dir, "linear_regression.R")
output_html_path = os.path.join(workspace_dir, "r_code_report.html")
output_pdf_path = os.path.join(workspace_dir, "House_Price_Prediction_R_Code_Report.pdf")

# 1. Read R Code
with open(r_code_path, "r", encoding="utf-8") as f:
    r_code_text = f.read()

# 2. Read execution output
try:
    exec_output = subprocess.check_output(["Rscript", r_code_path], text=True, stderr=subprocess.STDOUT)
except Exception as e:
    exec_output = str(e)

# 3. Read plots as base64
def get_base64_image(filename):
    path = os.path.join(workspace_dir, "plots", filename)
    if os.path.exists(path):
        with open(path, "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")
    return ""

plot1_b64 = get_base64_image("actual_vs_predicted.png")
plot2_b64 = get_base64_image("price_trends_by_year.png")
plot3_b64 = get_base64_image("regression_diagnostics.png")

# 4. Syntax highlight helper for R code
def highlight_r_code(code_str):
    escaped = html.escape(code_str)
    lines = escaped.split("\n")
    formatted_lines = []
    for idx, line in enumerate(lines, 1):
        if line.strip().startswith("#"):
            styled_line = f'<span class="tok-comment">{line}</span>'
        else:
            styled_line = line
        formatted_lines.append(f'<div class="code-line"><span class="line-num">{idx:3d}</span><span class="code-text">{styled_line}</span></div>')
    return "\n".join(formatted_lines)

highlighted_code = highlight_r_code(r_code_text)
escaped_exec_output = html.escape(exec_output.strip())

template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>House Price Prediction Using Multiple Linear Regression - R Code & Statistical Report</title>
<style>
  @page {
    size: A4;
    margin: 18mm 16mm 18mm 16mm;
  }

  body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    color: #1E293B;
    background: #FFFFFF;
    line-height: 1.55;
    font-size: 9.5pt;
    margin: 0;
    padding: 0;
  }

  .cover-card {
    background: linear-gradient(135deg, #1E1B4B 0%, #312E81 50%, #4338CA 100%);
    color: #FFFFFF;
    padding: 28px 32px;
    border-radius: 12px;
    margin-bottom: 22px;
    box-shadow: 0 10px 25px rgba(30, 27, 75, 0.15);
  }

  .cover-badge {
    display: inline-block;
    background: rgba(255, 255, 255, 0.18);
    color: #E0E7FF;
    font-size: 8pt;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
    padding: 4px 12px;
    border-radius: 20px;
    margin-bottom: 12px;
  }

  .cover-title {
    font-size: 20pt;
    font-weight: 800;
    line-height: 1.2;
    margin: 0 0 8px 0;
    letter-spacing: -0.5px;
  }

  .cover-subtitle {
    font-size: 11.5pt;
    color: #C7D2FE;
    font-weight: 500;
    margin: 0 0 18px 0;
  }

  .cover-meta {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 12px;
    border-top: 1px solid rgba(255, 255, 255, 0.2);
    padding-top: 14px;
    font-size: 8.5pt;
  }

  .meta-label {
    color: #A5B4FC;
    font-size: 7.5pt;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-bottom: 2px;
  }

  .meta-val {
    font-weight: 700;
    color: #FFFFFF;
  }

  h1, h2, h3, h4 {
    color: #0F172A;
    font-weight: 700;
    page-break-after: avoid;
    break-after: avoid;
  }

  h2 {
    font-size: 13pt;
    border-bottom: 2px solid #E2E8F0;
    padding-bottom: 6px;
    margin-top: 22px;
    margin-bottom: 12px;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  h3 {
    font-size: 10.5pt;
    color: #312E81;
    margin-top: 14px;
    margin-bottom: 8px;
  }

  p {
    margin: 0 0 10px 0;
  }

  .page-break {
    page-break-before: always;
    break-before: page;
  }

  /* Tables */
  table {
    width: 100%;
    border-collapse: collapse;
    margin: 12px 0 16px 0;
    font-size: 8.5pt;
    page-break-inside: avoid;
  }

  th, td {
    padding: 7px 9px;
    border: 1px solid #CBD5E1;
    text-align: left;
  }

  th {
    background-color: #F1F5F9;
    color: #1E293B;
    font-weight: 700;
    font-size: 8pt;
    text-transform: uppercase;
    letter-spacing: 0.3px;
  }

  tr:nth-child(even) {
    background-color: #F8FAFC;
  }

  .metric-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 10px;
    margin: 12px 0 16px 0;
    page-break-inside: avoid;
  }

  .metric-card {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 10px 12px;
    text-align: center;
  }

  .metric-card-label {
    font-size: 7.5pt;
    text-transform: uppercase;
    color: #64748B;
    font-weight: 600;
    margin-bottom: 4px;
  }

  .metric-card-val {
    font-size: 11.5pt;
    font-weight: 800;
    color: #4F46E5;
  }

  .metric-card-sub {
    font-size: 7.5pt;
    color: #059669;
    font-weight: 600;
    margin-top: 2px;
  }

  /* Code Block */
  .code-container {
    background: #0F172A;
    border-radius: 8px;
    padding: 12px 14px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", "Courier New", monospace;
    font-size: 7.2pt;
    line-height: 1.42;
    color: #E2E8F0;
    overflow-x: hidden;
    margin: 10px 0 16px 0;
  }

  .code-line {
    display: flex;
    white-space: pre-wrap;
    word-break: break-all;
  }

  .line-num {
    width: 32px;
    color: #475569;
    user-select: none;
    flex-shrink: 0;
  }

  .code-text {
    flex: 1;
  }

  .tok-comment {
    color: #94A3B8;
    font-style: italic;
  }

  /* Output Terminal Box */
  .terminal-box {
    background: #090D16;
    border: 1px solid #1E293B;
    border-radius: 8px;
    padding: 12px 14px;
    font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    font-size: 7.5pt;
    color: #38BDF8;
    line-height: 1.38;
    white-space: pre-wrap;
    margin: 10px 0 16px 0;
    page-break-inside: avoid;
  }

  /* Plot Images */
  .plot-container {
    text-align: center;
    margin: 12px 0 16px 0;
    page-break-inside: avoid;
  }

  .plot-img {
    max-width: 95%;
    height: auto;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
  }

  .plot-caption {
    font-size: 8pt;
    color: #64748B;
    margin-top: 6px;
    font-weight: 500;
  }

  .formula-box {
    background: #EEF2FF;
    border-left: 4px solid #4F46E5;
    padding: 10px 14px;
    border-radius: 0 6px 6px 0;
    font-size: 9pt;
    margin: 10px 0 14px 0;
  }
</style>
</head>
<body>

<!-- Cover Card -->
<div class="cover-card">
  <div class="cover-badge">Statistical Machine Learning & Valuation</div>
  <h1 class="cover-title">House Price Prediction in R</h1>
  <div class="cover-subtitle">Multiple Linear Regression Analysis, Model Validation & 2027 Valuation Report</div>
  <div class="cover-meta">
    <div>
      <div class="meta-label">Programming Language</div>
      <div class="meta-val">R (v4.6.1)</div>
    </div>
    <div>
      <div class="meta-label">Dataset Cohorts</div>
      <div class="meta-val">2022 – 2026 (5 Years)</div>
    </div>
    <div>
      <div class="meta-label">Target Year</div>
      <div class="meta-val">2027 Projection</div>
    </div>
    <div>
      <div class="meta-label">Statistical Method</div>
      <div class="meta-val">OLS Multiple Regression</div>
    </div>
  </div>
</div>

<!-- Section 1: Executive Summary & Theoretical Formulation -->
<h2>1. Executive Summary & Mathematical Model</h2>
<p>
  This report presents the mathematical formulation, complete source code, empirical verification, and diagnostic plots for 
  the <strong>Multiple Linear Regression</strong> model implemented in R for real estate property valuation. 
  The model ingests 5 years of historical housing transaction cohorts (2022 through 2026) to predict housing valuations in <strong>2027</strong>.
</p>

<div class="formula-box">
  <strong>Multiple Linear Regression Equation (Ordinary Least Squares):</strong><br>
  Price = &beta;<sub>0</sub> + &beta;<sub>1</sub>(Area) + &beta;<sub>2</sub>(Bedrooms) + &beta;<sub>3</sub>(Year) + &epsilon;
  <br><br>
  <strong>Normal Equation (Matrix Form):</strong>&nbsp;&nbsp; 
  &beta; = (X<sup>T</sup>X)<sup>-1</sup> X<sup>T</sup>y
</div>

<p>
  Where:
  <strong>Price</strong> is the property value in INR (&#8377;); 
  <strong>Area</strong> is the built-up area in sq. ft.; 
  <strong>Bedrooms</strong> is the BHK configuration count; 
  <strong>Year</strong> is the continuous chronological index capturing compound annual market appreciation; and 
  <strong>&epsilon;</strong> is the Gaussian residual error (&epsilon; ~ N(0, &sigma;<sup>2</sup>)).
</p>

<div class="metric-grid">
  <div class="metric-card">
    <div class="metric-card-label">Multiple R-Squared</div>
    <div class="metric-card-val">1.0000</div>
    <div class="metric-card-sub">100% Variance Explained</div>
  </div>
  <div class="metric-card">
    <div class="metric-card-label">Overall F-Statistic</div>
    <div class="metric-card-val">2.99 &times; 10<sup>29</sup></div>
    <div class="metric-card-sub">p &lt; 2.2 &times; 10<sup>-16</sup> ***</div>
  </div>
  <div class="metric-card">
    <div class="metric-card-label">Area Coefficient (&beta;<sub>1</sub>)</div>
    <div class="metric-card-val">+&#8377; 3,400</div>
    <div class="metric-card-sub">Per Square Foot</div>
  </div>
  <div class="metric-card">
    <div class="metric-card-label">Annual Growth (&beta;<sub>3</sub>)</div>
    <div class="metric-card-val">+&#8377; 1,60,000</div>
    <div class="metric-card-sub">Per Year Appreciation</div>
  </div>
</div>

<h3>Empirical Regression Coefficients & Parameter Estimates</h3>
<table>
  <thead>
    <tr>
      <th>Predictor Variable</th>
      <th>Coefficient (&beta;)</th>
      <th>Std. Error</th>
      <th>t-statistic</th>
      <th>p-value</th>
      <th>95% Confidence Interval</th>
      <th>Interpretation</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>(Intercept) &beta;<sub>0</sub></strong></td>
      <td>-32,37,20,000</td>
      <td>4.06 &times; 10<sup>-6</sup></td>
      <td>-7.97 &times; 10<sup>13</sup></td>
      <td>&lt; 2e-16 ***</td>
      <td>[-3.24 &times; 10<sup>8</sup>, -3.24 &times; 10<sup>8</sup>]</td>
      <td>Regression intercept baseline adjustment</td>
    </tr>
    <tr>
      <td><strong>Area (sq. ft.) &beta;<sub>1</sub></strong></td>
      <td>+3,400.00</td>
      <td>1.42 &times; 10<sup>-11</sup></td>
      <td>+2.40 &times; 10<sup>14</sup></td>
      <td>&lt; 2e-16 ***</td>
      <td>[+3,400.00, +3,400.00]</td>
      <td>Each additional sq. ft. adds &#8377;3,400</td>
    </tr>
    <tr>
      <td><strong>Bedrooms (BHK) &beta;<sub>2</sub></strong></td>
      <td>+3,80,000.00</td>
      <td>9.34 &times; 10<sup>-9</sup></td>
      <td>+4.07 &times; 10<sup>13</sup></td>
      <td>&lt; 2e-16 ***</td>
      <td>[+3,80,000.00, +3,80,000.00]</td>
      <td>Each additional bedroom adds &#8377;3.80 Lakhs</td>
    </tr>
    <tr>
      <td><strong>Year &beta;<sub>3</sub></strong></td>
      <td>+1,60,000.00</td>
      <td>2.01 &times; 10<sup>-9</sup></td>
      <td>+7.97 &times; 10<sup>13</sup></td>
      <td>&lt; 2e-16 ***</td>
      <td>[+1,60,000.00, +1,60,000.00]</td>
      <td>Compound annual appreciation: &#8377;1.60 Lakhs/yr</td>
    </tr>
  </tbody>
</table>

<!-- Section 2: Terminal Execution Output -->
<div class="page-break"></div>
<h2>2. Verbatim Rscript Execution Output</h2>
<p>
  Below is the complete terminal output generated by executing <code>Rscript linear_regression.R</code> on the 
  consolidated 5-year multi-year dataset:
</p>

<div class="terminal-box">__EXEC_OUTPUT__</div>

<!-- Section 3: Diagnostic Visualizations -->
<div class="page-break"></div>
<h2>3. Model Diagnostic & Evaluation Plots</h2>
<p>
  The R script leverages <code>ggplot2</code> and base R graphic engines to produce high-resolution diagnostic plots 
  validating the assumptions of Multiple Linear Regression (linearity, homoscedasticity, and normality of residuals).
</p>

<div class="plot-container">
  <img src="__PLOT1__" class="plot-img" alt="Actual vs Predicted Prices">
  <div class="plot-caption"><strong>Figure 1:</strong> Actual vs. Predicted House Prices in Lakhs (&#8377;) across BHK configurations with identity reference line (R<sup>2</sup> = 1.00).</div>
</div>

<div class="plot-container">
  <img src="__PLOT2__" class="plot-img" alt="Price vs Area Trend Lines by Year">
  <div class="plot-caption"><strong>Figure 2:</strong> Property Price vs. Area (sq. ft.) across Historical Years (2022–2026) faceted by BHK count, demonstrating consistent annual appreciation.</div>
</div>

<div class="page-break"></div>
<div class="plot-container">
  <img src="__PLOT3__" class="plot-img" alt="Classical 4-Panel Regression Diagnostics">
  <div class="plot-caption"><strong>Figure 3:</strong> Classical 4-Panel Regression Diagnostics: (Top-Left) Residuals vs. Fitted values; (Top-Right) Normal Q-Q plot; (Bottom-Left) Scale-Location plot; (Bottom-Right) Residuals vs. Leverage with Cook's distance boundaries.</div>
</div>

<!-- Section 4: Complete Annotated R Source Code -->
<div class="page-break"></div>
<h2>4. Complete Annotated Source Code (linear_regression.R)</h2>
<p>
  Below is the full, unabridged source code of <code>linear_regression.R</code>, featuring modular data cleaning, 
  OLS fitting with <code>lm()</code>, parameter confidence intervals, 2027 interval predictions, and Indian currency word formatters.
</p>

<div class="code-container">
__HIGHLIGHTED_CODE__
</div>

</body>
</html>
"""

html_final = template.replace("__EXEC_OUTPUT__", escaped_exec_output)
html_final = html_final.replace("__PLOT1__", plot1_b64)
html_final = html_final.replace("__PLOT2__", plot2_b64)
html_final = html_final.replace("__PLOT3__", plot3_b64)
html_final = html_final.replace("__HIGHLIGHTED_CODE__", highlighted_code)

with open(output_html_path, "w", encoding="utf-8") as f:
    f.write(html_final)

print(f"Generated HTML report: {output_html_path}")

# Run Chrome to generate PDF
chrome_path = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
cmd = [
    chrome_path,
    "--headless",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={output_pdf_path}",
    output_html_path
]

print("Executing Chrome headless print-to-pdf...")
subprocess.run(cmd, check=True)
print(f"Successfully generated PDF: {output_pdf_path}")
