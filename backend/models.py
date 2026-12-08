from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Boolean, Float, ForeignKey, Text, DateTime
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)


class FarmerProfile(Base):
    __tablename__ = "farmer_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, index=True)
    fullName = Column(String, index=True)
    farmName = Column(String)
    location = Column(String)
    farmSize = Column(String)
    primaryCrops = Column(String)
    photoUrl = Column(String)


class Settings(Base):
    __tablename__ = "settings"

    id = Column(Integer, primary_key=True, index=True)
    autoIrrigate = Column(Boolean, default=True)
    pushNotifications = Column(Boolean, default=True)
    highContrastMode = Column(Boolean, default=False)
    aiStrictness = Column(String, default="balanced")
    weeklyReports = Column(Boolean, default=False)


class SensorLog(Base):
    __tablename__ = "sensor_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(String, index=True)
    moisture = Column(Float)
    temperature = Column(Float)
    humidity = Column(Float, nullable=True)
    npk_n = Column(Float, nullable=True)
    npk_p = Column(Float, nullable=True)
    npk_k = Column(Float, nullable=True)
    zone = Column(String)


class CropDiagnostic(Base):
    __tablename__ = "crop_diagnostics"

    id = Column(Integer, primary_key=True, index=True)
    disease_key = Column(String, index=True)
    disease_name = Column(String)
    confidence = Column(Float)
    inference_source = Column(String)  # pytorch_cnn | symptom_nlp | openai_fallback
    language = Column(String, default="en")
    symptoms = Column(Text, nullable=True)
    diagnosis_summary = Column(Text)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class AgentDecisionLog(Base):
    __tablename__ = "agent_decision_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(String, index=True)
    zone = Column(String, default="Zone 1")
    action_id = Column(Integer)
    action = Column(String)
    irrigation_mm = Column(Float, default=0.0)
    reason = Column(Text)
    confidence = Column(String)
    safety_overridden = Column(Boolean, default=False)
    moisture = Column(Float, nullable=True)
    temperature = Column(Float, nullable=True)
    et0 = Column(Float, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
