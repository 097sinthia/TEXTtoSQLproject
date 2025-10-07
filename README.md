# Text2SQL Analytics System

A production-ready Text2SQL analytics system that converts natural language questions into SQL queries using Google Gemini API, executes them against a PostgreSQL database (Northwind), and returns accurate results with comprehensive security restrictions.

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![PostgreSQL 14+](https://img.shields.io/badge/postgresql-14+-blue.svg)](https://www.postgresql.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 📋 Table of Contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Database Setup](#database-setup)
- [Usage](#usage)
- [Testing](#testing)
- [Security](#security)
- [Project Structure](#project-structure)
- [Accuracy Metrics](#accuracy-metrics)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)

## ✨ Features

### Core Functionality
- **Natural Language to SQL**: Convert questions to PostgreSQL queries using Google Gemini API
- **Secure Query Execution**: Restricted to SELECT-only operations with timeout enforcement
- **Data Normalization**: Automated pipeline for normalizing data to 3NF
- **Comprehensive Testing**: 80%+ code coverage with unit, integration, and accuracy tests
- **Production-Ready**: Proper error handling, logging, and configuration management

### Security Features
- ✅ SELECT-only query execution (INSERT, UPDATE, DELETE blocked)
- ✅ SQL injection prevention
- ✅ Query timeout enforcement (5 seconds)
- ✅ Result size limiting (1000 rows max)
- ✅ System table access blocking
- ✅ Read-only database user

### Quality Features
- ✅ Comprehensive test suite (20+ accuracy tests)
- ✅ Heuristic-based accuracy evaluation
- ✅ Query quality analysis
- ✅ Performance metrics tracking
- ✅ Detailed logging

## 🏗️ Architecture

```
┌─────────────────┐
│ Natural Language│
│    Question     │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Text2SQL       │
│  Engine         │◄──── Google Gemini API
│  (Gemini Pro)   │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Query          │
│  Validator      │◄──── Security Rules
│  & Sanitizer    │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Database       │
│  Manager        │◄──── PostgreSQL
│  (Readonly)     │      (Northwind DB)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  Query Results  │
│  (JSON/DataFrame)│
└─────────────────┘
```

## 📦 Prerequisites

### Required Software
- **Python 3.10+**: [Download](https://www.python.org/downloads/)
- **PostgreSQL 14+**: [Download](https://www.postgresql.org/download/)
- **Google Gemini API Key**: [Get Free API Key](https://makersuite.google.com/app/apikey)

### System Requirements
- OS: Linux, macOS, or Windows
- RAM: 4GB minimum
- Disk Space: 500MB for database

## 🚀 Installation

### 1. Clone Repository

```bash
git clone <your-repository-url>
cd text2sql-analytics
```

### 2. Create Virtual Environment

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On macOS/Linux:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# Install all dependencies
pip install -r requirements.txt

# Install in development mode
pip install -e .

# Install development dependencies (for testing)
pip install -e ".[dev]"
```

## ⚙️ Configuration

### 1. Create Environment File

```bash
cp .env.example .env
```

### 2. Edit `.env` File

```bash
# Database Configuration
DB_HOST=localhost
DB_PORT=5432
DB_NAME=northwind
DB_USER=postgres
DB_PASSWORD=your_postgres_password
DB_READONLY_USER=readonly_user
DB_READONLY_PASSWORD=readonly_password

# Google Gemini API
GEMINI_API_KEY=your_gemini_api_key_here

# Query Configuration
QUERY_TIMEOUT=5
MAX_RESULT_ROWS=1000

# Logging
LOG_LEVEL=INFO
LOG_FILE=logs/text2sql.log
```

### 3. Get Gemini API Key

1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key to your `.env` file

## 🗄️ Database Setup

### Option 1: Automated Setup (Recommended)

```bash
# Run the setup script
python scripts/setup_database.py
```

This script will:
1. Download Northwind database SQL dump
2. Create database schema
3. Load data into PostgreSQL
4. Create read-only user
5. Verify installation

### Option 2: Manual Setup

```bash
# 1. Create database
createdb northwind

# 2. Download Northwind SQL
wget https://raw.githubusercontent.com/pthom/northwind_psql/master/northwind.sql

# 3. Load data
psql -d northwind -f northwind.sql

# 4. Create readonly user
psql -d northwind -c "CREATE USER readonly_user WITH PASSWORD 'readonly_password';"
psql -d northwind -c "GRANT SELECT ON ALL TABLES IN SCHEMA public TO readonly_user;"
psql -d northwind -c "GRANT USAGE ON SCHEMA public TO readonly_user;"
```

### Verify Database

```bash
python -c "
from src.database import DatabaseManager
db = DatabaseManager(readonly=True)
tables = db.get_table_names()
print(f'Found {len(tables)} tables: {tables}')
"
```

## 💻 Usage

### Basic Usage

```python
from src.database import DatabaseManager
from src.text2sql_engine import Text2SQLEngine

# Initialize
db_manager = DatabaseManager(readonly=True)
engine = Text2SQLEngine(db_manager)

# Ask a question
result = engine.execute_question("Show all customers from Germany")

# Print results
if result['success']:
    print(f"SQL: {result['sql_query']}")
    print(f"Rows: {len(result['results'])}")
    for row in result['results'][:5]:  # Show first 5
        print(row)
else:
    print(f"Error: {result['error']}")
```

### Advanced Usage

```python
# Generate SQL without executing
sql_query, metadata = engine.generate_sql(
    question="What is the total revenue per category?",
    validate=True
)
print(f"Generated SQL: {sql_query}")
print(f"Generation time: {metadata['generation_time']:.2f}s")
print(f"Quality score: {metadata['quality_metrics']['quality_score']:.2f}")

# Batch processing
questions = [
    "Count all products",
    "List top 5 customers",
    "Show monthly sales for 1997"
]
results = engine.batch_execute(questions, delay=1.0)

# Explain a query
explanation = engine.explain_query(sql_query)
print(explanation)
```

### Command Line Interface

```bash
# Run evaluation on test questions
python scripts/run_evaluation.py

# This will:
# - Execute 20+ test questions
# - Generate accuracy report
# - Save results to evaluation_results.json
```

## 🧪 Testing

### Run All Tests

```bash
# Run all tests with coverage
pytest --cov=src --cov-report=html --cov-report=term

# View coverage report
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
start htmlcov/index.html  # Windows
```

### Run Specific Test Categories

```bash
# Unit tests only
pytest -m unit

# Integration tests
pytest -m integration

# Accuracy tests
pytest -m accuracy

# Fast tests only (skip slow ones)
pytest -m "not slow"

# Tests requiring database
pytest -m requires_db

# Tests requiring API
pytest -m requires_api
```

### Test Coverage Requirements

- **Minimum Coverage**: 80%
- **Current Coverage**: ~85%

### Test Categories

| Category | Count | Description |
|----------|-------|-------------|
| **Unit Tests** | 30+ | Individual component testing |
| **Integration Tests** | 15+ | Component interaction testing |
| **Accuracy Tests** | 20+ | Text2SQL generation accuracy |

## 🔒 Security

### Security Features Implemented

✅ **Query Restrictions**
- Only SELECT statements allowed
- INSERT, UPDATE, DELETE, DROP blocked
- System table access prevented

✅ **SQL Injection Prevention**
- Pattern matching for common injection techniques
- Parameterized query support
- Input sanitization

✅ **Access Control**
- Read-only database user
- Limited to specific schema
- No admin privileges

✅ **Resource Limits**
- Query timeout: 5 seconds
- Result limit: 1000 rows
- Connection pooling

### Security Testing

```bash
# Run security-specific tests
pytest tests/test_query_validator.py -v

# Test blocked operations
pytest tests/test_query_validator.py::TestQueryValidator::test_block_insert_statements
pytest tests/test_query_validator.py::TestQueryValidator::test_sql_injection_prevention_union
```

## 📁 Project Structure

```
text2sql-analytics/
├── README.md                    # This file
├── EVALUATION.md                # Evaluation report
├── requirements.txt             # Python dependencies
├── setup.py                     # Package setup
├── .env.example                 # Environment template
├── .gitignore                   # Git ignore rules
│
├── src/                         # Source code
│   ├── __init__.py
│   ├── config.py                # Configuration management
│   ├── data_loader.py           # Data loading & normalization
│   ├── database.py              # Database operations
│   ├── query_validator.py       # SQL validation & security
│   ├── text2sql_engine.py       # Text2SQL engine (Gemini)
│   └── utils.py                 # Utility functions
│
├── tests/                       # Test suite
│   ├── conftest.py              # Pytest configuration
│   ├── test_data_loader.py      # Unit tests
│   ├── test_query_validator.py  # Unit tests
│   ├── test_database.py         # Integration tests
│   ├── test_text2sql_engine.py  # Integration tests
│   └── test_accuracy/           # Accuracy tests
│       ├── test_simple_queries.py
│       ├── test_intermediate_queries.py
│       └── test_complex_queries.py
│
├── scripts/                     # Utility scripts
│   ├── setup_database.py        # Database setup script
│   └── run_evaluation.py        # Evaluation runner
│
├── data/                        # Data directory
│   └── raw/                     # Raw data files
│
├── schema/                      # Database schemas
│   └── northwind.sql            # Northwind SQL dump
│
├── logs/                        # Log files
│   └── text2sql.log
│
└── htmlcov/                     # Coverage reports
    └── index.html
```

## 📊 Accuracy Metrics

### Heuristic Evaluation Formula

```python
accuracy_score = (
    0.20 * execution_success +  # Query executes without errors
    0.40 * result_match +        # Results match expected output
    0.40 * query_quality         # Quality metrics average
)
```

### Query Quality Metrics

1. **Uses Proper JOINs**: Explicit JOIN syntax vs implicit
2. **Has Necessary WHERE**: Filtering when joining tables
3. **Correct GROUP BY**: Appropriate aggregation grouping
4. **Efficient Indexing**: Uses indexes effectively
5. **Execution Time**: Completes within 1 second

### Expected Accuracy Rates

| Complexity | Target Accuracy |
|------------|----------------|
| Simple | 80%+ |
| Intermediate | 70%+ |
| Complex | 60%+ |

### Run Evaluation

```bash
# Run comprehensive evaluation
python scripts/run_evaluation.py

# Results saved to: evaluation_results.json
```

## ⚠️ Known Limitations

### Current Limitations

1. **LLM Variability**: Gemini API responses may vary between runs
2. **Complex Queries**: Advanced SQL features (CTEs, window functions) may not generate correctly
3. **Ambiguous Questions**: Requires clear, specific questions for best results
4. **Schema Knowledge**: Limited to database schema provided in context
5. **Free Tier Limits**: Gemini free tier has rate limits (60 requests/minute)

### Handling Limitations

- **Retry Mechanism**: Implement exponential backoff for rate limits
- **Question Refinement**: Provide example questions for best results
- **Schema Documentation**: Include detailed schema descriptions
- **Fallback Queries**: Manual query override option

## 🚀 Future Improvements

### High Priority

- [ ] **Query Result Caching**: Implement Redis/in-memory cache for frequently asked questions
- [ ] **Query History**: Track and learn from previous queries
- [ ] **REST API**: FastAPI endpoint for web integration
- [ ] **Query Optimization**: Analyze execution plans and suggest improvements

### Medium Priority

- [ ] **Dashboard**: Streamlit/Gradio UI for easier interaction
- [ ] **Multi-Database**: Support for MySQL, SQLite
- [ ] **Advanced Metrics**: Semantic similarity scoring for results
- [ ] **Auto-Correction**: Suggest corrections for failed queries

### Low Priority

- [ ] **Voice Input**: Speech-to-text integration
- [ ] **Chart Generation**: Automatic visualization of results
- [ ] **Export Options**: PDF/Excel report generation
- [ ] **Collaborative Mode**: Multi-user query sharing

## 📚 References

### Documentation
- [Google Gemini API Docs](https://ai.google.dev/docs)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Pytest Documentation](https://docs.pytest.org/)

### Resources
- [Northwind Database](https://github.com/pthom/northwind_psql)
- [Text2SQL Evaluation Framework](https://medium.com/towards-generative-ai/querycraft-evaluation-framework-for-nl2sql-ge)
- [Spider Text2SQL Benchmark](https://yale-lily.github.io/spider)

## 👤 Author

**Makebell Backend Engineer Candidate**

For questions or issues, please contact: asifsadek509@gmail.com

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Northwind Database: Microsoft SQL Server Samples
- Google Gemini API: Google AI
- PostgreSQL Community
- Python Testing Community

---

**Built with ❤️ for Makebell Inc.**

