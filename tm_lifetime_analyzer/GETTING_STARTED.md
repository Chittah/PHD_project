# Getting Started Guide - TM Lifetime Analyzer

## Welcome!

This guide will help you quickly set up and start analyzing Thulium lifetime data using the TM Lifetime Analyzer software.

---

## 5-Minute Quick Start

### Step 1: Installation (2 minutes)

```bash
# Navigate to project directory
cd tm_lifetime_analyzer

# Create virtual environment
python -m venv venv

# Activate it (Linux/macOS)
source venv/bin/activate
# Or on Windows:
# venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 2: Run First Example (3 minutes)

```bash
# Go to examples directory
cd examples

# Run basic fitting demo
python basic_fitting.py
```

**Expected Output:**
```
============================================================
Example 1: Basic Lifetime Fitting
============================================================
[Step 1] Creating synthetic experimental data...
   Time range: 0.0 - 10000.0 μs
   Number of points: 500
[Step 2] Initializing lifetime model and data processor...
   ✓ Model initialized: LifetimeModel
   ✓ Data processor initialized: DataProcessor
...
Decay lifetime (τ_decay):     1333.33 μs
Fit quality (R²):              0.999991 EXCELLENT fit quality
```

**Congratulations!** Your installation is working.

---

## Understanding the Project Structure

```
tm_lifetime_analyzer/
│
├── src/                          # Core software modules
│   ├── lifetime_model.py         # 🔧 Fitting algorithms
│   ├── data_processor.py         # 🔧 Data loading & preprocessing
│   └── optimizer.py              # 🔧 Batch analysis & optimization
│
├── examples/                     # 📚 Learning tutorials
│   ├── basic_fitting.py
│   ├── batch_optimization.py
│   └── doping_trend_analysis.py
│
├── data/                         # 📊 Sample data
│   ├── sample_lifetime_data.csv
│   ├── sample_data_with_metadata.json
│   └── DATA_TEMPLATE.md
│
├── docs/                         # 📖 Documentation
│   ├── README.md                 # Main documentation
│   ├── ALGORITHM.md              # Mathematical details
│   ├── THEORY.md                 # Physical theory
│   ├── API.md                    # Function reference
│   ├── INSTALLATION.md           # Setup instructions
│   └── TROUBLESHOOTING.md        # Problem solving
│
└── requirements.txt              # Python dependencies
```

---

## Understanding the Workflow

### Three Main Components

#### 1. **LifetimeModel** - Fitting Engine
Analyzes single decay curves using mathematical models.

```python
from src.lifetime_model import LifetimeModel

model = LifetimeModel()
params = model.fit_bi_exponential(time, intensity, yb_doping, tm_doping)
```

**What it does:**
- Fits bi-exponential and tri-exponential decay curves
- Calculates energy transfer efficiency
- Estimates quenching rates

#### 2. **DataProcessor** - Data Management
Loads and preprocesses experimental data.

```python
from src.data_processor import DataProcessor

processor = DataProcessor()
time, intensity = processor.load_from_csv('data.csv')
time_clean, intensity_clean = processor.preprocess_data(time, intensity)
```

**What it does:**
- Loads CSV, Excel, JSON files
- Removes baseline and noise
- Normalizes data
- Saves results

#### 3. **ParameterOptimizer** - Analysis Engine
Optimizes parameters across multiple samples and analyzes trends.

```python
from src.optimizer import ParameterOptimizer

optimizer = ParameterOptimizer(model)
results = optimizer.optimize_batch(data_dict)
trend = optimizer.estimate_parameter_trend('tau_decay')
```

**What it does:**
- Batch optimization of multiple samples
- Analyzes concentration dependence
- Predicts lifetimes for unknown compositions
- Validates models with cross-validation

---

## Your First Analysis: Step-by-Step

### Step 1: Prepare Your Data

**Format your data as CSV:**
```csv
time,intensity
0.0,1000.0
50.0,850.5
100.0,723.1
```

Or **use JSON with metadata:**
```json
{
    "metadata": {
        "sample_name": "YF3:Yb1%,Tm1%",
        "doping_yb": 1.0,
        "doping_tm": 1.0
    },
    "data": {
        "time": [0.0, 50.0, 100.0, ...],
        "intensity": [1000.0, 850.5, 723.1, ...]
    }
}
```

**See** `data/DATA_TEMPLATE.md` for detailed format requirements.

---

### Step 2: Write Analysis Script

Create `analyze_my_data.py`:

```python
import numpy as np
from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor

# 1. Load data
processor = DataProcessor()
time, intensity = processor.load_from_csv(
    'data/my_sample.csv',
    time_column='time',
    intensity_column='intensity'
)

# 2. Preprocess
time_clean, intensity_clean = processor.preprocess_data(
    time, intensity,
    baseline_correction=True,
    smoothing=True,
    normalization=True
)

# 3. Fit
model = LifetimeModel()
params = model.fit_bi_exponential(
    time_clean, intensity_clean,
    doping_yb=1.0,  # Your Yb concentration
    doping_tm=1.0   # Your Tm concentration
)

# 4. Display results
if params:
    print(f"✓ Analysis Complete!")
    print(f"  Decay lifetime: {params.tau_decay:.2f} μs")
    print(f"  Fit quality (R²): {params.quality_factor:.4f}")
    
    if params.quality_factor > 0.95:
        print(f"  ✓ Excellent fit quality")
    else:
        print(f"  ⚠ Consider improving data quality")
else:
    print("✗ Fitting failed")

# 5. Save results
processor.save_processed_data('output/cleaned_data.csv')
processor.save_results([params], 'output/results.json')
```

**Run it:**
```bash
python analyze_my_data.py
```

---

### Step 3: Analyze Multiple Samples

Create `batch_analysis.py`:

```python
from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor
from src.optimizer import ParameterOptimizer
import json

# Load multiple samples
samples = {
    'Yb0.5_Tm1': {
        'time': [...],
        'intensity': [...],
        'doping_yb': 0.5,
        'doping_tm': 1.0
    },
    'Yb1.0_Tm1': {
        'time': [...],
        'intensity': [...],
        'doping_yb': 1.0,
        'doping_tm': 1.0
    },
    'Yb2.0_Tm1': {
        'time': [...],
        'intensity': [...],
        'doping_yb': 2.0,
        'doping_tm': 1.0
    },
}

# Optimize all
model = LifetimeModel()
optimizer = ParameterOptimizer(model)
results = optimizer.optimize_batch(samples)

# Analyze concentration trend
trend = optimizer.estimate_parameter_trend('tau_decay')

print(f"Analyzed {len(results)} samples")
print(f"Lifetime trend quality (R²): {trend['r_squared']:.4f}")

# Predict at unknown concentration
predicted_tau = optimizer.predict_lifetime(
    yb_tm_ratio=1.5,
    parameter_name='tau_decay'
)
print(f"\nPredicted lifetime at Yb/Tm=1.5: {predicted_tau:.2f} μs")
```

---

## Common Use Cases

### Use Case 1: Quick Single-Sample Analysis

**Goal:** Measure lifetime of one YF3:Yb,Tm sample

**Script:**
```python
# See "Your First Analysis" section above
```

**Time required:** ~5 minutes

---

### Use Case 2: Optimize Yb Concentration

**Goal:** Find optimal Yb doping level for maximum lifetime

**Script:**
```python
from src.optimizer import ParameterOptimizer

# Prepare samples with varying Yb
samples = {
    f'Yb{yb}': {
        'time': time,
        'intensity': intensity,
        'doping_yb': yb,
        'doping_tm': 1.0
    }
    for yb in [0.5, 1.0, 2.0, 3.0, 5.0]
}

# Analyze trend
optimizer = ParameterOptimizer(model)
results = optimizer.optimize_batch(samples)
trend = optimizer.estimate_parameter_trend('tau_decay')

# Find optimal
max_idx = np.argmax(trend['parameter_values'])
optimal_ratio = trend['ratio_values'][max_idx]
max_lifetime = trend['parameter_values'][max_idx]

print(f"Optimal Yb/Tm ratio: {optimal_ratio:.2f}")
print(f"Maximum lifetime: {max_lifetime:.2f} μs")
```

**Time required:** ~15 minutes

---

### Use Case 3: Study Energy Transfer Efficiency

**Goal:** Understand how Yb→Tm energy transfer varies with concentration

**Script:**
```python
# Fit undoped reference
ref_tau = 10000  # Undoped Tm lifetime

for params in results:
    efficiency = model.estimate_energy_transfer_efficiency(
        tau_with_acceptor=params.tau_decay,
        tau_without_acceptor=ref_tau
    )
    print(f"Yb/Tm={params.yb_tm_ratio:.1f}: "
          f"Transfer efficiency = {efficiency:.1%}")
```

**Time required:** ~10 minutes

---

## Quick Reference

### Common Parameters

| Variable | Unit | Typical Range |
|----------|------|---------------|
| `time` | μs | 0-10000 |
| `intensity` | counts | 100-10000 |
| `doping_yb` | mol% | 0.1-10 |
| `doping_tm` | mol% | 0.1-5 |
| `tau_decay` | μs | 500-5000 |
| `R²` | - | 0-1 (>0.95 = good) |

### Key Functions

**Load data:**
```python
time, intensity = processor.load_from_csv('file.csv')
```

**Preprocess:**
```python
time_p, intensity_p = processor.preprocess_data(time, intensity)
```

**Fit single sample:**
```python
params = model.fit_bi_exponential(time, intensity, yb, tm)
```

**Fit multiple samples:**
```python
results = optimizer.optimize_batch(data_dict)
```

**Analyze trend:**
```python
trend = optimizer.estimate_parameter_trend('tau_decay')
```

**Predict:**
```python
tau_pred = optimizer.predict_lifetime(ratio, 'tau_decay')
```

---

## Troubleshooting

### Problem: "ModuleNotFoundError: No module named 'src'"

**Solution:**
```bash
# Make sure you're in the project root directory
cd tm_lifetime_analyzer

# And virtual environment is activated
source venv/bin/activate
```

### Problem: Fitting gives poor R² (<0.95)

**Solutions:**
1. Check data quality (SNR > 50:1)
2. Apply baseline correction: `baseline_correction=True`
3. Apply smoothing: `smoothing=True`
4. Extend time range (measure until background)

See `docs/TROUBLESHOOTING.md` for more help.

---

## Next Steps

1. **Explore Examples**
   - Run all three examples in `examples/`
   - Modify them to understand the code

2. **Read Documentation**
   - [README.md](../README.md) - Overview
   - [ALGORITHM.md](../docs/ALGORITHM.md) - Mathematical details
   - [API.md](../docs/API.md) - Function reference

3. **Analyze Your Data**
   - Format your CSV data
   - Create analysis script
   - Run and interpret results

4. **Advanced Analysis**
   - Batch optimization
   - Concentration trend analysis
   - Cross-validation
   - Sensitivity analysis

---

## Key Concepts

### Bi-exponential Decay
Your lifetime data typically consists of two decay components:
- **Fast decay (τ₁)**: Clustered/interacting ions, rapid quenching
- **Slow decay (τ₂)**: Isolated ions, radiative decay

### Energy Transfer Efficiency (η)
Fraction of Yb excitations transferred to Tm:
$$\eta = 1 - \frac{\tau_{Tm+Yb}}{\tau_{Tm only}}$$

### Fit Quality (R²)
How well the model matches your data (0-1):
- R² > 0.99: Excellent
- R² > 0.95: Good
- R² > 0.90: Acceptable
- R² < 0.90: Poor, needs improvement

---

## Performance Tips

- **Speed up processing:** Use `preprocess_data()` once, then fit multiple times
- **Batch processing:** Use `optimize_batch()` instead of loops
- **Memory efficiency:** Use numpy float32 for large datasets
- **Parallelization:** Use multiprocessing for many samples (advanced)

---

## Best Practices

✓ **Do:**
- Always preprocess before fitting
- Check R² > 0.95 for reliable results
- Save raw data before preprocessing
- Document doping percentages
- Verify time units are consistent
- Use consistent file naming

✗ **Don't:**
- Skip baseline correction
- Fit data with SNR < 50:1
- Mix time units (ns vs μs)
- Ignore poor fit quality
- Oversmooth data
- Use default bounds without checking

---

## Resources

- **[README.md](../README.md)** - Complete project documentation
- **[ALGORITHM.md](../docs/ALGORITHM.md)** - Mathematical equations and methods
- **[THEORY.md](../docs/THEORY.md)** - Physical theory of Tm lifetimes
- **[API.md](../docs/API.md)** - Complete API reference
- **[INSTALLATION.md](../docs/INSTALLATION.md)** - Setup instructions
- **[TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md)** - Problem solving

---

## Support

If you encounter issues:

1. Check [TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md)
2. Review relevant example in `examples/`
3. Consult [API.md](../docs/API.md) for function details
4. Check [THEORY.md](../docs/THEORY.md) for physics background

---

## Example Output

After running a successful analysis, you'll get:

```
============================================================
FITTING RESULTS
============================================================

Fitted Parameters:
  Decay lifetime (τ_decay):     1500.25 μs
  Rise time (τ_rise):           0.00 μs
  Decay amplitude:              0.600
  Rise amplitude:               0.000

Composition:
  Yb doping:                    1.0 mol%
  Tm doping:                    1.0 mol%
  Yb/Tm ratio:                  1.00

Fit Quality:
  R² value:                     0.999991
  EXCELLENT fit quality

Additional Metrics:
  Average lifetime:             1500.25 μs
  Energy transfer efficiency:   92.5%
```

---

**Getting Started Version:** 1.0  
**Last Updated:** 2024-01-17  
**Questions?** See [TROUBLESHOOTING.md](../docs/TROUBLESHOOTING.md)
