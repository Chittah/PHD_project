"""
TM Lifetime Analyzer - Setup Configuration
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="tm_lifetime_analyzer",
    version="1.0.0",
    author="PhD Researcher",
    author_email="researcher@institution.edu",
    description="Lifetime modeling and analysis for Thulium-doped YF3 compounds",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/tm_lifetime_analyzer",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Intended Audience :: Science/Research",
        "Topic :: Scientific/Engineering :: Physics",
        "Development Status :: 4 - Beta",
    ],
    python_requires=">=3.8",
    install_requires=[
        "numpy>=1.20.0",
        "scipy>=1.7.0",
        "pandas>=1.3.0",
        "matplotlib>=3.4.0",
        "openpyxl>=3.0.0",
        "flask>=2.2.0",
    ],
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-cov>=2.12",
            "black>=21.0",
            "flake8>=3.9",
            "sphinx>=4.0",
        ],
    },
    include_package_data=True,
    keywords="lifetime fluorescence YF3 Thulium Ytterbium spectroscopy modeling",
)
