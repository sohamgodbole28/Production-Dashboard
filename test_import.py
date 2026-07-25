from database import engine, Base, SessionLocal
from import_excel import import_records_from_excel
from models import Record, User
import models_new
import bcrypt

def test():
    # Drop all tables and recreate to start fresh
    print("Dropping all existing tables...")
    Base.metadata.drop_all(bind=engine)
    
    print("Creating all tables...")
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        # Create default admin user
        print("Seeding default admin user...")
        pwd_hash = bcrypt.hashpw(b"admin123", bcrypt.gensalt()).decode('utf-8')
        admin = User(username="admin", password_hash=pwd_hash, must_change_password=True)
        db.add(admin)
        db.commit()
        print("Admin user seeded successfully.")
        
        # Test excel import
        excel_path = r"F:\Production Dashboard\Sept 2025.xlsx"
        print(f"Importing Excel from {excel_path}...")
        res = import_records_from_excel(db, excel_path)
        print("Import result:", res)
        
        # Count records
        record_count = db.query(Record).count()
        print(f"Total records in DB: {record_count}")
        
        # Fetch a sample record to print
        sample = db.query(Record).first()
        if sample:
            print("Sample record fitting_type:", sample.fitting_type)
            print("Sample record pps_no:", sample.pps_no)
            print("Sample record part_code:", sample.part_code)
            print("Sample record total_amount:", sample.total_amount)
    finally:
        db.close()

if __name__ == '__main__':
    test()
