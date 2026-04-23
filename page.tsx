'use client';

import { useState } from 'react';
import axios from 'axios';
import { ArrowLeftIcon, SaveIcon } from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const CATEGORIES = [
  { value: 'hiring', label: 'Hiring' },
  { value: 'firing', label: 'Firing' },
  { value: 'product', label: 'Product' },
  { value: 'strategy', label: 'Strategy' },
  { value: 'fundraising', label: 'Fundraising' },
  { value: 'partnership', label: 'Partnership' },
  { value: 'other', label: 'Other' }
];

const STAKES_LEVELS = [
  { value: 'low', label: 'Low - Minor impact' },
  { value: 'medium', label: 'Medium - Moderate impact' },
  { value: 'high', label: 'High - Significant impact' },
  { value: 'critical', label: 'Critical - Company-defining' }
];

export default function LogDecision() {
  const [formData, setFormData] = useState({
    decision_category: '',
    decision_question: '',
    situation_summary: '',
    stakes_level: 'medium',
    chosen_option: '',
    reasoning: '',
    predicted_outcome: '',
    confidence_level: 0.5
  });

  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  // Mock user ID
  const userId = '00000000-0000-0000-0000-000000000001';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);

    try {
      await axios.post(`${API_URL}/api/decisions?user_id=${userId}`, formData);
      setSaved(true);
      setTimeout(() => {
        window.location.href = '/';
      }, 2000);
    } catch (error) {
      console.error('Error saving decision:', error);
      alert('Failed to save decision. Please try again.');
    } finally {
      setSaving(false);
    }
  };

  const updateForm = (field: string, value: any) => {
    setFormData(prev => ({ ...prev, [field]: value }));
  };

  if (saved) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="bg-white rounded-lg shadow-lg p-8 max-w-md text-center">
          <div className="w-16 h-16 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-4">
            <SaveIcon className="w-8 h-8 text-green-600" />
          </div>
          <h2 className="text-2xl font-bold text-gray-900 mb-2">Decision Logged!</h2>
          <p className="text-gray-600 mb-4">
            We'll follow up in 7, 30, and 90 days to track the outcome.
          </p>
          <p className="text-sm text-gray-500">Redirecting to dashboard...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <button
            onClick={() => window.location.href = '/'}
            className="flex items-center text-gray-600 hover:text-gray-900 transition mb-4"
          >
            <ArrowLeftIcon className="w-4 h-4 mr-2" />
            Back to Dashboard
          </button>
          <h1 className="text-2xl font-bold text-gray-900">Log a Decision</h1>
          <p className="text-sm text-gray-500 mt-1">
            Record a strategic decision you're making to track its outcome over time
          </p>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <form onSubmit={handleSubmit} className="bg-white rounded-lg shadow-lg p-8">
          {/* Decision Category */}
          <div className="mb-6">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Decision Category *
            </label>
            <select
              required
              value={formData.decision_category}
              onChange={(e) => updateForm('decision_category', e.target.value)}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              <option value="">Select a category...</option>
              {CATEGORIES.map(cat => (
                <option key={cat.value} value={cat.value}>{cat.label}</option>
              ))}
            </select>
          </div>

          {/* Decision Question */}
          <div className="mb-6">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              What decision are you making? *
            </label>
            <input
              type="text"
              required
              value={formData.decision_question}
              onChange={(e) => updateForm('decision_question', e.target.value)}
              placeholder="e.g., Should I hire Jane as VP of Engineering?"
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Situation Summary */}
          <div className="mb-6">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Context / Situation
            </label>
            <textarea
              value={formData.situation_summary}
              onChange={(e) => updateForm('situation_summary', e.target.value)}
              placeholder="Briefly describe the situation and why you're making this decision..."
              rows={4}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Stakes Level */}
          <div className="mb-6">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Stakes Level *
            </label>
            <select
              required
              value={formData.stakes_level}
              onChange={(e) => updateForm('stakes_level', e.target.value)}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            >
              {STAKES_LEVELS.map(level => (
                <option key={level.value} value={level.value}>{level.label}</option>
              ))}
            </select>
          </div>

          {/* Chosen Option */}
          <div className="mb-6">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              What did you decide? *
            </label>
            <input
              type="text"
              required
              value={formData.chosen_option}
              onChange={(e) => updateForm('chosen_option', e.target.value)}
              placeholder="e.g., Yes, extend offer to Jane"
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Reasoning */}
          <div className="mb-6">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Why did you make this decision?
            </label>
            <textarea
              value={formData.reasoning}
              onChange={(e) => updateForm('reasoning', e.target.value)}
              placeholder="What was your reasoning? What factors did you consider?"
              rows={4}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Predicted Outcome */}
          <div className="mb-6">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              What outcome do you predict?
            </label>
            <textarea
              value={formData.predicted_outcome}
              onChange={(e) => updateForm('predicted_outcome', e.target.value)}
              placeholder="What do you think will happen as a result of this decision?"
              rows={3}
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Confidence Level */}
          <div className="mb-8">
            <label className="block text-sm font-semibold text-gray-700 mb-2">
              Confidence Level: {Math.round(formData.confidence_level * 100)}%
            </label>
            <input
              type="range"
              min="0"
              max="1"
              step="0.1"
              value={formData.confidence_level}
              onChange={(e) => updateForm('confidence_level', parseFloat(e.target.value))}
              className="w-full"
            />
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>Not confident</span>
              <span>Very confident</span>
            </div>
          </div>

          {/* Submit Button */}
          <div className="flex gap-4">
            <button
              type="button"
              onClick={() => window.location.href = '/'}
              className="flex-1 px-6 py-3 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition font-medium"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="flex-1 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition font-medium disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
            >
              {saving ? (
                <>
                  <div className="animate-spin rounded-full h-5 w-5 border-b-2 border-white mr-2"></div>
                  Saving...
                </>
              ) : (
                <>
                  <SaveIcon className="w-5 h-5 mr-2" />
                  Log Decision
                </>
              )}
            </button>
          </div>
        </form>

        {/* Info Box */}
        <div className="mt-6 bg-blue-50 border border-blue-200 rounded-lg p-6">
          <h3 className="font-semibold text-blue-900 mb-2">What happens next?</h3>
          <ul className="space-y-2 text-sm text-blue-800">
            <li>• We'll send you follow-up reminders at 7 days, 30 days, and 90 days</li>
            <li>• Track the actual outcome and compare to your prediction</li>
            <li>• Over time, we'll identify patterns in your decision-making</li>
            <li>• Get personalized insights to improve your decision quality</li>
          </ul>
        </div>
      </main>
    </div>
  );
}
