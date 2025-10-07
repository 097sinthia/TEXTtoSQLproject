from setuptools import setup, find_packages

setup(
    name="text2sql-analytics",
    version="1.0.0",
    description="Production-ready Text2SQL Analytics System with PostgreSQL",
    author="Makebell Backend Engineer Candidate",
    python_requires=">=3.10",
    packages=find_packages(),
    install_requires=[
        "python-dotenv>=1.0.0",
        "psycopg2-binary>=2.9.9",
        "SQLAlchemy>=2.0.23",
        "pandas>=2.1.3",
        "openpyxl>=3.1.2",
        "google-generativeai>=0.3.1",
        "requests>=2.31.0",
        "colorama>=0.4.6",
        "tabulate>=0.9.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.3",
            "pytest-cov>=4.1.0",
            "pytest-asyncio>=0.21.1",
            "pytest-timeout>=2.2.0",
            "black>=23.11.0",
            "flake8>=6.1.0",
            "mypy>=1.7.1",
        ]
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
)

