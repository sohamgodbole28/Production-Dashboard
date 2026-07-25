from database import engine
from sqlalchemy import text

def add_rollback_columns():
    with engine.connect() as conn:
        print("Adding uploaded_file_id to records...")
        try:
            conn.execute(text("ALTER TABLE records ADD COLUMN uploaded_file_id INTEGER REFERENCES uploaded_files(id) ON DELETE CASCADE"))
        except Exception as e:
            print(e)
            
        print("Adding uploaded_file_id to dpr_records...")
        try:
            conn.execute(text("ALTER TABLE dpr_records ADD COLUMN uploaded_file_id INTEGER REFERENCES uploaded_files(id) ON DELETE CASCADE"))
        except Exception as e:
            print(e)
            
        conn.commit()

if __name__ == "__main__":
    add_rollback_columns()
