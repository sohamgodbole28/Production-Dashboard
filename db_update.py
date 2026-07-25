from database import engine
from sqlalchemy import text

def update_schema():
    with engine.connect() as conn:
        print("Emptying rate_master...")
        try:
            conn.execute(text("DELETE FROM rate_master"))
        except Exception as e:
            print("Delete error:", e)
            
        print("Adding columns...")
        try:
            conn.execute(text("ALTER TABLE rate_master ADD COLUMN source_production_record_id INTEGER REFERENCES records(id)"))
        except Exception as e:
            print(e)
            
        try:
            conn.execute(text("ALTER TABLE rate_master ADD COLUMN source_dpr_record_id INTEGER REFERENCES dpr_records(id)"))
        except Exception as e:
            print(e)
            
        try:
            conn.execute(text("ALTER TABLE rate_master ADD COLUMN confidence_score VARCHAR(20)"))
        except Exception as e:
            print(e)
            
        conn.commit()

if __name__ == "__main__":
    update_schema()
