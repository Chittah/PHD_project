# Troubleshooting Guide - TM Lifetime Analyzer

## Table of Contents
1. [Data Loading Issues](#data-loading-issues)
2. [Fitting Problems](#fitting-problems)
3. [Poor Fit Quality](#poor-fit-quality)
4. [Parameter Interpretation](#parameter-interpretation)
5. [Performance Issues](#performance-issues)
6. [Common Error Messages](#common-error-messages)

---

## Data Loading Issues

### Q: "FileNotFoundError: No such file or directory"

**Problem:** File path is incorrect or file doesn't exist.

**Solutions:**
```python
from pathlib import Path

# Verify file exists
filepath = 'data/my_file.csv'
if not Path(filepath).exists():
    print(f"File not found: {filepath}")

# Use absolute path
from pathlib import Path
abs_path = Path('/absolute/path/to/file.csv')

# List files in directory
import os
files = os.listdir('data/')
print(files)
```

---

### Q: "KeyError: 'time' column not found"

**Problem:** Column name doesn't match the file.

**Solution:**
```python
import pandas as pd

# Check actual column names
df = pd.read_csv('data.csv')
print(df.columns)  # Print actual names

# Load with correct column names
time, intensity = processor.load_from_csv(
    'data.csv',
    time_column='time_microseconds',  # Use actual name
    intensity_column='intensity_counts'
)
```

---

### Q: "ValueError: could not convert string to float"

**Problem:** Data contains non-numeric values or special characters.

**Solutions:**
1. Check for headers in data rows
2. Use `skip_rows` parameter
3. Clean data before loading

```python
# Skip first 5 rows
time, intensity = processor.load_from_csv(
    'data.csv',
    skip_rows=5
)

# For JSON: ensure numeric values
import json
with open('data.json', 'r') as f:
    data = json.load(f)
    # Verify data['data']['time'] contains floats
```

---

## Fitting Problems

### Q: Fitting fails with "singular matrix" error

**Problem:** Levenberg-Marquardt algorithm encounters numerical issues.

**Causes:**
- Initial guess too far from true values
- Parameters not independent
- Data too noisy
- Time units causing numerical overflow

**Solutions:**

```python
# Try different initial guess
params = model.fit_bi_exponential(
    time, intensity,
    doping_yb, doping_tm,
    initial_guess=(200, 5000, 0.5, 0.5)  # Different guess
)

# Try with preprocessed data
time_p, intensity_p = processor.preprocess_data(
    time, intensity,
    baseline_correction=True,
    smoothing=True
)

# Use time normalization to avoid overflow
time_normalized = time / np.max(time)  # Scale to [0, 1]
```

---

### Q: Fitting returns None (convergence failure)

**Problem:** Optimizer failed to converge within max iterations.

**Debugging:**
```python
import warnings

# Show warnings
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    params = model.fit_bi_exponential(time, intensity, yb, tm)
    if w:
        for warning in w:
            print(f"Warning: {warning.message}")

# Print convergence details
print(f"Fit result: {params}")
```

**Solutions:**
1. Improve data quality (reduce noise)
2. Better baseline correction
3. Extend time range
4. Try simpler model (bi-exponential vs. rise-time)

---

### Q: "OverflowError: math range error"

**Problem:** Numbers are too large for floating-point representation.

**Cause:** Time values in nanoseconds with large decay times.

**Solution:**
```python
# Convert to consistent units (microseconds)
time_us = time_ns / 1000  # Convert from ns to μs
tau_us = 1500  # In microseconds

# Or normalize
time_norm = time / np.max(time)
```

---

## Poor Fit Quality

### Q: R² < 0.95 - what does this mean?

**Interpretation:**
- R² = 0.99: Excellent fit
- R² = 0.95-0.99: Good fit
- R² = 0.90-0.95: Acceptable
- R² < 0.90: Poor fit, investigate

**Check R² value:**
```python
if params and params.quality_factor < 0.95:
    print(f"⚠ Warning: Fit quality is {params.quality_factor:.4f}")
```

---

### Q: Fitted parameters don't match expected values

**Problem:** Large deviation between fitted and expected lifetime.

**Potential causes:**
1. **Wrong doping concentrations:** Verify mol%
2. **Time unit mismatch:** Confusion between ns/μs/ms
3. **Baseline offset:** Residual baseline remaining
4. **Wrong model:** Needs tri-exponential instead of bi-exponential

**Diagnostic:**
```python
# Check residuals visually
import matplotlib.pyplot as plt

residuals = params.residuals
plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.plot(time_proc, intensity_proc, 'o', label='Data')

# Refit to plot model
from src.lifetime_model import LifetimeModel
intensity_fitted = LifetimeModel.bi_exponential_decay(
    time_proc, 
    params.tau_decay*0.3, params.tau_decay,
    0.5, 0.5
)
plt.plot(time_proc, intensity_fitted, 'r-', label='Fit')
plt.legend()

plt.subplot(1, 2, 2)
plt.plot(time_proc, residuals, 'o')
plt.axhline(0, color='k', linestyle='--')
plt.ylabel('Residuals')
plt.show()
```

**Solutions:**
- Verify doping concentrations are correct
- Check time units consistently used
- Try different baseline correction method
- Apply different smoothing

---

### Q: Biexponential vs. Triexponential - which to use?

**Decision tree:**

```
1. Plot residuals after bi-exponential fit
   ├─ Random scatter → Bi-exponential is good
   └─ Systematic pattern → Try tri-exponential
   
2. Try tri-exponential
   ├─ Third component << first two → Bi-exponential sufficient
   └─ All three significant → Use tri-exponential
   
3. Compare R² values
   ├─ ΔR² < 0.01 → Keep simpler model (Occam's razor)
   └─ ΔR² > 0.05 → Use tri-exponential
```

**Implementation:**
```python
# Compare models
params_2exp = model.fit_bi_exponential(time, intensity, yb, tm)
# Note: tri-exponential fitting not directly provided
# Would need custom implementation

# Use which gives better R²
```

---

## Parameter Interpretation

### Q: What does negative amplitude mean?

**Problem:** Amplitude should be ≥ 0.

**Cause:** Fitting algorithm exceeded bounds.

**Solution:**
```python
# Check parameter bounds in source code
# Adjust bounds if needed for custom fitting

# Verify parameter validity
if params.amplitude_decay < 0:
    print("⚠ Invalid fit - negative amplitude")
    # Try different initial guess
```

---

### Q: Tau values seem too large (unrealistic)

**Problem:** Fitted lifetime much larger than expected.

**Checklist:**
- [ ] Units consistent? (ns vs. μs vs. ms)
- [ ] Is data normalized to [0, 1]?
- [ ] Does intensity reach background?
- [ ] Baseline removed properly?

**Example - unit confusion:**
```python
# WRONG: Mixing units
time_ns = np.linspace(0, 10000, 100)  # in nanoseconds
tau_ms = 1.5  # Expected in milliseconds
# Mismatch! ns vs ms

# CORRECT: Convert to consistent units
time_us = time_ns / 1000  # Convert to microseconds
tau_us = 1500  # In microseconds
```

---

### Q: Rise time is negative or very large?

**Problem:** Energy transfer model didn't fit well.

**Solutions:**
1. Check if rise time is actually present in data
2. Use bi-exponential decay if no energy transfer
3. Improve baseline correction
4. Increase SNR if possible

```python
# Check if rise time is needed
params_rise = model.fit_with_rise_time(time, intensity, yb, tm)
params_decay = model.fit_bi_exponential(time, intensity, yb, tm)

# Compare quality
print(f"With rise time: R² = {params_rise.quality_factor:.4f}")
print(f"Pure decay: R² = {params_decay.quality_factor:.4f}")

# If similar, stick with simpler model
```

---

## Performance Issues

### Q: Batch optimization is slow

**Problem:** Processing many samples takes long.

**Solutions:**
```python
# 1. Preprocess data first
time_p, intensity_p = processor.preprocess_data(time, intensity)

# 2. Use simpler model (bi-exp vs tri-exp)
results = optimizer.optimize_batch(data, model_type='bi_exponential_decay')

# 3. Parallelize (pseudo-code, needs multiprocessing module)
from multiprocessing import Pool

def fit_sample(args):
    name, data = args
    return optimizer.optimize_single_sample(
        data['time'], data['intensity'],
        data['doping_yb'], data['doping_tm']
    )

with Pool(4) as pool:
    results = pool.map(fit_sample, data_dict.items())
```

---

### Q: Memory error with large datasets

**Problem:** NumPy arrays too large for RAM.

**Solutions:**
```python
# Process in chunks
chunk_size = 1000
for i in range(0, len(time), chunk_size):
    time_chunk = time[i:i+chunk_size]
    intensity_chunk = intensity[i:i+chunk_size]
    # Process chunk

# Use memory-efficient data types
time = np.array(time, dtype=np.float32)  # Instead of float64
```

---

## Common Error Messages

### "RuntimeError: Optimal parameters not found"

**Cause:** `curve_fit` failed to optimize.

**Fix:**
```python
# Use bounds to constrain search space
# In lifetime_model.py, bounds are already set:
# bounds=([1, 0.1, 0, 0], [10000, 5000, 1, 1])

# If still failing, data quality issue
# Check SNR, baseline correction, time range
```

---

### "ValueError: initial_guess must have length n"

**Cause:** Initial guess has wrong number of parameters.

**Solution:**
```python
# Bi-exponential needs 4 parameters
initial_guess = (tau1, tau2, A1, A2)  # 4 values

# Rise-time model needs 4 parameters
initial_guess = (tau_rise, tau_decay, A_rise, A_decay)  # 4 values
```

---

### "UserWarning: Covariance of parameters could not be estimated"

**Meaning:** Levenberg-Marquardt found minimum but couldn't estimate uncertainty.

**Implication:** R² is valid, but parameter errors are unreliable.

**Mitigation:**
```python
if params:
    print(f"R² = {params.quality_factor:.4f} ✓ (reliable)")
    print(f"τ = {params.tau_decay:.2f} μs")
    print("Note: Parameter uncertainties not available")
```

---

## Getting Help

### Debug Checklist

```python
# 1. Verify data
print(f"Time range: {time[0]:.1f} - {time[-1]:.1f} μs")
print(f"Intensity range: {intensity.min():.1f} - {intensity.max():.1f}")
print(f"Number of points: {len(time)}")

# 2. Check preprocessing
time_p, intensity_p = processor.preprocess_data(time, intensity)
print(f"After preprocessing: {intensity_p.min():.4f} - {intensity_p.max():.4f}")

# 3. Verify composition
print(f"Yb: {doping_yb} mol%, Tm: {doping_tm} mol%")
print(f"Ratio: {doping_yb/doping_tm:.2f}")

# 4. Check fit
if params:
    print(f"R²: {params.quality_factor:.6f}")
    print(f"τ_decay: {params.tau_decay:.2f} μs")
else:
    print("Fitting failed!")
```

### Reporting Issues

When reporting problems, include:
1. Data file (sample or representative)
2. Code that reproduces issue
3. Complete error message/traceback
4. Expected vs. actual behavior

```python
# Example complete code to share
import numpy as np
from src.lifetime_model import LifetimeModel

time = np.array([...])
intensity = np.array([...])

model = LifetimeModel()
params = model.fit_bi_exponential(time, intensity, 1.0, 1.0)
# Error occurs here...
```

---

## FAQ Summary

| Issue | Quick Fix |
|-------|-----------|
| File not found | Check path, use absolute path |
| Column not found | Verify column names with `df.columns` |
| Poor fit (R² < 0.95) | Improve baseline, reduce noise, extend time |
| Negative amplitude | Different initial guess, check bounds |
| Slow performance | Preprocess first, use simpler model |
| Memory error | Process in chunks, use float32 |

---

**Guide Version:** 1.0  
**Last Updated:** 2024-01-17
