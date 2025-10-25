"""Initialize database with schema."""
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from sqlalchemy import text
from backend.db.database import engine
from dotenv import load_dotenv

load_dotenv()


def init_database():
    """Initialize database by running schema.sql."""
    schema_file = Path(__file__).parent / "schema.sql"

    print(f"Reading schema from: {schema_file}")

    with open(schema_file, 'r') as f:
        schema_sql = f.read()

    print("Executing schema SQL...")

    with engine.connect() as conn:
        # Execute schema in a transaction
        trans = conn.begin()
        try:
            # Split by semicolon and execute each statement
            statements = [s.strip() for s in schema_sql.split(';') if s.strip()]

            for i, statement in enumerate(statements, 1):
                if statement:
                    print(f"Executing statement {i}/{len(statements)}...")
                    conn.execute(text(statement))

            trans.commit()
            print("✅ Database schema initialized successfully!")

        except Exception as e:
            trans.rollback()
            print(f"❌ Error initializing database: {e}")
            raise


if __name__ == "__main__":
    print("Initializing NYC Block Alerts database...")
    init_database()
