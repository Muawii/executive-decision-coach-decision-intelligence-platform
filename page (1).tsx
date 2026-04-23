'use client';

import { useState, useEffect } from 'react';
import axios from 'axios';
import { 
  BriefcaseIcon, 
  TrendingUpIcon, 
  AlertCircleIcon,
  CheckCircleIcon,
  ClockIcon,
  PlusIcon
} from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export default function Dashboard() {
  const [user, setUser] = useState(null);
  const [briefing, setBriefing] = useState(null);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  // Mock user ID - in production, this would come from auth
  const userId = '00000000-0000-0000-0000-000000000001';

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    try {
      setLoading(true);
      
      // Load daily briefing
      const briefingRes = await axios.get(`${API_URL}/api/briefing/${userId}`);
      setBriefing(briefingRes.data);
      
      // Load dashboard stats
      const statsRes = await axios.get(`${API_URL}/api/dashboard/${userId}`);
      setStats(statsRes.data);
      
    } catch (error) {
      console.error('Error loading dashboard:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading your briefing...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">Executive Decision Coach</h1>
              <p className="text-sm text-gray-500 mt-1">Your AI Chief of Staff</p>
            </div>
            <button
              onClick={() => window.location.href = '/log-decision'}
              className="inline-flex items-center px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition"
            >
              <PlusIcon className="w-5 h-5 mr-2" />
              Log Decision
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Daily Briefing */}
        {briefing && (
          <div className="bg-gradient-to-r from-blue-500 to-blue-600 rounded-lg shadow-lg p-6 mb-8 text-white">
            <h2 className="text-xl font-semibold mb-4 flex items-center">
              <BriefcaseIcon className="w-6 h-6 mr-2" />
              Daily Briefing - {new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}
            </h2>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <h3 className="font-semibold text-blue-100 mb-2">Top Priority Today</h3>
                <p className="text-lg">{briefing.priority || 'Review your goals and decisions'}</p>
              </div>
              
              {briefing.pattern_alert && (
                <div className="bg-red-500 bg-opacity-20 rounded-lg p-4">
                  <h3 className="font-semibold text-red-100 mb-2 flex items-center">
                    <AlertCircleIcon className="w-5 h-5 mr-2" />
                    Pattern Alert
                  </h3>
                  <p>{briefing.pattern_alert}</p>
                </div>
              )}
            </div>
            
            {briefing.pending_followups && briefing.pending_followups.length > 0 && (
              <div className="mt-6">
                <h3 className="font-semibold text-blue-100 mb-3">Decisions Needing Follow-up</h3>
                <ul className="space-y-2">
                  {briefing.pending_followups.slice(0, 3).map((item, idx) => (
                    <li key={idx} className="flex items-start">
                      <ClockIcon className="w-4 h-4 mr-2 mt-1 flex-shrink-0" />
                      <span>{typeof item === 'string' ? item : item.question || 'Follow up needed'}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}
            
            {briefing.opportunity && (
              <div className="mt-6 bg-green-500 bg-opacity-20 rounded-lg p-4">
                <h3 className="font-semibold text-green-100 mb-2 flex items-center">
                  <TrendingUpIcon className="w-5 h-5 mr-2" />
                  Opportunity
                </h3>
                <p>{briefing.opportunity}</p>
              </div>
            )}
          </div>
        )}

        {/* Stats Grid */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
            <StatCard
              title="Total Decisions"
              value={stats.total_decisions}
              icon={<BriefcaseIcon className="w-6 h-6" />}
              color="blue"
            />
            <StatCard
              title="Outcomes Recorded"
              value={stats.decisions_with_outcomes}
              subtitle={`${stats.total_decisions > 0 ? Math.round((stats.decisions_with_outcomes / stats.total_decisions) * 100) : 0}% completion`}
              icon={<CheckCircleIcon className="w-6 h-6" />}
              color="green"
            />
            <StatCard
              title="Avg Success Rating"
              value={stats.avg_success_rating ? `${Math.round(stats.avg_success_rating * 100)}%` : 'N/A'}
              icon={<TrendingUpIcon className="w-6 h-6" />}
              color="purple"
            />
            <StatCard
              title="Active Goals"
              value={stats.active_goals}
              icon={<CheckCircleIcon className="w-6 h-6" />}
              color="orange"
            />
          </div>
        )}

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <QuickActionCard
            title="Log a Decision"
            description="Record a strategic decision you're making"
            action={() => window.location.href = '/log-decision'}
            color="blue"
          />
          <QuickActionCard
            title="Review Decisions"
            description="See your decision history and outcomes"
            action={() => window.location.href = '/decisions'}
            color="green"
          />
          <QuickActionCard
            title="View Insights"
            description="Get your weekly patterns and learnings"
            action={() => window.location.href = '/insights'}
            color="purple"
          />
        </div>

        {/* Patterns Alert */}
        {stats && stats.negative_patterns > 0 && (
          <div className="mt-8 bg-yellow-50 border-l-4 border-yellow-400 p-6 rounded-r-lg">
            <div className="flex items-start">
              <AlertCircleIcon className="w-6 h-6 text-yellow-400 mr-3 flex-shrink-0" />
              <div>
                <h3 className="text-lg font-semibold text-yellow-900 mb-2">
                  {stats.negative_patterns} Negative Pattern{stats.negative_patterns > 1 ? 's' : ''} Detected
                </h3>
                <p className="text-yellow-700 mb-3">
                  We've identified repeated patterns in your decisions that may be limiting your success.
                </p>
                <button
                  onClick={() => window.location.href = '/patterns'}
                  className="inline-flex items-center px-4 py-2 bg-yellow-400 text-yellow-900 rounded-lg hover:bg-yellow-500 transition font-medium"
                >
                  Review Patterns
                </button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function StatCard({ title, value, subtitle, icon, color }) {
  const colorClasses = {
    blue: 'bg-blue-50 text-blue-600',
    green: 'bg-green-50 text-green-600',
    purple: 'bg-purple-50 text-purple-600',
    orange: 'bg-orange-50 text-orange-600'
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <div className="flex items-center justify-between mb-4">
        <div className={`p-3 rounded-lg ${colorClasses[color]}`}>
          {icon}
        </div>
      </div>
      <h3 className="text-gray-500 text-sm font-medium mb-1">{title}</h3>
      <p className="text-3xl font-bold text-gray-900">{value}</p>
      {subtitle && <p className="text-sm text-gray-500 mt-1">{subtitle}</p>}
    </div>
  );
}

function QuickActionCard({ title, description, action, color }) {
  const colorClasses = {
    blue: 'hover:border-blue-500 hover:shadow-blue-100',
    green: 'hover:border-green-500 hover:shadow-green-100',
    purple: 'hover:border-purple-500 hover:shadow-purple-100'
  };

  return (
    <button
      onClick={action}
      className={`bg-white rounded-lg shadow p-6 text-left transition border-2 border-transparent ${colorClasses[color]} hover:shadow-lg`}
    >
      <h3 className="text-lg font-semibold text-gray-900 mb-2">{title}</h3>
      <p className="text-gray-600">{description}</p>
    </button>
  );
}
