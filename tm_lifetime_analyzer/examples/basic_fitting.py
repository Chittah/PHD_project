"""
Example 1: Basic Lifetime Fitting
Simple example showing how to load data and fit a bi-exponential decay model
"""

import numpy as np
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.lifetime_model import LifetimeModel
from src.data_processor import DataProcessor


def example_basic_fitting():
    """Demonstrate basic lifetime fitting workflow"""
    
    print("=" * 60)
    print("Example 1: Basic Lifetime Fitting")
    print("=" * 60)
    
    # Step 1: Create synthetic data (simulating experimental measurement)
    print("\n[Step 1] Creating synthetic experimental data...")
    
    # Parameters for synthetic data
    tau1 = 500  # Fast decay lifetime (μs)
    tau2 = 2000  # Slow decay lifetime (μs)
    A1 = 0.6  # Fast component amplitude
    A2 = 0.4  # Slow component amplitude
    
    # Generate time array (0-10 ms)
    time = np.linspace(0, 10000, 500)
    
    # Generate ideal decay curve
    intensity_ideal = A1 * np.exp(-time / tau1) + A2 * np.exp(-time / tau2)
    
    # Add realistic noise (1%)
    noise = np.random.normal(0, 0.01 * intensity_ideal)
    intensity_noisy = intensity_ideal + noise
    intensity_noisy = np.maximum(intensity_noisy, 0)  # Remove negative values
    
    print(f"   Time range: {time[0]:.1f} - {time[-1]:.1f} μs")
    print(f"   Number of points: {len(time)}")
    print(f"   Signal-to-noise ratio: ~100:1")
    
    # Step 2: Initialize components
    print("\n[Step 2] Initializing lifetime model and data processor...")
    
    model = LifetimeModel()
    processor = DataProcessor()
    
    print("   ✓ Model initialized: LifetimeModel")
    print("   ✓ Data processor initialized: DataProcessor")
    
    # Step 3: Preprocess data
    print("\n[Step 3] Preprocessing data...")
    
    time_proc, intensity_proc = processor.preprocess_data(
        time, intensity_noisy,
        baseline_correction=True,
        smoothing=True,
        outlier_removal=False,
        normalization=True
    )
    
    print("   ✓ Baseline correction applied")
    print("   ✓ Smoothing (Savitzky-Golay) applied")
    print("   ✓ Data normalized (max = 1.0)")
    
    # Step 4: Fit bi-exponential model
    print("\n[Step 4] Fitting bi-exponential decay model...")
    print("   Model: I(t) = A₁·exp(-t/τ₁) + A₂·exp(-t/τ₂)")
    
    params = model.fit_bi_exponential(
        time_proc, intensity_proc,
        doping_yb=1.0,  # 1.0 mol% Yb
        doping_tm=1.0,  # 1.0 mol% Tm
        initial_guess=(500, 2000, 0.6, 0.4)
    )
    
    # Step 5: Display results
    print("\n" + "=" * 60)
    print("FITTING RESULTS")
    print("=" * 60)
    
    if params:
        print(f"\nFitted Parameters:")
        print(f"  Decay lifetime (τ_decay):     {params.tau_decay:.2f} μs")
        print(f"  Rise time (τ_rise):           {params.tau_rise:.2f} μs")
        print(f"  Decay amplitude:              {params.amplitude_decay:.3f}")
        print(f"  Rise amplitude:               {params.amplitude_rise:.3f}")
        
        print(f"\nComposition:")
        print(f"  Yb doping:                    {params.doping_yb:.1f} mol%")
        print(f"  Tm doping:                    {params.doping_tm:.1f} mol%")
        print(f"  Yb/Tm ratio:                  {params.yb_tm_ratio:.2f}")
        
        print(f"\nFit Quality:")
        print(f"  R² value:                     {params.quality_factor:.6f}")
        print(f"  {'EXCELLENT' if params.quality_factor > 0.99 else 'GOOD' if params.quality_factor > 0.95 else 'ACCEPTABLE'} fit quality")
        
        print(f"\nComparison with synthetic parameters:")
        print(f"  Expected τ_decay: {(A1*tau1 + A2*tau2)/(A1+A2):.2f} μs")
        print(f"  Fitted τ_decay:   {params.tau_decay:.2f} μs")
        
        # Step 6: Calculate additional metrics
        print("\n[Step 5] Computing physical metrics...")
        
        avg_lifetime = model.calculate_average_lifetime(params)
        print(f"\nAdditional Metrics:")
        print(f"  Average lifetime:             {avg_lifetime:.2f} μs")
        
        # Example: Energy transfer efficiency calculation
        tau_undoped = 20000  # Reference undoped Tm lifetime
        eta = model.estimate_energy_transfer_efficiency(params.tau_decay, tau_undoped)
        print(f"  Energy transfer efficiency:   {eta:.1%}")
        print(f"    (vs. undoped reference: {tau_undoped} μs)")
        
    else:
        print("  ✗ Fitting failed!")
    
    print("\n" + "=" * 60)
    print("Example completed successfully!")
    print("=" * 60)


def example_with_file_io():
    """Example showing data loading from CSV"""
    
    print("\n\n" + "=" * 60)
    print("Example 2: Data Loading from CSV File")
    print("=" * 60)
    
    # Create a sample CSV file
    sample_csv_path = Path(__file__).parent / "sample_data.csv"
    
    print(f"\nCreating sample data file: {sample_csv_path}")
    
    # Generate and save sample data
    np.random.seed(42)
    time = np.linspace(0, 5000, 300)
    intensity = 1000 * (0.7 * np.exp(-time / 800) + 0.3 * np.exp(-time / 2500))
    intensity += np.random.normal(0, 15, len(intensity))  # Add noise
    
    # Save to CSV
    data_array = np.column_stack((time, intensity))
    np.savetxt(sample_csv_path, data_array, delimiter=',', 
               header='time,intensity', comments='')
    
    print(f"   ✓ Saved {len(time)} data points to {sample_csv_path.name}")
    
    # Load and process
    processor = DataProcessor()
    time_loaded, intensity_loaded = processor.load_from_csv(
        str(sample_csv_path),
        time_column='time',
        intensity_column='intensity'
    )
    
    print(f"   ✓ Loaded: {len(time_loaded)} time points, {len(intensity_loaded)} intensity points")
    
    # Preprocess
    time_proc, intensity_proc = processor.preprocess_data(
        time_loaded, intensity_loaded
    )
    
    print(f"   ✓ Preprocessing complete")
    
    # Fit
    model = LifetimeModel()
    params = model.fit_bi_exponential(time_proc, intensity_proc, 2.0, 1.0)
    
    if params:
        print(f"\nFitted Results:")
        print(f"  Decay lifetime: {params.tau_decay:.2f} μs")
        print(f"  Fit quality (R²): {params.quality_factor:.6f}")
    
    print("\nExample 2 completed!")


if __name__ == "__main__":
    # Run examples
    example_basic_fitting()
    example_with_file_io()
    
    print("\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)
