from database import SessionLocal
from services.rate_generator import generate_rate_intelligence
from models_new import SellingRateMaster, ProductionRateMaster

def test():
    db = SessionLocal()
    try:
        print("Running rate intelligence generation...")
        generate_rate_intelligence(db)
        
        selling = db.query(SellingRateMaster).count()
        production = db.query(ProductionRateMaster).count()
        
        print(f"Generated {selling} Selling Rates and {production} Production Rates.")
    except Exception as e:
        print(f"Failed: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    test()
