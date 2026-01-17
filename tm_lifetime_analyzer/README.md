# TM Lifetime Analyzer - YF3:Yb,Tm Fluorescence Lifetime Modeling

A comprehensive Python software package for modeling and analyzing fluorescence lifetime data of Thulium (Tm) in Yttrium Fluoride (YF3) crystals co-doped with Ytterbium (Yb).

## Overview

This project develops advanced algorithms to analyze experimental fluorescence lifetime measurements of Tm ions in YF3 crystals with varying Yb co-dopant concentrations. The software enables:

- **Lifetime Curve Fitting**: Bi-exponential and multi-component decay analysis
- **Rise Time Analysis**: Characterize energy transfer processes
- **Doping Optimization**: Correlate lifetime with dopant concentrations
- **Energy Transfer Efficiency**: Calculate Förster energy transfer metrics
- **Quenching Analysis**: Estimate non-radiative quenching rates
- **Predictive Modeling**: Forecast lifetimes for unknown compositions

## Key Features

### 1. Advanced Lifetime Modeling
- **Bi-exponential decay** for complex lifetime behavior
- **Rise time component** analysis for energy transfer
- **Tri-exponential model** for systems with multiple relaxation pathways
- Customizable fitting models for different experimental conditions

### 2. Data Processing
- Multi-format support (CSV, Excel, JSON)
- Baseline correction (linear, polynomial, minimum)
- Noise filtering and smoothing (Savitzky-Golay, moving average)
- Outlier detection and removal
- Data normalization with multiple methods

### 3. Parameter Optimization
- Single-sample and batch optimization
- Global optimization using differential evolution
- Cross-validation for model validation
- Sensitivity analysis
- Trend estimation across doping concentrations

### 4. Physical Analysis
- Energy transfer efficiency calculations
- Non-radiative quenching rate estimation
- Doping concentration relationship modeling
- Weighted average lifetime calculations

## Project Structure

```
tm_lifetime_analyzer/
├── src/
│   ├── __init__.py                 # Package initialization
│   ├── lifetime_model.py           # Core lifetime modeling algorithms
│   ├── data_processor.py           # Data loading and preprocessing
│   └── optimizer.py                # Parameter optimization and fitting
├── tests/
│   ├── test_lifetime_model.py      # Unit tests for lifetime model
│   ├── test_data_processor.py      # Unit tests for data processor
│   └── test_optimizer.py           # Unit tests for optimizer
├── docs/
│   ├── ALGORITHM.md                # Detailed algorithm documentation
│   ├── API.md                      # API reference
│   ├── THEORY.md                   # Physical theory background
│   └── TROUBLESHOOTING.md          # Common issues and solutions
├── examples/
│   ├── basic_fitting.py            # Simple lifetime fitting example
│   ├── batch_optimization.py       # Multiple sample optimization
│   ├── doping_trend_analysis.py   # Doping concentration analysis
│   └── sample_data.csv             # Example experimental data
├── data/
│   ├── calibration/                # Calibration data
│   ├── references/                 # Reference lifetime values
│   └── templates/                  # Data input templates
├── requirements.txt                # Python dependencies
└── setup.py                        # Installation configuration
```

## Installation

### Prerequisites
- Python 3.8 or higher
- pip package manager

### Setup

```bash
# Clone or navigate to the project directory
cd tm_lifetime_analyzer

# Install dependencies
pip install -r requirements.txt

# Optional: Install in development mode
pip install -e .
```

### Dependencies
- numpy >= 1.20.0
- scipy >= 1.7.0
- pandas >= 1.3.0
- matplotlib >= 3.4.0
- openpyxl >= 3.6.0 (for Excel support)

## Quick Start

### Basic Lifetime Fitting

```python
import numpy as np
from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor

# Initialize components
model = LifetimeModel()
processor = DataProcessor()

# Load experimental data
time, intensity = processor.load_from_csv('your_data.csv')

# Preprocess data
time_proc, intensity_proc = processor.preprocess_data(
    time, intensity,
    baseline_correction=True,
    smoothing=True,
    normalization=True
)

# Fit bi-exponential model
params = model.fit_bi_exponential(
    time_proc, intensity_proc,
    doping_yb=1.0,    # 1.0 mol% Yb
    doping_tm=1.0     # 1.0 mol% Tm
)

# Display results
print(f"Decay lifetime: {params.tau_decay:.2f} μs")
print(f"Rise time: {params.tau_rise:.2f} μs")
print(f"Fit quality (R²): {params.quality_factor:.4f}")
```

### Batch Analysis with Multiple Doping Concentrations

```python
from src.optimizer import ParameterOptimizer

optimizer = ParameterOptimizer(model)

# Prepare batch data
data_dict = {
    'sample_1': {'time': t1, 'intensity': i1, 'doping_yb': 1.0, 'doping_tm': 1.0},
    'sample_2': {'time': t2, 'intensity': i2, 'doping_yb': 2.0, 'doping_tm': 1.0},
    'sample_3': {'time': t3, 'intensity': i3, 'doping_yb': 3.0, 'doping_tm': 1.0},
}

# Optimize all samples
results = optimizer.optimize_batch(data_dict)

# Analyze trends with doping concentration
trend_analysis = optimizer.estimate_parameter_trend('tau_decay')
```

### Predictive Modeling

```python
# Predict lifetime for unknown doping ratio
yb_tm_ratio_new = 2.5
predicted_tau = optimizer.predict_lifetime(
    yb_tm_ratio=yb_tm_ratio_new,
    parameter_name='tau_decay'
)

print(f"Predicted lifetime at Yb/Tm = {yb_tm_ratio_new}: {predicted_tau:.2f} μs")
```

## Usage Examples

See the `examples/` directory for comprehensive usage examples:

1. **basic_fitting.py** - Simple single-sample lifetime fitting
2. **batch_optimization.py** - Multiple samples with different doping concentrations
3. **doping_trend_analysis.py** - Analyze how lifetime varies with doping
4. **energy_transfer_analysis.py** - Calculate energy transfer efficiency

## Algorithm Overview

### Lifetime Modeling Equations

#### Bi-exponential Decay
$$I(t) = A_1 e^{-t/\tau_1} + A_2 e^{-t/\tau_2}$$

where:
- $I(t)$ = fluorescence intensity at time $t$
- $\tau_1, \tau_2$ = decay lifetime components
- $A_1, A_2$ = relative amplitudes
- $t$ = time

#### Rise Time + Decay
$$I(t) = A_{rise}(1 - e^{-t/\tau_{rise}}) + A_{decay}e^{-t/\tau_{decay}}$$

#### Effective Lifetime
$$\tau_{eff} = \frac{A_1\tau_1 + A_2\tau_2}{A_1 + A_2}$$

#### Energy Transfer Efficiency
$$\eta = 1 - \frac{\tau_{with}}{\tau_{without}}$$

#### Quenching Rate
$$W_q = \frac{1}{\tau_{doped}} - \frac{1}{\tau_{undoped}}$$

## Data Format

### Input CSV Format
```csv
time,intensity
0.0,1000.0
0.1,950.0
0.2,910.0
...
```

### Input JSON Format
```json
{
    "metadata": {
        "sample_name": "YF3:Yb1.0,Tm1.0",
        "measurement_date": "2024-01-15",
        "doping_yb": 1.0,
        "doping_tm": 1.0
    },
    "data": {
        "time": [0.0, 0.1, 0.2, ...],
        "intensity": [1000.0, 950.0, 910.0, ...]
    }
}
```

## Physical Theory

The software is based on:

1. **Förster Energy Transfer Theory** - for Yb→Tm energy transfer
2. **Rate Equations** - for multi-level populations
3. **Quenching Mechanisms** - concentration-dependent lifetime reduction
4. **Exponential Decay Model** - fluorescence decay kinetics

See `docs/THEORY.md` for detailed theoretical background.

## API Reference

Comprehensive API documentation is available in `docs/API.md`

### Main Classes

#### LifetimeModel
```python
model = LifetimeModel()
params = model.fit_bi_exponential(time, intensity, doping_yb, doping_tm)
```

#### DataProcessor
```python
processor = DataProcessor()
time, intensity = processor.load_from_csv('data.csv')
time_proc, intensity_proc = processor.preprocess_data(time, intensity)
```

#### ParameterOptimizer
```python
optimizer = ParameterOptimizer(model)
results = optimizer.optimize_batch(data_dict)
trend = optimizer.estimate_parameter_trend('tau_decay')
```

## Troubleshooting

Common issues and solutions are documented in `docs/TROUBLESHOOTING.md`

### Common Issues

**Q: Fitting fails with "singular matrix" error**
- Solution: Check data quality, try different initial guesses, consider different model

**Q: Lifetime values seem unrealistic**
- Solution: Verify time units, check baseline correction, validate doping concentrations

**Q: Cross-validation shows high variance**
- Solution: Increase sample size, check data consistency, adjust regularization

## Contributing

To contribute improvements:

1. Ensure all tests pass: `pytest tests/`
2. Follow code style: PEP 8
3. Add tests for new features
4. Update documentation
5. Create detailed pull request with motivation

## References

### Key Publications
1. Macalik et al. - "Yb³⁺→Tm³⁺ energy transfer in fluoride materials"
2. Carnall et al. - "Energy level structure and transition probabilities of trivalent lanthanides"
3. Förster, Th. - "Energiewanderung und Fluoreszenz"

### Standards
- JCGM Guide for Expression of Uncertainty
- ISO/IEC Guide 35 - Certification of Reference Materials

## License

This project is part of PhD research. Please cite appropriately if used in publications.

## Author

PhD Researcher - Spectroscopy & Material Science Laboratory

## Contact & Support

For issues, suggestions, or questions:
1. Check `docs/TROUBLESHOOTING.md`
2. Review example files in `examples/`
3. Consult API documentation in `docs/API.md`

## Version History

### v1.0.0 (2024-01-17)
- Initial release
- Bi-exponential and tri-exponential models
- Batch optimization and trend analysis
- Energy transfer efficiency calculations
- Cross-validation framework
