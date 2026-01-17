# Data Input Template for TM Lifetime Analyzer

## CSV Format Template

**Minimum required columns:**
```
time,intensity
```

**Example with additional metadata:**
```
time_microseconds,intensity_counts,uncertainty
0.0,1000.0,10.0
50.0,850.5,9.2
100.0,723.1,7.8
```

**Guidelines:**
- Time column: in consistent units (ns, μs, or ms)
- Intensity column: photon counts, voltage, or normalized units
- No missing values
- At least 50 points recommended
- Include decay tail to background level

---

## JSON Format Template

```json
{
    "metadata": {
        "sample_name": "YF3:Yb(X%),Tm(Y%)",
        "material": "Yttrium Fluoride",
        "doping_yb_percent": 1.0,
        "doping_tm_percent": 1.0,
        "measurement_date": "YYYY-MM-DD",
        "measurement_temperature_k": 300,
        "excitation_wavelength_nm": 980,
        "detection_wavelength_nm": 1900,
        "sample_id": "YF3-Yb1-Tm1-001",
        "operator": "Name",
        "notes": "Optional notes about sample or measurement"
    },
    "data": {
        "time": [0.0, 50.0, 100.0, ...],
        "intensity": [1000.0, 850.5, 723.1, ...],
        "uncertainty": [10.0, 9.2, 7.8, ...]
    },
    "expected_parameters": {
        "tau_decay_us": 1500,
        "tau_rise_us": 100,
        "amplitude_decay": 0.6,
        "amplitude_rise": 0.4
    },
    "experimental_setup": {
        "excitation_source": "980nm laser",
        "power_mw": 100,
        "detector": "IR PMT",
        "sampling_rate_hz": 1000000
    }
}
```

---

## Excel Format Template

**Sheet name:** "Measurements" or "Data"

**Column structure:**
| time | intensity | error |
|------|-----------|-------|
| 0.0  | 1000.0    | 10.0  |
| 50.0 | 850.5     | 9.2   |
| ...  | ...       | ...   |

**Metadata sheet:** "Metadata" (optional)
- Use key-value pairs

---

## Quality Requirements

### Data Quality Checklist

- [ ] At least 50 time points
- [ ] Time range covers 5× decay time
- [ ] Signal starts at maximum
- [ ] Decays to near background
- [ ] Uniform time spacing (recommended)
- [ ] No negative intensities
- [ ] Signal-to-noise > 100:1
- [ ] Units clearly specified
- [ ] Doping percentages documented

### Time Coverage

**Minimum time range:**
$$t_{max} > 5 \times \tau_{expected}$$

For 1500 μs expected lifetime: measure at least to 7500 μs

### Signal-to-Noise Requirements

| SNR | Fitting Quality |
|-----|-----------------|
| < 10:1 | Poor - difficult to fit |
| 10-50:1 | Acceptable - with noise filtering |
| 50-100:1 | Good - standard quality |
| > 100:1 | Excellent - reliable results |

---

## Example Data Import

### Using Python

```python
from src.data_processor import DataProcessor

processor = DataProcessor()

# CSV import
time, intensity = processor.load_from_csv(
    'data/YF3_Yb1_Tm1.csv'
)

# JSON import
data = processor.load_from_json(
    'data/sample_data_with_metadata.json'
)

# Excel import
time, intensity = processor.load_from_excel(
    'data/measurements.xlsx',
    sheet_name='Measurements'
)
```

---

## Data Preprocessing Recommendations

### 1. Baseline Correction
- Use when dark counts are significant
- Method: 'linear' for simple offset
- Method: 'polynomial' for curved baseline

### 2. Smoothing
- Apply when noise > 2% of signal
- Use Savitzky-Golay (window_size=5-7)
- Avoid over-smoothing (preserves decay features)

### 3. Normalization
- Method: 'max' for standard normalization
- Recommended: normalize to intensity at t=0

### 4. Outlier Removal
- Use z-score method (threshold=3σ)
- Be cautious with small datasets

---

## Typical Lifetime Values

### YF3:Tm³⁺ (Reference)
- Without Yb: τ ≈ 15-20 ms

### YF3:Yb,Tm²⁺ (Co-doped)
| Yb% | Tm% | Expected τ (μs) | Notes |
|-----|-----|-----------------|-------|
| 0.1 | 1.0 | 800-900 | Low energy transfer |
| 1.0 | 1.0 | 1200-1500 | Optimal range |
| 2.0 | 1.0 | 1400-1600 | High transfer |
| 5.0 | 1.0 | 1200-1400 | Quenching begins |
| 10.0 | 1.0 | 800-1000 | Significant quenching |

---

## Troubleshooting Data Issues

### Problem: Data won't load
**Solutions:**
- Check column names match exactly
- Verify file encoding (UTF-8)
- Ensure no empty rows
- Check for commas in text values

### Problem: Fit quality is poor (R² < 0.95)
**Possible causes:**
- High noise level (SNR < 50:1)
- Baseline not properly removed
- Time range too short
- Wrong doping concentrations
- Multiple decay components

**Solutions:**
- Apply stronger smoothing
- Improve baseline correction
- Extend measurement time
- Try tri-exponential model

### Problem: Lifetime values unrealistic
**Check:**
- Time units are correct
- Doping percentages are correct
- Data starts at maximum
- Baseline is zero at long times

---

## Data Security & Archiving

### Recommended File Organization

```
data/
├── raw/              # Original measurements
│   ├── 2024-01/
│   └── 2024-02/
├── processed/        # After preprocessing
├── results/          # Analysis output
└── references/       # Literature values
```

### Backup & Version Control

```bash
# Version your data
git add data/raw/sample_*.csv
git commit -m "Add lifetime measurements for YF3:Yb,Tm batch X"

# Archive important results
tar -czf results_2024-01.tar.gz data/results/
```

---

## Data Citation

When publishing results using this software, cite:

```bibtex
@software{tm_lifetime_analyzer,
  title={TM Lifetime Analyzer: YF3:Yb,Tm Fluorescence Modeling},
  author={PhD Researcher},
  year={2024},
  note={Version 1.0}
}
```

---

**Template Version:** 1.0  
**Last Updated:** 2024-01-17
