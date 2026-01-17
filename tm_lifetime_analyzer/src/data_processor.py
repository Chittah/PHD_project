"""
Data Processing Module
Handles experimental data loading, cleaning, and preprocessing
"""

import numpy as np
import pandas as pd
from pathlib import Path
from typing import Tuple, Dict, List, Optional
import json
from dataclasses import asdict
from .lifetime_model import LifetimeParameters


class DataProcessor:
    """
    Processes experimental lifetime data for YF3:Yb,Tm compounds
    
    Features:
    - Load data from CSV, Excel, JSON formats
    - Baseline correction and noise filtering
    - Data normalization
    - Missing value handling
    - Metadata management
    """
    
    def __init__(self):
        """Initialize data processor"""
        self.raw_data = None
        self.processed_data = None
        self.metadata = {}
        
    def load_from_csv(self, filepath: str, time_column: str = 'time',
                     intensity_column: str = 'intensity',
                     skip_rows: int = 0) -> Tuple[np.ndarray, np.ndarray]:
        """
        Load experimental data from CSV file
        
        Parameters:
        -----------
        filepath : str
            Path to CSV file
        time_column : str
            Name of time column
        intensity_column : str
            Name of intensity column
        skip_rows : int
            Number of header rows to skip
            
        Returns:
        --------
        Tuple[np.ndarray, np.ndarray]
            Time and intensity arrays
        """
        try:
            df = pd.read_csv(filepath, skiprows=skip_rows)
            
            if time_column not in df.columns or intensity_column not in df.columns:
                raise ValueError(f"Columns '{time_column}' or '{intensity_column}' not found")
            
            self.raw_data = df
            self.metadata['source_file'] = filepath
            self.metadata['source_format'] = 'CSV'
            
            time = df[time_column].values
            intensity = df[intensity_column].values
            
            return time, intensity
            
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return None, None
    
    def load_from_excel(self, filepath: str, sheet_name: str = 0,
                       time_column: str = 'time',
                       intensity_column: str = 'intensity') -> Tuple[np.ndarray, np.ndarray]:
        """
        Load experimental data from Excel file
        
        Parameters:
        -----------
        filepath : str
            Path to Excel file
        sheet_name : str or int
            Excel sheet name or index
        time_column : str
            Column name for time data
        intensity_column : str
            Column name for intensity data
            
        Returns:
        --------
        Tuple[np.ndarray, np.ndarray]
            Time and intensity arrays
        """
        try:
            df = pd.read_excel(filepath, sheet_name=sheet_name)
            
            if time_column not in df.columns or intensity_column not in df.columns:
                raise ValueError(f"Columns '{time_column}' or '{intensity_column}' not found")
            
            self.raw_data = df
            self.metadata['source_file'] = filepath
            self.metadata['source_format'] = 'Excel'
            
            time = df[time_column].values
            intensity = df[intensity_column].values
            
            return time, intensity
            
        except Exception as e:
            print(f"Error loading Excel file: {e}")
            return None, None
    
    def load_from_json(self, filepath: str) -> Dict:
        """
        Load experimental data and metadata from JSON file
        
        Parameters:
        -----------
        filepath : str
            Path to JSON file
            
        Returns:
        --------
        Dict
            Dictionary containing data and metadata
        """
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
            
            self.metadata = data.get('metadata', {})
            self.metadata['source_file'] = filepath
            self.metadata['source_format'] = 'JSON'
            
            return data
            
        except Exception as e:
            print(f"Error loading JSON: {e}")
            return None
    
    @staticmethod
    def remove_baseline(time: np.ndarray, intensity: np.ndarray,
                       method: str = 'linear') -> np.ndarray:
        """
        Remove baseline from intensity data
        
        Parameters:
        -----------
        time : np.ndarray
            Time array
        intensity : np.ndarray
            Intensity data
        method : str
            Method: 'linear', 'polynomial', or 'minimum'
            
        Returns:
        --------
        np.ndarray
            Baseline-corrected intensity
        """
        if method == 'linear':
            # Linear fit at start and end
            baseline = np.polyfit([time[0], time[-1]], [intensity[0], intensity[-1]], 1)
            baseline_vals = np.polyval(baseline, time)
            
        elif method == 'polynomial':
            # Polynomial fit (order 2)
            baseline_poly = np.polyfit(time, intensity, 2)
            baseline_vals = np.polyval(baseline_poly, time)
            
        elif method == 'minimum':
            # Use minimum value as baseline
            baseline_vals = np.min(intensity) * np.ones_like(intensity)
            
        else:
            raise ValueError(f"Unknown method: {method}")
        
        corrected = intensity - baseline_vals
        return np.maximum(corrected, 0)
    
    @staticmethod
    def smooth_data(intensity: np.ndarray, window_size: int = 5,
                   method: str = 'savitzky_golay') -> np.ndarray:
        """
        Apply smoothing to intensity data
        
        Parameters:
        -----------
        intensity : np.ndarray
            Intensity data
        window_size : int
            Smoothing window size
        method : str
            Method: 'savitzky_golay' or 'moving_average'
            
        Returns:
        --------
        np.ndarray
            Smoothed intensity
        """
        from scipy.signal import savgol_filter
        
        if method == 'savitzky_golay':
            return savgol_filter(intensity, window_size, 2)
        
        elif method == 'moving_average':
            kernel = np.ones(window_size) / window_size
            smoothed = np.convolve(intensity, kernel, mode='same')
            return smoothed
        
        else:
            raise ValueError(f"Unknown smoothing method: {method}")
    
    @staticmethod
    def normalize_data(intensity: np.ndarray, method: str = 'max') -> np.ndarray:
        """
        Normalize intensity data
        
        Parameters:
        -----------
        intensity : np.ndarray
            Intensity data
        method : str
            Method: 'max' (0-1), 'minmax' (0-1), or 'zscore'
            
        Returns:
        --------
        np.ndarray
            Normalized intensity
        """
        if method == 'max':
            return intensity / np.max(intensity)
        
        elif method == 'minmax':
            return (intensity - np.min(intensity)) / (np.max(intensity) - np.min(intensity))
        
        elif method == 'zscore':
            return (intensity - np.mean(intensity)) / np.std(intensity)
        
        else:
            raise ValueError(f"Unknown normalization method: {method}")
    
    @staticmethod
    def remove_outliers(time: np.ndarray, intensity: np.ndarray,
                       threshold: float = 3.0) -> Tuple[np.ndarray, np.ndarray]:
        """
        Remove outliers using z-score method
        
        Parameters:
        -----------
        time : np.ndarray
            Time array
        intensity : np.ndarray
            Intensity data
        threshold : float
            Z-score threshold (default: 3.0)
            
        Returns:
        --------
        Tuple[np.ndarray, np.ndarray]
            Filtered time and intensity arrays
        """
        z_scores = np.abs((intensity - np.mean(intensity)) / np.std(intensity))
        mask = z_scores < threshold
        
        return time[mask], intensity[mask]
    
    def preprocess_data(self, time: np.ndarray, intensity: np.ndarray,
                       baseline_correction: bool = True,
                       smoothing: bool = True,
                       outlier_removal: bool = True,
                       normalization: bool = True) -> Tuple[np.ndarray, np.ndarray]:
        """
        Complete preprocessing pipeline
        
        Parameters:
        -----------
        time : np.ndarray
            Time array
        intensity : np.ndarray
            Intensity data
        baseline_correction : bool
            Apply baseline correction
        smoothing : bool
            Apply smoothing
        outlier_removal : bool
            Remove outliers
        normalization : bool
            Normalize data
            
        Returns:
        --------
        Tuple[np.ndarray, np.ndarray]
            Processed time and intensity arrays
        """
        processed_intensity = intensity.copy()
        processed_time = time.copy()
        
        # Remove outliers first
        if outlier_removal:
            processed_time, processed_intensity = self.remove_outliers(
                processed_time, processed_intensity
            )
        
        # Baseline correction
        if baseline_correction:
            processed_intensity = self.remove_baseline(processed_time, processed_intensity)
        
        # Smoothing
        if smoothing:
            processed_intensity = self.smooth_data(processed_intensity)
        
        # Normalization
        if normalization:
            processed_intensity = self.normalize_data(processed_intensity)
        
        self.processed_data = pd.DataFrame({
            'time': processed_time,
            'intensity': processed_intensity
        })
        
        return processed_time, processed_intensity
    
    def save_processed_data(self, filepath: str, format: str = 'csv'):
        """
        Save processed data to file
        
        Parameters:
        -----------
        filepath : str
            Output file path
        format : str
            Format: 'csv' or 'excel'
        """
        if self.processed_data is None:
            print("No processed data to save")
            return
        
        if format == 'csv':
            self.processed_data.to_csv(filepath, index=False)
        elif format == 'excel':
            self.processed_data.to_excel(filepath, index=False)
        else:
            print(f"Unsupported format: {format}")
    
    def save_results(self, parameters_list: List[LifetimeParameters],
                    filepath: str, format: str = 'json'):
        """
        Save fitting results
        
        Parameters:
        -----------
        parameters_list : List[LifetimeParameters]
            List of fitted parameters
        filepath : str
            Output file path
        format : str
            Format: 'json' or 'csv'
        """
        if format == 'json':
            data = {
                'metadata': self.metadata,
                'results': [asdict(p) for p in parameters_list]
            }
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2)
                
        elif format == 'csv':
            df = pd.DataFrame([asdict(p) for p in parameters_list])
            df.to_csv(filepath, index=False)
        
        print(f"Results saved to {filepath}")
