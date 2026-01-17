"""
Lifetime Model Module
Provides core algorithms for modeling Tm lifetime with bi-exponential decay and rise components
"""

import numpy as np
from scipy.optimize import curve_fit
from scipy.integrate import odeint
from dataclasses import dataclass
from typing import Tuple, Dict, Optional
import warnings


@dataclass
class LifetimeParameters:
    """Data class to store lifetime modeling parameters"""
    tau_decay: float  # Decay lifetime (ms or μs)
    tau_rise: float   # Rise time (ms or μs)
    amplitude_decay: float  # Amplitude of decay component
    amplitude_rise: float   # Amplitude of rise component
    doping_yb: float  # Yb doping percentage
    doping_tm: float  # Tm doping percentage
    yb_tm_ratio: float  # Yb/Tm ratio
    quality_factor: float = 0.0  # R-squared value
    residuals: Optional[np.ndarray] = None


class LifetimeModel:
    """
    Advanced lifetime modeling class for YF3 co-doped with Yb and Tm.
    
    Supports:
    - Bi-exponential decay modeling
    - Rise time analysis
    - Parameter optimization with doping concentrations
    - Quenching mechanism analysis
    - Energy transfer efficiency calculations
    """
    
    def __init__(self):
        """Initialize the lifetime model"""
        self.parameters = []
        self.fitting_model = "bi-exponential"
        
    @staticmethod
    def bi_exponential_decay(t: np.ndarray, tau1: float, tau2: float, 
                            A1: float, A2: float) -> np.ndarray:
        """
        Bi-exponential decay model
        
        Parameters:
        -----------
        t : np.ndarray
            Time array (ns, μs, or ms)
        tau1 : float
            First decay lifetime component
        tau2 : float
            Second decay lifetime component
        A1 : float
            Amplitude of first decay component
        A2 : float
            Amplitude of second decay component
            
        Returns:
        --------
        np.ndarray
            Modeled intensity decay
        """
        return A1 * np.exp(-t / tau1) + A2 * np.exp(-t / tau2)
    
    @staticmethod
    def bi_exponential_with_rise(t: np.ndarray, tau_rise: float, tau_decay: float,
                                 A_rise: float, A_decay: float) -> np.ndarray:
        """
        Model with rise time and decay
        
        Parameters:
        -----------
        t : np.ndarray
            Time array
        tau_rise : float
            Rise time constant
        tau_decay : float
            Decay lifetime
        A_rise : float
            Rise amplitude
        A_decay : float
            Decay amplitude
            
        Returns:
        --------
        np.ndarray
            Combined rise and decay curve
        """
        rise = A_rise * (1 - np.exp(-t / tau_rise))
        decay = A_decay * np.exp(-t / tau_decay)
        return rise + decay
    
    @staticmethod
    def tri_exponential_decay(t: np.ndarray, tau1: float, tau2: float, tau3: float,
                             A1: float, A2: float, A3: float) -> np.ndarray:
        """
        Tri-exponential decay model for complex lifetime behavior
        
        Parameters:
        -----------
        t : np.ndarray
            Time array
        tau1, tau2, tau3 : float
            Three decay lifetime components
        A1, A2, A3 : float
            Amplitudes of decay components
            
        Returns:
        --------
        np.ndarray
            Tri-exponential decay curve
        """
        return (A1 * np.exp(-t / tau1) + 
                A2 * np.exp(-t / tau2) + 
                A3 * np.exp(-t / tau3))
    
    def fit_bi_exponential(self, time: np.ndarray, intensity: np.ndarray,
                          doping_yb: float, doping_tm: float,
                          initial_guess: Optional[Tuple] = None) -> LifetimeParameters:
        """
        Fit bi-exponential decay to experimental data
        
        Parameters:
        -----------
        time : np.ndarray
            Experimental time points
        intensity : np.ndarray
            Measured intensity values
        doping_yb : float
            Yb doping percentage
        doping_tm : float
            Tm doping percentage
        initial_guess : Tuple, optional
            Initial parameter guess (tau1, tau2, A1, A2)
            
        Returns:
        --------
        LifetimeParameters
            Optimized lifetime parameters
        """
        # Normalize intensity
        intensity_norm = intensity / np.max(intensity)
        
        # Default initial guess
        if initial_guess is None:
            initial_guess = (1000, 100, 0.5, 0.5)
        
        try:
            # Fit the model
            popt, pcov = curve_fit(
                self.bi_exponential_decay,
                time, intensity_norm,
                p0=initial_guess,
                maxfev=10000,
                bounds=([1, 0.1, 0, 0], [10000, 5000, 1, 1])
            )
            
            tau1, tau2, A1, A2 = popt
            
            # Calculate fit quality
            predictions = self.bi_exponential_decay(time, *popt)
            residuals = intensity_norm - predictions
            ss_res = np.sum(residuals**2)
            ss_tot = np.sum((intensity_norm - np.mean(intensity_norm))**2)
            r_squared = 1 - (ss_res / ss_tot)
            
            # Determine which is faster decay
            if tau1 < tau2:
                tau_fast, tau_slow = tau1, tau2
                A_fast, A_slow = A1, A2
            else:
                tau_fast, tau_slow = tau2, tau1
                A_fast, A_slow = A2, A1
            
            # Calculate average lifetime
            avg_lifetime = (A_fast * tau_fast + A_slow * tau_slow) / (A_fast + A_slow)
            
            return LifetimeParameters(
                tau_decay=avg_lifetime,
                tau_rise=0.0,
                amplitude_decay=A_decay,
                amplitude_rise=0.0,
                doping_yb=doping_yb,
                doping_tm=doping_tm,
                yb_tm_ratio=doping_yb / doping_tm if doping_tm > 0 else 0,
                quality_factor=r_squared,
                residuals=residuals
            )
            
        except RuntimeError as e:
            warnings.warn(f"Fitting failed: {e}")
            return None
    
    def fit_with_rise_time(self, time: np.ndarray, intensity: np.ndarray,
                          doping_yb: float, doping_tm: float,
                          initial_guess: Optional[Tuple] = None) -> LifetimeParameters:
        """
        Fit model including rise time component
        
        Parameters:
        -----------
        time : np.ndarray
            Experimental time points
        intensity : np.ndarray
            Measured intensity values
        doping_yb : float
            Yb doping percentage
        doping_tm : float
            Tm doping percentage
        initial_guess : Tuple, optional
            Initial parameters (tau_rise, tau_decay, A_rise, A_decay)
            
        Returns:
        --------
        LifetimeParameters
            Fitted parameters including rise time
        """
        # Normalize intensity
        intensity_norm = intensity / np.max(intensity)
        
        if initial_guess is None:
            initial_guess = (100, 1000, 0.3, 0.7)
        
        try:
            popt, pcov = curve_fit(
                self.bi_exponential_with_rise,
                time, intensity_norm,
                p0=initial_guess,
                maxfev=10000,
                bounds=([1, 10, 0, 0], [1000, 10000, 1, 1])
            )
            
            tau_rise, tau_decay, A_rise, A_decay = popt
            
            # Calculate fit quality
            predictions = self.bi_exponential_with_rise(time, *popt)
            residuals = intensity_norm - predictions
            ss_res = np.sum(residuals**2)
            ss_tot = np.sum((intensity_norm - np.mean(intensity_norm))**2)
            r_squared = 1 - (ss_res / ss_tot)
            
            return LifetimeParameters(
                tau_decay=tau_decay,
                tau_rise=tau_rise,
                amplitude_decay=A_decay,
                amplitude_rise=A_rise,
                doping_yb=doping_yb,
                doping_tm=doping_tm,
                yb_tm_ratio=doping_yb / doping_tm if doping_tm > 0 else 0,
                quality_factor=r_squared,
                residuals=residuals
            )
            
        except RuntimeError as e:
            warnings.warn(f"Fitting with rise time failed: {e}")
            return None
    
    def estimate_energy_transfer_efficiency(self, tau_with_acceptor: float,
                                           tau_without_acceptor: float) -> float:
        """
        Calculate energy transfer efficiency using Förster theory
        
        Formula: η = 1 - (τ_with / τ_without)
        
        Parameters:
        -----------
        tau_with_acceptor : float
            Lifetime with energy transfer (doped with both Yb and Tm)
        tau_without_acceptor : float
            Lifetime without energy transfer (undoped)
            
        Returns:
        --------
        float
            Energy transfer efficiency (0-1)
        """
        if tau_without_acceptor <= 0:
            return 0.0
        efficiency = 1 - (tau_with_acceptor / tau_without_acceptor)
        return np.clip(efficiency, 0, 1)
    
    def estimate_quenching_rate(self, doping_concentration: float,
                               tau_doped: float, tau_undoped: float) -> float:
        """
        Estimate non-radiative quenching rate
        
        Parameters:
        -----------
        doping_concentration : float
            Ion doping concentration (mol% or wt%)
        tau_doped : float
            Lifetime of doped sample
        tau_undoped : float
            Lifetime of undoped reference
            
        Returns:
        --------
        float
            Quenching rate coefficient
        """
        if tau_undoped <= 0 or tau_doped <= 0:
            return 0.0
        
        # Calculate quenching coefficient
        # W_q = (1/tau_doped - 1/tau_undoped) / concentration
        quenching_rate = (1/tau_doped - 1/tau_undoped) / doping_concentration
        return quenching_rate
    
    def calculate_average_lifetime(self, parameters: LifetimeParameters) -> float:
        """
        Calculate effective average lifetime considering all components
        
        Returns:
        --------
        float
            Weighted average lifetime
        """
        if parameters is None:
            return 0.0
        
        # Weighted average considering amplitudes
        total_amplitude = parameters.amplitude_decay + parameters.amplitude_rise
        if total_amplitude == 0:
            return parameters.tau_decay
        
        avg = (parameters.amplitude_decay * parameters.tau_decay + 
               parameters.amplitude_rise * parameters.tau_rise) / total_amplitude
        return avg
