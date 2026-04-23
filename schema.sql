-- Executive Decision Coach Database Schema
-- PostgreSQL 15+ with pgvector extension

-- Enable extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgvector";

-- Users table
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255),
    role VARCHAR(100), -- 'CEO', 'Founder', 'VP', 'Executive'
    company VARCHAR(255),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    last_login TIMESTAMPTZ,
    onboarding_completed BOOLEAN DEFAULT FALSE,
    settings JSONB DEFAULT '{}'::jsonb
);

-- Executive goals
CREATE TABLE executive_goals (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    goal_type VARCHAR(50) DEFAULT 'outcome', -- 'outcome', 'process', 'learning'
    time_horizon VARCHAR(50), -- 'this_quarter', 'this_year', '3_year'
    
    -- Measurement
    success_metric VARCHAR(100),
    target_value FLOAT,
    current_value FLOAT,
    unit VARCHAR(50),
    
    -- Progress
    status VARCHAR(50) DEFAULT 'active', -- 'active', 'at_risk', 'blocked', 'completed'
    percent_complete FLOAT DEFAULT 0,
    
    -- Priority
    priority_score FLOAT DEFAULT 0.5,
    
    -- Timeline
    created_at TIMESTAMPTZ DEFAULT NOW(),
    target_date DATE,
    completed_at TIMESTAMPTZ,
    
    -- Metadata
    tags TEXT[],
    
    INDEX idx_goals_user (user_id),
    INDEX idx_goals_status (status)
);

-- Executive decisions
CREATE TABLE executive_decisions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    
    -- Decision context
    decision_category VARCHAR(50) NOT NULL, -- 'hiring', 'product', 'fundraising', 'partnership', 'strategy', 'firing'
    decision_question TEXT NOT NULL,
    situation_summary TEXT,
    stakes_level VARCHAR(20) DEFAULT 'medium', -- 'critical', 'high', 'medium', 'low'
    
    -- Options & choice
    options_considered JSONB[], -- [{option: str, pros: [], cons: []}]
    chosen_option TEXT,
    reasoning TEXT,
    confidence_level FLOAT, -- 0 to 1
    
    -- Prediction
    predicted_outcome TEXT,
    predicted_timeline VARCHAR(50),
    
    -- Actual outcome (filled later)
    actual_outcome TEXT,
    outcome_recorded_at TIMESTAMPTZ,
    success_rating FLOAT, -- 0 to 1
    lessons_learned TEXT,
    would_decide_same_way BOOLEAN,
    
    -- Relationships
    related_goal_ids UUID[],
    
    -- Vector embedding
    embedding VECTOR(1536),
    
    INDEX idx_decisions_user (user_id),
    INDEX idx_decisions_category (decision_category),
    INDEX idx_decisions_timestamp (timestamp DESC),
    INDEX idx_decisions_outcome_pending (user_id, outcome_recorded_at) WHERE outcome_recorded_at IS NULL
);

-- Leadership patterns
CREATE TABLE leadership_patterns (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pattern_type VARCHAR(50), -- 'decision', 'delegation', 'hiring', 'conflict'
    pattern_name VARCHAR(255),
    description TEXT,
    
    -- Pattern structure
    trigger_conditions JSONB,
    typical_behavior TEXT,
    typical_outcome TEXT,
    
    -- Statistics
    occurrence_count INT DEFAULT 0,
    successful_outcomes INT DEFAULT 0,
    failed_outcomes INT DEFAULT 0,
    success_rate FLOAT DEFAULT 0,
    
    -- Quality
    is_beneficial BOOLEAN,
    severity_if_negative VARCHAR(20), -- 'minor', 'moderate', 'critical'
    
    -- Tracking
    first_detected TIMESTAMPTZ DEFAULT NOW(),
    last_occurred TIMESTAMPTZ,
    
    -- Evidence
    example_decision_ids UUID[],
    
    INDEX idx_patterns_user (user_id),
    INDEX idx_patterns_beneficial (is_beneficial)
);

-- Executive beliefs
CREATE TABLE executive_beliefs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    belief_domain VARCHAR(50), -- 'leadership', 'strategy', 'people', 'product', 'self'
    belief_statement TEXT NOT NULL,
    confidence FLOAT DEFAULT 0.5, -- 0 to 1
    
    -- Evidence
    supporting_evidence_ids UUID[],
    contradicting_evidence_ids UUID[],
    
    -- Impact
    is_limiting BOOLEAN DEFAULT FALSE,
    
    -- Tracking
    first_expressed TIMESTAMPTZ DEFAULT NOW(),
    last_challenged TIMESTAMPTZ,
    
    INDEX idx_beliefs_user (user_id)
);

-- Follow-up tasks (for outcome tracking)
CREATE TABLE follow_up_tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    decision_id UUID NOT NULL REFERENCES executive_decisions(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    scheduled_date DATE NOT NULL,
    follow_up_type VARCHAR(50), -- '7d_check', '30d_check', '90d_check'
    
    questions TEXT[],
    
    completed BOOLEAN DEFAULT FALSE,
    completed_at TIMESTAMPTZ,
    
    INDEX idx_followups_scheduled (scheduled_date, completed),
    INDEX idx_followups_user (user_id, completed)
);

-- Daily briefings (cached)
CREATE TABLE daily_briefings (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    briefing_date DATE NOT NULL,
    
    -- Content
    urgent_decisions JSONB[],
    top_priorities TEXT[],
    pattern_alerts TEXT[],
    opportunities TEXT[],
    
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(user_id, briefing_date),
    INDEX idx_briefings_user_date (user_id, briefing_date DESC)
);

-- Weekly insights (cached)
CREATE TABLE weekly_insights (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    week_start DATE NOT NULL,
    week_end DATE NOT NULL,
    
    -- Insights
    summary TEXT,
    patterns_detected JSONB[],
    decisions_made_count INT,
    outcomes_recorded_count INT,
    key_learnings TEXT[],
    recommendations TEXT[],
    
    generated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(user_id, week_start),
    INDEX idx_insights_user_week (user_id, week_start DESC)
);

-- Activity log (for analytics)
CREATE TABLE activity_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_type VARCHAR(50), -- 'decision_logged', 'outcome_recorded', 'login', 'briefing_viewed'
    activity_data JSONB,
    timestamp TIMESTAMPTZ DEFAULT NOW(),
    
    INDEX idx_activity_user_time (user_id, timestamp DESC),
    INDEX idx_activity_type (activity_type)
);

-- Create view for active decisions pending outcomes
CREATE VIEW pending_outcomes AS
SELECT 
    d.*,
    u.email,
    u.full_name,
    DATE_PART('day', NOW() - d.timestamp) as days_since_decision
FROM executive_decisions d
JOIN users u ON d.user_id = u.id
WHERE d.outcome_recorded_at IS NULL
  AND d.timestamp < NOW() - INTERVAL '7 days'
ORDER BY d.timestamp ASC;

-- Create view for user dashboards
CREATE VIEW user_dashboard_stats AS
SELECT 
    u.id as user_id,
    u.email,
    u.full_name,
    COUNT(DISTINCT d.id) as total_decisions,
    COUNT(DISTINCT d.id) FILTER (WHERE d.outcome_recorded_at IS NOT NULL) as decisions_with_outcomes,
    AVG(d.success_rating) FILTER (WHERE d.success_rating IS NOT NULL) as avg_decision_success,
    COUNT(DISTINCT g.id) as total_goals,
    COUNT(DISTINCT g.id) FILTER (WHERE g.status = 'active') as active_goals,
    COUNT(DISTINCT p.id) as patterns_detected,
    COUNT(DISTINCT p.id) FILTER (WHERE p.is_beneficial = false) as negative_patterns,
    MAX(d.timestamp) as last_decision_logged
FROM users u
LEFT JOIN executive_decisions d ON u.id = d.user_id
LEFT JOIN executive_goals g ON u.id = g.user_id
LEFT JOIN leadership_patterns p ON u.id = p.user_id
GROUP BY u.id, u.email, u.full_name;
