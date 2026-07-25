from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.sql import func
from database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    must_change_password = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class Record(Base):
    __tablename__ = "records"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    shift = Column(Integer, nullable=False)
    fitting_type = Column(String(50), nullable=False, index=True)
    pps_no = Column(String(50), nullable=False, index=True)
    part_code = Column(String(100), nullable=False, index=True)
    operation_type = Column(String(100), nullable=True, index=True)
    od_01 = Column(Float, nullable=True)
    od_02 = Column(Float, nullable=True)
    noms = Column(String(50), nullable=True)
    produce_qty = Column(Integer, nullable=False, default=0)
    ok_qty = Column(Integer, nullable=False, default=0)
    rej_qty = Column(Integer, nullable=False, default=0)
    grit = Column(String(50), nullable=True)
    machine_method = Column(String(100), nullable=True)
    operator_name = Column(String(100), nullable=True)
    remarks = Column(Text, nullable=True)
    rate = Column(Float, nullable=False, default=0.0)
    amount = Column(Float, nullable=False, default=0.0)
    no_of_loads = Column(Float, nullable=False, default=0.0)
    load_amount = Column(Float, nullable=False, default=0.0)
    total_amount = Column(Float, nullable=False, default=0.0)
    extra_rate = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    uploaded_file_id = Column(Integer, ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=True)

class DPRRecord(Base):
    __tablename__ = "dpr_records"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(Date, nullable=False, index=True)
    shift = Column(Integer, nullable=False)
    fitting_type = Column(String(50), nullable=False, index=True)
    part_code = Column(String(100), nullable=False, index=True)
    operation_type = Column(String(100), nullable=True, index=True)
    od_01 = Column(Float, nullable=True)
    od_02 = Column(Float, nullable=True)
    noms = Column(String(50), nullable=True)
    produce_qty = Column(Integer, nullable=False, default=0)
    ok_qty = Column(Integer, nullable=False, default=0)
    rej_qty = Column(Integer, nullable=False, default=0)
    grit = Column(String(50), nullable=True)
    resource_code = Column(String(100), nullable=True)
    process_name = Column(String(100), nullable=True)
    operator_name = Column(String(100), nullable=True)
    efficiency = Column(Float, nullable=True)
    remarks = Column(Text, nullable=True)
    new_pc_rate = Column(Float, nullable=False, default=0.0)
    total_new_pc_rate = Column(Float, nullable=False, default=0.0)
    safety_ppe_cost_pc = Column(Float, nullable=False, default=0.0)
    total_safety_ppe_cost_deduction = Column(Float, nullable=False, default=0.0)
    power_cut = Column(Float, nullable=False, default=0.0)
    other_work = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    uploaded_file_id = Column(Integer, ForeignKey("uploaded_files.id", ondelete="CASCADE"), nullable=True)

class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String(255), nullable=False)
    file_hash = Column(String(64), unique=True, index=True, nullable=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
