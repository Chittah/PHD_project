# TM Lifetime Analyzer - YF3:Yb,Tm Fluorescence Lifetime Modeling

A comprehensive web-based application for modeling and analyzing fluorescence lifetime data of Thulium (Tm³⁺) in Yttrium Fluoride (YF₃) crystals co-doped with Ytterbium (Yb³⁺) using advanced ODE-based upconversion physics.

## Overview

This project implements a full-stack web application for analyzing experimental fluorescence lifetime measurements through physics-based ODE (Ordinary Differential Equation) modeling. The system combines:

- **Interactive Web Interface**: Real-time parameter control and visualization (HTML/CSS/JavaScript)
- **Flask Backend API**: RESTful endpoints for physics configuration and ODE solving (Python)
- **ODE Physics Engine**: Multi-level Yb³⁺→Tm³⁺ energy transfer modeling with 8-state population dynamics
- **NetworkX Visualization**: Energy flow diagrams showing population pathways
- **Advanced Preprocessing**: Baseline correction, smoothing, normalization
- **Comprehensive Configuration**: Full parameter tracking with summary panels

## Key Features

### 1. **Physics-Based ODE Modeling**
- **8-State Energy Ladder**: N₀ (ground) → N₇ (¹I₆ top tier)
- **5-Step Energy Transfer**: W_ET1 through W_ET5 (Yb³⁺ sensitization)
- **Radiative & Non-Radiative Decay**: Temperature-dependent phonon coupling
- **Cross-Relaxation**: High-doping recirculation pathways
- **Real-Time ODE Solver**: scipy.integrate.odeint for population dynamics

### 2. **Interactive Web Application**
- **Drag-and-Drop File Upload**: CSV/JSON data support with styled interface
- **Real-Time Configuration**: All parameters with instant validation
- **Population Dynamics Visualization**: NetworkX graphs showing energy flow
- **Comprehensive Summary Panel**: All active settings displayed before fitting
- **ND Filter Control**: Functional toggle affecting intensity scaling (1% transmission)

### 3. **Data Processing Pipeline**
- **Multi-Format Support**: CSV, JSON with metadata
- **Baseline Correction**: Removes detector background
- **Savitzky-Golay Smoothing**: Noise reduction
- **Peak Normalization**: Scale-invariant fitting
- **Time Unit Conversion**: Automatic ns/μs/ms scaling

### 4. **Advanced Analysis Tools**
- **Spectroscopy Calculator**: Lattice energy, phonon energy
- **Non-Radiative Rate Calculator**: W_nr with phonon coupling
- **Anchor Mode**: Fix experimental/radiative lifetimes
- **Batch Processing**: Multiple samples with efficiency plots
- **Quality Metrics**: R², residuals, parameter uncertainties

---

## Web Application Architecture

### **File Structure**
```
tm_lifetime_analyzer/
├── app.py                          # Flask backend (1336 lines)
├── interactive_fitter.html         # Main UI (2997 lines)
├── styles.css                      # External stylesheet (715 lines)
├── src/
│   ├── lifetime_model.py           # ODE physics engine (990 lines)
│   ├── data_processor.py           # Data I/O
│   └── optimizer.py                # Parameter optimization
├── static/plots/                   # Generated diagrams
├── data/                           # Sample datasets
├── examples/                       # Python examples
└── docs/                           # Theory & API docs
```

---

## HTML Structure & JavaScript Functions

### **interactive_fitter.html** (2997 lines)

#### **HTML Sections** (Lines 1-850)

| Section | Lines | Description |
|---------|-------|-------------|
| **Head Setup** | 1-20 | MathJax, Chart.js, external CSS link |
| **Upload Data** | 25-68 | Styled file upload with gradient background, drag-drop support |
| **Sample Composition** | 70-150 | Yb/Tm doping, host material, annealing temp inputs |
| **Measurement Settings** | 160-280 | Time unit, emission wavelength, pulse parameters |
| **Advanced Detector Settings** | 290-540 | Integration time, bandwidth, count rates, laser power, **ND filter toggle** |
| **Preprocessing Controls** | 550-600 | Baseline, smoothing, normalization checkboxes |
| **Configuration Summary** | 610-760 | Comprehensive parameter display (10 sections) |
| **Population Dynamics Panel** | 730-750 | NetworkX diagram display (green-bordered card) |
| **Visualization Area** | 770-830 | Chart.js canvas for lifetime plots |
| **Results Display** | 840-900 | Fitted parameters, R², quality indicators |

#### **JavaScript Functions** (Lines 851-2997)

##### **Physics Configuration Functions**
| Function | Lines | Purpose |
|----------|-------|---------|
| `updateActivePhysics()` | 865-945 | Updates active model display based on doping concentrations |
| `applyPhysicsSettings()` | 2113-2422 | **MAIN CONFIG FUNCTION** - Validates inputs, sends to backend, populates summary panel |
| `syncPhysicsConstants()` | 1124-1195 | Auto-calculates phonon energy from lattice energy |
| `calculateLatticeEnergy()` | 994-1099 | Backend API call for Born-Landé lattice energy calculation |

##### **Data Processing Functions**
| Function | Lines | Purpose |
|----------|-------|---------|
| `processMultipleFiles()` | 1316-1383 | Handles drag-drop file uploads, parses CSV/JSON |
| `parseCSV()` | 1428-1465 | CSV parsing with comma/tab/semicolon detection |
| `parseJSON()` | 1559-1580 | JSON parsing with metadata extraction |
| `plotRawData()` | 1602-1637 | Chart.js plot of uploaded data |

##### **Fitting & Backend Interface**
| Function | Lines | Purpose |
|----------|-------|---------|
| `fitData()` | 1638-1740 | Main fitting wrapper - applies preprocessing, calls backend |
| `fitViaBackend()` | 2423-2852 | **CORE FITTING FUNCTION** - POST to /fit, receives ODE results, dynamics_map, physics_output |
| `removeBaseline()` | 1741-1762 | Subtracts minimum intensity |
| `smoothData()` | 1763-1783 | Moving average smoothing |
| `applyFitWindow()` | 1784-1821 | Crops data to specified time range |

##### **Non-Radiative & Advanced Calculations**
| Function | Lines | Purpose |
|----------|-------|---------|
| `updateWnrCalculation()` | 1196-1286 | Real-time W_nr = (1000/τ_exp) - (1000/τ_rad) display |
| `syncPhononToInput()` | 1100-1123 | Updates phonon energy input field |

##### **Batch & Visualization**
| Function | Lines | Purpose |
|----------|-------|---------|
| `runBatch()` | 2853-2936 | Batch fit multiple files from folder |
| `generateEfficiencyPlot()` | 2937-2997 | Creates efficiency vs doping plots |

##### **UI Helpers**
| Function | Lines | Purpose |
|----------|-------|---------|
| `toggleSection()` | 947-964 | Collapsible section animation |
| `selectElement()` | 965-993 | Periodic table element selection for lattice calc |

---

## CSS Styling

### **styles.css** (715 lines)

| Section | Lines | Components Styled |
|---------|-------|-------------------|
| **Global Resets** | 1-20 | Body gradient background, universal box-sizing |
| **Layout** | 22-50 | Container, header, main-content grid |
| **Control Panels** | 52-95 | Section cards, collapsibles |
| **Input Elements** | 97-180 | Sliders, checkboxes, text fields with focus states |
| **Buttons** | 182-230 | Primary/success gradients, hover/active effects |
| **File Upload** | 232-280 | Gradient background, hover animations, drag-over states |
| **Visualization** | 282-350 | Chart containers, result displays |
| **Quality Indicators** | 352-420 | Color-coded R² badges (excellent/good/acceptable/poor) |
| **Cards & Collapsibles** | 422-490 | Border gradients, transition animations |
| **Periodic Table** | 562-630 | Element buttons for lattice calculator |
| **Responsive** | 632-715 | Media queries (1024px, 768px breakpoints) |

**Key Style Features:**
- **Purple gradient theme**: `#667eea` → `#764ba2`
- **Dark visualization area**: `#1a1a2e` background
- **Smooth transitions**: 0.3s ease on all interactive elements
- **Accessibility**: High contrast, focus indicators

---

## Flask Backend API

### **app.py** (1336 lines)

#### **Global Configuration** (Lines 1-35)
```python
Flask(__name__)
current_physics_config = {}  # Stores locked configuration
model = LifetimeModel()      # ODE solver instance
```

#### **API Endpoints**

| Route | Method | Lines | Purpose |
|-------|--------|-------|---------|
| `/` | GET | 440-442 | Serves interactive_fitter.html |
| `/styles.css` | GET | 445-446 | Serves external stylesheet |
| `/static/plots/<filename>` | GET | 450-452 | Serves generated PNG diagrams |
| `/fit` | POST | 456-815 | **MAIN ODE FITTING ENDPOINT** |
| `/api/configure_physics` | POST | 817-1053 | **PHYSICS CONFIGURATION** |
| `/api/calculate_lattice_energy` | POST | 1055-1097 | Born-Landé calculator |
| `/api/batch_fit` | POST | 1099-1223 | Batch processing |
| `/api/generate_plot` | POST | 1225-1336 | Creates efficiency plots |

#### **Core Backend Functions**

##### **generate_physics_output()** (Lines 38-236)
```python
def generate_physics_output(emission_wavelength, emission_state, params, 
                           time_scale, time_unit, phonon_energy_cm, ...)
```
**Purpose**: Generates LaTeX-formatted ODE equations and physics explanation
**Returns**: HTML string with MathJax equations showing:
- Rate equations for selected emission state
- Population/depopulation terms
- Energy level diagram ASCII art
- Parameter values with units

##### **generate_population_map()** (Lines 237-438)
```python
def generate_population_map(fit_results, selected_wavelength, params, 
                           phonon_energy_cm, doping_yb, doping_tm)
```
**Purpose**: Creates NetworkX energy flow diagram
**Returns**: Path to saved PNG (static/plots/dynamics_map.png)

**Diagram Structure:**
- **7 Nodes**: N₀ (ground), N₁ (³F₄), N₂ (³H₅), N₃ (³H₄), N₅ (¹G₄), N₆ (¹D₂), N₇ (¹I₆)
- **Vertical Layout**: Energy increases from y=0 (ground) to y=9.5 (top)
- **Edge Types**:
  - Green arrows → Energy Transfer (W_ET1-5)
  - Blue arrows → Radiative Emission (A_10, A_30, etc.)
  - Red curves → Recirculation (A_51, A_61, A_71)
- **Active State Highlighting**: Selected emission wavelength in red (#ff6b6b)
- **Legend**: 4 entries explaining arrow types

##### **/fit Endpoint** (Lines 456-815)

##### **/fit Endpoint** (Lines 456-815)
**Flow:**
1. Receive time/intensity arrays from frontend
2. Check if physics configured (current_physics_config)
3. Extract doping, emission wavelength, measurement parameters
4. Apply time scale conversion (ns/μs → ms)
5. Preprocess data (baseline, smoothing, normalization)
6. Call `model.fit_multilevel_ode()` with constrained optimization
7. Generate population diagram via `generate_population_map()`
8. Generate physics LaTeX output via `generate_physics_output()`
9. Return JSON with fitted parameters, R², dynamics_map path

**Preprocessing Steps** (Lines 640-655):
```python
# 1. Baseline Correction
baseline = np.min(intensity)
intensity_processed = intensity - baseline

# 2. Smoothing (moving average)
kernel = np.ones(smoothing_window) / smoothing_window
intensity_processed = np.convolve(intensity_processed, kernel, mode='same')

# 3. Normalization
max_intensity = np.max(intensity_processed)
intensity_processed = intensity_processed / max_intensity
```

##### **/api/configure_physics Endpoint** (Lines 817-1053)
**Flow:**
1. Receive configuration: doping, host, phonon_energy_cm, advanced settings
2. **Model Selection** (Lines 851-867):
   - Tm < 0.1%: LINEAR_UC_MODEL (W_CR=0)
   - Tm > 0.2%: RECIRCULATING_MODEL (W_CR active)
   - Tm 0.1-0.2%: OPTIMAL_MODEL
3. **Adaptive W_ET Bounds** (Lines 869-877):
   - Yb < 5%: W_ET < 10 ms⁻¹
   - Yb > 15%: W_ET < 50 ms⁻¹
   - Yb 5-15%: W_ET < 20 ms⁻¹
4. **Measurement Quality Factors** (Lines 880-920):
   - `pump_scale_factor = laser_power / 100.0`
   - **ND Filter**: If active, multiply by 0.01 (1% transmission)
   - `snr_factor = log10(pulse_count_rate + 1) / 3.0`
   - `spectral_purity = 5.0 / emission_bandwidth`
   - Adjust W_ET bounds by SNR
5. Store in `current_physics_config` global dict
6. Return JSON with model_selected, regime, bounds

---

## ODE Physics Engine - How ODEs Solve the Modeling

### **Theoretical Foundation**

The system models Yb³⁺→Tm³⁺ upconversion using **coupled population dynamics ODEs**. Each energy level's population N_i evolves according to:

$$\frac{dN_i}{dt} = \sum_j (\text{Population Terms}) - \sum_k (\text{Depopulation Terms})$$

### **Energy Level Structure**

```
    Energy (cm⁻¹)
    
N₇  ¹I₆    (28000)  ─────  345nm UV emission
     │ A₇₁ (recirculation)
     │
N₆  ¹D₂    (26000)  ─────  362nm, 452nm Blue emission
     │ A₆₀, A₆₁
     │
N₅  ¹G₄    (21000)  ─────  477nm Blue, 650nm Red emission
     │ A₅₀, A₅₁ (recirculation)
     │
N₃  ³H₄    (12900)  ─────  775nm NIR emission
     │ A₃₀
     │
N₂  ³H₅    (8200)   ─────  1230nm NIR emission
     │ A₂₀
     │
N₁  ³F₄    (5600)   ─────  1800nm NIR emission (METASTABLE)
     │ A₁₀
     │
N₀  ³H₆    (0)      ─────  Ground State
```

### **ODE System Implementation**

#### **Location**: `src/lifetime_model.py`

##### **multilevel_ode_system()** (Lines 389-458)
```python
def multilevel_ode_system(state: np.ndarray, t: float, params: Dict[str, float]) -> np.ndarray
```

**State Vector** (9 components):
```python
state = [N₀, N₁, N₂, N₃, N₅, N₆, N₇, Yb_ground, Yb_excited]
```

**Key ODEs** (Simplified):

**1. Ground State (N₀)**
```python
dN₀_dt = (A_10 * N₁ + A_30 * N₃ + A_50 * N₅ + A_60 * N₆  # Radiative decay
          - W_ET1 * Yb_ex * N₀                              # ET1 excitation
          - W_CR * N₅ * N₀)                                 # Cross-relaxation (if high Tm)
```

**2. Metastable State N₁ (³F₄, 1800nm)**
```python
dN₁_dt = (A_10 * N₁                          # Emission to ground
          + A_51 * N₅ + A_61 * N₆ + A_71 * N₇  # Recirculation from upper states
          - W_ET2 * Yb_ex * N₁                 # ET2 up-pump to N₃
          + W_nr_21 * N₂)                      # Non-radiative from N₂
```

**3. Intermediate State N₂ (³H₅, 1230nm)**
```python
dN₂_dt = (W_ET2 * Yb_ex * N₁  # Population from ET2
          - A_20 * N₂          # Radiative decay
          - W_nr_21 * N₂)      # Non-radiative to N₁
```

**4. NIR State N₃ (³H₄, 775nm) - CRITICAL**
```python
dN₃_dt = (W_ET1 * Yb_ex * N₀              # Population from ground via ET1
          + W_CR * N₁ * (1 if Tm > 2% else 0)  # Cross-relaxation feed
          - A_30 * N₃                       # Radiative emission
          - W_ET3 * Yb_ex * N₃             # ET3 up-pump to N₅
          - W_nr_31 * N₃)                  # Non-radiative decay
```

**5. Blue State N₅ (¹G₄, 477nm) - MAIN UPCONVERSION**
```python
dN₅_dt = (W_ET3 * Yb_ex * N₃  # Population from N₃ via ET3
          - A_50 * N₅          # Ground emission
          - A_51 * N₅          # Recirculation to N₁
          - W_ET4 * Yb_ex * N₅ # ET4 up-pump to N₆
          - W_CR * N₅ * N₀     # Cross-relaxation (if high Tm)
          - W_nr_51 * N₅)      # Non-radiative decay
```

**6. UV State N₆ (¹D₂, 362nm/452nm)**
```python
dN₆_dt = (W_ET4 * Yb_ex * N₅  # Population from N₅ via ET4
          - A_60 * N₆          # Ground emission
          - A_61 * N₆          # Recirculation to N₁
          - W_ET5 * Yb_ex * N₆ # ET5 up-pump to N₇
          - W_nr_61 * N₆)      # Non-radiative decay
```

**7. Top Tier N₇ (¹I₆, 345nm)**
```python
dN₇_dt = (W_ET5 * Yb_ex * N₆  # Population via ET5 (requires 5 sequential steps!)
          - A_71 * N₇          # Recirculation to N₁
          - W_nr_71 * N₇)      # Strong non-radiative decay
```

**8-9. Yb³⁺ Donor Dynamics**
```python
dYb_ex_dt = (W_pump * Yb_gnd  # 980nm laser excitation
             - A_Y * Yb_ex     # Radiative decay (~1ms)
             - W_ET1 * Yb_ex * N₀ - W_ET2 * Yb_ex * N₁  # Energy transfer losses
             - W_ET3 * Yb_ex * N₃ - W_ET4 * Yb_ex * N₅
             - W_ET5 * Yb_ex * N₆)

dYb_gnd_dt = -dYb_ex_dt  # Conservation
```

### **Non-Radiative Decay Rates**

**Energy Gap Law** (Lines 430-440 in lifetime_model.py):
```python
W_nr(ΔE) = C × exp(-α × (ΔE/ℏω - 1))
```

Where:
- **C**: Electron-phonon coupling constant (~10⁶-10⁸ s⁻¹)
- **α**: Dimensionless parameter (typically 4-6)
- **ΔE**: Energy gap between states (cm⁻¹)
- **ℏω**: Phonon energy of host lattice (350-550 cm⁻¹ for YF₃)

**Key Non-Radiative Pathways:**
- **W_nr_21**: ³H₅ → ³F₄ (ΔE ≈ 2600 cm⁻¹, ~2 phonons)
- **W_nr_31**: ³H₄ → ³F₄ (ΔE ≈ 7300 cm⁻¹, ~14 phonons, slower)
- **W_nr_51**: ¹G₄ → ³H₄ (ΔE ≈ 8100 cm⁻¹, moderate)
- **W_nr_61**: ¹D₂ → ¹G₄ (ΔE ≈ 5000 cm⁻¹, fast)
- **W_nr_71**: ¹I₆ → ¹D₂ (ΔE ≈ 2000 cm⁻¹, very fast)

### **ODE Solver Integration**

#### **fit_multilevel_ode()** (Lines 459-867 in lifetime_model.py)

**Optimization Process:**

1. **Parameter Vector Construction** (Lines 529-604):
```python
vec = [W_pump, W_ET1, W_ET2, W_ET3, W_ET4, W_ET5, 
       A_10, A_30, A_50, A_51, A_60, A_61, A_71, 
       W_CR (optional)]
```

2. **Initial Conditions** (Lines 643-650):
```python
N₀_init = n_tm_sites * 1.0  # All Tm in ground state
N₁ to N₇_init = 0.0          # Empty excited states
Yb_gnd_init = n_yb_sites     # All Yb in ground
Yb_ex_init = 0.0             # No Yb excited initially
```

3. **Time Evolution** (Lines 655-670):
```python
solution = scipy.integrate.odeint(
    multilevel_ode_system,
    y0=initial_state,
    t=time,
    args=(params,),
    rtol=1e-6,
    atol=1e-9
)
```

4. **Extract Target State Population** (Lines 680-690):
```python
if emission_state == 6:  # 477nm Blue
    N_target = solution[:, 4]  # N₅ (¹G₄)
elif emission_state == 4:    # 775nm NIR
    N_target = solution[:, 3]  # N₃ (³H₄)
# ... etc
```

5. **Optimize via Least Squares** (Lines 605-730):
```python
def residuals(vec):
    params = build_params(vec)
    N_target = solve_ode_system(time, params)
    scale_factor = np.max(measured_intensity) / np.max(N_target)
    N_scaled = N_target * scale_factor
    return measured_intensity - N_scaled

result = scipy.optimize.least_squares(
    residuals,
    x0=initial_guess,
    bounds=(lower_bounds, upper_bounds),
    method='trf',  # Trust Region Reflective
    max_nfev=5000
)
```

### **Physical Interpretation of Fitted Parameters**

| Parameter | Typical Range | Physical Meaning |
|-----------|---------------|------------------|
| **W_pump** | 10-1000 ms⁻¹ | Laser excitation rate of Yb³⁺ |
| **W_ET1** | 0.1-10 ms⁻¹ | Yb³⁺→Tm³⁺ ET to ³H₄ (first step) |
| **W_ET2** | 0.05-5 ms⁻¹ | Yb³⁺→Tm³⁺ ET to ³H₅ (second step) |
| **W_ET3** | 0.01-1 ms⁻¹ | Yb³⁺→Tm³⁺ ET to ¹G₄ (third step - blue) |
| **W_ET4** | 0.001-0.1 ms⁻¹ | Yb³⁺→Tm³⁺ ET to ¹D₂ (fourth step - UV) |
| **W_ET5** | 0.0001-0.01 ms⁻¹ | Yb³⁺→Tm³⁺ ET to ¹I₆ (fifth step - top) |
| **A_10** | 0.5-2 ms⁻¹ | Radiative rate ³F₄→³H₆ (~1ms lifetime) |
| **A_30** | 10-50 ms⁻¹ | Radiative rate ³H₄→³H₆ (~40μs) |
| **A_50** | 0.2-2 ms⁻¹ | Radiative rate ¹G₄→³H₆ (blue emission) |
| **A_51** | 0.5-5 ms⁻¹ | Recirculation ¹G₄→³F₄ (competes with A_50) |
| **A_60** | 0.1-1 ms⁻¹ | Radiative rate ¹D₂→³H₆ |
| **A_61** | 1-10 ms⁻¹ | Recirculation ¹D₂→³F₄ |
| **A_71** | 5-50 ms⁻¹ | Recirculation ¹I₆→³F₄ (dominant pathway) |
| **W_CR** | 0.01-1 ms⁻¹ | Cross-relaxation (only if Tm > 0.2%) |

### **Key Physics Insights**

1. **Sequential Nature**: Each upconversion step requires previous states to be populated
   - 477nm (blue) requires 3 ET steps
   - 345nm (UV) requires 5 ET steps
   - Higher orders = lower efficiency

2. **Recirculation Advantage**:
   - States N₅, N₆, N₇ recirculate to N₁ (metastable)
   - N₁ has ~1ms lifetime → acts as "population battery"
   - Enables re-excitation under continuous pumping

3. **Competition**:
   - Radiative vs Non-Radiative decay
   - Direct emission vs Recirculation
   - Energy Transfer vs Yb decay

4. **Doping Effects**:
   - **High Yb** (>10%): Faster ET rates, stronger upconversion
   - **High Tm** (>0.2%): Cross-relaxation active, recirculation critical
   - **Low Tm** (<0.1%): Linear model, no W_CR

5. **Temperature Effects** (via phonon energy):
   - Higher phonon energy → faster W_nr → shorter lifetimes
   - YF₃ (ℏω≈350 cm⁻¹) better than oxides (ℏω≈550 cm⁻¹)

---

## Configuration Summary Panel

### **10 Comprehensive Sections** (Lines 610-760 in HTML)

| Section | Elements Displayed |
|---------|-------------------|
| **Data File** | Uploaded filename, point count, time/intensity ranges |
| **Active Physics Model** | Model type (LINEAR/OPTIMAL/RECIRCULATING), regime description |
| **Emission Wavelength** | Selected wavelength (477/775/1800 nm), excitation (980nm) |
| **Sample Composition** | Yb/Tm doping (%), host material, annealing temp (°C) |
| **Measurement Settings** | Time unit, pulse width, delay, rep rate, filter |
| **Advanced Detector** | Integration time, bandwidth, count rates, laser power, **ND filter status** |
| **Preprocessing** | Baseline, smoothing, normalization (enabled/disabled) |
| **Non-Radiative Params** | Mode, phonon energy (cm⁻¹ & kJ/mol), coupling C, alpha α, anchor info |
| **Model Bounds** | W_ET upper limit, cross-relaxation status, time scale factor |
| **Phonon Energy** | Displayed in both cm⁻¹ and kJ/mol |

**Color Coding:**
- Green (#10b981): Active features
- Gray (#888): Disabled features
- Red (#ef4444): Anchor mode active
- Yellow (#fff3cd): ND filter section background

---

## Installation & Setup

### Prerequisites
- **Python 3.8+**
- **pip** package manager
- **Modern web browser** (Chrome, Firefox, Edge)

### Dependencies
```txt
flask >= 2.0.0
numpy >= 1.20.0
scipy >= 1.7.0
matplotlib >= 3.4.0
networkx >= 3.0
```

### Setup Steps

```bash
# 1. Navigate to project directory
cd tm_lifetime_analyzer

# 2. Install Python dependencies
pip install -r requirements.txt

# 3. Start Flask server
python3 app.py

# 4. Open browser
# Navigate to: http://localhost:5050
```

**Port Configuration**: Flask runs on port 5050 (configurable in app.py line 1334)

---

## Usage Guide

### **1. Upload Data**
- Click styled upload area or drag CSV/JSON file
- Example format:
```csv
time,intensity
0.0,1000.0
0.1,950.3
0.2,903.2
...
```

### **2. Configure Physics**
```
Sample Composition:
  ✓ Yb Doping: 10.0%
  ✓ Tm Doping: 0.1%
  ✓ Host: YF3
  ✓ Anneal Temp: 500°C

Measurement Settings:
  ✓ Time Unit: ms
  ✓ Emission: 477nm (Blue)
  ✓ Pulse Width: 100 μs
  
Advanced Settings:
  ✓ Laser Power: 100%
  ✓ ND Filter: No Filter (or ND2 if used)
  
Click "Apply & Configure Solver"
```

### **3. Review Configuration Summary**
- 10-section panel appears
- Verify all parameters
- Check active physics model

### **4. Fit Data**
- Click "Fit Data via Backend ODE"
- Wait for optimization (~5-30 seconds)
- Results display:
  - R² quality metric
  - Fitted parameters (W_ET, A_rad)
  - Population dynamics diagram
  - ODE equations with fitted values

### **5. Analyze Results**
- **Population Diagram**: Shows energy flow pathways
- **Physics Output**: LaTeX equations with values
- **Quality Indicators**: Color-coded R² badges
- **Parameter Table**: All fitted rates with uncertainties

---

## Example Workflow

### **Blue Emission (477nm) Analysis**

```python
# Sample: YF3:10%Yb,0.1%Tm annealed at 500°C
# Measurement: 980nm pump, 477nm detection, pulsed
# Goal: Extract W_ET3 and A_50 rates

# Frontend Inputs:
dopingYb = 10.0
dopingTm = 0.1
host = "YF3"
annealTemp = 500
emissionWavelength = "477"
timeUnit = "ms"
pulseWidth = 100  # μs
ndFilter = "No"

# Backend Processing:
# 1. Model selected: OPTIMAL_MODEL (0.1% < Tm < 0.2%)
# 2. W_ET bounds: < 20 ms⁻¹
# 3. Time scale: 1.0 (already in ms)
# 4. Phonon energy: ~350 cm⁻¹ (YF3)

# ODE Solver:
# - Targets N₅ (¹G₄) population
# - Requires W_ET1, W_ET2, W_ET3 for 3-step upconversion
# - Optimizes against measured decay curve

# Typical Results:
W_ET1 = 2.5 ms⁻¹  # Yb→Tm first step
W_ET2 = 1.2 ms⁻¹  # Second step
W_ET3 = 0.45 ms⁻¹ # Third step (rate-limiting)
A_50 = 0.8 ms⁻¹   # Blue emission rate
A_51 = 2.1 ms⁻¹   # Recirculation (dominant)
R² = 0.976        # Excellent fit
```

### **NIR Emission (1800nm) Analysis**

```python
# Emission: 1800nm (³F₄ metastable state)
# Expected: Long lifetime (~1 ms)

emissionWavelength = "1800"

# ODE targets N₁ (³F₄)
# Fitted parameters:
A_10 = 0.9 ms⁻¹   # Direct emission
A_51 = 3.2 ms⁻¹   # Recirculation from ¹G₄
A_61 = 5.7 ms⁻¹   # Recirculation from ¹D₂
A_71 = 12.3 ms⁻¹  # Recirculation from ¹I₆

# Effective lifetime: ~1.1 ms (matches literature)
```

---

## Key Algorithms

### **1. Adaptive Time Scale Detection** (app.py lines 488-492)
```python
time_scale = current_physics_config.get("time_scale", 1.0)
time_ms = time * time_scale  # Convert ns/μs → ms
```

### **2. Energy Gap Law Implementation** (lifetime_model.py lines 430-440)
```python
def compute_W_nr(delta_E_cm, phonon_energy_cm, C, alpha):
    n_phonons = delta_E_cm / phonon_energy_cm
    return C * np.exp(-alpha * (n_phonons - 1))
```

### **3. Pump Saturation Modeling** (lifetime_model.py lines 570-580)
```python
W_pump = base_pump * (laser_power / 100.0)
if nd_filter_used:
    W_pump *= 0.01  # ND2 = 1% transmission
```

### **4. Cross-Relaxation Gating** (lifetime_model.py lines 420-425)
```python
if doping_tm > 0.002:  # >0.2% Tm
    W_CR_active = True
    dN₅_dt -= W_CR * N₅ * N₀  # Quenching pathway
```

---

## Quality Metrics

| R² Value | Badge Color | Interpretation |
|----------|-------------|----------------|
| **> 0.95** | 🟢 Green "Excellent" | Publication-quality fit |
| **0.90-0.95** | 🟡 Yellow "Good" | Acceptable for analysis |
| **0.80-0.90** | 🟠 Orange "Acceptable" | Requires investigation |
| **< 0.80** | 🔴 Red "Poor" | Check data quality, preprocessing |

**Common R² Issues:**
- **Noisy data** → Enable smoothing
- **Baseline drift** → Enable baseline correction
- **Wrong time unit** → Verify ns/μs/ms
- **ND filter forgotten** → Select "ND Filter Used"
- **Emission mismatch** → Check wavelength vs state

---

## Advanced Features

### **ND Filter Functional Integration**
**Purpose**: Accounts for neutral density filter attenuation in measurements

**Implementation** (app.py lines 903-907):
```python
if nd_filter_used:
    pump_scale_factor *= 0.01  # ND2 = OD 2.0 → 1% transmission
    print(f"🔴 ND2 Filter Active: Pump and signal scaled to 1% transmission")
```

**UI Control** (HTML lines 520-545):
- Radio buttons: "No Filter" vs "ND Filter Used"
- Yellow warning box with info icon
- Summary displays filter status with color coding

**Effect on Modeling**:
- Reduces effective `W_pump` by 99%
- Prevents over-estimation of ET rates
- Critical for accurate fits with attenuated signals

### **Non-Radiative Anchor Mode**
**Purpose**: Fix experimental/radiative lifetimes when known from separate measurement

**Activation** (HTML lines 1250-1280):
```javascript
use_anchor: anchorCheckbox.checked
tau_feeding_3F4_us: parseFloat(tauExpInput.value)
tau_rad_3H4_us: parseFloat(tauRadInput.value)
```

**Backend Processing**:
```python
W_nr_31 = (1000/tau_exp) - (1000/tau_rad)  # Calculate W_nr from anchors
```

**Display** (Configuration Summary):
```
🔥 NON-RADIATIVE PARAMETERS
   τ_exp: 45 μs
   τ_rad: 50 μs
   🔒 ANCHOR MODE ACTIVE
```

### **Batch Processing**
**Location**: HTML lines 2853-2936

**Process**:
1. Select folder with multiple CSV files
2. Each file auto-parsed for doping from filename
3. Fits run sequentially
4. Results collected in table
5. Efficiency plot generated

**Filename Format**:
```
YF3_10Yb_0.1Tm_500C.csv  → Extracts: 10% Yb, 0.1% Tm
775nm_5Yb_0.05Tm.csv     → Extracts: 5% Yb, 0.05% Tm
```

---

## Troubleshooting

### **Problem: "Physics engine not configured" error**
**Solution**: Click "Apply & Configure Solver" before "Fit Data"

### **Problem: Fit fails with "singular matrix"**
**Cause**: Poor initial guess or contradictory constraints
**Solution**: 
- Check preprocessing enabled
- Verify emission wavelength matches data
- Try different W_ET bounds

### **Problem: R² < 0.8 (poor fit)**
**Diagnostics**:
1. Check time unit conversion (ns vs ms)
2. Enable baseline correction
3. Verify ND filter status
4. Check emission state selection
5. Inspect raw data for artifacts

### **Problem: Population diagram not showing**
**Cause**: Backend didn't generate PNG or frontend cache issue
**Solution**:
```bash
# Check if file exists:
ls static/plots/dynamics_map.png

# Clear browser cache: Ctrl+Shift+R
```

### **Problem: Lifetime values unrealistic (e.g., 0.001 ms for metastable state)**
**Cause**: Wrong time scale or missing recirculation
**Solution**: 
- Verify time_unit matches data
- Check if high-doping model needed (Tm > 0.2%)
- Enable cross-relaxation if applicable

---

## References

### **Key Publications**
1. **Macalik et al. (2020)** - "Yb³⁺→Tm³⁺ energy transfer in YF₃"
2. **Pollnau et al. (2000)** - "Power dependence of upconversion luminescence"
3. **Auzel (2004)** - "Upconversion and anti-Stokes processes"
4. **Carnall et al. (1989)** - "Energy level structure of trivalent lanthanides"

### **Theoretical Background**
- **Förster-Dexter Theory**: Energy transfer mechanisms
- **Miyakawa-Dexter Model**: Multi-phonon non-radiative decay
- **Rate Equation Formalism**: Population dynamics modeling

### **Standards**
- **ISO/IEC Guide 98-3**: Uncertainty in measurement
- **JCGM 100**: GUM (Guide to Expression of Uncertainty)

---

## File Line Reference Summary

| File | Total Lines | Key Sections |
|------|-------------|--------------|
| **app.py** | 1336 | Lines 456-815 (/fit), 817-1053 (config), 237-438 (diagram) |
| **interactive_fitter.html** | 2997 | Lines 25-68 (upload), 610-760 (summary), 2423-2852 (fitting) |
| **styles.css** | 715 | Lines 1-20 (global), 232-280 (upload), 632-715 (responsive) |
| **lifetime_model.py** | 990 | Lines 389-458 (ODE system), 459-867 (fit_multilevel_ode) |

---

## Contributing

To extend functionality:
1. **New emission wavelength**: Add to `emission_map` (app.py line 500)
2. **New ODE state**: Extend `multilevel_ode_system()` (lifetime_model.py line 389)
3. **New preprocessing**: Add function in HTML lines 1741-1821
4. **New visualization**: Modify Chart.js config (HTML lines 1602-1637)

---

## License & Citation

**License**: Academic Use - PhD Research Project

**Citation Format**:
```
Author Name (2026). "TM Lifetime Analyzer: ODE-Based Modeling of Yb³⁺→Tm³⁺ 
Upconversion in YF₃ Crystals". PhD Thesis, [Institution]. 
Software Version 2.0. https://github.com/...
```

---

## Author

**PhD Researcher** - Spectroscopy & Material Science Laboratory  
**Contact**: [Email/Institution]  
**Last Updated**: February 17, 2026

---

## Version History

### **v2.0** (Feb 2026) - ODE-Based Web Application
- Complete rewrite with Flask backend
- Interactive web interface with real-time config
- 8-state ODE population dynamics modeling
- NetworkX energy flow diagrams
- ND filter functional integration
- Comprehensive configuration summary
- External CSS styling (715 lines)

### **v1.0** (Jan 2024) - Python Package
- Bi-exponential fitting
- Batch optimization
- Basic energy transfer calculations

---

## Quick Start - Web Interface

### **Launch Application**
```bash
cd tm_lifetime_analyzer
python3 app.py
# Server starts on http://localhost:5050
```

### **Basic Workflow**
1. **Open Browser**: Navigate to `http://localhost:5050`
2. **Upload Data**: Drag CSV file to styled upload area
3. **Configure Sample**: 
   - Enter Yb/Tm doping percentages
   - Select host material (YF3, YVO4, etc.)
   - Set annealing temperature
4. **Measurement Settings**:
   - Choose time unit (ms, μs, ns)
   - Select emission wavelength (477nm for blue, 775nm for NIR, etc.)
   - Enter pulse parameters
5. **Advanced Settings**:
   - Set laser power, count rates, integration time
   - Toggle ND filter if used in measurement
6. **Apply Configuration**: Click "Apply & Configure Solver" button
7. **Review Summary**: Check 10-section configuration panel
8. **Fit Data**: Click "Fit Data via Backend ODE"
9. **Analyze Results**: View R², parameters, population diagram

### **Python API Usage (Advanced)**
For programmatic access to ODE solver:

```python
from src.lifetime_model import LifetimeModel
import numpy as np

# Initialize ODE model
model = LifetimeModel()

# Your experimental data
time_ms = np.array([0.0, 0.1, 0.2, ...])  # Time in ms
intensity = np.array([1000, 950, 903, ...])  # Normalized

# Fit using multilevel ODE
results = model.fit_multilevel_ode(
    time_ms, 
    intensity,
    doping_yb=10.0,     # 10% Yb³⁺
    doping_tm=0.1,      # 0.1% Tm³⁺
    emission_state=6,   # State 6 = 477nm blue
    host="YF3",
    anneal_temp=500,
    constrained=True    # Use physics constraints
)

# Extract results
W_ET1 = results['params']['W_ET1']  # First ET step rate
A_50 = results['params']['A_50']     # Blue emission rate
r_squared = results['r_squared']     # Fit quality
tau_eff = results['tau_eff_ms']      # Effective lifetime

print(f"ET1 Rate: {W_ET1:.3f} ms⁻¹")
print(f"Blue Emission: {A_50:.3f} ms⁻¹")
print(f"R²: {r_squared:.4f}")
print(f"τ_eff: {tau_eff:.3f} ms")
```

---

## Python Examples (Legacy)

The `examples/` directory contains legacy Python scripts for direct API usage:

1. **basic_fitting.py** - Direct ODE fitting without web interface
2. **batch_optimization.py** - Loop through multiple samples
3. **doping_trend_analysis.py** - Analyze parameter trends vs doping

**Note**: For most users, the web interface (interactive_fitter.html) is recommended for its intuitive controls and comprehensive visualization.

---
---

## Appendix: Data Format Examples

### **Input CSV Format**
```csv
time,intensity
0.0,1000.0
0.1,950.3
0.2,903.2
0.3,858.1
0.4,815.2
...
```

### **Input JSON Format with Metadata**
```json
{
    "metadata": {
        "sample_name": "YF3:10Yb,0.1Tm",
        "measurement_date": "2026-02-17",
        "doping_yb": 10.0,
        "doping_tm": 0.1,
        "anneal_temp": 500,
        "emission_wavelength": 477,
        "time_unit": "ms"
    },
    "data": {
        "time": [0.0, 0.1, 0.2, 0.3, 0.4],
        "intensity": [1000.0, 950.3, 903.2, 858.1, 815.2]
    }
}
```

---

## Mathematical Equations Reference

### **Population Dynamics**
$$\frac{dN_i}{dt} = \sum_j W_{ji} N_j - \sum_k W_{ik} N_i$$

### **Energy Transfer Rate (Förster-Dexter)**
$$W_{ET} = \frac{C_{DA}}{R^6} \propto n_{donor} \times n_{acceptor}$$

### **Multi-Phonon Non-Radiative Decay (Miyakawa-Dexter)**
$$W_{nr}(\Delta E) = C \exp\left[-\alpha\left(\frac{\Delta E}{\hbar\omega} - 1\right)\right]$$

### **Effective Lifetime**
$$\tau_{eff} = \int_0^\infty \frac{I(t)}{I_{max}} dt$$

### **Cross-Relaxation Rate**
$$W_{CR} = C_{CR} \times n_{Tm}^2 \quad \text{(for Tm > 0.2\%)}$$

---

**End of Documentation**
