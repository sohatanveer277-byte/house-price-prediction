import os
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error

REQUIRED_COLUMNS = ['Area', 'Bedrooms', 'Price']
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')
MODEL_PATH = os.path.join(MODEL_DIR, 'model.joblib')


def format_inr(number):
    """
    Format a number as Indian Currency string, e.g., 5280000 -> '₹ 52,80,000'
    """
    try:
        val = int(round(float(number)))
    except (ValueError, TypeError):
        return "₹ 0"
    
    is_negative = val < 0
    s = str(abs(val))
    
    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last3
        
    return f"{'-' if is_negative else ''}₹ {formatted}"


def number_to_inr_words(number):
    """
    Convert a numeric price to Indian numbering words,
    e.g., 5280000 -> 'Fifty Two Lakhs Eighty Thousand Rupees (Approx.)'
    """
    try:
        val = int(round(float(number)))
    except (ValueError, TypeError):
        return "Zero Rupees"
        
    if val <= 0:
        return "Zero Rupees"
        
    ones = [
        "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
        "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
        "Seventeen", "Eighteen", "Nineteen"
    ]
    tens = [
        "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"
    ]

    def two_digits(n):
        if n < 20:
            return ones[n]
        return tens[n // 10] + ("" if n % 10 == 0 else " " + ones[n % 10])

    def three_digits(n):
        h = n // 100
        rem = n % 100
        parts = []
        if h > 0:
            parts.append(ones[h] + " Hundred")
        if rem > 0:
            parts.append(two_digits(rem))
        return " ".join(parts)

    crore = val // 10000000
    rem = val % 10000000
    lakh = rem // 100000
    rem = rem % 100000
    thousand = rem // 1000
    rem = rem % 1000
    hundreds = rem

    parts = []
    if crore > 0:
        parts.append(two_digits(crore) + (" Crore" if crore == 1 else " Crores"))
    if lakh > 0:
        parts.append(two_digits(lakh) + (" Lakh" if lakh == 1 else " Lakhs"))
    if thousand > 0:
        parts.append(two_digits(thousand) + " Thousand")
    if hundreds > 0:
        parts.append(three_digits(hundreds))

    words = " ".join([p for p in parts if p]).strip()
    return f"{words} Rupees (Approx.)" if words else "Zero Rupees"


def validate_and_clean_dataframe(df, year):
    """
    Validate that the DataFrame has required columns (Area, Bedrooms, Price),
    check numeric validity, positive values, and return cleaned DataFrame.
    """
    if df is None or df.empty:
        raise ValueError("Uploaded file is empty.")

    # Normalize column names: strip spaces and case-insensitive matching
    col_map = {}
    for col in df.columns:
        norm = str(col).strip().lower()
        if norm == 'area':
            col_map[col] = 'Area'
        elif norm in ['bedrooms', 'bedroom', 'bhk']:
            col_map[col] = 'Bedrooms'
        elif norm in ['price', 'cost', 'house price']:
            col_map[col] = 'Price'

    df = df.rename(columns=col_map)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required column(s): {', '.join(missing)}. File must contain Area, Bedrooms, Price.")

    # Filter to required columns
    cleaned = df[REQUIRED_COLUMNS].copy()

    # Convert to numeric, errors='coerce' to identify invalid strings
    for col in REQUIRED_COLUMNS:
        cleaned[col] = pd.to_numeric(cleaned[col], errors='coerce')

    # Drop nulls caused by missing or unparseable non-numeric values
    initial_len = len(cleaned)
    cleaned = cleaned.dropna()
    dropped_nan = initial_len - len(cleaned)

    # Validate positive numbers
    cleaned = cleaned[cleaned['Area'] > 0]
    cleaned = cleaned[cleaned['Price'] > 0]
    cleaned = cleaned[cleaned['Bedrooms'] >= 1]
    cleaned['Bedrooms'] = cleaned['Bedrooms'].round().astype(int)

    # Drop duplicates
    cleaned = cleaned.drop_duplicates()

    if cleaned.empty:
        raise ValueError("No valid data rows found after validation. Ensure Area, Bedrooms, and Price are positive numbers.")

    cleaned['Year'] = int(year)
    return cleaned, dropped_nan


def read_uploaded_file(file_storage, year):
    """
    Read file from Flask FileStorage or local filepath (CSV or XLSX).
    """
    filename = getattr(file_storage, 'filename', str(file_storage)).lower()

    if filename.endswith('.csv'):
        # Seek if it's a stream
        if hasattr(file_storage, 'seek'):
            file_storage.seek(0)
        df = pd.read_csv(file_storage)
    elif filename.endswith(('.xlsx', '.xls')):
        if hasattr(file_storage, 'seek'):
            file_storage.seek(0)
        df = pd.read_excel(file_storage)
    else:
        raise ValueError("Unsupported file format. Please upload a .csv or .xlsx file.")

    return validate_and_clean_dataframe(df, year)


class HousingModelManager:
    """
    Manages combined historical datasets across years (2022-2026),
    trains scikit-learn Linear Regression, saves/loads joblib model,
    and performs 2027 price predictions.
    """
    def __init__(self, model_path=MODEL_PATH):
        self.model_path = model_path
        self.model = None
        self.feature_names = ['Area', 'Bedrooms', 'Year']
        self.os_ensure_dirs()
        self.load_model()

    def os_ensure_dirs(self):
        os.makedirs(os.path.dirname(self.model_path), exist_ok=True)

    def load_model(self):
        if os.path.exists(self.model_path):
            try:
                self.model = joblib.load(self.model_path)
            except Exception:
                self.model = None

    def train(self, combined_df):
        """
        Train LinearRegression model on combined dataset.
        Columns required: Area, Bedrooms, Year, Price.
        """
        if combined_df is None or len(combined_df) < 2:
            raise ValueError("At least 2 valid historical records are required to train a Linear Regression model.")

        X = combined_df[self.feature_names]
        y = combined_df['Price']

        # Ensure numeric type
        X = X.astype(float)
        y = y.astype(float)

        model = LinearRegression()
        model.fit(X, y)

        # Basic evaluation without fabrication
        metrics = {
            "record_count": len(combined_df),
            "years": sorted(list(combined_df['Year'].unique()))
        }

        if len(combined_df) >= 5:
            preds = model.predict(X)
            metrics["r2_score"] = float(r2_score(y, preds))
            metrics["mae"] = float(mean_absolute_error(y, preds))
            metrics["rmse"] = float(np.sqrt(mean_squared_error(y, preds)))

        # Save model
        self.os_ensure_dirs()
        joblib.dump(model, self.model_path)
        self.model = model

        return model, metrics

    def predict(self, area, bedrooms, target_year=2027):
        """
        Predict price for given area, bedrooms, and target_year (default 2027).
        """
        if self.model is None:
            self.load_model()
            if self.model is None:
                raise ValueError("Model is not trained yet. Please upload historical data.")

        area = float(area)
        bedrooms = int(bedrooms)
        target_year = int(target_year)

        if area <= 0:
            raise ValueError("Area must be greater than 0.")
        if bedrooms < 1:
            raise ValueError("Number of bedrooms must be at least 1.")

        features = pd.DataFrame([{
            'Area': area,
            'Bedrooms': bedrooms,
            'Year': target_year
        }], columns=self.feature_names)

        predicted_val = self.model.predict(features)[0]

        # In case of negative extrapolation from low values, protect baseline
        if predicted_val < 0:
            predicted_val = max(0, predicted_val)

        return float(predicted_val)
