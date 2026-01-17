# API Reference - TM Lifetime Analyzer

## Table of Contents
1. [LifetimeModel](#lifetimemodel)
2. [DataProcessor](#dataprocessor)
3. [ParameterOptimizer](#parameteroptimizer)
4. [LifetimeParameters](#lifetimeparameters)
5. [Complete API Examples](#complete-api-examples)

---

## LifetimeModel

### Overview
Main class for lifetime curve fitting and physical calculations.

```python
from src.lifetime_model import LifetimeModel

model = LifetimeModel()
```

### Methods

#### `bi_exponential_decay(t, tau1, tau2, A1, A2)`
**Static method for bi-exponential decay calculation**

Calculates fluorescence intensity following bi-exponential decay.

**Parameters:**
- `t` : np.ndarray
  - Time array (ns, μs, or ms)
  - Shape: (N,)
  
- `tau1` : float
  - First decay lifetime component
  - Units: same as t
  
- `tau2` : float
  - Second decay lifetime component
  - Units: same as t
  
- `A1` : float
  - Amplitude of first component
  - Range: [0, 1]
  
- `A2` : float
  - Amplitude of second component
  - Range: [0, 1]

**Returns:**
- np.ndarray
  - Calculated intensity: $I(t) = A_1 e^{-t/\tau_1} + A_2 e^{-t/\tau_2}$
  - Shape: (N,)

**Example:**
```python
import numpy as np
from src.lifetime_model import LifetimeModel

time = np.linspace(0, 5000, 100)
intensity = LifetimeModel.bi_exponential_decay(
    time, 
    tau1=500, 
    tau2=2000,
    A1=0.6, 
    A2=0.4
)
```

---

#### `bi_exponential_with_rise(t, tau_rise, tau_decay, A_rise, A_decay)`
**Static method with rise and decay components**

Models energy transfer rise time and radiative decay.

**Parameters:**
- `t` : np.ndarray
  - Time array
  
- `tau_rise` : float
  - Rise time constant (energy transfer)
  - Typical range: 1-500 μs
  
- `tau_decay` : float
  - Radiative decay lifetime
  - Typical range: 500-20000 μs
  
- `A_rise` : float
  - Rise amplitude
  - Range: [0, 1]
  
- `A_decay` : float
  - Decay amplitude
  - Range: [0, 1]

**Returns:**
- np.ndarray
  - Combined rise and decay curve

**Physical Meaning:**
- Rise time reflects Yb→Tm energy transfer
- Decay time is Tm radiative lifetime

**Example:**
```python
intensity = LifetimeModel.bi_exponential_with_rise(
    time,
    tau_rise=100,      # 100 μs rise time
    tau_decay=1500,    # 1.5 ms decay
    A_rise=0.3,
    A_decay=0.7
)
```

---

#### `tri_exponential_decay(t, tau1, tau2, tau3, A1, A2, A3)`
**Static method for three-component decay**

For systems with multiple relaxation pathways.

**Parameters:** Similar to bi-exponential but with 3 components

**Returns:**
- np.ndarray
  - $I(t) = A_1 e^{-t/\tau_1} + A_2 e^{-t/\tau_2} + A_3 e^{-t/\tau_3}$

**Use Cases:**
- Clustered ions with multiple sites
- High dopant concentrations
- Complex energy migration pathways

---

#### `fit_bi_exponential(time, intensity, doping_yb, doping_tm, initial_guess=None)`
**Fit bi-exponential model to experimental data**

**Parameters:**
- `time` : np.ndarray
  - Experimental time points
  - Shape: (N,)
  
- `intensity` : np.ndarray
  - Measured intensity values
  - Shape: (N,), same length as time
  
- `doping_yb` : float
  - Yb doping percentage (mol%)
  - Range: [0.01, 100]
  
- `doping_tm` : float
  - Tm doping percentage (mol%)
  - Range: [0.01, 100]
  
- `initial_guess` : Tuple, optional
  - Initial parameter guess: (tau1, tau2, A1, A2)
  - Default: (1000, 100, 0.5, 0.5)

**Returns:**
- LifetimeParameters | None
  - Fitted parameters if successful
  - None if fitting failed

**Raises:**
- Warning if fitting fails to converge

**Example:**
```python
params = model.fit_bi_exponential(
    time=experimental_time,
    intensity=experimental_intensity,
    doping_yb=1.0,
    doping_tm=1.0,
    initial_guess=(800, 2000, 0.4, 0.6)
)

if params:
    print(f"Decay lifetime: {params.tau_decay:.2f} μs")
    print(f"Fit quality: {params.quality_factor:.4f}")
```

---

#### `fit_with_rise_time(time, intensity, doping_yb, doping_tm, initial_guess=None)`
**Fit model including energy transfer rise time**

**Parameters:** Similar to fit_bi_exponential

**Returns:**
- LifetimeParameters
  - Includes tau_rise and tau_decay

**Use When:**
- Observing energy transfer rise component
- Analyzing Yb→Tm transfer efficiency
- High Yb concentration samples

---

#### `estimate_energy_transfer_efficiency(tau_with_acceptor, tau_without_acceptor)`
**Calculate Förster energy transfer efficiency**

Based on lifetime comparison with/without energy transfer.

**Parameters:**
- `tau_with_acceptor` : float
  - Lifetime with energy transfer (doped system)
  
- `tau_without_acceptor` : float
  - Reference lifetime without transfer (undoped)

**Returns:**
- float
  - Energy transfer efficiency
  - Range: [0, 1]
  - Formula: $\eta = 1 - \frac{\tau_{with}}{\tau_{without}}$

**Interpretation:**
- 0.0 = No energy transfer
- 0.5 = 50% energy transfer
- 1.0 = 100% energy transfer (complete)

**Example:**
```python
eta = model.estimate_energy_transfer_efficiency(
    tau_with_acceptor=1500,    # Doped sample
    tau_without_acceptor=10000  # Reference
)
print(f"Energy transfer efficiency: {eta:.1%}")  # Output: 85.0%
```

---

#### `estimate_quenching_rate(doping_concentration, tau_doped, tau_undoped)`
**Calculate non-radiative quenching rate coefficient**

**Parameters:**
- `doping_concentration` : float
  - Ion concentration (mol%)
  
- `tau_doped` : float
  - Lifetime of doped sample
  
- `tau_undoped` : float
  - Reference undoped lifetime

**Returns:**
- float
  - Quenching rate coefficient
  - Higher value = stronger quenching

**Formula:**
$$W_q = \frac{1/\tau_{doped} - 1/\tau_{undoped}}{[doping]}$$

**Use Case:**
Quantify how concentration affects lifetime through non-radiative pathways.

---

#### `calculate_average_lifetime(parameters)`
**Compute effective average lifetime from fitted parameters**

**Parameters:**
- `parameters` : LifetimeParameters
  - Fitted parameters object

**Returns:**
- float
  - Weighted average lifetime
  - Formula: $\tau_{avg} = \frac{A_1\tau_1 + A_2\tau_2}{A_1 + A_2}$

---

## DataProcessor

### Overview
Handles experimental data loading, preprocessing, and saving.

```python
from src.data_processor import DataProcessor

processor = DataProcessor()
```

### Methods

#### `load_from_csv(filepath, time_column='time', intensity_column='intensity', skip_rows=0)`
**Load data from CSV file**

**Parameters:**
- `filepath` : str
  - Path to CSV file
  
- `time_column` : str
  - Column name containing time data
  
- `intensity_column` : str
  - Column name containing intensity data
  
- `skip_rows` : int
  - Number of header rows to skip

**Returns:**
- Tuple[np.ndarray, np.ndarray]
  - (time_array, intensity_array)

**CSV Format:**
```csv
time,intensity
0.0,1000.0
0.1,950.2
0.2,903.5
```

**Example:**
```python
time, intensity = processor.load_from_csv(
    'lifetime_data.csv',
    time_column='time_us',
    intensity_column='counts'
)
```

---

#### `load_from_excel(filepath, sheet_name=0, time_column='time', intensity_column='intensity')`
**Load data from Excel file**

**Parameters:**
- `filepath` : str
  - Path to Excel file (.xlsx, .xls)
  
- `sheet_name` : str or int
  - Sheet name or index (default: first sheet)
  
- `time_column`, `intensity_column` : str
  - Column names in Excel

**Returns:**
- Tuple[np.ndarray, np.ndarray]

---

#### `load_from_json(filepath)`
**Load data and metadata from JSON file**

**Parameters:**
- `filepath` : str
  - Path to JSON file

**Returns:**
- Dict
  - Dictionary with 'metadata' and 'data' keys

**JSON Format:**
```json
{
    "metadata": {
        "sample_name": "YF3:Yb1.0,Tm1.0",
        "doping_yb": 1.0,
        "doping_tm": 1.0,
        "measurement_date": "2024-01-15"
    },
    "data": {
        "time": [...],
        "intensity": [...]
    }
}
```

---

#### `remove_baseline(time, intensity, method='linear')`
**Static method to remove baseline from data**

**Parameters:**
- `time` : np.ndarray
  
- `intensity` : np.ndarray
  
- `method` : str
  - 'linear': Line through endpoints
  - 'polynomial': Polynomial (degree 2) fit
  - 'minimum': Subtract minimum value

**Returns:**
- np.ndarray
  - Baseline-corrected intensity (clipped to ≥0)

**Example:**
```python
intensity_corrected = DataProcessor.remove_baseline(
    time, 
    intensity,
    method='polynomial'
)
```

---

#### `smooth_data(intensity, window_size=5, method='savitzky_golay')`
**Apply smoothing filter to reduce noise**

**Parameters:**
- `intensity` : np.ndarray
  - Intensity data to smooth
  
- `window_size` : int
  - Smoothing window (must be odd for Savitzky-Golay)
  
- `method` : str
  - 'savitzky_golay': Polynomial smoothing (preserves features)
  - 'moving_average': Simple averaging

**Returns:**
- np.ndarray
  - Smoothed intensity

**Recommendation:**
Use Savitzky-Golay for lifetime data (better feature preservation)

---

#### `normalize_data(intensity, method='max')`
**Normalize intensity data**

**Parameters:**
- `intensity` : np.ndarray
  
- `method` : str
  - 'max': Divide by maximum → [0, 1]
  - 'minmax': Scale to [0, 1]
  - 'zscore': Standardize (mean=0, std=1)

**Returns:**
- np.ndarray
  - Normalized intensity

---

#### `remove_outliers(time, intensity, threshold=3.0)`
**Remove outliers using z-score method**

**Parameters:**
- `time`, `intensity` : np.ndarray
  
- `threshold` : float
  - Z-score threshold (default: 3.0 = 3σ)

**Returns:**
- Tuple[np.ndarray, np.ndarray]
  - Filtered (time, intensity)

**Outlier Definition:**
Points with $|z| > threshold$ where $z = (x - \mu)/\sigma$

---

#### `preprocess_data(time, intensity, baseline_correction=True, smoothing=True, outlier_removal=True, normalization=True)`
**Complete preprocessing pipeline**

**Parameters:**
- `time`, `intensity` : np.ndarray
  
- `baseline_correction`, `smoothing`, `outlier_removal`, `normalization` : bool
  - Enable/disable each step

**Returns:**
- Tuple[np.ndarray, np.ndarray]
  - Processed (time, intensity)

**Processing Order:**
1. Outlier removal
2. Baseline correction
3. Smoothing
4. Normalization

**Example:**
```python
time_proc, intensity_proc = processor.preprocess_data(
    time, intensity,
    baseline_correction=True,
    smoothing=True,
    normalization=True
)
```

---

#### `save_processed_data(filepath, format='csv')`
**Save preprocessed data to file**

**Parameters:**
- `filepath` : str
  
- `format` : str
  - 'csv' or 'excel'

---

#### `save_results(parameters_list, filepath, format='json')`
**Save fitting results**

**Parameters:**
- `parameters_list` : List[LifetimeParameters]
  
- `filepath` : str
  
- `format` : str
  - 'json' or 'csv'

---

## ParameterOptimizer

### Overview
Optimization and trend analysis across multiple samples.

```python
from src.optimizer import ParameterOptimizer
from src.lifetime_model import LifetimeModel

model = LifetimeModel()
optimizer = ParameterOptimizer(model)
```

### Methods

#### `optimize_single_sample(time, intensity, doping_yb, doping_tm, model_type='bi_exponential_decay')`
**Optimize parameters for one sample**

**Parameters:**
- `time`, `intensity` : np.ndarray
  
- `doping_yb`, `doping_tm` : float
  
- `model_type` : str
  - 'bi_exponential_decay' or 'with_rise_time'

**Returns:**
- LifetimeParameters | None

---

#### `optimize_batch(data_dict, model_type='bi_exponential_decay')`
**Optimize multiple samples**

**Parameters:**
- `data_dict` : Dict
  - Format:
  ```python
  {
      'sample_1': {
          'time': time_array,
          'intensity': intensity_array,
          'doping_yb': float,
          'doping_tm': float
      },
      'sample_2': {...}
  }
  ```
  
- `model_type` : str

**Returns:**
- List[LifetimeParameters]

**Example:**
```python
results = optimizer.optimize_batch({
    'Yb1_Tm1': {
        'time': t1, 'intensity': i1,
        'doping_yb': 1.0, 'doping_tm': 1.0
    },
    'Yb2_Tm1': {
        'time': t2, 'intensity': i2,
        'doping_yb': 2.0, 'doping_tm': 1.0
    }
})
```

---

#### `estimate_parameter_trend(parameter_name='tau_decay')`
**Analyze how parameters vary with doping composition**

**Parameters:**
- `parameter_name` : str
  - 'tau_decay', 'tau_rise', 'amplitude_decay'

**Returns:**
- Dict
  - Keys: 'parameter', 'ratio_values', 'parameter_values', 'trend_function', 'coefficients', 'r_squared'

**Example:**
```python
trend = optimizer.estimate_parameter_trend('tau_decay')
print(f"Trend quality (R²): {trend['r_squared']:.4f}")

# Evaluate trend at arbitrary point
tau_at_ratio_2 = trend['trend_function'](2.0)
```

---

#### `predict_lifetime(yb_tm_ratio, parameter_name='tau_decay')`
**Predict parameter at unknown doping ratio**

**Parameters:**
- `yb_tm_ratio` : float
  - Yb/Tm ratio to predict for
  
- `parameter_name` : str

**Returns:**
- float | None
  - Predicted parameter value

**Example:**
```python
predicted_tau = optimizer.predict_lifetime(
    yb_tm_ratio=2.5,
    parameter_name='tau_decay'
)
print(f"Predicted lifetime at Yb/Tm=2.5: {predicted_tau:.2f} μs")
```

---

#### `sensitivity_analysis(base_params, parameter, variation_percent=10.0)`
**Analyze sensitivity to parameter variations**

**Parameters:**
- `base_params` : LifetimeParameters
  
- `parameter` : str
  - Parameter to vary
  
- `variation_percent` : float
  - Variation as % of base value (default: 10%)

**Returns:**
- Dict
  - 'parameter', 'base_value', 'variation_range', 'sensitivity_data'

---

#### `global_optimization(time_series, intensity_series, doping_yb_values, doping_tm_values)`
**Global optimization across all samples (Differential Evolution)**

**Parameters:**
- `time_series`, `intensity_series` : List[np.ndarray]
- `doping_yb_values`, `doping_tm_values` : List[float]

**Returns:**
- Dict
  - 'success', 'optimal_params', 'final_error', 'iterations'

---

#### `cross_validate(all_data, n_folds=5)`
**K-fold cross-validation for model assessment**

**Parameters:**
- `all_data` : Dict
  - Full dataset (same format as optimize_batch)
  
- `n_folds` : int
  - Number of folds (default: 5)

**Returns:**
- Dict
  - 'fold_errors', 'mean_error', 'std_error', 'fold_details'

**Example:**
```python
cv_results = optimizer.cross_validate(all_data, n_folds=5)
print(f"Cross-validation mean error: {cv_results['mean_error']:.6f}")
print(f"Model {'validated ✓' if cv_results['mean_error'] < 0.05 else 'needs improvement'}")
```

---

## LifetimeParameters

### Overview
Data class storing fitted lifetime parameters.

```python
from src.lifetime_model import LifetimeParameters
```

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| `tau_decay` | float | Decay lifetime (μs, ns, ms) |
| `tau_rise` | float | Rise time for energy transfer |
| `amplitude_decay` | float | Decay amplitude [0-1] |
| `amplitude_rise` | float | Rise amplitude [0-1] |
| `doping_yb` | float | Yb doping concentration (mol%) |
| `doping_tm` | float | Tm doping concentration (mol%) |
| `yb_tm_ratio` | float | Computed ratio: doping_yb / doping_tm |
| `quality_factor` | float | R² fit quality [0-1] |
| `residuals` | np.ndarray | Fitting residuals |

### Usage

```python
# Access parameters
print(f"Lifetime: {params.tau_decay} μs")
print(f"Yb/Tm ratio: {params.yb_tm_ratio}")
print(f"Fit quality: {params.quality_factor:.4f}")

# Convert to dictionary
params_dict = params.__dict__
```

---

## Complete API Examples

### Example 1: Simple Single-Sample Fitting

```python
import numpy as np
from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor

# Load data
processor = DataProcessor()
time, intensity = processor.load_from_csv('data.csv')

# Preprocess
time_proc, intensity_proc = processor.preprocess_data(time, intensity)

# Fit
model = LifetimeModel()
params = model.fit_bi_exponential(time_proc, intensity_proc, 1.0, 1.0)

# Results
if params and params.quality_factor > 0.95:
    print(f"✓ Valid fit: τ = {params.tau_decay:.2f} μs (R² = {params.quality_factor:.4f})")
else:
    print("✗ Fit failed or poor quality")
```

### Example 2: Batch Analysis with Trend

```python
from src.optimizer import ParameterOptimizer

# Prepare batch data
data_dict = {...}  # Multiple samples

# Optimize all
optimizer = ParameterOptimizer(model)
results = optimizer.optimize_batch(data_dict)

# Analyze trend
trend = optimizer.estimate_parameter_trend('tau_decay')

# Predict
predicted = optimizer.predict_lifetime(2.5, 'tau_decay')
print(f"Predicted: {predicted:.2f} μs")
```

### Example 3: Complete Workflow

```python
# 1. Load and preprocess multiple files
samples = {}
for file in datafiles:
    time, intensity = processor.load_from_csv(file)
    time_p, intensity_p = processor.preprocess_data(time, intensity)
    samples[file] = {'time': time_p, 'intensity': intensity_p, ...}

# 2. Batch optimization
results = optimizer.optimize_batch(samples)

# 3. Analysis
trend = optimizer.estimate_parameter_trend('tau_decay')
cv_results = optimizer.cross_validate(samples)

# 4. Predictions
for ratio in [0.5, 1.0, 2.0, 3.0]:
    tau = optimizer.predict_lifetime(ratio)
    print(f"Yb/Tm={ratio}: τ={tau:.1f} μs")

# 5. Save results
processor.save_results(results, 'output.json')
```

---

**API Version:** 1.0  
**Last Updated:** 2024-01-17
