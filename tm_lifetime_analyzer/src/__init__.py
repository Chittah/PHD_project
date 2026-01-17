"""
TM Lifetime Analyzer - A software package for modeling Tm lifetime in YF3 co-doped with Yb and Tm
"""

__version__ = "1.0.0"
__author__ = "PhD Researcher"
__description__ = "Lifetime modeling and analysis for Thulium-doped compounds"

from .lifetime_model import LifetimeModel
from .data_processor import DataProcessor
from .optimizer import ParameterOptimizer

__all__ = ['LifetimeModel', 'DataProcessor', 'ParameterOptimizer']
