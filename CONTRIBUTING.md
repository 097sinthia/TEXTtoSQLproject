# Contributing to Text2SQL Analytics System

Thank you for your interest in contributing! This document provides guidelines for contributing to the project.

## Development Setup

### 1. Fork and Clone

```bash
git clone <your-fork-url>
cd text2sql-analytics
```

### 2. Create Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

### 3. Install Dependencies

```bash
# Install in development mode
pip install -e ".[dev]"
```

### 4. Setup Pre-commit Hooks (Optional)

```bash
pip install pre-commit
pre-commit install
```

## Development Workflow

### 1. Create a Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

### 2. Make Changes

- Write clean, documented code
- Follow PEP 8 style guidelines
- Add type hints where applicable
- Update docstrings

### 3. Run Tests

```bash
# Run all tests
pytest

# Run specific test category
pytest -m unit
pytest -m integration

# Run with coverage
pytest --cov=src --cov-report=html
```

### 4. Format Code

```bash
# Auto-format with black
black src tests

# Check with flake8
flake8 src tests --max-line-length=100
```

### 5. Commit Changes

```bash
git add .
git commit -m "feat: Add new feature description"
```

**Commit Message Convention:**
- `feat:` New feature
- `fix:` Bug fix
- `docs:` Documentation changes
- `test:` Test additions/changes
- `refactor:` Code refactoring
- `style:` Code style changes
- `chore:` Maintenance tasks

### 6. Push and Create PR

```bash
git push origin feature/your-feature-name
```

Then create a Pull Request on GitHub.

## Code Standards

### Python Style Guide

- Follow PEP 8
- Maximum line length: 100 characters
- Use type hints for function signatures
- Write docstrings for all public functions/classes

### Example Function

```python
def process_query(
    query: str,
    timeout: int = 5
) -> Tuple[List[Dict[str, Any]], float]:
    """
    Process SQL query and return results.
    
    Args:
        query: SQL query string to execute
        timeout: Maximum execution time in seconds
        
    Returns:
        Tuple of (results as list of dicts, execution_time)
        
    Raises:
        QueryExecutionError: If query execution fails
    """
    # Implementation
    pass
```

### Testing Guidelines

1. **Write tests for all new features**
2. **Maintain 80%+ code coverage**
3. **Use descriptive test names**
4. **Use pytest fixtures for setup**
5. **Mock external dependencies**

### Example Test

```python
@pytest.mark.unit
def test_query_validation_blocks_insert():
    """Test that INSERT statements are blocked."""
    validator = QueryValidator()
    query = "INSERT INTO users (name) VALUES ('test')"
    
    is_valid, error = validator.validate(query)
    
    assert is_valid is False
    assert "INSERT" in error
```

## Documentation

### Update Documentation

When adding new features, update:

1. **README.md** - If user-facing changes
2. **Docstrings** - For all new functions/classes
3. **Type hints** - For all function signatures
4. **EVALUATION.md** - If affecting accuracy/performance

### Documentation Style

- Use clear, concise language
- Provide code examples
- Include expected outputs
- Link to related documentation

## Pull Request Process

### Before Submitting

- [ ] All tests pass
- [ ] Code coverage maintained or improved
- [ ] Documentation updated
- [ ] Code formatted with black
- [ ] No linting errors
- [ ] Commits follow convention

### PR Description Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Documentation update
- [ ] Performance improvement

## Testing
How was this tested?

## Checklist
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] Code formatted
- [ ] All tests passing
```

## Reporting Issues

### Bug Reports

Include:
- Description of the bug
- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment details (OS, Python version)
- Error messages/logs

### Feature Requests

Include:
- Description of the feature
- Use case / motivation
- Proposed implementation (optional)
- Examples

## Questions?

Feel free to open an issue for:
- Questions about the codebase
- Clarifications on requirements
- Suggestions for improvements

---

**Thank you for contributing!** 🎉

