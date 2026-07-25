from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class SellingRateMaster(Base):
    __tablename__ = "selling_rate_master"

    id = Column(Integer, primary_key=True, index=True)
    part_code = Column(String(100), nullable=True, index=True)
    fitting_type = Column(String(50), nullable=True, index=True)
    od_01 = Column(Float, nullable=True)
    od_02 = Column(Float, nullable=True)
    operation_type = Column(String(100), nullable=True, index=True)
    selling_rate = Column(Float, nullable=False, default=0.0)
    effective_date = Column(Date, nullable=True)
    source_record_id = Column(Integer, ForeignKey("records.id"), nullable=True)
    status = Column(String(50), default="Active")
    source_file = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class ProductionRateMaster(Base):
    __tablename__ = "production_rate_master"

    id = Column(Integer, primary_key=True, index=True)
    part_code = Column(String(100), nullable=True, index=True)
    fitting_type = Column(String(50), nullable=True, index=True)
    od_01 = Column(Float, nullable=True)
    od_02 = Column(Float, nullable=True)
    operation_type = Column(String(100), nullable=True, index=True)
    production_rate = Column(Float, nullable=False, default=0.0)
    ppe_cost = Column(Float, nullable=False, default=0.0)
    effective_date = Column(Date, nullable=True)
    source_record_id = Column(Integer, ForeignKey("dpr_records.id"), nullable=True)
    status = Column(String(50), default="Active")
    source_file = Column(String(255), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

class CompanySheetRecord(Base):
    __tablename__ = "company_sheet_records"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=True)
    pps_no = Column(String(50), nullable=True, index=True)
    part_code = Column(String(100), nullable=True, index=True)
    fitting_type = Column(String(50), nullable=True)
    od_01 = Column(Float, nullable=True)
    od_02 = Column(Float, nullable=True)
    operation_type = Column(String(100), nullable=True, index=True)
    quantity = Column(Integer, nullable=True, default=0)
    
    # New separate rates
    selling_rate = Column(Float, nullable=True)
    production_rate = Column(Float, nullable=True)
    
    # Metadata
    selling_match_confidence = Column(String(20), nullable=True)
    production_match_confidence = Column(String(20), nullable=True)
    
    source_file = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class RateValidationMismatch(Base):
    __tablename__ = "rate_validation_mismatches"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=True)
    pps_no = Column(String(50), nullable=True)
    part_code = Column(String(100), nullable=True)
    operation_type = Column(String(100), nullable=True)
    expected_rate = Column(Float, nullable=True)
    uploaded_rate = Column(Float, nullable=True)
    difference = Column(Float, nullable=True)
    difference_percentage = Column(Float, nullable=True)
    validation_status = Column(String(20), nullable=True) # Warning, Critical
    source_file = Column(String(255), nullable=True)
    is_resolved = Column(Boolean, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

class ManualReviewTask(Base):
    __tablename__ = "manual_review_tasks"

    id = Column(Integer, primary_key=True, index=True)
    company_sheet_record_id = Column(Integer, ForeignKey("company_sheet_records.id"), nullable=True)
    candidate_selling_rate_id = Column(Integer, ForeignKey("selling_rate_master.id"), nullable=True)
    candidate_production_rate_id = Column(Integer, ForeignKey("production_rate_master.id"), nullable=True)
    selling_confidence_score = Column(String(20), nullable=True)
    production_confidence_score = Column(String(20), nullable=True)
    issue_type = Column(String(100), nullable=True) 
    is_resolved = Column(Boolean, default=False)
    resolved_by = Column(String(50), nullable=True)
    resolution_action = Column(String(100), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    resolved_at = Column(DateTime(timezone=True), nullable=True)

class SystemSettings(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(100), unique=True, nullable=False)
    value = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
