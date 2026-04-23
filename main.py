"""
Executive Decision Coach - FastAPI Backend
"""
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, date, timedelta
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker, Session
import os
from dotenv import load_dotenv
import uuid

from models import (
    Base, User, ExecutiveGoal, ExecutiveDecision, 
    LeadershipPattern, ExecutiveBelief, FollowUpTask,
    DailyBriefing, WeeklyInsight, ActivityLog
)
from decision_engine import ExecutiveDecisionEngine

# Load environment variables
load_dotenv()

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost/executive_coach")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Initialize decision engine
decision_engine = ExecutiveDecisionEngine(
    anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
    openai_api_key=os.getenv("OPENAI_API_KEY")
)

# FastAPI app
app = FastAPI(title="Executive Decision Coach API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # Frontend origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Pydantic models (request/response schemas)
class UserCreate(BaseModel):
    email: EmailStr
    full_name: str
    role: str
    company: Optional[str] = None


class GoalCreate(BaseModel):
    title: str
    description: Optional[str] = None
    goal_type: str = "outcome"
    time_horizon: Optional[str] = None
    success_metric: Optional[str] = None
    target_value: Optional[float] = None
    target_date: Optional[date] = None


class DecisionCreate(BaseModel):
    decision_category: str
    decision_question: str
    situation_summary: Optional[str] = None
    stakes_level: str = "medium"
    options_considered: Optional[List[Dict]] = None
    chosen_option: Optional[str] = None
    reasoning: Optional[str] = None
    confidence_level: Optional[float] = None
    predicted_outcome: Optional[str] = None
    predicted_timeline: Optional[str] = None
    related_goal_ids: Optional[List[uuid.UUID]] = None


class OutcomeRecord(BaseModel):
    actual_outcome: str
    success_rating: float = Field(ge=0, le=1)
    lessons_learned: Optional[str] = None
    would_decide_same_way: bool = True


class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: Optional[str]
    role: Optional[str]
    company: Optional[str]
    onboarding_completed: bool


# API Endpoints

@app.get("/")
def read_root():
    return {"message": "Executive Decision Coach API", "version": "1.0.0"}


@app.post("/api/users", response_model=UserResponse)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    """Create a new user"""
    # Check if user exists
    existing_user = db.execute(
        select(User).where(User.email == user.email)
    ).scalar_one_or_none()
    
    if existing_user:
        raise HTTPException(status_code=400, detail="User already exists")
    
    db_user = User(
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        company=user.company
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    
    # Log activity
    log_activity(db, db_user.id, "user_created", {"email": user.email})
    
    return db_user


@app.get("/api/users/{user_id}", response_model=UserResponse)
def get_user(user_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get user by ID"""
    user = db.execute(
        select(User).where(User.id == user_id)
    ).scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user


@app.post("/api/users/{user_id}/onboarding")
def complete_onboarding(
    user_id: uuid.UUID,
    goals: List[GoalCreate],
    db: Session = Depends(get_db)
):
    """Complete user onboarding by setting up initial goals"""
    user = db.execute(
        select(User).where(User.id == user_id)
    ).scalar_one_or_none()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # Create goals
    for goal_data in goals:
        goal = ExecutiveGoal(
            user_id=user_id,
            **goal_data.dict()
        )
        db.add(goal)
    
    # Mark onboarding complete
    user.onboarding_completed = True
    db.commit()
    
    log_activity(db, user_id, "onboarding_completed", {"goals_count": len(goals)})
    
    return {"message": "Onboarding completed", "goals_created": len(goals)}


@app.post("/api/decisions")
def create_decision(
    decision: DecisionCreate,
    user_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    """Log a new decision"""
    # Generate embedding
    embedding_text = f"{decision.decision_question} {decision.situation_summary or ''}"
    embedding = decision_engine.generate_embedding(embedding_text)
    
    db_decision = ExecutiveDecision(
        user_id=user_id,
        decision_category=decision.decision_category,
        decision_question=decision.decision_question,
        situation_summary=decision.situation_summary,
        stakes_level=decision.stakes_level,
        options_considered=decision.options_considered,
        chosen_option=decision.chosen_option,
        reasoning=decision.reasoning,
        confidence_level=decision.confidence_level,
        predicted_outcome=decision.predicted_outcome,
        predicted_timeline=decision.predicted_timeline,
        related_goal_ids=decision.related_goal_ids or [],
        embedding=embedding  # Store as list
    )
    
    db.add(db_decision)
    db.commit()
    db.refresh(db_decision)
    
    # Schedule follow-ups
    schedule_follow_ups(db, db_decision.id, user_id)
    
    log_activity(db, user_id, "decision_logged", {
        "category": decision.decision_category,
        "decision_id": str(db_decision.id)
    })
    
    return {
        "id": db_decision.id,
        "message": "Decision logged successfully",
        "follow_ups_scheduled": True
    }


@app.get("/api/decisions/{user_id}")
def get_decisions(
    user_id: uuid.UUID,
    category: Optional[str] = None,
    limit: int = 50,
    db: Session = Depends(get_db)
):
    """Get user's decisions"""
    query = select(ExecutiveDecision).where(ExecutiveDecision.user_id == user_id)
    
    if category:
        query = query.where(ExecutiveDecision.decision_category == category)
    
    query = query.order_by(ExecutiveDecision.timestamp.desc()).limit(limit)
    
    decisions = db.execute(query).scalars().all()
    
    return {
        "decisions": [
            {
                "id": d.id,
                "timestamp": d.timestamp,
                "category": d.decision_category,
                "question": d.decision_question,
                "chosen_option": d.chosen_option,
                "has_outcome": d.outcome_recorded_at is not None,
                "success_rating": d.success_rating
            }
            for d in decisions
        ]
    }


@app.post("/api/decisions/{decision_id}/outcome")
def record_outcome(
    decision_id: uuid.UUID,
    outcome: OutcomeRecord,
    db: Session = Depends(get_db)
):
    """Record outcome for a decision"""
    decision = db.execute(
        select(ExecutiveDecision).where(ExecutiveDecision.id == decision_id)
    ).scalar_one_or_none()
    
    if not decision:
        raise HTTPException(status_code=404, detail="Decision not found")
    
    # Update decision with outcome
    decision.actual_outcome = outcome.actual_outcome
    decision.success_rating = outcome.success_rating
    decision.lessons_learned = outcome.lessons_learned
    decision.would_decide_same_way = outcome.would_decide_same_way
    decision.outcome_recorded_at = datetime.utcnow()
    
    db.commit()
    
    # Get similar decisions for analysis
    similar_decisions = get_similar_decisions(db, decision, limit=5)
    
    # Analyze decision quality
    analysis = decision_engine.analyze_decision_quality(
        decision_to_dict(decision),
        [decision_to_dict(d) for d in similar_decisions]
    )
    
    # Update patterns
    update_patterns(db, decision)
    
    log_activity(db, decision.user_id, "outcome_recorded", {
        "decision_id": str(decision_id),
        "success_rating": outcome.success_rating
    })
    
    return {
        "message": "Outcome recorded successfully",
        "analysis": analysis
    }


@app.get("/api/briefing/{user_id}")
def get_daily_briefing(user_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get daily briefing for user"""
    today = date.today()
    
    # Check if briefing already generated today
    existing = db.execute(
        select(DailyBriefing).where(
            DailyBriefing.user_id == user_id,
            DailyBriefing.briefing_date == today
        )
    ).scalar_one_or_none()
    
    if existing:
        return {
            "date": today,
            "priority": existing.top_priorities[0] if existing.top_priorities else None,
            "pending_followups": existing.urgent_decisions,
            "pattern_alert": existing.pattern_alerts[0] if existing.pattern_alerts else None,
            "opportunity": existing.opportunities[0] if existing.opportunities else None
        }
    
    # Generate new briefing
    user = db.execute(select(User).where(User.id == user_id)).scalar_one()
    decisions = db.execute(
        select(ExecutiveDecision).where(ExecutiveDecision.user_id == user_id)
        .order_by(ExecutiveDecision.timestamp.desc())
        .limit(50)
    ).scalars().all()
    
    goals = db.execute(
        select(ExecutiveGoal).where(ExecutiveGoal.user_id == user_id)
    ).scalars().all()
    
    patterns = db.execute(
        select(LeadershipPattern).where(LeadershipPattern.user_id == user_id)
    ).scalars().all()
    
    briefing_data = decision_engine.generate_daily_briefing(
        user_to_dict(user),
        [decision_to_dict(d) for d in decisions],
        [goal_to_dict(g) for g in goals],
        [pattern_to_dict(p) for p in patterns]
    )
    
    # Cache briefing
    db_briefing = DailyBriefing(
        user_id=user_id,
        briefing_date=today,
        urgent_decisions=briefing_data.get('pending_followups', []),
        top_priorities=[briefing_data.get('priority', '')],
        pattern_alerts=[briefing_data.get('pattern_alert')] if briefing_data.get('pattern_alert') else [],
        opportunities=[briefing_data.get('opportunity', '')]
    )
    db.add(db_briefing)
    db.commit()
    
    log_activity(db, user_id, "briefing_viewed", {"date": str(today)})
    
    return {
        "date": today,
        **briefing_data
    }


@app.get("/api/insights/{user_id}/weekly")
def get_weekly_insights(
    user_id: uuid.UUID,
    week_start: Optional[date] = None,
    db: Session = Depends(get_db)
):
    """Get weekly insights"""
    if not week_start:
        # Get current week
        today = date.today()
        week_start = today - timedelta(days=today.weekday())
    
    week_end = week_start + timedelta(days=6)
    
    # Check if insights already generated
    existing = db.execute(
        select(WeeklyInsight).where(
            WeeklyInsight.user_id == user_id,
            WeeklyInsight.week_start == week_start
        )
    ).scalar_one_or_none()
    
    if existing:
        return {
            "week_start": week_start,
            "week_end": week_end,
            "summary": existing.summary,
            "patterns_detected": existing.patterns_detected,
            "key_learnings": existing.key_learnings,
            "recommendations": existing.recommendations
        }
    
    # Generate insights
    user = db.execute(select(User).where(User.id == user_id)).scalar_one()
    
    week_decisions = db.execute(
        select(ExecutiveDecision).where(
            ExecutiveDecision.user_id == user_id,
            ExecutiveDecision.timestamp >= week_start,
            ExecutiveDecision.timestamp < week_end + timedelta(days=1)
        )
    ).scalars().all()
    
    week_outcomes = [d for d in week_decisions if d.outcome_recorded_at is not None]
    
    patterns = db.execute(
        select(LeadershipPattern).where(LeadershipPattern.user_id == user_id)
    ).scalars().all()
    
    goals = db.execute(
        select(ExecutiveGoal).where(ExecutiveGoal.user_id == user_id)
    ).scalars().all()
    
    insights = decision_engine.generate_weekly_insights(
        user_to_dict(user),
        [decision_to_dict(d) for d in week_decisions],
        [decision_to_dict(d) for d in week_outcomes],
        [pattern_to_dict(p) for p in patterns],
        [goal_to_dict(g) for g in goals]
    )
    
    # Cache insights
    db_insights = WeeklyInsight(
        user_id=user_id,
        week_start=week_start,
        week_end=week_end,
        summary=insights.get('summary'),
        patterns_detected=insights.get('patterns_detected', []),
        decisions_made_count=len(week_decisions),
        outcomes_recorded_count=len(week_outcomes),
        key_learnings=insights.get('key_learnings', []),
        recommendations=insights.get('recommendations', [])
    )
    db.add(db_insights)
    db.commit()
    
    return {
        "week_start": week_start,
        "week_end": week_end,
        **insights
    }


@app.get("/api/goals/{user_id}")
def get_goals(user_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get user's goals"""
    goals = db.execute(
        select(ExecutiveGoal).where(ExecutiveGoal.user_id == user_id)
        .order_by(ExecutiveGoal.priority_score.desc())
    ).scalars().all()
    
    return {
        "goals": [goal_to_dict(g) for g in goals]
    }


@app.get("/api/patterns/{user_id}")
def get_patterns(user_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get detected patterns"""
    patterns = db.execute(
        select(LeadershipPattern).where(LeadershipPattern.user_id == user_id)
    ).scalars().all()
    
    return {
        "patterns": [pattern_to_dict(p) for p in patterns]
    }


@app.get("/api/dashboard/{user_id}")
def get_dashboard(user_id: uuid.UUID, db: Session = Depends(get_db)):
    """Get dashboard stats"""
    # Get counts
    total_decisions = db.execute(
        select(ExecutiveDecision).where(ExecutiveDecision.user_id == user_id)
    ).scalars().all()
    
    decisions_with_outcomes = [d for d in total_decisions if d.outcome_recorded_at]
    
    active_goals = db.execute(
        select(ExecutiveGoal).where(
            ExecutiveGoal.user_id == user_id,
            ExecutiveGoal.status == 'active'
        )
    ).scalars().all()
    
    patterns = db.execute(
        select(LeadershipPattern).where(LeadershipPattern.user_id == user_id)
    ).scalars().all()
    
    # Calculate stats
    avg_success = None
    if decisions_with_outcomes:
        ratings = [d.success_rating for d in decisions_with_outcomes if d.success_rating]
        if ratings:
            avg_success = sum(ratings) / len(ratings)
    
    return {
        "total_decisions": len(total_decisions),
        "decisions_with_outcomes": len(decisions_with_outcomes),
        "avg_success_rating": avg_success,
        "active_goals": len(active_goals),
        "patterns_detected": len(patterns),
        "negative_patterns": len([p for p in patterns if p.is_beneficial == False])
    }


# Helper functions

def schedule_follow_ups(db: Session, decision_id: uuid.UUID, user_id: uuid.UUID):
    """Schedule follow-up reminders for decision outcomes"""
    today = date.today()
    
    follow_ups = [
        (7, "7d_check"),
        (30, "30d_check"),
        (90, "90d_check")
    ]
    
    for days, check_type in follow_ups:
        task = FollowUpTask(
            decision_id=decision_id,
            user_id=user_id,
            scheduled_date=today + timedelta(days=days),
            follow_up_type=check_type,
            questions=[
                "How did this decision turn out?",
                "What was the actual outcome?",
                "Would you make the same decision again?"
            ]
        )
        db.add(task)
    
    db.commit()


def get_similar_decisions(db: Session, decision: ExecutiveDecision, limit: int = 5):
    """Find similar decisions for comparison"""
    # Simple similarity: same category
    similar = db.execute(
        select(ExecutiveDecision).where(
            ExecutiveDecision.user_id == decision.user_id,
            ExecutiveDecision.decision_category == decision.decision_category,
            ExecutiveDecision.id != decision.id,
            ExecutiveDecision.outcome_recorded_at.isnot(None)
        ).limit(limit)
    ).scalars().all()
    
    return similar


def update_patterns(db: Session, decision: ExecutiveDecision):
    """Update or create patterns based on decision"""
    # Simple pattern detection: group by category
    category_decisions = db.execute(
        select(ExecutiveDecision).where(
            ExecutiveDecision.user_id == decision.user_id,
            ExecutiveDecision.decision_category == decision.decision_category,
            ExecutiveDecision.outcome_recorded_at.isnot(None)
        )
    ).scalars().all()
    
    if len(category_decisions) >= 3:
        # Check if pattern exists
        pattern = db.execute(
            select(LeadershipPattern).where(
                LeadershipPattern.user_id == decision.user_id,
                LeadershipPattern.pattern_type == 'decision',
                LeadershipPattern.pattern_name == f"{decision.decision_category}_pattern"
            )
        ).scalar_one_or_none()
        
        # Calculate stats
        ratings = [d.success_rating for d in category_decisions if d.success_rating]
        avg_rating = sum(ratings) / len(ratings) if ratings else 0.5
        
        if not pattern:
            pattern = LeadershipPattern(
                user_id=decision.user_id,
                pattern_type='decision',
                pattern_name=f"{decision.decision_category}_pattern",
                description=f"Pattern in {decision.decision_category} decisions",
                occurrence_count=len(category_decisions),
                successful_outcomes=sum(1 for r in ratings if r >= 0.6),
                failed_outcomes=sum(1 for r in ratings if r < 0.6),
                success_rate=avg_rating,
                is_beneficial=avg_rating >= 0.6,
                example_decision_ids=[d.id for d in category_decisions[:3]]
            )
            db.add(pattern)
        else:
            pattern.occurrence_count = len(category_decisions)
            pattern.successful_outcomes = sum(1 for r in ratings if r >= 0.6)
            pattern.failed_outcomes = sum(1 for r in ratings if r < 0.6)
            pattern.success_rate = avg_rating
            pattern.is_beneficial = avg_rating >= 0.6
        
        db.commit()


def log_activity(db: Session, user_id: uuid.UUID, activity_type: str, data: Dict):
    """Log user activity"""
    log = ActivityLog(
        user_id=user_id,
        activity_type=activity_type,
        activity_data=data
    )
    db.add(log)
    db.commit()


# Conversion helpers
def user_to_dict(user: User) -> Dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "company": user.company
    }


def goal_to_dict(goal: ExecutiveGoal) -> Dict:
    return {
        "id": goal.id,
        "title": goal.title,
        "description": goal.description,
        "status": goal.status,
        "priority_score": goal.priority_score,
        "percent_complete": goal.percent_complete
    }


def decision_to_dict(decision: ExecutiveDecision) -> Dict:
    return {
        "id": decision.id,
        "timestamp": decision.timestamp,
        "decision_category": decision.decision_category,
        "decision_question": decision.decision_question,
        "chosen_option": decision.chosen_option,
        "predicted_outcome": decision.predicted_outcome,
        "actual_outcome": decision.actual_outcome,
        "success_rating": decision.success_rating,
        "outcome_recorded_at": decision.outcome_recorded_at,
        "related_goal_ids": decision.related_goal_ids or []
    }


def pattern_to_dict(pattern: LeadershipPattern) -> Dict:
    return {
        "id": pattern.id,
        "pattern_name": pattern.pattern_name,
        "description": pattern.description,
        "occurrence_count": pattern.occurrence_count,
        "success_rate": pattern.success_rate,
        "is_beneficial": pattern.is_beneficial
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
