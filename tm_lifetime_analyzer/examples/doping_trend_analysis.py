"""
Example 3: Doping Concentration Trend Analysis
Analyze how lifetime varies with doping concentration and predict unknown compositions
"""

import numpy as np
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor
from src.optimizer import ParameterOptimizer


def example_trend_analysis():
    """Analyze lifetime trends across doping concentrations"""
    
    print("=" * 70)
    print("Example 4: Doping Concentration Trend Analysis")
    print("=" * 70)
    
    print("\n[Step 1] Generating experimental-like data across Yb concentrations...")
    print("-" * 70)
    
    np.random.seed(42)
    
    # Simulate experimental data with realistic Yb concentration variation
    # Theory: τ_Tm increases with Yb (energy transfer) up to optimum,
    # then decreases (back-transfer and quenching)
    
    yb_concentrations = np.array([0.1, 0.5, 1.0, 2.0, 3.0, 4.0, 5.0, 7.0])
    tm_concentration = 1.0  # Fixed at 1.0 mol%
    
    # Model: Lifetime follows approximately parabolic trend with Yb
    # τ(Yb) = τ₀ + k₁·[Yb] - k₂·[Yb]²
    tau0 = 800  # Base lifetime
    k1 = 200    # Linear increase coefficient
    k2 = 15     # Quadratic decrease coefficient
    
    # Generate data
    data_dict = {}
    for yb_conc in yb_concentrations:
        # True lifetime at this composition
        tau_true = tau0 + k1 * yb_conc - k2 * (yb_conc ** 2)
        
        # Generate synthetic decay curve
        time = np.linspace(0, 10000, 500)
        tau_fast = tau_true * 0.3
        tau_slow = tau_true * 1.0
        
        intensity = 0.4 * np.exp(-time / tau_fast) + 0.6 * np.exp(-time / tau_slow)
        
        # Add realistic noise
        noise = np.random.normal(0, 0.02 * intensity)
        intensity_noisy = intensity + noise
        intensity_noisy = np.maximum(intensity_noisy, 0)
        
        sample_name = f"YF3_Yb{yb_conc:.1f}pct_Tm{tm_concentration:.1f}pct"
        data_dict[sample_name] = {
            'time': time,
            'intensity': intensity_noisy,
            'doping_yb': yb_conc,
            'doping_tm': tm_concentration
        }
        
        print(f"  ✓ {sample_name}: τ_true ≈ {tau_true:.2f} μs ({len(time)} points)")
    
    # Step 2: Optimize parameters
    print("\n[Step 2] Fitting all samples...")
    print("-" * 70)
    
    model = LifetimeModel()
    processor = DataProcessor()
    optimizer = ParameterOptimizer(model)
    
    # Preprocess
    preprocessed_data = {}
    for sample_name, data in data_dict.items():
        time_proc, intensity_proc = processor.preprocess_data(
            data['time'],
            data['intensity']
        )
        preprocessed_data[sample_name] = {
            **data,
            'time': time_proc,
            'intensity': intensity_proc
        }
    
    # Optimize batch
    results = optimizer.optimize_batch(preprocessed_data)
    print(f"  ✓ Fitted {len(results)} samples successfully")
    
    # Step 3: Trend analysis
    print("\n[Step 3] Analyzing concentration dependence...")
    print("-" * 70)
    
    trend = optimizer.estimate_parameter_trend('tau_decay')
    
    if trend:
        print(f"\nTrend Analysis Results:")
        print(f"  Parameter analyzed: {trend['parameter']}")
        print(f"  Number of data points: {len(trend['ratio_values'])}")
        print(f"  Yb/Tm ratio range: {min(trend['ratio_values']):.2f} - {max(trend['ratio_values']):.2f}")
        print(f"  Lifetime range: {min(trend['parameter_values']):.2f} - {max(trend['parameter_values']):.2f} μs")
        print(f"  Trend quality (R²): {trend['r_squared']:.6f}")
        
        # Polynomial coefficients
        c0, c1, c2 = trend['coefficients']
        print(f"\nFitted Polynomial: τ = {c0:.2f} + {c1:.2f}·(Yb/Tm) + {c2:.4f}·(Yb/Tm)²")
    
    # Step 4: Predictions and extrapolation
    print("\n[Step 4] Predicting lifetimes for unknown compositions...")
    print("-" * 70)
    
    # Test predictions at intermediate and extrapolated ratios
    test_ratios = [0.3, 0.75, 1.5, 3.5, 6.0, 8.0]
    
    print(f"\nPredicted lifetimes:")
    print(f"{'Yb/Tm Ratio':<15} {'Predicted τ (μs)':<20} {'Interpolation':<15}")
    print("-" * 50)
    
    for ratio in test_ratios:
        predicted = optimizer.predict_lifetime(ratio, 'tau_decay')
        
        # Determine interpolation vs extrapolation
        if trend:
            min_ratio = min(trend['ratio_values'])
            max_ratio = max(trend['ratio_values'])
            
            if min_ratio <= ratio <= max_ratio:
                interp_type = "Interpolation"
            else:
                interp_type = "Extrapolation"
        else:
            interp_type = "Unknown"
        
        if predicted:
            print(f"{ratio:<15.2f} {predicted:<20.2f} {interp_type:<15}")
    
    # Step 5: Physical interpretation
    print("\n[Step 5] Physical Interpretation...")
    print("-" * 70)
    
    if trend and len(trend['parameter_values']) > 0:
        tau_values = np.array(trend['parameter_values'])
        ratios = np.array(trend['ratio_values'])
        
        # Find optimal ratio (maximum lifetime)
        max_idx = np.argmax(tau_values)
        optimal_ratio = ratios[max_idx]
        max_tau = tau_values[max_idx]
        
        print(f"\nOptimal Yb/Tm Ratio: {optimal_ratio:.2f}")
        print(f"Maximum lifetime: {max_tau:.2f} μs at this ratio")
        
        # Calculate quenching effect
        tau_low_yb = tau_values[0]
        tau_high_yb = tau_values[-1]
        quenching_percent = 100 * (max_tau - tau_high_yb) / max_tau
        
        print(f"\nQuenching at high Yb concentration:")
        print(f"  Lifetime at Yb/Tm={ratios[0]:.2f}: {tau_low_yb:.2f} μs")
        print(f"  Lifetime at Yb/Tm={ratios[-1]:.2f}: {tau_high_yb:.2f} μs")
        print(f"  Quenching effect: {quenching_percent:.1f}%")
        
        # Energy transfer efficiency estimate
        tau_undoped = tau0  # Reference
        eta_optimal = (max_tau - tau_undoped) / tau_undoped * 100
        
        print(f"\nEnergy Transfer Analysis:")
        print(f"  Reference lifetime (Yb-free): {tau_undoped:.2f} μs")
        print(f"  Maximum lifetime improvement: {eta_optimal:.1f}%")
    
    # Step 6: Cross-validation
    print("\n[Step 6] Performing cross-validation...")
    print("-" * 70)
    
    cv_results = optimizer.cross_validate(preprocessed_data, n_folds=5)
    
    print(f"5-Fold Cross-Validation Results:")
    print(f"  Mean error: {cv_results['mean_error']:.6f}")
    print(f"  Std dev:    {cv_results['std_error']:.6f}")
    print(f"  {'Model validated ✓' if cv_results['mean_error'] < 0.05 else 'Model shows issues'}")
    
    print("\n" + "=" * 70)
    print("Trend Analysis Summary")
    print("=" * 70)
    print(f"Samples analyzed: {len(results)}")
    print(f"Concentration range: Yb = {min(yb_concentrations):.1f} - {max(yb_concentrations):.1f} mol%")
    print(f"Trend model quality (R²): {trend['r_squared']:.6f}")
    print(f"Fit quality (avg R²): {np.mean([r.quality_factor for r in results if r]):.6f}")
    print("=" * 70)


if __name__ == "__main__":
    example_trend_analysis()
    
    print("\n" + "=" * 70)
    print("Trend Analysis Example Completed!")
    print("=" * 70)
