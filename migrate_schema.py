import os
from sqlalchemy import text
from database import engine
from models import Base as ModelsBase
from models_new import Base as ModelsNewBase

def migrate():
    with engine.connect() as conn:
        try:
            conn.execute(text("ALTER TABLE records ADD COLUMN operation_type VARCHAR(100)"))
            print("Added operation_type to records")
        except Exception as e:
            print(f"Skipping records alter: {e}")
            
        try:
            conn.execute(text("ALTER TABLE dpr_records ADD COLUMN operation_type VARCHAR(100)"))
            print("Added operation_type to dpr_records")
        except Exception as e:
            print(f"Skipping dpr_records alter: {e}")
            
        # 2. Drop old tables
        tables_to_drop = [
            "rate_validation_mismatches", 
            "manual_review_tasks",
            "company_sheet_records", 
            "rate_master", 
            "selling_rate_master",
            "production_rate_master"
        ]
        
        for table in tables_to_drop:
            try:
                conn.execute(text(f"DROP TABLE IF EXISTS {table} CASCADE"))
                print(f"Dropped {table}")
            except Exception as e:
                print(f"Error dropping {table}: {e}")
                
        conn.commit()
    
    # 3. Recreate the schema
    print("Creating tables via SQLAlchemy...")
    ModelsBase.metadata.create_all(bind=engine)
    ModelsNewBase.metadata.create_all(bind=engine)
    print("Done")

if __name__ == "__main__":
    migrate()
