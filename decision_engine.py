"""
Executive Decision Engine
Core intelligence for analyzing decisions, detecting patterns, and generating recommendations
"""
from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta, date
import anthropic
import openai
import json
import numpy as np
from collections import defaultdict


class ExecutiveDecisionEngine:
    """
    Core decision intelligence engine
    """
    
    def __init__(self, anthropic_api_key: str, openai_api_key: str):
        self.anthropic_client = anthropic.Anthropic(api_key=anthropic_api_key)
        self.openai_client = openai.OpenAI(api_key=openai_api_key)
        
    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text using OpenAI"""
        response = self.openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=text
        )
        return response.data[0].embedding
    
    def generate_daily_briefing(
        self, 
        user_data: Dict[str, Any],
        decisions: List[Dict],
        goals: List[Dict],
        patterns: List[Dict]
    ) -> Dict[str, Any]:
        """
        Generate morning briefing for executive
        """
        # Identify pending decisions
        urgent_decisions = [
            d for d in decisions 
            if d.get('outcome_recorded_at') is None 
            and (datetime.now() - d.get('timestamp', datetime.now())).days >= 7
        ]
        
        # Get active goals
        active_goals = [g for g in goals if g.get('status') == 'active']
        top_goals = sorted(active_goals, key=lambda x: x.get('priority_score', 0), reverse=True)[:3]
        
        # Get active negative patterns
        negative_patterns = [p for p in patterns if p.get('is_beneficial') == False]
        
        # Generate briefing with Claude
        prompt = f"""You are an AI Chief of Staff for an executive. Generate a concise daily briefing.

User: {user_data.get('full_name')} - {user_data.get('role')} at {user_data.get('company')}

Top 3 Goals:
{json.dumps([{'title': g.get('title'), 'status': g.get('status')} for g in top_goals], indent=2)}

Pending Decisions (need outcome tracking):
{json.dumps([{'question': d.get('decision_question'), 'days_ago': (datetime.now() - d.get('timestamp', datetime.now())).days} for d in urgent_decisions[:5]], indent=2)}

Active Negative Patterns:
{json.dumps([{'pattern': p.get('pattern_name'), 'count': p.get('occurrence_count')} for p in negative_patterns], indent=2)}

Generate a briefing with:
1. Top priority for today (1 sentence)
2. Decisions that need follow-up (list 2-3)
3. Pattern alert if any (1 sentence warning)
4. One opportunity to pursue (1 sentence)

Keep it concise and actionable. Format as JSON:
{{
  "priority": "...",
  "pending_followups": ["...", "..."],
  "pattern_alert": "..." or null,
  "opportunity": "..."
}}"""

        try:
            message = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text
            # Extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                briefing = json.loads(response_text[start_idx:end_idx])
            else:
                briefing = {
                    "priority": "Review pending decisions",
                    "pending_followups": [d.get('decision_question', '')[:100] for d in urgent_decisions[:2]],
                    "pattern_alert": None,
                    "opportunity": "Continue making progress on top goals"
                }
        except Exception as e:
            print(f"Error generating briefing: {e}")
            briefing = {
                "priority": "Review your decisions and goals",
                "pending_followups": [],
                "pattern_alert": None,
                "opportunity": "Log today's key decisions"
            }
        
        return briefing
    
    def detect_patterns(self, decisions: List[Dict]) -> List[Dict]:
        """
        Detect behavioral patterns from decision history
        """
        if len(decisions) < 3:
            return []
        
        patterns = []
        
        # Group decisions by category
        by_category = defaultdict(list)
        for d in decisions:
            category = d.get('decision_category')
            if category:
                by_category[category].append(d)
        
        # Analyze each category
        for category, cat_decisions in by_category.items():
            if len(cat_decisions) < 3:
                continue
            
            # Calculate success rate
            outcomes = [d for d in cat_decisions if d.get('success_rating') is not None]
            if len(outcomes) >= 2:
                avg_success = np.mean([d['success_rating'] for d in outcomes])
                
                # Check for time delays
                decisions_with_timeline = [d for d in cat_decisions if d.get('predicted_timeline')]
                
                pattern = {
                    'pattern_type': 'decision',
                    'pattern_name': f"{category.replace('_', ' ').title()} Decision Pattern",
                    'description': f"You've made {len(cat_decisions)} {category} decisions",
                    'occurrence_count': len(cat_decisions),
                    'successful_outcomes': sum(1 for d in outcomes if d['success_rating'] >= 0.6),
                    'failed_outcomes': sum(1 for d in outcomes if d['success_rating'] < 0.6),
                    'success_rate': float(avg_success),
                    'is_beneficial': avg_success >= 0.6,
                    'example_decision_ids': [d.get('id') for d in cat_decisions[:3]]
                }
                
                # Add specific insights
                if avg_success < 0.4:
                    pattern['severity_if_negative'] = 'high'
                    pattern['typical_outcome'] = f"Low success rate ({avg_success:.0%}) on {category} decisions"
                
                patterns.append(pattern)
        
        return patterns
    
    def generate_recommendations(
        self,
        user_data: Dict[str, Any],
        recent_decisions: List[Dict],
        goals: List[Dict],
        patterns: List[Dict]
    ) -> List[str]:
        """
        Generate actionable recommendations for executive
        """
        recommendations = []
        
        # Check for goals without recent progress
        for goal in goals:
            if goal.get('status') == 'active':
                # Check if any recent decisions relate to this goal
                related = [d for d in recent_decisions if goal.get('id') in d.get('related_goal_ids', [])]
                if len(related) == 0:
                    recommendations.append(
                        f"No recent progress on '{goal.get('title')}' - consider: what's one decision you can make this week to move it forward?"
                    )
        
        # Pattern-based recommendations
        for pattern in patterns:
            if pattern.get('is_beneficial') == False and pattern.get('occurrence_count', 0) >= 3:
                recommendations.append(
                    f"Pattern alert: {pattern.get('typical_outcome', 'Repeated negative outcome')} - consider changing your approach"
                )
        
        # Decision velocity recommendation
        if len(recent_decisions) < 2:
            recommendations.append(
                "You've logged fewer than 2 decisions this week. High-performing executives make ~3-5 strategic decisions weekly. What decisions are you facing?"
            )
        
        return recommendations[:5]  # Top 5 recommendations
    
    def generate_weekly_insights(
        self,
        user_data: Dict[str, Any],
        week_decisions: List[Dict],
        week_outcomes: List[Dict],
        patterns: List[Dict],
        goals: List[Dict]
    ) -> Dict[str, Any]:
        """
        Generate weekly insight report using Claude
        """
        # Prepare context
        context = {
            'user': {
                'name': user_data.get('full_name'),
                'role': user_data.get('role'),
                'company': user_data.get('company')
            },
            'decisions_this_week': len(week_decisions),
            'outcomes_recorded': len(week_outcomes),
            'decision_categories': list(set(d.get('decision_category') for d in week_decisions)),
            'patterns': [
                {
                    'name': p.get('pattern_name'),
                    'beneficial': p.get('is_beneficial'),
                    'count': p.get('occurrence_count')
                }
                for p in patterns[:3]
            ],
            'top_goals': [
                {
                    'title': g.get('title'),
                    'progress': g.get('percent_complete')
                }
                for g in goals[:3]
            ]
        }
        
        prompt = f"""You are an AI Chief of Staff. Analyze this week's activity and generate insights.

Context:
{json.dumps(context, indent=2)}

Recent Decisions:
{json.dumps([{'question': d.get('decision_question'), 'category': d.get('decision_category'), 'outcome': d.get('actual_outcome') if d.get('outcome_recorded_at') else 'pending'} for d in week_decisions], indent=2)}

Generate a weekly insight report with:
1. Summary (2-3 sentences about the week)
2. Key patterns noticed (2-3 patterns)
3. Learnings (2-3 specific learnings from outcomes)
4. Recommendations (3-5 specific actions for next week)

Format as JSON:
{{
  "summary": "...",
  "patterns_detected": ["...", "..."],
  "key_learnings": ["...", "..."],
  "recommendations": ["...", "...", "..."]
}}"""

        try:
            message = self.anthropic_client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1500,
                messages=[{"role": "user", "content": prompt}]
            )
            
            response_text = message.content[0].text
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                insights = json.loads(response_text[start_idx:end_idx])
            else:
                insights = self._generate_fallback_insights(week_decisions, week_outcomes)
        except Exception as e:
            print(f"Error generating insights: {e}")
            insights = self._generate_fallback_insights(week_decisions, week_outcomes)
        
        return insights
    
    def _generate_fallback_insights(self, decisions: List[Dict], outcomes: List[Dict]) -> Dict:
        """Fallback insights if LLM fails"""
        return {
            "summary": f"You made {len(decisions)} decisions this week and recorded {len(outcomes)} outcomes.",
            "patterns_detected": ["Continue tracking decisions regularly"],
            "key_learnings": ["Consistent decision logging builds valuable insights over time"],
            "recommendations": [
                "Log at least 3 decisions next week",
                "Follow up on pending outcomes",
                "Review your top goals and ensure decisions align"
            ]
        }
    
    def analyze_decision_quality(
        self,
        decision: Dict,
        similar_decisions: List[Dict]
    ) -> Dict[str, Any]:
        """
        Analyze quality of a decision after outcome is recorded
        """
        success_rating = decision.get('success_rating', 0.5)
        
        # Compare to similar decisions
        if similar_decisions:
            similar_avg = np.mean([d.get('success_rating', 0.5) for d in similar_decisions if d.get('success_rating')])
            relative_performance = success_rating - similar_avg
        else:
            relative_performance = 0
        
        # Analyze prediction accuracy
        predicted = decision.get('predicted_outcome', '')
        actual = decision.get('actual_outcome', '')
        
        analysis = {
            'success_rating': success_rating,
            'relative_to_similar': relative_performance,
            'prediction_quality': 'good' if success_rating >= 0.6 else 'poor',
            'key_learning': decision.get('lessons_learned', ''),
            'would_repeat': decision.get('would_decide_same_way', True)
        }
        
        # Generate insights
        if success_rating < 0.4:
            analysis['insight'] = "This decision had a poor outcome. Review your reasoning to identify what you'd do differently."
        elif success_rating >= 0.8:
            analysis['insight'] = "Excellent outcome! Document what made this decision successful for future reference."
        else:
            analysis['insight'] = "Decent outcome. Consider how you might improve similar decisions in the future."
        
        return analysis
