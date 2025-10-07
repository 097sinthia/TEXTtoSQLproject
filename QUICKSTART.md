# Quick Start Guide - Text2SQL Analytics System

Get up and running in 5 minutes!

## Prerequisites Check

Before starting, ensure you have:
- ✅ Python 3.10 or higher installed
- ✅ PostgreSQL 14+ installed and running
- ✅ Google Gemini API key ([Get it here](https://makersuite.google.com/app/apikey))

## Step-by-Step Setup

### 1. Install Dependencies (1 minute)

```bash
cd text2sql-analytics

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment (1 minute)

Create a `.env` file:

```bash
# Copy template
cat > .env << 'EOF'
DB_HOST=localhost
DB_PORT=5432
DB_NAME=northwind
DB_USER=postgres
DB_PASSWORD=your_password
DB_READONLY_USER=readonly_user
DB_READONLY_PASSWORD=readonly_pass

GEMINI_API_KEY=your_gemini_api_key

QUERY_TIMEOUT=5
MAX_RESULT_ROWS=1000
LOG_LEVEL=INFO
LOG_FILE=logs/text2sql.log
EOF
```

**Important**: Replace `your_password` and `your_gemini_api_key` with actual values!

### 3. Setup Database (2 minutes)

```bash
# Option A: Using the setup script (recommended)
python scripts/setup_database.py

# Option B: Using Docker
docker-compose up -d
sleep 5
python scripts/setup_database.py
```

### 4. Verify Installation (30 seconds)

```bash
# Run a quick test
python -c "
from src.database import DatabaseManager
db = DatabaseManager(readonly=True)
tables = db.get_table_names()
print(f'✓ Success! Found {len(tables)} tables')
db.close()
"
```

### 5. Try It Out! (30 seconds)

```bash
# Run example script
python example.py
```

## Your First Query

Create a file `my_first_query.py`:

```python
from src.database import DatabaseManager
from src.text2sql_engine import Text2SQLEngine

# Initialize
db = DatabaseManager(readonly=True)
engine = Text2SQLEngine(db)

# Ask a question
result = engine.execute_question("How many products are there?")

if result['success']:
    print(f"SQL: {result['sql_query']}")
    print(f"Result: {result['results']}")
else:
    print(f"Error: {result['error']}")

db.close()
```

Run it:
```bash
python my_first_query.py
```

## Common Issues

### Issue: "Database connection failed"

**Solution**: Check PostgreSQL is running and credentials are correct
```bash
psql -U postgres -d northwind -c "SELECT 1"
```

### Issue: "GEMINI_API_KEY is required"

**Solution**: Verify `.env` file has the correct API key
```bash
grep GEMINI_API_KEY .env
```

### Issue: "No tables found"

**Solution**: Run database setup again
```bash
python scripts/setup_database.py
```

## Running Tests

```bash
# Quick test
pytest tests/test_query_validator.py -v

# Full test suite (requires DB and API)
pytest --cov=src --cov-report=term

# Unit tests only (fast)
pytest -m unit
```

## Next Steps

1. **Read the full README**: `README.md`
2. **Try accuracy tests**: `pytest tests/test_accuracy/ -v`
3. **Run evaluation**: `python scripts/run_evaluation.py`
4. **Explore examples**: Check `example.py` for more usage patterns

## Useful Commands

```bash
# Using Makefile (if you have make installed)
make install      # Install dependencies
make setup        # Setup database
make test         # Run tests
make coverage     # Run tests with coverage
make run          # Run example
make clean        # Clean up

# Without make
pip install -r requirements.txt
python scripts/setup_database.py
pytest
python example.py
```

## Getting Help

- 📖 **Full Documentation**: See `README.md`
- 🐛 **Issues**: Check `EVALUATION.md` for known issues
- 💬 **Questions**: Contact asifsadek509@gmail.com

## Architecture Overview

```
Your Question → Gemini API → SQL Generator → Validator → PostgreSQL → Results
```

**Security**: All queries are validated and only SELECT operations are allowed.

**Performance**: Queries timeout after 5 seconds, max 1000 rows returned.

## Success Checklist

- [ ] Dependencies installed
- [ ] `.env` file configured
- [ ] Database setup completed
- [ ] Example script runs successfully
- [ ] Tests pass (at least unit tests)

If all checkboxes are ✅, you're ready to go!

---

**Happy Querying!** 🚀

For detailed documentation, see `README.md`

