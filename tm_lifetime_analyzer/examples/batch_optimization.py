"""
Example 2: Batch Optimization Across Multiple Samples
Demonstrates fitting multiple samples with different doping concentrations
"""

import numpy as np
import sys
from pathlib import Path
import json

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor
from src.optimizer import ParameterOptimizer


def generate_sample_data(tau_base: float, doping_yb: float, doping_tm: float, 
                         noise_level: float = 0.02) -> tuple:
    """
    Generate synthetic lifetime data with concentration-dependent lifetime
    
    Parameters:
    -----------
    tau_base : float
        Base lifetime for this composition
    doping_yb : float
        Yb doping concentration
    doping_tm : float
        Tm doping concentration
    noise_level : float
        Noise as fraction of signal
        
    Returns:
    --------
    tuple
        (time, intensity) arrays
    """
    time = np.linspace(0, 8000, 400)
    
    # Concentration-dependent lifetime model
    # Higher Yb/Tm ratio increases lifetime (energy transfer)
    yb_tm_ratio = doping_yb / doping_tm if doping_tm > 0 else 1
    
    # Bi-exponential decay with concentration dependence
    tau_fast = tau_base * 0.3 * (1 + 0.1 * yb_tm_ratio)
    tau_slow = tau_base * 1.0 * (1 + 0.2 * yb_tm_ratio)
    A_fast = 0.4
    A_slow = 0.6
    
    # Generate signal
    intensity = A_fast * np.exp(-time / tau_fast) + A_slow * np.exp(-time / tau_slow)
    
    # Add noise
    noise = np.random.normal(0, noise_level * intensity)
    intensity_noisy = intensity + noise
    intensity_noisy = np.maximum(intensity_noisy, 0)
    
    return time, intensity_noisy


def example_batch_analysis():
    """Main example: Batch optimization of multiple samples"""
    
    print("=" * 70)
    print("Example 2: Batch Optimization - Multiple Doping Concentrations")
    print("=" * 70)
    
    # Step 1: Prepare data for multiple samples with different compositions
    print("\n[Step 1] Generating synthetic data for multiple samples...")
    print("-" * 70)
    
    np.random.seed(42)
    
    # Define sample compositions (Yb/Tm pairs)
    compositions = [
        {'name': 'Sample_1', 'yb': 0.5, 'tm': 1.0, 'tau_base': 800},
        {'name': 'Sample_2', 'yb': 1.0, 'tm': 1.0, 'tau_base': 1000},
        {'name': 'Sample_3', 'yb': 2.0, 'tm': 1.0, 'tau_base': 1200},
        {'name': 'Sample_4', 'yb': 3.0, 'tm': 1.0, 'tau_base': 1300},
        {'name': 'Sample_5', 'yb': 5.0, 'tm': 1.0, 'tau_base': 1350},
    ]
    
    # Prepare data dictionary for optimizer
    data_dict = {}
    
    for comp in compositions:
        time, intensity = generate_sample_data(
            comp['tau_base'],
            comp['yb'],
            comp['tm']
        )
        
        data_dict[comp['name']] = {
            'time': time,
            'intensity': intensity,
            'doping_yb': comp['yb'],
            'doping_tm': comp['tm']
        }
        
        print(f"  ✓ {comp['name']}: Yb={comp['yb']:.1f}%, Tm={comp['tm']:.1f}% "
              f"({len(time)} points)")
    
    # Step 2: Initialize components
    print("\n[Step 2] Initializing optimizer and model...")
    print("-" * 70)
    
    model = LifetimeModel()
    processor = DataProcessor()
    optimizer = ParameterOptimizer(model)
    
    print("  ✓ LifetimeModel initialized")
    print("  ✓ DataProcessor initialized")
    print("  ✓ ParameterOptimizer initialized")
    
    # Step 3: Batch optimization
    print("\n[Step 3] Performing batch optimization...")
    print("-" * 70)
    
    # Preprocess all data
    preprocessed_data = {}
    for sample_name, data in data_dict.items():
        time_proc, intensity_proc = processor.preprocess_data(
            data['time'],
            data['intensity'],
            baseline_correction=True,
            smoothing=True,
            normalization=True
        )
        preprocessed_data[sample_name] = {
            **data,
            'time': time_proc,
            'intensity': intensity_proc
        }
    
    # Run batch optimization
    results = optimizer.optimize_batch(preprocessed_data)
    
    print(f"  ✓ Optimization completed for {len(results)} samples")
    
    # Step 4: Display and analyze results
    print("\n[Step 4] Analyzing results...")
    print("-" * 70)
    
    print("\n" + "=" * 70)
    print("BATCH OPTIMIZATION RESULTS")
    print("=" * 70)
    
    results_data = []
    
    for i, params in enumerate(results):
        if params:
            comp = compositions[i]
            
            print(f"\n{comp['name']}")
            print(f"  Composition: Yb={comp['yb']:.1f}% | Tm={comp['tm']:.1f}% | Ratio={comp['yb']/comp['tm']:.2f}")
            print(f"  Fitted τ_decay: {params.tau_decay:.2f} μs")
            print(f"  Rise time: {params.tau_rise:.2f} μs")
            print(f"  Amplitudes: A_decay={params.amplitude_decay:.3f}, A_rise={params.amplitude_rise:.3f}")
            print(f"  Fit quality (R²): {params.quality_factor:.6f} {'✓ GOOD' if params.quality_factor > 0.95 else '✗ POOR'}")
            
            results_data.append({
                'sample': comp['name'],
                'doping_yb': comp['yb'],
                'doping_tm': comp['tm'],
                'yb_tm_ratio': comp['yb'] / comp['tm'],
                'tau_decay': params.tau_decay,
                'tau_rise': params.tau_rise,
                'amplitude_decay': params.amplitude_decay,
                'amplitude_rise': params.amplitude_rise,
                'r_squared': params.quality_factor
            })
    
    # Step 5: Trend analysis
    print("\n[Step 5] Analyzing concentration dependence...")
    print("-" * 70)
    
    trend = optimizer.estimate_parameter_trend('tau_decay')
    
    if trend:
        print(f"\nLifetime vs. Yb/Tm Ratio Trend Analysis:")
        print(f"  Polynomial fit order: 2")
        print(f"  Trend coefficients: {trend['coefficients']}")
        print(f"  Trend quality (R²): {trend['r_squared']:.6f}")
        
        # Predict at unknown ratio
        test_ratios = [0.75, 1.5, 4.0]
        print(f"\nPredicted lifetimes at unknown Yb/Tm ratios:")
        for ratio in test_ratios:
            predicted = trend['trend_function'](ratio)
            print(f"  Yb/Tm = {ratio:.2f}: τ ≈ {predicted:.2f} μs")
    
    # Step 6: Save results
    print("\n[Step 6] Saving results...")
    print("-" * 70)
    
    results_file = Path(__file__).parent / "batch_optimization_results.json"
    
    with open(results_file, 'w') as f:
        json.dump({
            'analysis_type': 'batch_optimization',
            'num_samples': len(results),
            'results': results_data,
            'trend_analysis': {
                'parameter': 'tau_decay',
                'r_squared': trend['r_squared'] if trend else None
            }
        }, f, indent=2)
    
    print(f"  ✓ Results saved to {results_file.name}")
    
    print("\n" + "=" * 70)
    print("Batch Analysis Summary")
    print("=" * 70)
    print(f"Samples processed: {len(results)}")
    print(f"Lifetime range: {min(r['tau_decay'] for r in results_data):.2f} - "
          f"{max(r['tau_decay'] for r in results_data):.2f} μs")
    print(f"Average R² quality: {np.mean([r['r_squared'] for r in results_data]):.6f}")
    
    if trend:
        print(f"Concentration trend quality: {trend['r_squared']:.6f}")
        
        # Analyze trend
        tau_values = [r['tau_decay'] for r in results_data]
        if max(tau_values) > min(tau_values):
            lifetime_increase_percent = 100 * (max(tau_values) - min(tau_values)) / min(tau_values)
            print(f"Lifetime increase with Yb: {lifetime_increase_percent:.1f}%")
    
    print("=" * 70)


def example_sensitivity_analysis():
    """Example showing sensitivity analysis for optimized parameters"""
    
    print("\n\n" + "=" * 70)
    print("Example 3: Parameter Sensitivity Analysis")
    print("=" * 70)
    
    # Use the first fitted sample
    np.random.seed(42)
    time, intensity = generate_sample_data(1000, 2.0, 1.0)
    
    model = LifetimeModel()
    processor = DataProcessor()
    optimizer = ParameterOptimizer(model)
    
    # Preprocess and fit
    time_proc, intensity_proc = processor.preprocess_data(time, intensity)
    params = model.fit_bi_exponential(time_proc, intensity_proc, 2.0, 1.0)
    
    if params:
        print(f"\nBase Parameters:")
        print(f"  τ_decay = {params.tau_decay:.2f} μs")
        print(f"  A_decay = {params.amplitude_decay:.3f}")
        
        # Analyze sensitivity to decay lifetime
        sensitivity = optimizer.sensitivity_analysis(
            params,
            parameter='tau_decay',
            variation_percent=10
        )
        
        print(f"\nSensitivity to τ_decay (±10% variation):")
        print(f"  Base value: {sensitivity['base_value']:.2f} μs")
        print(f"  Range: {sensitivity['variation_range'][0]:.2f} - {sensitivity['variation_range'][1]:.2f} μs")
        
        lifetimes = [s['average_lifetime'] for s in sensitivity['sensitivity_data']]
        tau_values = [s['parameter_value'] for s in sensitivity['sensitivity_data']]
        
        sensitivity_percent = 100 * (max(lifetimes) - min(lifetimes)) / np.mean(lifetimes)
        print(f"  Output sensitivity: ±{sensitivity_percent/2:.2f}% in average lifetime")
    
    print("\nExample 3 completed!")


if __name__ == "__main__":
    # Run examples
    example_batch_analysis()
    example_sensitivity_analysis()
    
    print("\n" + "=" * 70)
    print("All examples completed successfully!")
    print("=" * 70)
