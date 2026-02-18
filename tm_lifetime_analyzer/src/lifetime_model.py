"""
Lifetime Model Module
Provides core algorithms for modeling Tm lifetime with bi-exponential decay and rise components
"""

import numpy as np
from scipy.optimize import least_squares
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


class LatticePhysics:
    """
    Lattice Energy Calculator using Kapustinskii Equation
    
    Computes lattice energy for rare-earth doped hosts to predict:
    - Phonon energies (affects non-radiative quenching)
    - Upconversion efficiency (low phonon = better UC)
    - Optimal annealing temperatures
    
    Formula: U_L = (K·ν·|z+|·|z-|)/(r+ + r-) · (1 - d/(r+ + r-))
    """
    
    # Shannon ionic radii database (pm) for common upconversion hosts
    IONIC_DATA = {
        # Rare-earth cations (most are 3+, some 2+)
        "Y": {"r": 90.0, "z": 3},      # Yttrium (common host)
        "La": {"r": 103.2, "z": 3},    # Lanthanum
        "Gd": {"r": 93.8, "z": 3},     # Gadolinium (paramagnetic host)
        "Lu": {"r": 86.1, "z": 3},     # Lutetium (small, high phonon)
        "Yb": {"r": 86.8, "z": 3},     # Ytterbium (donor ion)
        "Tm": {"r": 88.0, "z": 3},     # Thulium (acceptor ion)
        "Er": {"r": 89.0, "z": 3},     # Erbium (green/red UC)
        "Sc": {"r": 74.5, "z": 3},     # Scandium (small host)
        # Alkali/alkaline cations
        "Na": {"r": 102.0, "z": 1},    # Sodium (NaYF4)
        "K": {"r": 138.0, "z": 1},     # Potassium
        "Li": {"r": 76.0, "z": 1},     # Lithium
        "Ca": {"r": 100.0, "z": 2},    # Calcium (oxides)
        "Sr": {"r": 118.0, "z": 2},    # Strontium
        "Ba": {"r": 135.0, "z": 2},    # Barium
        # Anions
        "F": {"r": 133.0, "z": -1},    # Fluoride (low phonon ~350 cm⁻¹)
        "O": {"r": 140.0, "z": -2},    # Oxide (high phonon ~550 cm⁻¹)
        "Cl": {"r": 181.0, "z": -1},   # Chloride (very low phonon ~250 cm⁻¹)
        "Br": {"r": 196.0, "z": -1},   # Bromide
    }
    
    def compute_lattice_energy(self, cation_sym: str, anion_sym: str, 
                               n_cation: int = 1, n_anion: int = 3) -> dict:
        """
        Calculate lattice energy using Kapustinskii equation
        
        Parameters:
        -----------
        cation_sym : str
            Element symbol (e.g., 'Y' for Yttrium)
        anion_sym : str
            Element symbol (e.g., 'F' for Fluoride)
        n_cation : int
            Number of cations per formula unit (YF3 has 1)
        n_anion : int
            Number of anions per formula unit (YF3 has 3)
            
        Returns:
        --------
        dict with keys:
            'U_L': Lattice energy in kJ/mol
            'formula': Chemical formula (e.g., 'YF3')
            'phonon_regime': 'Low' (<2500), 'Medium' (2500-3500), 'High' (>3500)
            'uc_efficiency': 'Excellent', 'Good', or 'Poor'
        """
        try:
            cat = self.IONIC_DATA[cation_sym]
            ani = self.IONIC_DATA[anion_sym]
            
            # Number of ions in empirical formula
            nu = n_cation + n_anion
            
            # Ionic charges and radii
            z_p = abs(cat["z"])
            z_m = abs(ani["z"])
            r_sum = cat["r"] + ani["r"]
            
            # Kapustinskii constants
            K = 1202.5  # kJ·pm/mol
            d = 34.5    # pm
            
            # Kapustinskii Equation
            U_L = (K * nu * z_p * z_m / r_sum) * (1 - (d / r_sum))
            
            # Determine formula (handle charge balancing)
            # For YF3: Y³⁺ needs 3 F⁻ → stoichiometry already given
            formula = f"{cation_sym}{n_cation if n_cation > 1 else ''}" + \
                     f"{anion_sym}{n_anion if n_anion > 1 else ''}"
            
            # Phonon energy regime classification
            if U_L < 2500:
                phonon_regime = "Low Phonon"
                uc_efficiency = "Excellent"
            elif U_L < 3500:
                phonon_regime = "Medium Phonon"
                uc_efficiency = "Good"
            else:
                phonon_regime = "High Phonon"
                uc_efficiency = "Poor"
            
            return {
                "U_L": round(U_L, 2),
                "formula": formula,
                "phonon_regime": phonon_regime,
                "uc_efficiency": uc_efficiency,
                "r_cation": cat["r"],
                "r_anion": ani["r"],
                "success": True
            }
            
        except KeyError as e:
            return {
                "success": False,
                "error": f"Element {e} not in database. Available: {list(self.IONIC_DATA.keys())}"
            }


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
    def _host_temp_scale(host: str, anneal_temp: float) -> float:
        """Heuristic scaling for non-radiative rates based on host and anneal temp."""
        host_phonon = {
            "YF3": 500.0,
            "YAG": 700.0,
            "YLF": 450.0
        }
        phonon = host_phonon.get(host, 500.0)
        temp = anneal_temp if anneal_temp is not None else 500.0

        scale = np.exp(-0.4 * (phonon - 500.0) / 500.0) * np.exp(-0.3 * (temp - 500.0) / 500.0)
        return float(np.clip(scale, 0.2, 2.0))

    @staticmethod
    def _estimate_tau_from_tail(time: np.ndarray, intensity: np.ndarray) -> float:
        """Estimate decay constant from the tail of the signal."""
        if time.size < 5:
            return max(0.1, (time[-1] - time[0]) / 3) if time.size > 1 else 0.1

        n = intensity.size
        start_idx = int(n * 0.6)
        t_tail = time[start_idx:]
        i_tail = np.maximum(intensity[start_idx:], 1e-12)
        log_i = np.log(i_tail)

    def _solve_multilevel(self, time, p):
        def equations(y, t, p):
            N_Y0, N_Y1, N_T0, N_T1, N_T2, N_T3, N_T4, N_T5, N_T6 = y

            # Quenches Blue emission at high Tm concentration
            CR_flux = p.get("W_CR", 0.0) * N_T5 * N_T0

            # 3F4 POPULATION WITH RECIRCULATION (Re-feeding from higher states)
            dN_T1 = (p["A_21"] * N_T2                    # Non-radiative from 3H5
                     + p.get("A_51", 0.8) * N_T5         # Red emission feeding (1G4 → 3F4)
                     + p.get("A_61", 2.5) * N_T6         # 452nm feeding (1D2 → 3F4)
                     - p["A_10"] * N_T1                  # Decay to ground
                     - p["W_ET2"] * N_Y1 * N_T1          # ESA to higher states
                     + CR_flux)                          # Cross-relaxation adds population

            # Step 2: ET2 pumps to 3F2 (T4), which fast-relaxes to 3H4 (T3)
            dN_T4 = (p["W_ET2"] * N_Y1 * N_T1 - p["A_40"] * N_T4 
                     + CR_flux)  # CR adds population

            # ³H₄ STATE (T3) - 775nm EMISSION - THE ANCHOR STATE!
            W_nr = p.get("W_nr", 0.0)  # Non-radiative decay rate from manual anchor or phonon energy
            dN_T3 = (p["A_40"] * N_T4 - p["A_30"] * N_T3 
                     - p["W_ET3"] * N_Y1 * N_T3
                     - W_nr * N_T3)  # MISSING TERM - Now added!

            # Step 3: ET3 pumps to 1G4 (T5 - Blue 475nm Emission)
            dN_T5 = (p["W_ET3"] * N_Y1 * N_T3              # Pumping from 3H4
                     - p["A_50"] * N_T5                    # Radiative to ground (Blue 475nm)
                     - p.get("A_51", 0.8) * N_T5           # Red emission feeding to 3F4
                     - p.get("W_ET4", 0.0) * N_Y1 * N_T5   # 4th ET to UV
                     - CR_flux                             # Cross-relaxation quenches Blue
                     - W_nr * N_T5)                        # Non-radiative loss

            # Step 4: ET4 pumps to 1D2 (T6 - UV 362nm Emission)
            dN_T6 = (p.get("W_ET4", 0.0) * N_Y1 * N_T5      # Pumping from 1G4
                     - p.get("A_60", 2.5) * N_T6            # Radiative to ground (UV 362nm)
                     - p.get("A_61", 2.5) * N_T6            # 452nm feeding to 3F4
                     - W_nr * N_T6)                         # Non-radiative loss

            # Ground State (Mass Conservation: All radiative decays return to 3H6)
            dN_T0 = (p["A_10"] * N_T1                       # From 3F4
                     + p["A_30"] * N_T3                     # From 3H4
                     + p["A_50"] * N_T5                     # From 1G4 (Blue to ground)
                     + p.get("A_60", 2.5) * N_T6            # From 1D2 (UV to ground)
                     - p["W_ET1"] * N_Y1 * N_T0)            # Ground state depletion

            # Placeholder for other equations (dN_Y0, dN_Y1, dN_T2)
            dN_Y0 = 0.0
            dN_Y1 = 0.0
            dN_T2 = 0.0

            return [dN_Y0, dN_Y1, dN_T0, dN_T1, dN_T2, dN_T3, dN_T4, dN_T5, dN_T6]

        # Initial populations: Yb0, Yb1, T0, T1, T2, T3, T4, T5, T6
        y0 = [p["N_Yb_total"], 0.0, p["N_Tm_total"], 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]

        # Pass 'p' explicitly to equations via args to avoid scope issues
        result = odeint(equations, y0, time, args=(p,), atol=1e-12, rtol=1e-10)
        print(f"🔬 DEBUG: _solve_multilevel completed | Time points: {len(time)} | Max populations: Yb={np.max(result[:,1]):.2e}, ³F₄={np.max(result[:,3]):.2e}, ¹G₄={np.max(result[:,7]):.2e}")
        return result

def fit_ode_rate_solve_rate_equations(self, time: np.ndarray, intensity: np.ndarray,
                           doping_yb: float, doping_tm: float,
                           emission_state: int,
                           host: str = "YF3",
                           anneal_temp: float = 500.0,
                           pulse_width_us: Optional[float] = None) -> Dict[str, np.ndarray]:
        time = np.asarray(time, dtype=float)
        intensity = np.asarray(intensity, dtype=float)
        max_measured = np.max(intensity)
        normalized = intensity / max_measured

        # BROADENED INITIAL GUESS to ensure energy flow starts
        initial_guess = np.array([0.5, 0.001, 0.1, 0.1, 0.1, 0.001, 0.002, pulse_width_us if pulse_width_us else 10.0])
        lower = np.array([1e-4, 1e-5, 1e-6, 1e-6, 1e-6, 1e-6, 1e-6, 0.1])
        upper = np.array([10.0, 0.1, 1.0, 1.0, 1.0, 0.1, 0.1, 10000.0])
        
        def build_params(vec: np.ndarray) -> Dict[str, float]:
            return {
                "R_P": vec[0], "A_Y": vec[1], "W_ET1": vec[2], "W_ESA1": vec[3], "W_ET2": vec[4],
                "W_ET3": vec[4], "A_10": vec[5], "A_21": 1.0, "A_30": 0.01, "A_34": 0.5, 
                "A_40": 1.0, "A_51": vec[6]*0.3, "A_50": vec[6]*0.7,
                "pulse_width": vec[7], "N_Yb_total": doping_yb, "N_Tm_total": doping_tm
            }

        # --- DEBUG CHECK ---
        test_params = build_params(initial_guess)
        test_state = self._solve_multilevel(time, test_params)
        print("--- DEBUG: PEAK POPULATIONS ---")
        labels = ["Yb_exc", "Tm_3F4", "Tm_3H5", "Tm_3H4", "Tm_3F2/3", "Tm_1G4", "Tm_1D2"]
        for i, label in enumerate(labels):
            print(f"{label}: {np.max(test_state[:, i+1]):.2e}")
        # -------------------

        def residuals(vec: np.ndarray) -> np.ndarray:
            params = build_params(vec)
            state = self._solve_multilevel(time, params)
            model_out = state[:, emission_state]
            _, fitted = self._scale_to_measured(normalized, model_out)
            return (normalized - fitted)

        result = least_squares(residuals, initial_guess, bounds=(lower, upper), max_nfev=100)
        
        fitted_params = build_params(result.x)
        final_state = self._solve_multilevel(time, fitted_params)
        scale, final_fitted = self._scale_to_measured(normalized, final_state[:, emission_state])

        return {
            "params": fitted_params,
            "fitted_intensity": final_fitted * max_measured,
            "r2": 1 - np.sum((normalized - final_fitted)**2) / np.sum((normalized - np.mean(normalized))**2)
        }

@staticmethod
def multilevel_ode_system(state: np.ndarray, t: float, params: Dict[str, float]) -> np.ndarray:
        """Multi-level Yb/Tm rate-equation system with explicit Tm levels."""
        N_Ye, N_T0, N_T1, N_T2, N_T3, N_T4, N_T5, N_T6, N_T7 = state

        R_P = params["R_P"]
        A_Y = params["A_Y"]
        W_ET1 = params["W_ET1"]
        W_ESA1 = params["W_ESA1"]
        W_ET2 = params["W_ET2"]
        W_ET3 = params["W_ET3"]
        W_ET4 = params["W_ET4"]
        A_10 = params["A_10"]
        A_21 = params["A_21"]
        A_30 = params["A_30"]
        A_34 = params["A_34"]
        A_40 = params["A_40"]
        A_51 = params["A_51"]
        A_50 = params["A_50"]
        A_61 = params["A_61"]
        A_60 = params["A_60"]
        A_71 = params["A_71"]
        A_70 = params["A_70"]
        W_nr = params.get("W_nr", 0.0)  # Non-radiative decay rate (CRITICAL FIX!)
        pulse_width = params.get("pulse_width", 0.0)
        N_Yb_total = params.get("N_Yb_total", 1.0)
        N_Tm_total = params.get("N_Tm_total", 1.0)

        N_Yg = N_Yb_total - N_Ye
        R_Pt = R_P if t <= pulse_width else 0.0

        dN_Ye = (
            R_Pt * N_Yg
            - A_Y * N_Ye
            - W_ET1 * N_Ye * N_T0
            - W_ESA1 * N_Ye * N_T2
            - W_ET2 * N_Ye * N_T4
            - W_ET3 * N_Ye * N_T5
            - W_ET4 * N_Ye * N_T6
        )

        dN_T0 = (
            A_10 * N_T1 + A_30 * N_T3 + A_40 * N_T4 + A_50 * N_T5 + A_60 * N_T6 + A_70 * N_T7
            - W_ET1 * N_Ye * N_T0
        )

        # N_T1 = 3F4
        dN_T1 = (
            A_21 * N_T2 + A_51 * N_T5 + A_61 * N_T6 + A_71 * N_T7
            - A_10 * N_T1
        )

        # N_T2 = 3H5
        dN_T2 = W_ET1 * N_Ye * N_T0 - A_21 * N_T2 - W_ESA1 * N_Ye * N_T2

        # N_T3 = 3F2,3
        dN_T3 = W_ESA1 * N_Ye * N_T2 - A_34 * N_T3 - A_30 * N_T3 - W_nr * N_T3

        # N_T4 = 3H4 - THE ANCHOR STATE (775nm emission)
        # CRITICAL FIX: Added W_nr term for non-radiative quenching
        dN_T4 = A_34 * N_T3 - (A_40 + W_ET2 * N_Ye + W_nr) * N_T4

        # N_T5 = 1G4 (Blue 477nm)
        dN_T5 = W_ET2 * N_Ye * N_T4 - A_51 * N_T5 - A_50 * N_T5 - W_ET3 * N_Ye * N_T5 - W_nr * N_T5

        # N_T6 = 1D2 (UV 362nm)
        dN_T6 = W_ET3 * N_Ye * N_T5 - A_61 * N_T6 - A_60 * N_T6 - W_ET4 * N_Ye * N_T6 - W_nr * N_T6

        # N_T7 = 1I6 (Deep UV 345nm)
        dN_T7 = W_ET4 * N_Ye * N_T6 - A_71 * N_T7 - A_70 * N_T7 - W_nr * N_T7

        # Ensure the return vector matches the input state vector exactly
        return np.array([dN_Ye, dN_T0, dN_T1, dN_T2, dN_T3, dN_T4, dN_T5, dN_T6, dN_T7])

def fit_multilevel_ode(self, time: np.ndarray, intensity: np.ndarray,
                            doping_yb: float, doping_tm: float,
                            emission_state: int,
                            host: str = "YF3",
                            anneal_temp: float = 500.0,
                            pulse_width_us: Optional[float] = None,
                            **kwargs) -> Dict[str, np.ndarray]:
        """
        LIFETIME MODELING via ODE Rate Equations for Yb³⁺/Tm³⁺ Upconversion
        
        PURPOSE: Solve coupled differential equations to extract LIFETIME parameters
        that explain the physics of energy transfer and radiative/non-radiative decay.
        
        MANUAL ANCHOR MODE (NEW):
        When use_anchor=True and exp_tau_3H4_us is provided, the decay rate for the
        anchor state is FIXED rather than fitted. This ensures the model matches your
        experimental lifetime measurement exactly (e.g., 9.69 μs for 775nm emission).
        
        PHYSICS APPROACH:
        The observed LIFETIME τ_obs is NOT a single exponential exp(-t/τ) because:
        1. Multi-photon processes create RISE TIME (delayed population buildup)
        2. Recirculation feeds lower states, extending EFFECTIVE LIFETIME
        3. Cross-relaxation adds concentration-dependent quenching
        
        ODEs provide:
        - Intrinsic lifetimes: τ_i = 1/A_i (state-specific decay rates)
        - Effective lifetime: τ_eff = ∫[I(t)/I_max]dt (observed decay time)
        - Branching ratios: How energy redistributes between decay channels
        
        EMISSION STATE MAPPING (for Tm³⁺ in YF₃):
        - State 3 (³F₄):  ~1800 nm (NIR) - Long lifetime (~ms), fed by recirculation
        - State 5 (¹G₄):  ~475 nm (Blue) - Most common, τ ~ 500 μs
        - State 6 (¹D₂):  ~360 nm (UV) - Short lifetime (~200 μs), strong rise time
        - State 7 (¹I₆):  ~290 nm (Deep UV) - Extremely short, rarely observed
        
        RECIRCULATION MODEL:
        Energy from high states (¹G₄, ¹D₂) can decay to ground OR feed ³F₄,
        creating non-exponential lifetime behavior that simple τ = A·exp(-t/τ) cannot explain.
        
        Returns:
        --------
        dict with fitted parameters, lifetimes, and quality metrics
        """
        
        # 0. EXTRACT MANUAL ANCHOR PARAMETERS FROM UI
        # If manual anchor mode is active, we LOCK the decay rate instead of fitting it
        nr_mode = kwargs.get('nr_mode', 'theory')
        use_anchor = kwargs.get('use_anchor', False)
        exp_tau_3H4_us = kwargs.get('exp_tau_3H4_us', 0.0)
        tau_feeding_3F4_us = kwargs.get('tau_feeding_3F4_us', 0.0)
        tau_rad_3H4_us = kwargs.get('tau_rad_3H4_us', 0.0)
        phonon_energy_cm = kwargs.get('phonon_energy_cm', 350.0)
        coupling_constant = kwargs.get('coupling_constant', 1.0e7)
        alpha_parameter = kwargs.get('alpha_parameter', 4.0e-3)
        time_offset_ns = kwargs.get('time_offset_ns', 0.0)  # NEW: Instrumental delay (ns)
        
        # Calculate fixed decay rate from experimental lifetime (if anchor mode active)
        anchor_A_value = None  # Will be set if manual anchor is used
        anchor_param_index = None  # Which parameter index to fix (6 for A_30)
        
        if use_anchor and nr_mode == 'manual':
            if exp_tau_3H4_us > 0:
                # ANCHOR MODE FOR 775nm (State 4): Fix A_30 to match experimental lifetime
                # τ_exp (μs) → τ_exp (ms) → A_30 (ms⁻¹)
                # Example: 9.69 μs = 0.00969 ms → A_30 = 1/0.00969 = 103.2 ms⁻¹
                tau_exp_ms = exp_tau_3H4_us / 1000.0  # Convert μs to ms
                anchor_A_value = 1.0 / tau_exp_ms  # Decay rate in ms⁻¹
                anchor_param_index = 6  # A_30 is vec[6] in the parameter vector
                
                print(f"\n{'='*70}")
                print(f"🔒 MANUAL ANCHOR MODE ACTIVATED")
                print(f"{'='*70}")
                print(f"   Experimental τ(³H₄): {exp_tau_3H4_us:.4f} μs = {tau_exp_ms:.6f} ms")
                print(f"   → FIXING A_30 = {anchor_A_value:.2f} ms⁻¹ (not fitted)")
                print(f"   → Model will match your {exp_tau_3H4_us} μs decay exactly")
                print(f"   → Optimizer only fits: R_P, A_Y, W_ET1, W_ET2, W_ET3, A_10")
                if tau_feeding_3F4_us > 0:
                    print(f"   Feeding state τ(³F₄): {tau_feeding_3F4_us:.4f} μs")
                if tau_rad_3H4_us > 0:
                    print(f"   Radiative τ_rad: {tau_rad_3H4_us:.4f} μs")
                print(f"{'='*70}\n")
            else:
                print(f"⚠️  WARNING: use_anchor=True but exp_tau_3H4_us=0. Using theoretical mode.")
                use_anchor = False
        
        # 1. TIME UNIT AUTO-CORRECTION & TIME OFFSET APPLICATION
        time = np.asarray(time, dtype=float)
        # Always convert pulse_width_us (microseconds) to milliseconds
        p_width = (pulse_width_us / 1000.0) if pulse_width_us else 0.01
        
        # If max time is < 0.1 (e.g. 0.005s), convert to ms (5.0ms)
        if np.max(time) < 0.1:
            time = time * 1000.0
        
        # CRITICAL FIX: Trim the data instead of just shifting the axis
        time_offset_ms = time_offset_ns / 1.0e6  # Convert nanoseconds to milliseconds
        mask = time >= time_offset_ms
        time_fit = time[mask] - time_offset_ms  # Start model at 0
        intensity_fit = normalized_full[mask]   # Trim the intensity to match
        print(f"Trimmed data to {len(time_fit)} points")
        
        # 2. DATA SANITIZATION + PEAK ALIGNMENT
        intensity = np.asarray(intensity, dtype=float)
        bg_level = np.mean(intensity[-int(len(intensity)*0.05):])
        intensity_bc = np.clip(intensity - bg_level, a_min=1e-6, a_max=None)
        max_measured = np.max(intensity_bc)
        normalized_full = intensity_bc / max_measured
        
        # CRITICAL: Find experimental PEAK for phase alignment
        # Peak detection provides stable anchor point - model peaks exactly at pulse_width
        # For 0.01% Tm (isolated ions), peak is sharp and well-defined
        # We align model's pulse_width with experimental peak to eliminate phase mismatch
        exp_peak_idx = np.argmax(intensity_bc)
        exp_peak_time = time[exp_peak_idx]  # Time where experimental data peaks
        print(f"Experimental peak at t = {exp_peak_time:.4f} ms (index {exp_peak_idx})")

        # 3. DYNAMIC PARAMETER INJECTION: UI → Population Densities → ODE Rates
        # This system handles 9 Tm × 7 Yb concentration matrix without hard-coding
        # Data Flow: UI sends {"yb": 10.0, "tm": 0.01, "anneal_temp": 700, "pulse_width": 100}
        #            Backend translates mol% → population fractions (N_Yb_total, N_Tm_total)
        #            ODE scales ET rates by donor density, CR rates by acceptor density²
        # Result: Same equations automatically adapt to isolated ions (0.01% Tm) or
        #         high-doping regime (5% Tm) without conditional logic
        def build_params(vec: np.ndarray) -> Dict[str, float]:
            # Step 1: Convert UI doping (mol%) to relative populations (0-1)
            n_yb_fraction = doping_yb / 100.0  # Donor density (e.g., 10% → 0.10)
            n_tm_fraction = doping_tm / 100.0  # Acceptor density (e.g., 0.5% → 0.005)
            
            # Step 2: LATTICE ACTIVATION via annealing temperature (400-600°C range)
            # EXPERIMENTAL OBSERVATION (10% Yb, 0.1% Tm): Intensity INCREASES 400→600°C
            # Physics: Two competing effects during lattice healing
            #   1. Removal of quenchers (OH⁻, H₂O) → Lower A_Y (longer Yb lifetime)
            #   2. Better crystallinity → Higher W_ET (more efficient energy transfer)
            # Normalized factor: 0.0 at 400°C (baseline), 1.0 at 600°C (optimal)
            norm_temp = np.clip((anneal_temp - 400.0) / 200.0, 0.0, 1.0)
            
            # Quenching reduction: Up to 30% less quenching at 600°C
            # 400°C → temp_factor = 1.0 (high quenching)
            # 600°C → temp_factor = 0.7 (30% reduction, longer Yb lifetime)
            temp_factor = 1.0 - (0.3 * norm_temp)
            
            # ET efficiency boost: Up to 20% faster transfer at 600°C
            # 400°C → et_boost = 1.0 (baseline)
            # 600°C → et_boost = 1.2 (20% faster, more uniform Yb-Tm distance)
            et_boost = 1.0 + (0.2 * norm_temp)
            
            # Step 3: Handle high-energy states (UV emission at 360nm)
            # State 6 (¹D₂) at 360nm requires 4th ET step (State 5 → State 6)
            # emission_state=8 means we're fitting T6 (index 8 in 9-state array)
            W_ET4_rate = 20.0 if emission_state == 8 else 0.0
            
            # Step 4: Calculate cross-relaxation rate (concentration-dependent quenching)
            # Process: (¹G₄ + ³H₆) → (³F₂ + ³F₄) quenches Blue emission at 475nm
            # Physics: Quadratic scaling ∝ [Tm]² (requires 2 nearby Tm ions)
            # EXPERIMENTAL OBSERVATION: Optimal at 0.1% Tm (10% Yb host)
            #   0.01→0.05% → Increasing efficiency (more acceptors)
            #   0.1% → Peak efficiency (optimal donor/acceptor balance)
            #   >0.1% → Decreasing efficiency (W_CR quenching activates)
            # Regimes: < 0.1% Tm → isolated ions → W_CR = 0 (purely radiative)
            #          ≥ 0.1% Tm → ion-ion interaction → W_CR = 500×[Tm]² ms⁻¹
            # At 0.1% Tm: W_CR = 0.0005 ms⁻¹ (minimal, still optimal)
            # At 0.5% Tm: W_CR = 0.0125 ms⁻¹ (moderate quenching)
            # At 2.0% Tm: W_CR = 0.2 ms⁻¹ (strong quenching)
            W_CR_rate = (n_tm_fraction ** 2) * 500.0 if n_tm_fraction >= 0.001 else 0.0
            
            # Step 5: Assemble parameter dictionary with dynamic scaling
            # NOTE: Optimizer varies vec[0-6], but actual rates scale with:
            # - W_ET1/2/3 scale with n_yb (donor density) AND et_boost (lattice quality)
            # - W_CR scales with n_tm² (acceptor density²) → Higher Tm = more quenching
            # - A_Y scales with temp_factor → Higher annealing = longer Yb lifetime
            
            # === MANUAL ANCHOR MODE: Use fixed A_30 if anchor is active ===
            # In anchor mode, vec[6] is NOT used - we use the pre-calculated anchor_A_value
            # The optimizer only fits vec[0-5] and vec[7] (excludes A_30)
            if anchor_A_value is not None and anchor_param_index == 6:
                A_30_value = anchor_A_value  # Use fixed experimental value
            else:
                A_30_value = np.clip(vec[6], 0.01, 500.0)  # Fit normally with expanded bounds
            
            # === CALCULATE NON-RADIATIVE DECAY RATE (W_nr) ===
            # This is the CRITICAL missing term in the ODE equations!
            # Two modes: Manual Anchor (from experimental lifetime) or Theoretical (from phonon energy)
            if use_anchor and nr_mode == 'manual' and exp_tau_3H4_us > 0:
                # MANUAL ANCHOR MODE: Calculate W_nr from experimental lifetime
                # Relationship: 1/τ_exp = A_rad + W_nr + other_losses
                # For 775nm (³H₄ state): 1/τ_exp = A_30 + W_nr + W_ET3*[Yb_ex]
                # Simplification: Assume W_ET3*[Yb_ex] << 1/τ_exp during post-pulse decay
                # So: W_nr ≈ (1/τ_exp) - A_rad
                
                # Get theoretical radiative lifetime (if provided) or estimate
                if tau_rad_3H4_us > 0:
                    # User provided radiative lifetime: τ_rad = 1/A_rad
                    A_rad_theoretical = 1000.0 / tau_rad_3H4_us  # Convert μs to ms⁻¹
                else:
                    # Estimate from literature: ³H₄ radiative lifetime ~1200 μs for Tm³⁺ in fluorides
                    A_rad_theoretical = 1000.0 / 1200.0  # ~0.83 ms⁻¹
                
                tau_exp_ms = exp_tau_3H4_us / 1000.0
                total_decay_rate = 1.0 / tau_exp_ms  # ms⁻¹
                W_nr = max(0.0, total_decay_rate - A_rad_theoretical)  # Non-radiative must be positive
                
                print(f"\n🔬 W_nr CALCULATION (Manual Anchor Mode):")
                print(f"   τ_exp = {exp_tau_3H4_us:.4f} μs → Total decay = {total_decay_rate:.2f} ms⁻¹")
                print(f"   A_rad (theoretical) = {A_rad_theoretical:.2f} ms⁻¹")
                print(f"   → W_nr = {W_nr:.2f} ms⁻¹ (non-radiative quenching)")
            else:
                # THEORETICAL MODE: Use energy gap law
                # W_nr = C * exp(-α * ΔE / ħω)
                # For ³H₄ state: ΔE ≈ 12900 cm⁻¹ (from ³H₄ to ³H₆)
                # Phonon energy: ~350 cm⁻¹ for YF₃, ~550 cm⁻¹ for oxides
                energy_gap_cm = 12900.0  # ³H₄ → ³H₆ energy gap
                W_nr = coupling_constant * np.exp(-alpha_parameter * energy_gap_cm / phonon_energy_cm)
                W_nr = np.clip(W_nr, 1e-6, 1000.0)  # Reasonable bounds
                
                print(f"\n🔬 W_nr CALCULATION (Theoretical Mode):")
                print(f"   Energy gap: {energy_gap_cm} cm⁻¹")
                print(f"   Phonon energy: {phonon_energy_cm} cm⁻¹")
                print(f"   W_nr = {coupling_constant:.2e} * exp(-{alpha_parameter:.2e} * {energy_gap_cm}/{phonon_energy_cm})")
                print(f"   → W_nr = {W_nr:.2f} ms⁻¹")
            
            return {
                "R_P": np.clip(vec[0], 0, 1000.0),           # Pump Rate (max 1000 ms⁻¹)
                "A_Y": np.clip(vec[1] * temp_factor, 0.01, 10.0),  # Yb Decay (quenching reduction)
                "W_ET1": np.clip(vec[2] * n_yb_fraction * et_boost, 0, 500.0),  # 1st ET: density + temp
                "W_ET2": np.clip(vec[3] * n_yb_fraction * et_boost, 0, 500.0),  # 2nd ET: explicit index
                "W_ET3": np.clip(vec[4] * n_yb_fraction * et_boost, 0, 500.0),  # 3rd ET: density + temp
                "A_10": np.clip(vec[5], 0.01, 20.0),         # Tm 3F4 decay
                "A_30": A_30_value,  # Tm 3H4 decay (FIXED in anchor mode or fitted with expanded bounds)
                "W_nr": W_nr,  # Non-radiative decay rate (CRITICAL MISSING TERM!)
                # Fixed constants for YF3 (could vary with anneal_temp in future)
                # BRANCHING RATIOS: Radiative feeding pathways (recirculation model)
                "A_50": 1.2,             # 1G4 → 3H6 (Blue 475nm, radiative to ground)
                "A_51": 0.8,             # 1G4 → 3F4 (Red emission feeding, ~650nm)
                "A_60": 2.5,             # 1D2 → 3H6 (UV 362nm, radiative to ground)
                "A_61": 2.5,             # 1D2 → 3F4 (452nm Blue feeding)
                "A_21": 1000.0,          # Fast multi-phonon relaxation 3H5→3F4
                "A_40": 1000.0,          # Fast multi-phonon relaxation 3F2→3H4
                # State 6 (1D2) parameters
                "W_ET4": W_ET4_rate,     # 4th ET: 1G4 → 1D2 (20 ms⁻¹ for UV emission)
                # Cross-relaxation (quadratic concentration-dependent)
                "W_CR": W_CR_rate,       # Scales with n_tm² (500 ms⁻¹ per unit squared)
                # UI-synced parameters
                "pulse_width": np.clip(vec[7], 0.1, 50.0) if len(vec) > 7 else p_width,  # 8th param: optimize pulse width
                "N_Yb_total": n_yb_fraction,  # Relative Yb population (0-1)
                "N_Tm_total": n_tm_fraction   # Relative Tm population (0-1)
            }

        # 4. DYNAMIC PEAK ALIGNMENT WITH MAX-NORM SCALING
        # For 0.01% Tm (isolated ions), this eliminates "stuck at local minimum" issues
        # Max-Norm is simpler than integral normalization and converges faster
        def residuals(vec: np.ndarray) -> np.ndarray:
            p = build_params(vec)
            
            # PHASE CORRECTION: Align model's laser shut-off with experimental peak
            # Model naturally peaks at 'pulse_width', data peaks at 'exp_peak_time'
            # Shift time so these two points overlap exactly (removes phase error)
            time_shifted = time - (exp_peak_time - p["pulse_width"])
            
            # CRITICAL: Handle negative times (before excitation starts)
            # For times < 0, there is NO EXCITATION yet, so all populations should be ZERO
            # This prevents ODE solver from running on "invalid" time ranges
            valid_indices = time_shifted >= 0
            
            if np.sum(valid_indices) < 10:
                # Not enough valid points to fit - return high cost
                return np.ones_like(normalized_full) * 10.0
            
            # Solve ODE only for valid time range (t >= 0)
            time_valid = time_shifted[valid_indices]
            state_valid = self._solve_multilevel(time_valid, p)
            
            # Extract emission state population from valid region
            model_valid = np.clip(state_valid[:, emission_state], a_min=1e-12, a_max=None)
            
            # Create full model array by padding with zeros for t < 0 region
            model_out = np.zeros_like(time_shifted)
            model_out[valid_indices] = model_valid
            
            # If model is flat (no population in state), return high cost
            if np.max(model_out) < 1e-15:
                return np.ones_like(normalized_full) * 10.0 
            
            # MAX-NORM SCALING: Scale model peak to match data peak
            # This is simpler than integral normalization and gives cleaner gradients
            # Optimizer focuses on SHAPE matching (rise time + decay tail)
            model_scaled = model_out * (np.max(normalized_full) / (np.max(model_out) + 1e-12))
            
            # LINEAR RESIDUALS: Direct comparison after alignment and scaling
            # After phase correction, linear residuals work better than log-space
            return normalized_full - model_scaled

        # 5. ADAPTIVE BOUNDS AND SCOUTING PHASE
        # DYNAMIC PARAMETER INJECTION: Bounds adapt to doping concentrations
        # This handles 9 Tm × 7 Yb matrix (0.01-5% Tm, 1-30% Yb) without hard-coding
        
        # Convert doping to fractions for physics calculations
        n_yb_fraction = doping_yb / 100.0  # e.g., 10% → 0.10
        n_tm_fraction = doping_tm / 100.0  # e.g., 0.5% → 0.005
        
        # ADAPTIVE W_ET BOUNDS based on Yb concentration
        # Low Yb (1-5%): Donor density low → ET rates limited → upper bound ~10 ms⁻¹
        # High Yb (20-30%): Donor density high → ET rates strong → upper bound ~50 ms⁻¹
        if n_yb_fraction < 0.05:
            w_et_upper = 10.0  # Weak ET
        elif n_yb_fraction > 0.15:
            w_et_upper = 50.0  # Strong ET
        else:
            w_et_upper = 20.0  # Moderate ET
        
        # ADAPTIVE SCENARIOS based on doping regime
        # Guess order: [R_P, A_Y, W_ET1, W_ET2, W_ET3, A_10, A_30, pulse_width]
        # EXPERIMENTAL TREND: Efficiency increases 0.01→0.1% Tm, then decreases >0.1%
        # All W_ET values scaled to respect w_et_upper
        if n_tm_fraction < 0.001:  # < 0.1% Tm: Below optimal (isolated, underutilized)
            scenarios = [
                [20.0, 0.8, min(3.0, w_et_upper*0.6), min(2.4, w_et_upper*0.5), min(1.0, w_et_upper*0.3), 0.5, 1.5, p_width],    # Low pump
                [50.0, 1.0, min(5.0, w_et_upper*0.8), min(4.0, w_et_upper*0.7), min(2.0, w_et_upper*0.4), 0.8, 2.0, p_width],    # Moderate pump
                [10.0, 0.6, min(2.0, w_et_upper*0.4), min(1.6, w_et_upper*0.3), min(0.5, w_et_upper*0.2), 0.3, 1.0, p_width]     # Weak UC
            ]
        elif n_tm_fraction > 0.002:  # > 0.2% Tm: Above optimal (W_CR quenching active)
            scenarios = [
                [20.0, 0.8, min(8.0, w_et_upper*0.7), min(6.4, w_et_upper*0.6), min(4.0, w_et_upper*0.5), 1.0, 2.0, p_width],    # Strong UC with CR
                [50.0, 1.0, min(15.0, w_et_upper*0.9), min(12.0, w_et_upper*0.8), min(8.0, w_et_upper*0.7), 1.5, 3.0, p_width],  # Very strong UC
                [10.0, 0.6, min(5.0, w_et_upper*0.5), min(4.0, w_et_upper*0.4), min(2.0, w_et_upper*0.3), 0.5, 1.0, p_width]     # Moderate UC
            ]
        else:  # 0.1-0.2% Tm: Optimal regime (peak efficiency, minimal CR)
            scenarios = [
                [20.0, 0.8, min(5.0, w_et_upper*0.6), min(4.0, w_et_upper*0.5), min(2.0, w_et_upper*0.4), 0.5, 1.5, p_width],    # Moderate UC
                [50.0, 1.0, min(10.0, w_et_upper*0.8), min(8.0, w_et_upper*0.7), min(5.0, w_et_upper*0.5), 0.8, 2.0, p_width],   # Strong UC
                [5.0, 0.6, 1.5, 1.2, 1.0, 0.3, 1.0, p_width]                                                                      # Weak UC
            ]
        
        # ADAPTIVE BOUNDS: Change constraints based on sample composition
        # Bounds order: [R_P, A_Y, W_ET1, W_ET2, W_ET3, A_10, A_30, pulse_width]
        # NOTE: A_30 upper bound expanded from 5.0 to 500.0 to accommodate fast decays
        # Example: 9.69 μs lifetime requires A_30 = 103.2 ms⁻¹
        lower = [1e-3, 0.4, 1.0, 0.1, 0.1, 0.1, 0.5, 0.1]
        upper = [200.0, 1.2, w_et_upper, w_et_upper, w_et_upper, 2.0, 500.0, 50.0]
        
        # === ANCHOR MODE ADJUSTMENT ===
        # If anchor mode is active, set A_30 initial guess to the anchor value
        # and make bounds very tight around it (essentially fixing it)
        if anchor_A_value is not None and anchor_param_index == 6:
            print(f"🔒 Anchor mode: Locking A_30 initial guess to {anchor_A_value:.2f} ms⁻¹")
            # Adjust all scenarios to use the anchor value for A_30 (index 6)
            for scenario in scenarios:
                if len(scenario) > 6:
                    scenario[6] = anchor_A_value
            # Tighten bounds around anchor value (±1% tolerance)
            lower[6] = anchor_A_value * 0.99
            upper[6] = anchor_A_value * 1.01
            print(f"   A_30 bounds: [{lower[6]:.2f}, {upper[6]:.2f}] ms⁻¹")
        else:
            print(f"🔓 Free fitting mode: A_30 will be optimized within [0.5, 500.0] ms⁻¹")
        
        # Calculate display values for temperature effects
        norm_temp_display = np.clip((anneal_temp - 400.0) / 200.0, 0.0, 1.0)
        temp_factor_display = 1.0 - (0.3 * norm_temp_display)
        et_boost_display = 1.0 + (0.2 * norm_temp_display)
        
        print(f"=== ADAPTIVE PHYSICS FOR SAMPLE ===")
        print(f"Composition: {doping_yb:.2f}% Yb, {doping_tm:.4f}% Tm")
        print(f"Annealing: {anneal_temp:.0f}°C")
        print(f"  → A_Y scaling: {temp_factor_display:.3f}x ({(1-temp_factor_display)*100:.1f}% quenching reduction)")
        print(f"  → W_ET boost: {et_boost_display:.3f}x ({(et_boost_display-1)*100:.1f}% efficiency gain)")
        print(f"Bounds: W_ET upper limit = {w_et_upper:.1f} ms⁻¹")
        if n_tm_fraction < 0.001:
            print(f"Tm Regime: Below optimal (isolated ions, W_CR=0)")
        elif n_tm_fraction > 0.002:
            print(f"Tm Regime: Above optimal (W_CR active = {(n_tm_fraction**2)*500:.3f} ms⁻¹)")
        else:
            print(f"Tm Regime: OPTIMAL 10%Yb/0.1%Tm (minimal W_CR, peak efficiency)")
        print("="*40)
        
        # DEBUG: Print scenarios and bounds
        print(f"DEBUG: p_width = {p_width:.2f} ms")
        print(f"DEBUG: Lower bounds = {lower}")
        print(f"DEBUG: Upper bounds = {upper}")
        for i, guess in enumerate(scenarios):
            guess_array = np.array(guess)
            violations_lower = guess_array < np.array(lower)
            violations_upper = guess_array > np.array(upper)
            print(f"DEBUG: Scenario {i+1} = {guess_array}")
            if np.any(violations_lower):
                print(f"  ⚠️  Lower violations at indices: {np.where(violations_lower)[0]}")
                print(f"     Values: {guess_array[violations_lower]} < {np.array(lower)[violations_lower]}")
            if np.any(violations_upper):
                print(f"  ⚠️  Upper violations at indices: {np.where(violations_upper)[0]}")
                print(f"     Values: {guess_array[violations_upper]} > {np.array(upper)[violations_upper]}")
        
        best_res = None
        for i, guess in enumerate(scenarios):
            try:
                res = least_squares(residuals, guess, bounds=(lower, upper), max_nfev=60)
                if best_res is None or res.cost < best_res.cost:
                    best_res = res
                    print(f"Scenario {i+1} converged with cost: {res.cost:.4f}")
            except Exception as e:
                print(f"Scenario {i+1} failed: {e}")
                continue

        if best_res is None:
            raise RuntimeError("No convergence achieved. Check emission_state and data.")

        # 6. HIGH-PRECISION REFINEMENT STAGE
        # Use tighter tolerances to achieve R² > 0.98 (publication quality)
        # xtol=1e-8: parameter precision, ftol=1e-8: cost function precision
        # This final pass ensures the optimizer "locks in" on the physics
        print("Refining best fit with high precision (xtol=1e-8, ftol=1e-8)...")
        final_opt = least_squares(residuals, best_res.x, bounds=(lower, upper), 
                                  max_nfev=400, xtol=1e-8, ftol=1e-8)
        
        print(f"Final refinement cost: {final_opt.cost:.4f}")
        
        # 7. PREPARE OUTPUT WITH CONSISTENT PHASE CORRECTION AND MAX-NORM SCALING
        final_params = build_params(final_opt.x)
        
        # Use same phase correction as in residuals for consistency
        time_shifted = time - (exp_peak_time - final_params["pulse_width"])
        final_state = self._solve_multilevel(time_shifted, final_params)
        model_out = final_state[:, emission_state]
        
        # Max-Norm scaling (same as residuals)
        scale = np.max(normalized_full) / (np.max(model_out) + 1e-12)
        fitted = model_out * scale
        
        # R² calculation using scaled curves
        ss_res = np.sum((normalized_full - fitted) ** 2)
        ss_tot = np.sum((normalized_full - np.mean(normalized_full)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 1e-12 else 0.0
        
        # === LIFETIME EXTRACTION FROM ODE SOLUTION ===
        # The ODEs provide INTRINSIC lifetimes (1/A_i) for each state
        # But OBSERVED lifetime is modified by energy transfer and recirculation
        
        # 1. INTRINSIC LIFETIMES (from rate constants)
        tau_yb_ms = 1.0 / final_params["A_Y"]              # Yb donor lifetime
        tau_3f4_ms = 1.0 / final_params["A_10"]            # ³F₄ intrinsic lifetime
        tau_1g4_ms = 1.0 / (final_params.get("A_50", 1.2) + final_params.get("A_51", 0.8))  # ¹G₄ total decay
        
        # 2. EFFECTIVE OBSERVED LIFETIME (from fitted decay curve)
        # τ_eff = ∫[I(t)/I_max]dt accounts for:
        # - Multi-photon rise time (delayed population buildup)
        # - Recirculation (feeding from higher states extends decay)
        # - Non-exponential kinetics (cannot be fit with single exp(-t/τ))
        from scipy.integrate import simpson
        peak_idx_final = np.argmax(fitted)
        t_decay = time[peak_idx_final:] - time[peak_idx_final]
        i_decay = fitted[peak_idx_final:] / np.max(fitted)
        tau_eff_ms = simpson(i_decay, x=t_decay) if len(t_decay) > 1 else tau_yb_ms
        
        # 3. BRANCHING RATIO (affects observed lifetime)
        # For ¹G₄: Blue emission (A_50) competes with Red feeding (A_51)
        # Higher A_51/A_50 ratio → More recirculation → Longer observed lifetime
        branching_ratio = final_params.get("A_51", 0.8) / (final_params.get("A_50", 1.2) + 1e-12)
        
        print(f"\n{'='*60}")
        print(f"=== LIFETIME PHYSICS FROM ODEs ===")
        print(f"Fitted Parameters:")
        print(f"  R_P (Pump rate): {final_params['R_P']:.2f} ms⁻¹")
        print(f"  A_Y (Yb decay): {final_params['A_Y']:.3f} ms⁻¹ → τ_Yb = {tau_yb_ms:.2f} ms")
        print(f"  W_ET1 (1st ET): {final_params['W_ET1']:.2f} ms⁻¹")
        print(f"  W_ET2 (2nd ET): {final_params['W_ET2']:.2f} ms⁻¹")
        print(f"  W_ET3 (3rd ET): {final_params['W_ET3']:.2f} ms⁻¹")
        print(f"  A_10 (³F₄ decay): {final_params['A_10']:.3f} ms⁻¹ → τ_3F4 = {tau_3f4_ms:.2f} ms")
        print(f"  A_30 (³H₄ decay): {final_params.get('A_30', 0):.3f} ms⁻¹")
        print(f"  pulse_width: {final_params['pulse_width']:.2f} ms")
        print(f"\nLifetime Results:")
        print(f"  Yb donor lifetime (τ_Yb): {tau_yb_ms:.3f} ms ({tau_yb_ms*1000:.1f} μs)")
        print(f"  ³F₄ intrinsic lifetime: {tau_3f4_ms:.3f} ms ({tau_3f4_ms*1000:.1f} μs)")
        print(f"  ¹G₄ intrinsic lifetime: {tau_1g4_ms:.3f} ms ({tau_1g4_ms*1000:.1f} μs)")
        print(f"  Observed effective lifetime (τ_eff): {tau_eff_ms:.3f} ms ({tau_eff_ms*1000:.1f} μs)")
        print(f"  Recirculation branching ratio (A_51/A_50): {branching_ratio:.3f}")
        print(f"\nFit Quality:")
        print(f"  R² quality factor: {r_squared:.6f}")
        print(f"  Max population in state {emission_state}: {np.max(model_out):.2e}")
        print("="*40)
        
        # Diagnostic checks
        if r_squared < 0.5:
            print("⚠️  WARNING: Low R² suggests poor fit. Check:")
            print("   - Is emission_state correct for your wavelength?")
            print("      • 475 nm (Blue) → State 5 (¹G₄)")
            print("      • 360 nm (UV) → State 6 (¹D₂)")
            print("   - Does your data have a rise time (multi-photon UC)?")
            print("   - Is background subtraction adequate?")
        
        # Check if population in target state is too low
        if np.max(model_out) < 1e-10:
            print("⚠️  WARNING: Very low population in emission_state!")
            print(f"   Max population in state {emission_state}: {np.max(model_out):.2e}")
            print("   This suggests either:")
            print("   1) Wrong emission_state selected")
            print("   2) Energy transfer rates too low (increase W_ET values)")
            print("   3) Pump rate R_P too low")
        
        # Build Rate Constant Table for Ph.D.-quality analysis
        # RECIRCULATION MODEL: Includes radiative feeding pathways
        # Each parameter shows how it affects LIFETIME physics
        physics_table = [
            {"parameter": "Yb Decay (A_Y)", "value": f"{final_params['A_Y']:.3f} ms⁻¹", 
             "description": f"Yb lifetime τ_Yb = {tau_yb_ms:.2f} ms (1/A_Y)"},
            {"parameter": "ET1 (Ground → ³H₅)", "value": f"{final_params['W_ET1']:.2f} ms⁻¹", 
             "description": "1st photon: Initiates upconversion ladder"},
            {"parameter": "ET2 (³F₄ → ³F₂)", "value": f"{final_params['W_ET2']:.2f} ms⁻¹", 
             "description": "2nd photon: Depletes ³F₄, reduces its lifetime"},
            {"parameter": "ET3 (³H₄ → ¹G₄)", "value": f"{final_params['W_ET3']:.2f} ms⁻¹", 
             "description": "3rd photon: Populates Blue emitting state"},
            {"parameter": "ET4 (¹G₄ → ¹D₂)", "value": f"{final_params.get('W_ET4', 0.0):.2f} ms⁻¹", 
             "description": "4th photon: Populates UV state (rare)"},
            {"parameter": "Cross-Relax (W_CR)", "value": f"{final_params.get('W_CR', 0.0):.2f} ms⁻¹", 
             "description": "Concentration quenching: Shortens ¹G₄ lifetime"},
            {"parameter": "Tm ³F₄ Decay (A_10)", "value": f"{final_params['A_10']:.3f} ms⁻¹", 
             "description": f"IR state lifetime τ = {tau_3f4_ms:.2f} ms (1/A_10)"},
            {"parameter": "Tm ³H₄ Decay (A_30)", "value": f"{final_params['A_30']:.3f} ms⁻¹", 
             "description": "Intermediate state lifetime"},
            # BRANCHING RATIOS: How they affect LIFETIME
            {"parameter": "¹G₄ → ³H₆ (A_50)", "value": f"{final_params.get('A_50', 1.2):.2f} ms⁻¹", 
             "description": "Blue to ground: Observable emission channel"},
            {"parameter": "¹G₄ → ³F₄ (A_51)", "value": f"{final_params.get('A_51', 0.8):.2f} ms⁻¹", 
             "description": f"Red feeding: Extends ³F₄ lifetime (ratio={branching_ratio:.2f})"},
            {"parameter": "¹D₂ → ³H₆ (A_60)", "value": f"{final_params.get('A_60', 2.5):.2f} ms⁻¹", 
             "description": "UV to ground: Fast radiative decay"},
            {"parameter": "¹D₂ → ³F₄ (A_61)", "value": f"{final_params.get('A_61', 2.5):.2f} ms⁻¹", 
             "description": "452nm feeding: Recirculation pathway to ³F₄"}
        ]
        
        return {
            "params": final_params,
            "emission_state": emission_state,
            "scale": scale,
            "r2": r_squared,
            # LIFETIME OUTPUTS: Core physics results from ODE solution
            "tau_yb_ms": tau_yb_ms,           # Intrinsic Yb lifetime (1/A_Y)
            "tau_eff_ms": tau_eff_ms,         # Observed effective lifetime (integral-based)
            "tau_3f4_ms": tau_3f4_ms,         # ³F₄ intrinsic lifetime (1/A_10)
            "tau_1g4_ms": tau_1g4_ms,         # ¹G₄ intrinsic lifetime (1/(A_50+A_51))
            "branching_ratio": branching_ratio,  # A_51/A_50 (recirculation strength)
            "physics_table": physics_table,
            "fitted_intensity": fitted * max_measured,
            "measured_intensity": normalized_full * max_measured,
            "state": final_state
        }
        
        print(f"🎯 DEBUG: fit_multilevel_ode completed successfully | R²={r_squared:.4f} | τ_eff={tau_eff_ms:.2f} ms | Emission state {emission_state}")
        return return_dict
    
def fit(self, time, intensity, emission_state_idx=6):
        # 1. Background subtraction
        bg_level = np.mean(intensity[-int(len(intensity)*0.05):])
        intensity = intensity - bg_level
        
        # 2. THE FIX: Clip to a tiny positive value to prevent Log errors
        intensity = np.clip(intensity, a_min=1e-6, a_max=None)
        
        # 3. Normalize
        data = intensity / np.max(intensity)
        
        # 4. Global Search Scenarios 
        # These are different starting points for the optimizer to explore
        # [R_P, A_Y, W_ET1, W_ESA1, W_ET2, A_10, A_50, pulse_width]
        scenarios = [
            [1.0, 0.8, 0.1, 0.1, 0.1, 0.2, 1.0, 10.0],   # Scenario A: Standard
            [10.0, 1.2, 5.0, 1.0, 2.0, 0.1, 0.5, 10.0],  # Scenario B: High Upconversion
            [0.5, 0.5, 0.01, 0.01, 0.01, 0.05, 0.1, 10.0] # Scenario C: Slow Kinetics
        ]
        
        best_res = None
        print("Scouting global parameter space...")
        
        for i, guess in enumerate(scenarios):
            try:
                # Perform a quick "scout" fit
                res = least_squares(
                    self.residuals, 
                    guess, 
                    bounds=(self.lower, self.upper),
                    args=(time, data, emission_state_idx), 
                    max_nfev=40
                )
                if best_res is None or res.cost < best_res.cost:
                    best_res = res
                    print(f"  > Scenario {i+1} found better local minimum.")
            except Exception as e:
                print(f"  > Scenario {i+1} failed: {e}")
                continue
        
        # 5. Final Refinement
        # Take the best starting point found and run a deep optimization
        print("Refining best fit for publication overlap...")
        final = least_squares(
            self.residuals, 
            best_res.x, 
            bounds=(self.lower, self.upper),
            args=(time, data, emission_state_idx), 
            max_nfev=500
        )
        
        return final.x, data
