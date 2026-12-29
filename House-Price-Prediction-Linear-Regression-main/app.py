import os
import json
import time
import shutil
import traceback
import pandas as pd
from flask import Flask, request, jsonify, render_template
from werkzeug.utils import secure_filename
from train_model import (
    HousingModelManager,
    read_uploaded_file,
    format_inr,
    number_to_inr_words,
    REQUIRED_COLUMNS
)

app = Flask(__name__)
app.secret_key = 'house_price_prediction_secret_key_2026'

# Base directories
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
SAMPLE_DIR = os.path.join(DATA_DIR, 'sample')
SESSIONS_DIR = os.path.join(DATA_DIR, 'sessions')

os.makedirs(SAMPLE_DIR, exist_ok=True)
os.makedirs(SESSIONS_DIR, exist_ok=True)

ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls'}
VALID_YEARS = [2022, 2023, 2024, 2025, 2026]


def get_session_id():
    """
    Extracts session ID from request header 'X-Session-ID' or query param.
    Defaults to 'default_session'.
    """
    sid = request.headers.get('X-Session-ID') or request.args.get('session_id')
    if sid:
        clean = secure_filename(str(sid)).strip()
        if clean:
            return clean
    return 'default_session'


def get_session_folder(sid):
    folder = os.path.join(SESSIONS_DIR, sid)
    os.makedirs(folder, exist_ok=True)
    return folder


def get_metadata(sid):
    meta_file = os.path.join(get_session_folder(sid), 'metadata.json')
    if os.path.exists(meta_file):
        try:
            with open(meta_file, 'r') as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_metadata(sid, meta):
    meta_file = os.path.join(get_session_folder(sid), 'metadata.json')
    tmp_file = meta_file + '.tmp'
    try:
        with open(tmp_file, 'w') as f:
            json.dump(meta, f, indent=2)
        os.replace(tmp_file, meta_file)
    except Exception as e:
        print(f"Error saving metadata for session {sid}: {e}")


def get_session_combined_dataset(sid):
    """
    Combines all currently uploaded yearly files for a given session.
    """
    all_dfs = []
    meta = get_metadata(sid)
    folder = get_session_folder(sid)
    for yr in VALID_YEARS:
        yr_str = str(yr)
        if yr_str in meta and meta[yr_str].get('uploaded'):
            csv_path = os.path.join(folder, f'data_{yr}.csv')
            if os.path.exists(csv_path):
                try:
                    df = pd.read_csv(csv_path)
                    df['Year'] = int(yr)
                    all_dfs.append(df)
                except Exception as e:
                    print(f"Error reading {csv_path}: {e}")

    if all_dfs:
        return pd.concat(all_dfs, ignore_index=True)
    return None


def get_session_model_manager(sid):
    model_path = os.path.join(get_session_folder(sid), 'model.joblib')
    return HousingModelManager(model_path)


def retrain_active_model(sid):
    """
    Retrains the Linear Regression model on all available uploaded datasets for this session.
    """
    combined = get_session_combined_dataset(sid)
    manager = get_session_model_manager(sid)
    if combined is not None and len(combined) >= 2:
        try:
            manager.train(combined)
            return True, len(combined)
        except Exception as e:
            print(f"Retraining error for session {sid}: {e}")
            return False, 0
    else:
        # If not enough records, remove model file
        if os.path.exists(manager.model_path):
            try:
                os.remove(manager.model_path)
            except OSError:
                pass
        manager.model = None
        return False, 0


def cleanup_old_sessions():
    """Removes session directories older than 24 hours to prevent disk buildup."""
    now = time.time()
    try:
        for item in os.listdir(SESSIONS_DIR):
            p = os.path.join(SESSIONS_DIR, item)
            if os.path.isdir(p) and item != 'default_session':
                if now - os.path.getmtime(p) > 86400:
                    shutil.rmtree(p, ignore_errors=True)
    except Exception:
        pass


@app.route('/')
def index():
    cleanup_old_sessions()
    return render_template('index.html')


@app.route('/api/status', methods=['GET'])
def get_status():
    sid = get_session_id()
    meta = get_metadata(sid)
    years_status = {}
    total_records = 0
    uploaded_years = []

    for yr in VALID_YEARS:
        yr_str = str(yr)
        if yr_str in meta and meta[yr_str].get('uploaded'):
            records = meta[yr_str].get('records', 0)
            years_status[yr_str] = {
                'uploaded': True,
                'filename': meta[yr_str].get('original_filename', f'data_{yr}.csv'),
                'records': records
            }
            total_records += records
            uploaded_years.append(yr)
        else:
            years_status[yr_str] = {
                'uploaded': False,
                'filename': None,
                'records': 0
            }

    manager = get_session_model_manager(sid)
    model_ready = manager.model is not None and total_records >= 2

    return jsonify({
        'success': True,
        'session_id': sid,
        'years': years_status,
        'total_records': total_records,
        'uploaded_years': uploaded_years,
        'model_ready': model_ready
    })


@app.route('/api/upload/<int:year>', methods=['POST'])
def upload_file(year):
    sid = get_session_id()
    if year not in VALID_YEARS:
        return jsonify({
            'success': False,
            'error': f"Invalid year {year}. Must be one of 2022 to 2026."
        }), 400

    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': "No file uploaded. Please select a .csv or .xlsx file."
        }), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': "No file selected."
        }), 400

    filename = secure_filename(file.filename)
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else ''
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({
            'success': False,
            'error': f"Unsupported format '{ext}'. Only .csv and .xlsx files are supported."
        }), 400

    try:
        # Validate and clean data
        df_cleaned, dropped_nan = read_uploaded_file(file, year)

        # Save validated data to session storage
        folder = get_session_folder(sid)
        dest_csv = os.path.join(folder, f'data_{year}.csv')
        df_cleaned[REQUIRED_COLUMNS].to_csv(dest_csv, index=False)

        # Update session metadata
        meta = get_metadata(sid)
        meta[str(year)] = {
            'uploaded': True,
            'original_filename': file.filename,
            'records': len(df_cleaned),
            'dropped_invalid_rows': dropped_nan
        }
        save_metadata(sid, meta)

        # Retrain model with session data
        model_ready, total_recs = retrain_active_model(sid)

        msg = f"Successfully uploaded {len(df_cleaned)} records for {year}."
        if dropped_nan > 0:
            msg += f" ({dropped_nan} invalid/empty rows were cleaned)."

        return jsonify({
            'success': True,
            'session_id': sid,
            'year': year,
            'filename': file.filename,
            'records': len(df_cleaned),
            'total_records': total_recs,
            'model_ready': model_ready,
            'message': msg
        })

    except ValueError as ve:
        return jsonify({
            'success': False,
            'error': str(ve)
        }), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': f"Error parsing file: {str(e)}"
        }), 500


@app.route('/api/remove/<int:year>', methods=['POST', 'DELETE'])
def remove_file(year):
    sid = get_session_id()
    if year not in VALID_YEARS:
        return jsonify({'success': False, 'error': f"Invalid year {year}."}), 400

    meta = get_metadata(sid)
    yr_str = str(year)
    if yr_str in meta:
        del meta[yr_str]
        save_metadata(sid, meta)

    folder = get_session_folder(sid)
    csv_path = os.path.join(folder, f'data_{year}.csv')
    if os.path.exists(csv_path):
        try:
            os.remove(csv_path)
        except OSError:
            pass

    model_ready, total_recs = retrain_active_model(sid)

    return jsonify({
        'success': True,
        'session_id': sid,
        'year': year,
        'total_records': total_recs,
        'model_ready': model_ready,
        'message': f"Removed data for {year}."
    })


@app.route('/api/reset', methods=['POST'])
def reset_session():
    sid = get_session_id()
    folder = get_session_folder(sid)
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder, exist_ok=True)
    return jsonify({
        'success': True,
        'session_id': sid,
        'message': 'Session cleared successfully.'
    })


@app.route('/api/predict', methods=['POST'])
def predict():
    sid = get_session_id()
    data = request.get_json() or {}
    bedrooms = data.get('bedrooms')
    area = data.get('area')
    target_year = int(data.get('year') or data.get('target_year') or 2027)

    if bedrooms is None or area is None:
        return jsonify({
            'success': False,
            'error': "Please provide both number of bedrooms and area."
        }), 400

    try:
        bedrooms = int(bedrooms)
        area = float(area)
    except (ValueError, TypeError):
        return jsonify({
            'success': False,
            'error': "Invalid input: Area and Bedrooms must be numeric."
        }), 400

    if area <= 0:
        return jsonify({
            'success': False,
            'error': "Area must be a positive number greater than 0."
        }), 400

    if bedrooms < 1 or bedrooms > 10:
        return jsonify({
            'success': False,
            'error': "Bedrooms must be between 1 and 10 BHK."
        }), 400

    manager = get_session_model_manager(sid)
    if manager.model is None:
        return jsonify({
            'success': False,
            'error': "Insufficient historical data. Please upload at least one year of historical data (2022–2026) with Area, Bedrooms, and Price to train the Linear Regression model."
        }), 400

    try:
        predicted_price = manager.predict(area=area, bedrooms=bedrooms, target_year=target_year)
        formatted_price = format_inr(predicted_price)
        price_words = number_to_inr_words(predicted_price)

        meta = get_metadata(sid)
        uploaded_years = [int(y) for y in meta.keys() if meta[y].get('uploaded')]

        return jsonify({
            'success': True,
            'session_id': sid,
            'predicted_price': predicted_price,
            'formatted_price': formatted_price,
            'price_words': price_words,
            'bedrooms': bedrooms,
            'area': area,
            'target_year': target_year,
            'uploaded_years': sorted(uploaded_years),
            'disclaimer': f"This is an estimated price for {target_year} based on the uploaded historical data using Linear Regression. Actual market prices may vary."
        })

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
