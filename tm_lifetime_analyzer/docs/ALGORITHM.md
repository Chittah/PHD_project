# Algorithm Documentation - Tm Lifetime Modeling

## Table of Contents
1. [Mathematical Framework](#mathematical-framework)
2. [Fitting Algorithms](#fitting-algorithms)
3. [Optimization Methods](#optimization-methods)
4. [Data Preprocessing](#data-preprocessing)
5. [Error Analysis](#error-analysis)
6. [Implementation Details](#implementation-details)

---

## Mathematical Framework

### Fundamental Lifetime Models

#### 1. Bi-exponential Decay Model

The most common model for Tm fluorescence in YF3:Yb,Tm systems:

$$I(t) = A_1 e^{-t/\tau_1} + A_2 e^{-t/\tau_2} + I_0$$

**Parameters:**
- $I(t)$ = Fluorescence intensity at time $t$
- $\tau_1, \tau_2$ = Decay lifetime components (typically $\tau_1 < \tau_2$)
- $A_1, A_2$ = Amplitudes (relative populations)
- $I_0$ = Baseline offset
- $t$ = Time (μs, ns, or ms)

**Physical Interpretation:**
- $\tau_1$ represents fast decay (multiphonon relaxation, rapid quenching)
- $\tau_2$ represents slow decay (radiative transition, isolated ions)
- Ratio $A_1/A_2$ indicates population distribution between states

**When to use:** Single doped samples or when energy transfer is minimal.

#### 2. Tri-exponential Decay Model

For complex systems with multiple relaxation pathways:

$$I(t) = A_1 e^{-t/\tau_1} + A_2 e^{-t/\tau_2} + A_3 e^{-t/\tau_3}$$

**Additional Parameter:**
- $\tau_3$ = Third decay component (intermediate relaxation)
- $A_3$ = Third amplitude

**When to use:** High doping concentrations, multiple quenching mechanisms, or clusters.

#### 3. Rise-Time Model

Captures energy transfer from Yb³⁺ to Tm³⁺:

$$I(t) = A_{rise}(1 - e^{-t/\tau_{rise}}) + A_{decay}e^{-t/\tau_{decay}}$$

**Parameters:**
- $\tau_{rise}$ = Energy transfer time constant
- $\tau_{decay}$ = Radiative decay lifetime
- $A_{rise}$ = Transfer amplitude
- $A_{decay}$ = Direct excitation amplitude

**Physical Meaning:**
- Rise time reflects energy transfer efficiency
- Decay time reflects final Tm radiative lifetime
- Ratio indicates energy transfer contribution

---

### Effective Lifetime Calculations

#### Average Lifetime (Biexponential)

$$\tau_{avg} = \frac{A_1 \tau_1 + A_2 \tau_2}{A_1 + A_2}$$

This is the amplitude-weighted average, most relevant for quantum efficiency.

#### Intensity-Weighted Lifetime

$$\tau_{int} = \int_0^{\infty} t \cdot I(t) dt \; / \int_0^{\infty} I(t) dt$$

#### Initial Decay Rate

$$\tau_{initial} = -\frac{1}{(dI/dt)_{t=0}} \cdot I(0)$$

---

## Fitting Algorithms

### Least Squares Fitting

The general optimization problem:

$$\min_{\boldsymbol{\theta}} \sum_{i=1}^{N} [I_{exp}(t_i) - I_{model}(t_i; \boldsymbol{\theta})]^2$$

**Implementation:**
```
Minimize: χ² = Σ (I_exp - I_model)² / σ_i²
Variables: θ = [τ₁, τ₂, A₁, A₂]
Constraints: τ > 0, 0 < A < 1
```

### Levenberg-Marquardt Algorithm

Used in `scipy.optimize.curve_fit`:

1. **Initialization:** Start with initial guess $\boldsymbol{\theta}_0$
2. **Iteration:**
   - Compute Jacobian matrix $J = \partial I_{model}/\partial \boldsymbol{\theta}$
   - Solve normal equations: $(J^T J + \lambda I)\delta\boldsymbol{\theta} = -J^T \mathbf{r}$
   - Update: $\boldsymbol{\theta}_{n+1} = \boldsymbol{\theta}_n + \delta\boldsymbol{\theta}$
   - Adjust damping parameter $\lambda$ based on improvement
3. **Convergence:** Stop when $|\delta\boldsymbol{\theta}| < \epsilon$

**Advantages:**
- Fast convergence near solution
- Robust for well-behaved problems
- Provides covariance matrix

**Disadvantages:**
- Can get trapped in local minima
- Requires good initial guess
- Sensitive to parameter scaling

### Initial Parameter Estimation

**For Bi-exponential:**

1. Take natural logarithm: $\ln I(t) = \ln(A_1 + A_2 e^{-t(\tau_1 - \tau_2)/\tau_1\tau_2})$
2. At large $t$: $\ln I(t) \approx \ln A_2 - t/\tau_2$ → estimate $\tau_2$ from slope
3. Subtract $A_2 e^{-t/\tau_2}$ → estimate $\tau_1$ from remaining exponential
4. Refine using least squares

---

## Optimization Methods

### Single-Sample Optimization

**Algorithm: Levenberg-Marquardt**

```python
Input: time, intensity, doping_yb, doping_tm
Output: LifetimeParameters

1. Normalize intensity: I_norm = I / max(I)
2. Estimate initial parameters from decay analysis
3. Call curve_fit with bounds:
   - τ: [1, 10000] (time units)
   - A: [0, 1]
4. Validate fit quality (R² > 0.95)
5. Return LifetimeParameters object
```

### Batch Optimization

**Algorithm: Sequential fitting across samples**

```python
Input: data_dict = {sample: {time, intensity, doping_yb, doping_tm}}
Output: List[LifetimeParameters]

for each sample in data_dict:
    1. Preprocess data
    2. Apply single-sample optimization
    3. Store results with metadata
    4. Track optimization history
return aggregated results
```

### Global Optimization (Differential Evolution)

For fitting common parameters across multiple samples:

**Algorithm: Differential Evolution**

```
1. Initialize population of parameter vectors
2. For each generation:
   a. Evaluate objective function for all vectors
   b. Select best vectors
   c. Create new vectors by mutation and crossover
   d. Keep improvements
3. Terminate when fitness converges or max iterations reached
```

**Objective Function:**
$$f(\boldsymbol{\theta}) = \sum_{k=1}^{K} \sum_{i=1}^{N_k} [I_k^{exp}(t_i) - I_k^{model}(t_i; \boldsymbol{\theta})]^2$$

where $K$ is number of samples.

---

## Data Preprocessing

### Baseline Correction

#### Method 1: Linear Baseline
```
1. Fit line through first and last points
2. Subtract from entire curve
3. Set negative values to zero
```

Equation: 
$$I_{corr}(t) = I(t) - [b_0 + b_1 t]$$

where $b_0, b_1$ estimated from endpoints.

#### Method 2: Polynomial Baseline
```
1. Fit polynomial (order 2-3) to data
2. Subtract fitted polynomial
3. Keep only positive values
```

#### Method 3: Minimum Value
```
Subtract minimum value from all points
I_corr = I - min(I)
```

### Noise Filtering

#### Savitzky-Golay Filter
Polynomial smoothing filter that preserves features:

$$\hat{I}_i = \sum_{j=-m}^{m} c_j I_{i+j}$$

**Parameters:**
- Window size: 5-11 points
- Polynomial order: 2-3

**Advantages:** Preserves peaks and transitions

#### Moving Average
Simple convolution with kernel:

$$\hat{I}_i = \frac{1}{w} \sum_{j=0}^{w-1} I_{i+j}$$

**Parameters:**
- Window size: $w$ = 3-7 points

**Disadvantage:** Can blur sharp features

### Outlier Detection

#### Z-score Method
```
1. Calculate mean and std: μ, σ
2. For each point: z = (I - μ) / σ
3. Remove if |z| > threshold (typically 3)
```

$$\text{outlier if} \quad |I_i - \bar{I}| > 3\sigma$$

### Data Normalization

#### Max Normalization
$$I_{norm} = \frac{I}{I_{max}}$$
Range: [0, 1]

#### Min-Max Normalization
$$I_{norm} = \frac{I - I_{min}}{I_{max} - I_{min}}$$
Range: [0, 1]

#### Z-score Normalization
$$I_{norm} = \frac{I - \mu}{\sigma}$$
Range: [-∞, ∞], mean=0, std=1

---

## Error Analysis

### Goodness of Fit Metrics

#### R² (Coefficient of Determination)
$$R^2 = 1 - \frac{SS_{res}}{SS_{tot}} = 1 - \frac{\sum(I_{exp} - I_{model})^2}{\sum(I_{exp} - \bar{I}_{exp})^2}$$

- **Interpretation:** $R^2 = 1$ perfect fit, $R^2 = 0$ poor fit
- **Acceptable:** $R^2 > 0.95$ for lifetime fitting

#### Residual Sum of Squares
$$SS_{res} = \sum_{i=1}^{N} [I_i^{exp} - I_i^{model}]^2$$

#### Root Mean Square Error
$$RMSE = \sqrt{\frac{1}{N} \sum_{i=1}^{N} [I_i^{exp} - I_i^{model}]^2}$$

#### Adjusted R²
Accounts for number of parameters:
$$R_{adj}^2 = 1 - \frac{(1-R^2)(N-1)}{N-p}$$

where $N$ = number of points, $p$ = number of parameters.

### Parameter Uncertainty

From Levenberg-Marquardt covariance matrix:

$$\text{Cov}(\boldsymbol{\theta}) = (J^T J)^{-1} \sigma^2$$

Parameter standard error:
$$SE(\theta_i) = \sqrt{\text{Cov}(\theta_i, \theta_i)}$$

Confidence intervals:
$$\theta_i \pm 1.96 \times SE(\theta_i) \quad \text{(95% CI)}$$

---

## Implementation Details

### Computational Considerations

**Memory Efficiency:**
```python
# For large datasets
- Use numpy arrays (C-contiguous)
- Process in chunks if N > 10^6
- Use float32 for intermediate calculations
```

**Numerical Stability:**
```python
# Avoid overflow/underflow
- Time normalization: t' = t / max(t)
- Intensity normalization: I' = I / max(I)
- Use log-space for very small numbers
```

### Algorithm Complexity

| Operation | Complexity | Memory |
|-----------|-----------|--------|
| Single fit (L-M) | O(N × p²) | O(N + p²) |
| Batch fit K samples | O(K × N × p²) | O(K×N) |
| Global optimization | O(G × K × N) | O(G×p) |
| Trend analysis | O(M × N) | O(M) |

where:
- N = data points
- p = parameters (~4)
- K = samples
- G = generations
- M = trend points

### Convergence Criteria

**For L-M fitting:**
```
1. Parameter change: ||θ_n - θ_{n-1}|| < ε₁ (default: 10⁻⁷)
2. Gradient norm: ||∇f(θ)|| < ε₂ (default: 10⁻⁶)
3. Max iterations: n < 10000
```

**For Differential Evolution:**
```
1. Relative tolerance: (f_best - f_prev) / f_best < tol
2. Max generations: 500
3. Stagnation: No improvement for 100 generations
```

---

## Validation & Testing

### Synthetic Data Testing

Generate known bi-exponential data:
```python
τ₁, τ₂, A₁, A₂ = 500, 2000, 0.6, 0.4
t = np.linspace(0, 10000, 1000)
I = A₁*np.exp(-t/τ₁) + A₂*np.exp(-t/τ₂)
I_noisy = I + np.random.normal(0, 0.01*I)
```

Fit and verify recovery of original parameters within 5%.

### Cross-Validation Protocol

**K-fold cross-validation:**
```
1. Split data into K folds
2. For each fold:
   a. Train on K-1 folds
   b. Test on held-out fold
   c. Calculate error metrics
3. Report mean and std of errors
4. Accept model if CV error < 5%
```

---

## References

### Mathematical Foundations
1. Golub & Van Loan (2013) - Matrix Computations
2. Boyd & Parikh (2014) - Optimization algorithms
3. Press et al. (2007) - Numerical recipes

### Spectroscopy Applications
1. Macalik et al. - "Yb→Tm energy transfer..."
2. Carnall et al. - Energy level structure of lanthanides
3. Förster (1948) - Intermolecular energy transfer

---

**Document Version:** 1.0
**Last Updated:** 2024-01-17
**Author:** PhD Research Team
