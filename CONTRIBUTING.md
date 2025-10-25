# Contributing to NYC Block Alerts

Thank you for your interest in contributing to NYC Block Alerts!

## Development Setup

1. Fork the repository
2. Clone your fork:
```bash
git clone https://github.com/YOUR_USERNAME/nyc-block-alerts.git
cd nyc-block-alerts
```

3. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Set up environment variables:
```bash
cp config/.env.example .env
# Edit .env with your API keys
```

6. Start services with Docker Compose:
```bash
docker-compose up -d db redis
```

7. Initialize database:
```bash
python backend/db/init_db.py
```

## Running Tests

```bash
pytest tests/
```

For coverage report:
```bash
pytest --cov=backend tests/
```

## Code Style

We use:
- **Black** for code formatting
- **Flake8** for linting
- **MyPy** for type checking

Run before committing:
```bash
black backend/
flake8 backend/
mypy backend/
```

## Making Changes

1. Create a new branch:
```bash
git checkout -b feature/your-feature-name
```

2. Make your changes
3. Add tests for new functionality
4. Run tests and linters
5. Commit with clear messages:
```bash
git commit -m "Add feature: description"
```

6. Push to your fork:
```bash
git push origin feature/your-feature-name
```

7. Open a Pull Request

## Pull Request Guidelines

- Include tests for new features
- Update documentation as needed
- Follow existing code style
- Write clear commit messages
- Reference related issues

## Areas for Contribution

- **Data Sources**: Add support for new NYC Open Data datasets
- **Features**: Implement SMS notifications, mobile app, etc.
- **Performance**: Optimize database queries, caching
- **Testing**: Increase test coverage
- **Documentation**: Improve guides and examples
- **Bug Fixes**: Fix reported issues

## Questions?

Open an issue or reach out to maintainers.

Thank you for contributing!
