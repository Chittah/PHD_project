# Installation & Setup Guide

## System Requirements

### Minimum Requirements
- **Python:** 3.8 or higher
- **RAM:** 4 GB (8 GB recommended)
- **Disk Space:** 500 MB
- **Operating System:** Windows, macOS, or Linux

### Recommended Setup
- **Python:** 3.10 or 3.11
- **RAM:** 16 GB
- **Conda** (recommended over pip)

---

## Installation Steps

### Option 1: pip (Standard Installation)

**Step 1: Clone or download the project**
```bash
# Navigate to project directory
cd tm_lifetime_analyzer
```

**Step 2: Create virtual environment (recommended)**
```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Linux/macOS:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

**Step 3: Install dependencies**
```bash
pip install -r requirements.txt
```

**Step 4: Verify installation**
```bash
python -c "from src import LifetimeModel; print('✓ Installation successful')"
```

---

### Option 2: Conda (Recommended)

**Step 1: Create conda environment**
```bash
conda create -n tm_lifetime python=3.10
conda activate tm_lifetime
```

**Step 2: Install from file**
```bash
conda install --file requirements-conda.txt
```

Or install manually:
```bash
conda install numpy scipy pandas matplotlib openpyxl
```

**Step 3: Navigate and verify**
```bash
cd tm_lifetime_analyzer
python -c "from src import LifetimeModel; print('✓ Installed')"
```

---

### Option 3: Development Installation

For contributing to the project:

```bash
# Clone repository
git clone <repository-url>
cd tm_lifetime_analyzer

# Create environment
python -m venv venv
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

# Install in development mode
pip install -e .
pip install -r requirements-dev.txt
```

---

## Dependencies

### Core Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| numpy | ≥1.20.0 | Numerical computations |
| scipy | ≥1.7.0 | Optimization, fitting |
| pandas | ≥1.3.0 | Data handling |
| matplotlib | ≥3.4.0 | Visualization (optional) |
| openpyxl | ≥3.6.0 | Excel support (optional) |

### Development Dependencies (optional)

```bash
pytest>=6.0          # Testing
pytest-cov>=2.12     # Coverage reporting
sphinx>=4.0          # Documentation
black>=21.0          # Code formatting
flake8>=3.9          # Linting
```

---

## File Structure After Installation

```
tm_lifetime_analyzer/
├── src/
│   ├── __init__.py
│   ├── lifetime_model.py      # ✓ Requires scipy, numpy
│   ├── data_processor.py      # ✓ Requires pandas, scipy
│   └── optimizer.py           # ✓ Requires scipy, numpy
├── examples/
│   ├── basic_fitting.py
│   ├── batch_optimization.py
│   └── doping_trend_analysis.py
├── data/
│   ├── sample_lifetime_data.csv
│   ├── sample_data_with_metadata.json
│   └── DATA_TEMPLATE.md
├── docs/
│   ├── ALGORITHM.md
│   ├── THEORY.md
│   ├── API.md
│   └── TROUBLESHOOTING.md
├── tests/                     # (Create as needed)
├── requirements.txt
└── README.md
```

---

## Verification & Testing

### Quick Verification

```python
# verify_installation.py
from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor
from src.optimizer import ParameterOptimizer
import numpy as np

# Test 1: Import
print("✓ Imports successful")

# Test 2: Create objects
model = LifetimeModel()
processor = DataProcessor()
optimizer = ParameterOptimizer(model)
print("✓ Objects created")

# Test 3: Simple calculation
time = np.linspace(0, 5000, 100)
intensity = LifetimeModel.bi_exponential_decay(time, 800, 2000, 0.5, 0.5)
print(f"✓ Calculation successful (shape: {intensity.shape})")

print("\n✓✓✓ Installation verified! ✓✓✓")
```

Run verification:
```bash
python verify_installation.py
```

---

### Run Examples

```bash
# Navigate to examples directory
cd examples

# Run basic fitting example
python basic_fitting.py

# Run batch optimization example
python batch_optimization.py

# Run trend analysis example
python doping_trend_analysis.py
```

---

## Common Installation Issues

### Issue: "ModuleNotFoundError: No module named 'numpy'"

**Solution:**
```bash
# Ensure virtual environment is activated
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

# Reinstall dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

---

### Issue: "Permission denied" on Linux/macOS

**Solution:**
```bash
# Try with user flag
pip install --user -r requirements.txt

# Or use conda instead
conda install --file requirements-conda.txt
```

---

### Issue: "Microsoft Visual C++ 14.0 is required" (Windows)

**Solution:**
1. Download: https://visualstudio.microsoft.com/visual-cpp-build-tools/
2. Install "Desktop development with C++"
3. Restart and retry `pip install`

---

### Issue: Incompatible Python Version

**Check Python version:**
```bash
python --version
```

**Install correct version:**
```bash
# Using conda (recommended)
conda create -n tm_lifetime python=3.10
conda activate tm_lifetime
```

---

## Configuration

### Create Configuration File (Optional)

Create `config.ini`:
```ini
[paths]
data_dir = ./data
results_dir = ./results
temp_dir = ./temp

[processing]
default_smoothing = savitzky_golay
default_window_size = 5
default_normalization = max

[fitting]
max_iterations = 10000
tolerance = 1e-7
confidence_level = 0.95
```

### Use Configuration:
```python
import configparser

config = configparser.ConfigParser()
config.read('config.ini')

data_dir = config.get('paths', 'data_dir')
```

---

## Updating Installation

### Update to Latest Version

```bash
# Get latest code
git pull origin main

# Update dependencies
pip install --upgrade -r requirements.txt
```

### Roll Back to Previous Version

```bash
git checkout <commit-hash>
```

---

## Virtual Environments

### Why Use Virtual Environments?

- Isolate project dependencies
- Avoid version conflicts
- Easy to share setup
- Simple to clean up

### Create and Manage

```bash
# Create environment
python -m venv tm_venv

# Activate
source tm_venv/bin/activate  # Linux/macOS
tm_venv\Scripts\activate     # Windows

# Check environment
which python  # Should show path in venv

# Install packages only in this environment
pip install -r requirements.txt

# Deactivate when done
deactivate
```

---

## Docker Setup (Advanced)

### Create Dockerfile

```dockerfile
FROM python:3.10

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "examples/basic_fitting.py"]
```

### Build and Run

```bash
docker build -t tm-lifetime-analyzer .
docker run -v $(pwd)/data:/app/data tm-lifetime-analyzer
```

---

## Troubleshooting Installation

### Dependency Conflicts

If you see "Requirement already satisfied but with different version":

```bash
# Clean install
pip install --force-reinstall -r requirements.txt
```

### Specific Version Requirements

```bash
# Install specific versions
pip install numpy==1.21.0 scipy==1.7.0 pandas==1.3.0
```

### Check Installed Packages

```bash
pip list
pip show numpy  # Show details about package
```

---

## IDE Setup

### VS Code Setup

**Install Extensions:**
1. Python (Microsoft)
2. Pylance
3. Jupyter

**Create `.vscode/settings.json`:**
```json
{
    "python.defaultInterpreterPath": "${workspaceFolder}/venv/bin/python",
    "python.linting.enabled": true,
    "python.linting.pylintEnabled": true,
    "editor.formatOnSave": true,
    "python.formatting.provider": "black"
}
```

### PyCharm Setup

1. File → Settings → Project → Python Interpreter
2. Add Interpreter → Existing Environment
3. Select `venv/bin/python` (or `venv\Scripts\python.exe` on Windows)
4. Apply

---

## Next Steps

After installation:

1. **Read Documentation**
   - Start with [README.md](README.md)
   - Review [ALGORITHM.md](docs/ALGORITHM.md)

2. **Run Examples**
   - Execute examples in `examples/` directory
   - Modify to test with your own data

3. **Prepare Your Data**
   - See [DATA_TEMPLATE.md](data/DATA_TEMPLATE.md)
   - Format data as CSV or JSON

4. **Analyze Your Data**
   - Follow [API Reference](docs/API.md)
   - Consult [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) if issues

---

## Support & Help

- Check [TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) for common issues
- Review [API.md](docs/API.md) for detailed function documentation
- Run examples to understand workflows
- Check error messages carefully - they're usually descriptive

---

**Setup Version:** 1.0  
**Last Updated:** 2024-01-17
