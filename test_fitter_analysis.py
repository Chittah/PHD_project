#!/usr/bin/env python3
"""
Test and analyze all fitting approaches for the Tm lifetime model.
"""
import numpy as np
from scipy.integrate import odeint
from scipy.optimize import minimize, least_squares
import csv

# Load sample data
def load_data(filename):
    time, intensity = [], []
    with open(filename) as f:
        reader = csv.DictReader(f)
        for row in reader:
            time.append(float(row['time']))
            intensity.append(float(row['intensity']))
    return np.array(time), np.array(intensity)

time_sample, intensity_sample = load_data('tm_lifetime_analyzer/data/sample_lifetime_data.csv')
time_test, intensity_test = load_data('tm_lifetime_analyzer/test_data.csv')

print("=" * 70)
print("APPROACH 1: TEST CURRENT HEURISTIC IMPLEMENTATION")
print("=" * 70)

# Simulate current JS behavior
def estimate_tau(time, intensity):
    """Estimate decay constant from tail (60%+ of data)"""
    n = len(intensity)
    start_idx = int(n * 0.6)
    t_tail = time[start_idx:]
    i_tail = np.maximum(intensity[start_idx:], 1e-6)
    
    log_i = np.log(i_tail)
    coeffs = np.polyfit(t_tail, log_i, 1)
    slope = coeffs[0]
    tau = -1 / slope if slope < 0 else (time[-1] - time[0]) / 3
    return max(0.1, tau)

def run_ode_heuristic(time, intensity, yb=1.0, tm=1.0):
    """Current heuristic rate constant mapping"""
    max_measured = np.max(intensity)
    normalized = intensity / max_measured
    
    time_range = time[-1] - time[0]
    tau_tail = estimate_tau(time, normalized)
    
    yb_factor = max(0.05, yb / 10)
    tm_factor = max(0.01, tm / 1)
    
    # Heuristic parameters
    R_P = (1 / max(time_range, 1e-3)) * 2.0 * yb_factor
    A_Y = 1 / max(tau_tail, 1e-3)
    W_ET = (1 / max(time_range, 1e-3)) * 1.5 * yb_factor * tm_factor
    A_T4 = 1 / max(tau_tail * 0.8, 1e-3)
    A_T5 = 1 / max(tau_tail * 0.6, 1e-3)
    A_T6 = 1 / max(tau_tail * 0.4, 1e-3)
    C_CR = (1 / max(time_range, 1e-3)) * 0.4 * tm_factor
    R_ESA = (1 / max(time_range, 1e-3)) * 0.6 * yb_factor
    tau_T1 = max(time_range * 0.05, 1e-3)
    tau_T3 = max(time_range * 0.03, 1e-3)
    
    def deriv(s, t):
        N_Ye, N_T0, N_T1, N_T2, N_T3, N_T4, N_T5, N_T6 = s
        N_Yg = 1.0 - N_Ye
        
        dN_Ye = R_P * N_Yg - A_Y * N_Ye - W_ET * N_Ye * N_T0
        dN_T1 = W_ET * N_Ye * N_T0 - N_T1/tau_T1 - R_ESA * N_T1 * N_Ye
        dN_T0 = A_T4*N_T4 + A_T5*N_T5 + A_T6*N_T6 - W_ET*N_Ye*N_T0
        dN_T2 = W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0
        dN_T3 = R_ESA*N_T1 - N_T3/tau_T3
        dN_T4 = 2*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + R_ESA*N_T1 - 2*C_CR*N_T3**2 - A_T4*N_T4
        dN_T5 = 3*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 2*R_ESA*N_T1 + R_ESA*N_T4 - 3*C_CR*N_T3**2 - 2*A_T4*N_T4 - A_T5*N_T5
        dN_T6 = 4*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 3*R_ESA*N_T1 + 2*R_ESA*N_T4 - 4*C_CR*N_T3**2 - 3*A_T4*N_T4 - 2*A_T5*N_T5 - A_T6*N_T6
        
        return [dN_Ye, dN_T0, dN_T1, dN_T2, dN_T3, dN_T4, dN_T5, dN_T6]
    
    s0 = [0, 1, 0, 0, 0, 0, 0, 0]
    sol = odeint(deriv, s0, time)
    N_T4_model = sol[:, 5]
    
    # Scale to measured
    scale = np.dot(normalized, N_T4_model) / np.dot(N_T4_model, N_T4_model)
    fitted = scale * N_T4_model
    
    # R²
    ss_res = np.sum((normalized - fitted)**2)
    ss_tot = np.sum((normalized - np.mean(normalized))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 1e-6 else 0.5
    
    return r2, fitted, {
        'R_P': R_P, 'A_Y': A_Y, 'W_ET': W_ET, 'A_T4': A_T4,
        'A_T5': A_T5, 'A_T6': A_T6, 'C_CR': C_CR, 'R_ESA': R_ESA
    }

r2_sample, fitted_sample, params_h = run_ode_heuristic(time_sample, intensity_sample)
r2_test, fitted_test, _ = run_ode_heuristic(time_test, intensity_test)

print(f"Sample data R²: {r2_sample:.4f}")
print(f"Test data R²: {r2_test:.4f}")
print(f"Heuristic params (sample): {params_h}")

print("\n" + "=" * 70)
print("APPROACH 2: ADJUSTED RATE CONSTANT SCALING (EXPONENTIAL)")
print("=" * 70)

def run_ode_exponential(time, intensity, yb=1.0, tm=1.0):
    """Exponential doping dependence instead of linear"""
    max_measured = np.max(intensity)
    normalized = intensity / max_measured
    
    time_range = time[-1] - time[0]
    tau_tail = estimate_tau(time, normalized)
    
    # Exponential scaling
    yb_factor = np.exp(yb / 20.0) - 1  # e^x-1 gives stronger sensitivity
    tm_factor = np.exp(tm / 10.0) - 1
    
    R_P = (1 / max(time_range, 1e-3)) * 1.0 * yb_factor
    A_Y = 1 / max(tau_tail, 1e-3)
    W_ET = (1 / max(time_range, 1e-3)) * 1.0 * yb_factor * tm_factor
    A_T4 = 1 / max(tau_tail, 1e-3)
    A_T5 = 1 / max(tau_tail * 1.5, 1e-3)
    A_T6 = 1 / max(tau_tail * 2.0, 1e-3)
    C_CR = (1 / max(time_range, 1e-3)) * 0.5 * tm_factor
    R_ESA = (1 / max(time_range, 1e-3)) * 0.3 * yb_factor
    tau_T1 = max(time_range * 0.1, 1e-3)
    tau_T3 = max(time_range * 0.05, 1e-3)
    
    def deriv(s, t):
        N_Ye, N_T0, N_T1, N_T2, N_T3, N_T4, N_T5, N_T6 = s
        N_Yg = 1.0 - N_Ye
        
        dN_Ye = R_P * N_Yg - A_Y * N_Ye - W_ET * N_Ye * N_T0
        dN_T1 = W_ET * N_Ye * N_T0 - N_T1/tau_T1 - R_ESA * N_T1 * N_Ye
        dN_T0 = A_T4*N_T4 + A_T5*N_T5 + A_T6*N_T6 - W_ET*N_Ye*N_T0
        dN_T2 = W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0
        dN_T3 = R_ESA*N_T1 - N_T3/tau_T3
        dN_T4 = 2*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + R_ESA*N_T1 - 2*C_CR*N_T3**2 - A_T4*N_T4
        dN_T5 = 3*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 2*R_ESA*N_T1 + R_ESA*N_T4 - 3*C_CR*N_T3**2 - 2*A_T4*N_T4 - A_T5*N_T5
        dN_T6 = 4*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 3*R_ESA*N_T1 + 2*R_ESA*N_T4 - 4*C_CR*N_T3**2 - 3*A_T4*N_T4 - 2*A_T5*N_T5 - A_T6*N_T6
        
        return [dN_Ye, dN_T0, dN_T1, dN_T2, dN_T3, dN_T4, dN_T5, dN_T6]
    
    s0 = [0, 1, 0, 0, 0, 0, 0, 0]
    sol = odeint(deriv, s0, time)
    N_T4_model = sol[:, 5]
    
    scale = np.dot(normalized, N_T4_model) / np.dot(N_T4_model, N_T4_model)
    fitted = scale * N_T4_model
    
    ss_res = np.sum((normalized - fitted)**2)
    ss_tot = np.sum((normalized - np.mean(normalized))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 1e-6 else 0.5
    
    return r2, fitted, {'yb_factor': yb_factor, 'tm_factor': tm_factor}

r2_sample_exp, _, params_exp = run_ode_exponential(time_sample, intensity_sample)
r2_test_exp, _, _ = run_ode_exponential(time_test, intensity_test)

print(f"Sample data R²: {r2_sample_exp:.4f}")
print(f"Test data R²: {r2_test_exp:.4f}")

print("\n" + "=" * 70)
print("APPROACH 3: SIMPLIFIED MODEL (NO CROSS-RELAXATION)")
print("=" * 70)

def run_ode_simplified(time, intensity, yb=1.0, tm=1.0):
    """Remove C_CR and R_ESA complex pathways"""
    max_measured = np.max(intensity)
    normalized = intensity / max_measured
    
    time_range = time[-1] - time[0]
    tau_tail = estimate_tau(time, normalized)
    
    yb_factor = max(0.05, yb / 10)
    tm_factor = max(0.01, tm / 1)
    
    R_P = (1 / max(time_range, 1e-3)) * 2.0 * yb_factor
    A_Y = 1 / max(tau_tail, 1e-3)
    W_ET = (1 / max(time_range, 1e-3)) * 2.0 * yb_factor * tm_factor
    A_T4 = 1 / max(tau_tail, 1e-3)
    
    def deriv(s, t):
        N_Ye, N_T0, N_T4 = s
        N_Yg = 1.0 - N_Ye
        
        # Simplified: Yb <-> Tm direct energy transfer -> N_T4 (3H4) radiates
        dN_Ye = R_P * N_Yg - A_Y * N_Ye - W_ET * N_Ye * N_T0
        dN_T0 = A_T4 * N_T4 - W_ET * N_Ye * N_T0
        dN_T4 = W_ET * N_Ye * N_T0 - A_T4 * N_T4
        
        return [dN_Ye, dN_T0, dN_T4]
    
    s0 = [0, 1, 0]
    sol = odeint(deriv, s0, time)
    N_T4_model = sol[:, 2]
    
    scale = np.dot(normalized, N_T4_model) / np.dot(N_T4_model, N_T4_model)
    fitted = scale * N_T4_model
    
    ss_res = np.sum((normalized - fitted)**2)
    ss_tot = np.sum((normalized - np.mean(normalized))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 1e-6 else 0.5
    
    return r2, fitted

r2_sample_simp, _ = run_ode_simplified(time_sample, intensity_sample)
r2_test_simp, _ = run_ode_simplified(time_test, intensity_test)

print(f"Sample data R²: {r2_sample_simp:.4f}")
print(f"Test data R²: {r2_test_simp:.4f}")

print("\n" + "=" * 70)
print("APPROACH 4: DIRECT PARAMETER FITTING (LEAST SQUARES)")
print("=" * 70)

def run_ode_fitted(time, intensity, yb=1.0, tm=1.0):
    """Optimize rate constants to match data"""
    max_measured = np.max(intensity)
    normalized = intensity / max_measured
    time_range = time[-1] - time[0]
    
    def objective(params):
        R_P, A_Y, W_ET, A_T4, A_T5, A_T6, C_CR, R_ESA, tau_T1, tau_T3 = params
        
        def deriv(s, t):
            N_Ye, N_T0, N_T1, N_T2, N_T3, N_T4, N_T5, N_T6 = s
            N_Yg = 1.0 - N_Ye
            
            dN_Ye = R_P * N_Yg - A_Y * N_Ye - W_ET * N_Ye * N_T0
            dN_T1 = W_ET * N_Ye * N_T0 - N_T1/tau_T1 - R_ESA * N_T1 * N_Ye
            dN_T0 = A_T4*N_T4 + A_T5*N_T5 + A_T6*N_T6 - W_ET*N_Ye*N_T0
            dN_T2 = W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0
            dN_T3 = R_ESA*N_T1 - N_T3/tau_T3
            dN_T4 = 2*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + R_ESA*N_T1 - 2*C_CR*N_T3**2 - A_T4*N_T4
            dN_T5 = 3*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 2*R_ESA*N_T1 + R_ESA*N_T4 - 3*C_CR*N_T3**2 - 2*A_T4*N_T4 - A_T5*N_T5
            dN_T6 = 4*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 3*R_ESA*N_T1 + 2*R_ESA*N_T4 - 4*C_CR*N_T3**2 - 3*A_T4*N_T4 - 2*A_T5*N_T5 - A_T6*N_T6
            
            return [dN_Ye, dN_T0, dN_T1, dN_T2, dN_T3, dN_T4, dN_T5, dN_T6]
        
        try:
            s0 = [0, 1, 0, 0, 0, 0, 0, 0]
            sol = odeint(deriv, s0, time, full_output=False)
            N_T4_model = sol[:, 5]
            
            scale = np.dot(normalized, N_T4_model) / (np.dot(N_T4_model, N_T4_model) + 1e-9)
            fitted = scale * N_T4_model
            
            error = np.sum((normalized - fitted)**2)
            return error
        except:
            return 1e9
    
    # Initial guess from heuristic
    tau_tail = estimate_tau(time, normalized)
    yb_factor = max(0.05, yb / 10)
    tm_factor = max(0.01, tm / 1)
    
    p0 = [
        (1 / max(time_range, 1e-3)) * 2.0 * yb_factor,  # R_P
        1 / max(tau_tail, 1e-3),                          # A_Y
        (1 / max(time_range, 1e-3)) * 1.5 * yb_factor * tm_factor,  # W_ET
        1 / max(tau_tail * 0.8, 1e-3),                    # A_T4
        1 / max(tau_tail * 0.6, 1e-3),                    # A_T5
        1 / max(tau_tail * 0.4, 1e-3),                    # A_T6
        (1 / max(time_range, 1e-3)) * 0.4 * tm_factor,   # C_CR
        (1 / max(time_range, 1e-3)) * 0.6 * yb_factor,   # R_ESA
        max(time_range * 0.05, 1e-3),                     # tau_T1
        max(time_range * 0.03, 1e-3),                     # tau_T3
    ]
    
    bounds = (
        [1e-6] * 10,
        [1e2] * 10
    )
    
    result = least_squares(objective, p0, bounds=bounds, max_nfev=500)
    params_opt = result.x
    
    # Evaluate final R²
    R_P, A_Y, W_ET, A_T4, A_T5, A_T6, C_CR, R_ESA, tau_T1, tau_T3 = params_opt
    
    def deriv(s, t):
        N_Ye, N_T0, N_T1, N_T2, N_T3, N_T4, N_T5, N_T6 = s
        N_Yg = 1.0 - N_Ye
        
        dN_Ye = R_P * N_Yg - A_Y * N_Ye - W_ET * N_Ye * N_T0
        dN_T1 = W_ET * N_Ye * N_T0 - N_T1/tau_T1 - R_ESA * N_T1 * N_Ye
        dN_T0 = A_T4*N_T4 + A_T5*N_T5 + A_T6*N_T6 - W_ET*N_Ye*N_T0
        dN_T2 = W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0
        dN_T3 = R_ESA*N_T1 - N_T3/tau_T3
        dN_T4 = 2*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + R_ESA*N_T1 - 2*C_CR*N_T3**2 - A_T4*N_T4
        dN_T5 = 3*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 2*R_ESA*N_T1 + R_ESA*N_T4 - 3*C_CR*N_T3**2 - 2*A_T4*N_T4 - A_T5*N_T5
        dN_T6 = 4*(W_ET*N_Ye*N_T0 - C_CR*N_T2*N_T0) + 3*R_ESA*N_T1 + 2*R_ESA*N_T4 - 4*C_CR*N_T3**2 - 3*A_T4*N_T4 - 2*A_T5*N_T5 - A_T6*N_T6
        
        return [dN_Ye, dN_T0, dN_T1, dN_T2, dN_T3, dN_T4, dN_T5, dN_T6]
    
    s0 = [0, 1, 0, 0, 0, 0, 0, 0]
    sol = odeint(deriv, s0, time)
    N_T4_model = sol[:, 5]
    
    scale = np.dot(normalized, N_T4_model) / np.dot(N_T4_model, N_T4_model)
    fitted = scale * N_T4_model
    
    ss_res = np.sum((normalized - fitted)**2)
    ss_tot = np.sum((normalized - np.mean(normalized))**2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot > 1e-6 else 0.5
    
    return r2, fitted, params_opt

r2_sample_fit, _, params_fit_s = run_ode_fitted(time_sample, intensity_sample)
r2_test_fit, _, _ = run_ode_fitted(time_test, intensity_test)

print(f"Sample data R²: {r2_sample_fit:.4f}")
print(f"Test data R²: {r2_test_fit:.4f}")
print(f"Fitted params (sample): {params_fit_s}")

print("\n" + "=" * 70)
print("SUMMARY")
print("=" * 70)
summary = {
    'Approach 1: Heuristic': (r2_sample, r2_test),
    'Approach 2: Exponential': (r2_sample_exp, r2_test_exp),
    'Approach 3: Simplified': (r2_sample_simp, r2_test_simp),
    'Approach 4: Fitted': (r2_sample_fit, r2_test_fit),
}

for approach, (r2_s, r2_t) in summary.items():
    print(f"{approach:35s} | Sample R²: {r2_s:.4f} | Test R²: {r2_t:.4f}")

print("\nBest approach (highest R²):")
best_sample = max(summary.items(), key=lambda x: x[1][0])
best_test = max(summary.items(), key=lambda x: x[1][1])
print(f"  Sample: {best_sample[0]} (R² = {best_sample[1][0]:.4f})")
print(f"  Test:   {best_test[0]} (R² = {best_test[1][1]:.4f})")
