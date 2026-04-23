"""
Database models for Executive Decision Coach
"""
from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import Column, String, Float, Integer, Boolean, DateTime, Date, Text, ARRAY, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
import uuid

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    full_name = Column(String(255))
    role = Column(String(100))
    company = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_login = Column(DateTime(timezone=True))
    onboarding_completed = Column(Boolean, default=False)
    settings = Column(JSONB, default={})


class ExecutiveGoal(Base):
    __tablename__ = "executive_goals"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    goal_type = Column(String(50), default='outcome')
    time_horizon = Column(String(50))
    
    # Measurement
    success_metric = Column(String(100))
    target_value = Column(Float)
    current_value = Column(Float)
    unit = Column(String(50))
    
    # Progress
    status = Column(String(50), default='active', index=True)
    percent_complete = Column(Float, default=0)
    priority_score = Column(Float, default=0.5)
    
    # Timeline
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    target_date = Column(Date)
    completed_at = Column(DateTime(timezone=True))
    
    tags = Column(ARRAY(Text))


class ExecutiveDecision(Base):
    __tablename__ = "executive_decisions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Decision context
    decision_category = Column(String(50), nullable=False)
    decision_question = Column(Text, nullable=False)
    situation_summary = Column(Text)
    stakes_level = Column(String(20), default='medium')
    
    # Options & choice
    options_considered = Column(JSONB)
    chosen_option = Column(Text)
    reasoning = Column(Text)
    confidence_level = Column(Float)
    
    # Prediction
    predicted_outcome = Column(Text)
    predicted_timeline = Column(String(50))
    
    # Actual outcome
    actual_outcome = Column(Text)
    outcome_recorded_at = Column(DateTime(timezone=True))
    success_rating = Column(Float)
    lessons_learned = Column(Text)
    would_decide_same_way = Column(Boolean)
    
    # Relationships
    related_goal_ids = Column(ARRAY(UUID(as_uuid=True)))
    
    # Vector embedding (for similarity search)
    embedding = Column(JSONB)  # Stored as JSONB for portability
    
    __table_args__ = (
        Index('idx_decisions_user', 'user_id'),
        Index('idx_decisions_category', 'decision_category'),
        Index('idx_decisions_timestamp', 'timestamp'),
    )


class LeadershipPattern(Base):
    __tablename__ = "leadership_patterns"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    pattern_type = Column(String(50))
    pattern_name = Column(String(255))
    description = Column(Text)
    
    # Pattern structure
    trigger_conditions = Column(JSONB)
    typical_behavior = Column(Text)
    typical_outcome = Column(Text)
    
    # Statistics
    occurrence_count = Column(Integer, default=0)
    successful_outcomes = Column(Integer, default=0)
    failed_outcomes = Column(Integer, default=0)
    success_rate = Column(Float, default=0)
    
    # Quality
    is_beneficial = Column(Boolean)
    severity_if_negative = Column(String(20))
    
    # Tracking
    first_detected = Column(DateTime(timezone=True), server_default=func.now())
    last_occurred = Column(DateTime(timezone=True))
    
    example_decision_ids = Column(ARRAY(UUID(as_uuid=True)))


class ExecutiveBelief(Base):
    __tablename__ = "executive_beliefs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    belief_domain = Column(String(50))
    belief_statement = Column(Text, nullable=False)
    confidence = Column(Float, default=0.5)
    
    # Evidence
    supporting_evidence_ids = Column(ARRAY(UUID(as_uuid=True)))
    contradicting_evidence_ids = Column(ARRAY(UUID(as_uuid=True)))
    
    # Impact
    is_limiting = Column(Boolean, default=False)
    
    # Tracking
    first_expressed = Column(DateTime(timezone=True), server_default=func.now())
    last_challenged = Column(DateTime(timezone=True))


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    decision_id = Column(UUID(as_uuid=True), nullable=False)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    
    scheduled_date = Column(Date, nullable=False, index=True)
    follow_up_type = Column(String(50))
    questions = Column(ARRAY(Text))
    
    completed = Column(Boolean, default=False, index=True)
    completed_at = Column(DateTime(timezone=True))


class DailyBriefing(Base):
    __tablename__ = "daily_briefings"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    briefing_date = Column(Date, nullable=False)
    
    # Content
    urgent_decisions = Column(JSONB)
    top_priorities = Column(ARRAY(Text))
    pattern_alerts = Column(ARRAY(Text))
    opportunities = Column(ARRAY(Text))
    
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('idx_briefings_user_date', 'user_id', 'briefing_date'),
    )


class WeeklyInsight(Base):
    __tablename__ = "weekly_insights"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False)
    week_start = Column(Date, nullable=False)
    week_end = Column(Date, nullable=False)
    
    # Insights
    summary = Column(Text)
    patterns_detected = Column(JSONB)
    decisions_made_count = Column(Integer)
    outcomes_recorded_count = Column(Integer)
    key_learnings = Column(ARRAY(Text))
    recommendations = Column(ARRAY(Text))
    
    generated_at = Column(DateTime(timezone=True), server_default=func.now())
    
    __table_args__ = (
        Index('idx_insights_user_week', 'user_id', 'week_start'),
    )


class ActivityLog(Base):
    __tablename__ = "activity_log"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    activity_type = Column(String(50), index=True)
    activity_data = Column(JSONB)
    timestamp = Column(DateTime(timezone=True), server_default=func.now(), index=True)
