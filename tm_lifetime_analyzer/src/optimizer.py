"""
Parameter Optimization Module
Optimizes lifetime modeling parameters across different doping concentrations
"""

import numpy as np
from scipy.optimize import minimize, differential_evolution
from scipy.interpolate import interp1d
from typing import Dict, List, Tuple, Optional
import warnings
from .lifetime_model import LifetimeModel, LifetimeParameters


class ParameterOptimizer:
    """
    Optimizes lifetime model parameters across different doping compositions
    
    Features:
    - Global parameter optimization
    - Doping concentration relationship modeling
    - Cross-validation and sensitivity analysis
    - Predictive modeling for unknown concentrations
    """
    
    def __init__(self, model: Optional[LifetimeModel] = None):
        """
        Initialize optimizer
        
        Parameters:
        -----------
        model : LifetimeModel, optional
            Lifetime model instance
        """
        self.model = model or LifetimeModel()
        self.optimization_history = []
        self.fitted_parameters = []
        
    def optimize_single_sample(self, time: np.ndarray, intensity: np.ndarray,
                              doping_yb: float, doping_tm: float,
                              model_type: str = 'bi_exponential_decay') -> LifetimeParameters:
        """
        Optimize parameters for a single sample
        
        Parameters:
        -----------
        time : np.ndarray
            Experimental time data
        intensity : np.ndarray
            Experimental intensity data
        doping_yb : float
            Yb doping percentage
        doping_tm : float
            Tm doping percentage
        model_type : str
            'bi_exponential_decay' or 'with_rise_time'
            
        Returns:
        --------
        LifetimeParameters
            Optimized parameters
        """
        intensity_norm = intensity / np.max(intensity)
        
        if model_type == 'bi_exponential_decay':
            params = self.model.fit_bi_exponential(time, intensity, doping_yb, doping_tm)
        elif model_type == 'with_rise_time':
            params = self.model.fit_with_rise_time(time, intensity, doping_yb, doping_tm)
        else:
            raise ValueError(f"Unknown model type: {model_type}")
        
        if params:
            self.fitted_parameters.append(params)
            self.optimization_history.append({
                'doping_yb': doping_yb,
                'doping_tm': doping_tm,
                'parameters': params
            })
        
        return params
    
    def optimize_batch(self, data_dict: Dict, model_type: str = 'bi_exponential_decay') -> List[LifetimeParameters]:
        """
        Optimize parameters for multiple samples
        
        Parameters:
        -----------
        data_dict : Dict
            Dictionary with structure:
            {
                'doping_yb_1': {'time': array, 'intensity': array, 'doping_yb': x, 'doping_tm': y},
                ...
            }
        model_type : str
            Fitting model type
            
        Returns:
        --------
        List[LifetimeParameters]
            List of fitted parameters
        """
        results = []
        
        for sample_name, data in data_dict.items():
            try:
                params = self.optimize_single_sample(
                    data['time'],
                    data['intensity'],
                    data['doping_yb'],
                    data['doping_tm'],
                    model_type=model_type
                )
                results.append(params)
            except Exception as e:
                warnings.warn(f"Failed to optimize {sample_name}: {e}")
                continue
        
        return results
    
    def estimate_parameter_trend(self, parameter_name: str = 'tau_decay') -> Dict:
        """
        Estimate how parameters vary with doping concentration
        
        Parameters:
        -----------
        parameter_name : str
            Parameter to analyze ('tau_decay', 'tau_rise', 'amplitude_decay')
            
        Returns:
        --------
        Dict
            Trend analysis results
        """
        if not self.fitted_parameters:
            return None
        
        # Extract doping ratios and parameter values
        yb_tm_ratios = [p.yb_tm_ratio for p in self.fitted_parameters]
        param_values = getattr(self.fitted_parameters, parameter_name)
        
        # Sort by ratio
        sorted_data = sorted(zip(yb_tm_ratios, param_values))
        ratios, values = zip(*sorted_data)
        
        # Fit polynomial trend
        coeffs = np.polyfit(ratios, values, 2)
        trend_poly = np.poly1d(coeffs)
        
        # Calculate trend quality
        trend_fit = trend_poly(ratios)
        ss_res = np.sum((np.array(values) - trend_fit)**2)
        ss_tot = np.sum((np.array(values) - np.mean(values))**2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        return {
            'parameter': parameter_name,
            'ratio_values': ratios,
            'parameter_values': values,
            'trend_function': trend_poly,
            'coefficients': coeffs,
            'r_squared': r_squared
        }
    
    def predict_lifetime(self, yb_tm_ratio: float, parameter_name: str = 'tau_decay') -> Optional[float]:
        """
        Predict lifetime for unknown doping composition using fitted trend
        
        Parameters:
        -----------
        yb_tm_ratio : float
            Yb/Tm doping ratio to predict for
        parameter_name : str
            Parameter to predict
            
        Returns:
        --------
        float
            Predicted parameter value
        """
        trend = self.estimate_parameter_trend(parameter_name)
        
        if trend is None:
            return None
        
        # Evaluate trend function at new ratio
        predicted_value = trend['trend_function'](yb_tm_ratio)
        
        return predicted_value
    
    def sensitivity_analysis(self, base_params: LifetimeParameters,
                            parameter: str, variation_percent: float = 10.0) -> Dict:
        """
        Analyze sensitivity to parameter variations
        
        Parameters:
        -----------
        base_params : LifetimeParameters
            Base parameters
        parameter : str
            Parameter to vary
        variation_percent : float
            Variation as percentage of base value
            
        Returns:
        --------
        Dict
            Sensitivity analysis results
        """
        base_value = getattr(base_params, parameter)
        
        variation = base_value * (variation_percent / 100)
        values = np.linspace(base_value - variation, base_value + variation, 10)
        
        results = {
            'parameter': parameter,
            'base_value': base_value,
            'variation_range': (values[0], values[-1]),
            'sensitivity_data': []
        }
        
        for value in values:
            # Calculate impact on average lifetime
            temp_params = base_params.__dict__.copy()
            setattr(base_params, parameter, value)
            avg_lifetime = self.model.calculate_average_lifetime(base_params)
            
            results['sensitivity_data'].append({
                'parameter_value': value,
                'average_lifetime': avg_lifetime
            })
        
        # Restore original value
        setattr(base_params, parameter, base_value)
        
        return results
    
    def global_optimization(self, time_series: List[np.ndarray],
                          intensity_series: List[np.ndarray],
                          doping_yb_values: List[float],
                          doping_tm_values: List[float]) -> Dict:
        """
        Global optimization across all samples using differential evolution
        
        Parameters:
        -----------
        time_series : List[np.ndarray]
            List of time arrays
        intensity_series : List[np.ndarray]
            List of intensity arrays
        doping_yb_values : List[float]
            List of Yb doping percentages
        doping_tm_values : List[float]
            List of Tm doping percentages
            
        Returns:
        --------
        Dict
            Global optimization results
        """
        
        def objective_function(global_params):
            """Objective function for optimization"""
            total_error = 0
            
            for time, intensity, yb, tm in zip(time_series, intensity_series,
                                              doping_yb_values, doping_tm_values):
                intensity_norm = intensity / np.max(intensity)
                
                # Extract and apply parameters
                tau_decay = global_params[0]
                tau_rise = global_params[1] if len(global_params) > 1 else 0
                A_decay = global_params[2] if len(global_params) > 2 else 1.0
                
                # Calculate predictions
                if tau_rise > 0:
                    predictions = self.model.bi_exponential_with_rise(
                        time, tau_rise, tau_decay, 0.3, A_decay
                    )
                else:
                    predictions = self.model.bi_exponential_decay(
                        time, tau_decay, tau_decay*0.1, A_decay, 0.1
                    )
                
                # Calculate residuals
                error = np.sum((intensity_norm - predictions)**2)
                total_error += error
            
            return total_error
        
        # Run global optimization
        bounds = [(1, 10000), (0.1, 5000), (0.1, 1.0)]
        result = differential_evolution(objective_function, bounds, seed=42, maxiter=500)
        
        return {
            'success': result.success,
            'optimal_params': result.x,
            'final_error': result.fun,
            'iterations': result.nit
        }
    
    def cross_validate(self, all_data: Dict, n_folds: int = 5) -> Dict:
        """
        Perform k-fold cross-validation
        
        Parameters:
        -----------
        all_data : Dict
            Complete dataset
        n_folds : int
            Number of folds
            
        Returns:
        --------
        Dict
            Cross-validation results
        """
        sample_names = list(all_data.keys())
        fold_size = len(sample_names) // n_folds
        
        cv_results = {
            'fold_errors': [],
            'mean_error': 0,
            'std_error': 0,
            'fold_details': []
        }
        
        for fold in range(n_folds):
            # Create train/test split
            test_indices = list(range(fold * fold_size, (fold + 1) * fold_size))
            train_indices = [i for i in range(len(sample_names)) if i not in test_indices]
            
            train_data = {sample_names[i]: all_data[sample_names[i]] for i in train_indices}
            test_data = {sample_names[i]: all_data[sample_names[i]] for i in test_indices}
            
            # Fit on training data
            self.optimize_batch(train_data)
            
            # Evaluate on test data
            fold_errors = []
            for sample_name, data in test_data.items():
                try:
                    params = self.optimize_single_sample(
                        data['time'],
                        data['intensity'],
                        data['doping_yb'],
                        data['doping_tm']
                    )
                    fold_errors.append(1 - params.quality_factor)
                except:
                    continue
            
            mean_fold_error = np.mean(fold_errors) if fold_errors else np.inf
            cv_results['fold_errors'].append(mean_fold_error)
            cv_results['fold_details'].append({
                'fold': fold,
                'error': mean_fold_error,
                'n_test_samples': len(test_data)
            })
        
        cv_results['mean_error'] = np.mean(cv_results['fold_errors'])
        cv_results['std_error'] = np.std(cv_results['fold_errors'])
        
        return cv_results
