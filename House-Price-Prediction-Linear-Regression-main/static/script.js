/**
 * House Price Prediction Using Linear Regression — Client JavaScript
 * Session-based isolated state:
 * - When page opens or refreshes: all 5 cards show Browse File (0/5 Datasets Ready).
 * - Uploading year X displays success checkmark, filename, records, and red Remove button for that year only.
 * - Removing year X restores only that year's Browse File interface.
 * - Clean responsive UI filling the full viewport.
 */

// Generate a unique session ID for this browser tab / visit
// Refreshing or reopening the page naturally creates a fresh session
const SESSION_ID = 'sess_' + Math.random().toString(36).substring(2, 10) + '_' + Date.now();

let selectedBedrooms = 2; // Default 2 BHK matching reference
let isModelReady = false;
const YEARS = [2022, 2023, 2024, 2025, 2026];

document.addEventListener('DOMContentLoaded', () => {
  setupUploadCards();
  // Initialize all cards to Browse File state immediately on load
  YEARS.forEach(yr => setCardState(yr, 'idle'));
  fetchInitialStatus();
});

/**
 * Configure drag-and-drop and file input change events for all 5 upload cards.
 */
function setupUploadCards() {
  YEARS.forEach(year => {
    const dropZone = document.getElementById(`drop-zone-${year}`);
    const fileInput = document.getElementById(`file-input-${year}`);

    if (!dropZone || !fileInput) return;

    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
      dropZone.addEventListener(eventName, preventDefaults, false);
      document.body.addEventListener(eventName, preventDefaults, false);
    });

    // Highlight drop zone on drag over
    ['dragenter', 'dragover'].forEach(eventName => {
      dropZone.addEventListener(eventName, () => dropZone.classList.add('drag-over'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropZone.addEventListener(eventName, () => dropZone.classList.remove('drag-over'), false);
    });

    // Handle dropped files
    dropZone.addEventListener('drop', (e) => {
      const dt = e.dataTransfer;
      const files = dt.files;
      if (files && files.length > 0) {
        uploadYearFile(year, files[0]);
      }
    }, false);

    // Handle file selected via file chooser dialog
    fileInput.addEventListener('change', (e) => {
      if (e.target.files && e.target.files.length > 0) {
        uploadYearFile(year, e.target.files[0]);
      }
    });
  });
}

function preventDefaults(e) {
  e.preventDefault();
  e.stopPropagation();
}

/**
 * Trigger file selection dialog for a specific year
 */
function triggerFileInput(year) {
  const input = document.getElementById(`file-input-${year}`);
  if (input) {
    input.value = ''; // Reset value to permit re-uploading same file
    input.click();
  }
}

/**
 * Update UI state of a specific year card (idle, loading, success, error)
 */
function setCardState(year, state, details = {}) {
  const dropZone = document.getElementById(`drop-zone-${year}`);
  if (!dropZone) return;

  const idleState = dropZone.querySelector('.drop-state-idle');
  const loadingState = dropZone.querySelector('.drop-state-loading');
  const successState = dropZone.querySelector('.drop-state-success');
  const errorState = dropZone.querySelector('.drop-state-error');

  if (idleState) idleState.style.display = 'none';
  if (loadingState) loadingState.style.display = 'none';
  if (successState) successState.style.display = 'none';
  if (errorState) errorState.style.display = 'none';

  if (state === 'idle') {
    if (idleState) idleState.style.display = 'flex';
  } else if (state === 'loading') {
    if (loadingState) loadingState.style.display = 'flex';
  } else if (state === 'success') {
    if (successState) {
      successState.style.display = 'flex';
      const nameEl = successState.querySelector('.file-name');
      const recordTextEl = successState.querySelector('.record-count-text');
      if (nameEl) {
        nameEl.textContent = details.filename || `data_${year}.csv`;
        nameEl.title = details.filename || `data_${year}.csv`;
      }
      if (recordTextEl) {
        recordTextEl.textContent = `${details.records || 0} records`;
      }
    }
  } else if (state === 'error') {
    if (errorState) {
      errorState.style.display = 'flex';
      const msgEl = errorState.querySelector('.error-msg');
      if (msgEl) {
        msgEl.textContent = details.error || 'Failed to upload file.';
        msgEl.title = details.error || 'Failed to upload file.';
      }
    }
  }
}

/**
 * Update the upload progress readiness badge (e.g. 0/5 Datasets Ready, 5/5 Datasets Ready)
 */
function updateStatusIndicators(yearsData, modelReady) {
  let uploadedCount = 0;

  YEARS.forEach(year => {
    const yrStr = year.toString();
    const info = yearsData && yearsData[yrStr];
    if (info && info.uploaded) {
      uploadedCount++;
    }
  });

  const progressBadge = document.getElementById('upload-progress-badge');
  const progressText = document.getElementById('progress-text');
  if (progressText && progressBadge) {
    progressText.textContent = `${uploadedCount}/5 Datasets Ready`;
    if (uploadedCount === 5) {
      progressBadge.classList.remove('pending-status');
    } else {
      progressBadge.classList.add('pending-status');
    }
  }

  isModelReady = Boolean(modelReady && uploadedCount > 0);
  const btnPredict = document.getElementById('btn-predict');
  if (btnPredict) {
    if (!isModelReady) {
      btnPredict.title = 'Please upload at least one historical dataset (2022–2026) to enable prediction.';
    } else {
      btnPredict.removeAttribute('title');
    }
  }

  // If no datasets are uploaded, ensure price card displays empty placeholder state
  if (uploadedCount === 0) {
    const emptyState = document.getElementById('price-empty-state');
    const resultState = document.getElementById('price-result-state');
    if (emptyState) emptyState.style.display = 'flex';
    if (resultState) resultState.style.display = 'none';
  }
}

/**
 * Upload a CSV/XLSX file for a specific year to Flask backend
 */
async function uploadYearFile(year, file) {
  if (!file) return;

  const validExts = ['.csv', '.xlsx', '.xls'];
  const fileNameLower = file.name.toLowerCase();
  const isValidExt = validExts.some(ext => fileNameLower.endsWith(ext));

  if (!isValidExt) {
    setCardState(year, 'error', {
      error: 'Unsupported format. Please upload .csv or .xlsx file.'
    });
    return;
  }

  // Set loading state
  setCardState(year, 'loading');
  hideAlert();

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch(`/api/upload/${year}`, {
      method: 'POST',
      headers: {
        'X-Session-ID': SESSION_ID
      },
      body: formData
    });

    const data = await res.json();

    if (res.ok && data.success) {
      setCardState(year, 'success', {
        filename: data.filename || file.name,
        records: data.records
      });
      // Refresh status indicators across all years
      await fetchInitialStatus();
    } else {
      setCardState(year, 'error', {
        error: data.error || 'Upload failed.'
      });
    }
  } catch (err) {
    setCardState(year, 'error', {
      error: 'Network error or backend unavailable.'
    });
  }
}

/**
 * Remove a specific year's dataset and restore Browse File interface
 */
async function removeYearFile(year) {
  hideAlert();
  try {
    const res = await fetch(`/api/remove/${year}`, {
      method: 'POST',
      headers: {
        'X-Session-ID': SESSION_ID
      }
    });
    const data = await res.json();
    if (res.ok && data.success) {
      setCardState(year, 'idle');
      await fetchInitialStatus();
    } else {
      showAlert(data.error || `Failed to remove dataset for ${year}.`);
    }
  } catch (err) {
    showAlert(`Network error while removing ${year} dataset.`);
  }
}

/**
 * Fetch initial upload and model status from backend for current session
 */
async function fetchInitialStatus() {
  try {
    const res = await fetch('/api/status', {
      headers: {
        'X-Session-ID': SESSION_ID
      }
    });
    const data = await res.json();

    if (res.ok && data.success && data.years) {
      YEARS.forEach(year => {
        const yrInfo = data.years[year.toString()];
        if (yrInfo && yrInfo.uploaded) {
          setCardState(year, 'success', {
            filename: yrInfo.filename,
            records: yrInfo.records
          });
        } else {
          setCardState(year, 'idle');
        }
      });
      updateStatusIndicators(data.years, data.model_ready);
    }
  } catch (err) {
    console.warn('Could not fetch initial status:', err);
  }
}

/**
 * Handle Bedroom Selection (1 BHK, 2 BHK, 3 BHK, 4 BHK)
 */
function selectBedrooms(bhk) {
  selectedBedrooms = parseInt(bhk, 10);
  const buttons = document.querySelectorAll('.btn-bhk');
  buttons.forEach(btn => {
    if (parseInt(btn.getAttribute('data-bhk'), 10) === selectedBedrooms) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });
}

/**
 * Show alert message in prediction section
 */
function showAlert(message) {
  const alertEl = document.getElementById('predict-alert');
  if (alertEl) {
    alertEl.textContent = message;
    alertEl.style.display = 'block';
  }
}

/**
 * Hide alert message
 */
function hideAlert() {
  const alertEl = document.getElementById('predict-alert');
  if (alertEl) {
    alertEl.style.display = 'none';
    alertEl.textContent = '';
  }
}

/**
 * Handle Prediction Form Submission
 */
async function handlePrediction(event) {
  event.preventDefault();
  hideAlert();

  const areaInput = document.getElementById('area-input');
  const areaVal = parseFloat(areaInput.value);

  if (isNaN(areaVal) || areaVal <= 0) {
    showAlert('Please enter a valid positive area in sq. ft.');
    areaInput.focus();
    return;
  }

  if (!isModelReady) {
    showAlert('Please upload at least one historical dataset (2022–2026) above to train the model before predicting.');
    const uploadCard = document.querySelector('.upload-main-card');
    if (uploadCard) {
      uploadCard.style.boxShadow = '0 0 0 3px rgba(99, 102, 241, 0.35)';
      setTimeout(() => { uploadCard.style.boxShadow = ''; }, 1200);
    }
    return;
  }

  const btnPredict = document.getElementById('btn-predict');
  const originalBtnHTML = btnPredict.innerHTML;
  btnPredict.disabled = true;
  btnPredict.innerHTML = '<span class="spinner" style="width:16px;height:16px;border-width:2px;display:inline-block;margin:0 6px 0 0;vertical-align:middle;"></span> Calculating Estimate...';

  try {
    const response = await fetch('/api/predict', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Session-ID': SESSION_ID
      },
      body: JSON.stringify({
        bedrooms: selectedBedrooms,
        area: areaVal,
        target_year: 2027
      })
    });

    const data = await response.json();

    if (response.ok && data.success) {
      // Hide empty state and show calculated result state
      const emptyState = document.getElementById('price-empty-state');
      const resultState = document.getElementById('price-result-state');
      if (emptyState) emptyState.style.display = 'none';
      if (resultState) resultState.style.display = 'flex';

      // Update Price Card
      const amountEl = document.getElementById('price-card-amount');
      const wordsEl = document.getElementById('price-card-words');
      const metaBhk = document.getElementById('meta-bhk');
      const metaArea = document.getElementById('meta-area');
      const metaYear = document.getElementById('meta-year');

      if (amountEl) amountEl.textContent = data.formatted_price;
      if (wordsEl) wordsEl.textContent = data.price_words;

      // Populate metadata tags
      if (metaBhk) metaBhk.textContent = `${selectedBedrooms} BHK`;
      if (metaArea) metaArea.textContent = `${Math.round(areaVal).toLocaleString()} sq. ft.`;
      if (metaYear) metaYear.textContent = `Year: ${data.target_year || 2027}`;

      // Smooth pop animation
      if (amountEl) {
        amountEl.style.transform = 'scale(1.06)';
        setTimeout(() => {
          amountEl.style.transform = 'scale(1)';
        }, 220);
      }

    } else {
      showAlert(data.error || 'Failed to calculate prediction.');
    }
  } catch (err) {
    showAlert('Network error: Unable to reach prediction server.');
  } finally {
    btnPredict.disabled = false;
    btnPredict.innerHTML = originalBtnHTML;
  }
}
