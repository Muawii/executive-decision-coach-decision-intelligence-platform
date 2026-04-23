#!/bin/bash

# Executive Decision Coach - Setup Script
# This script sets up the complete development environment

set -e

echo "🚀 Executive Decision Coach - Setup"
echo "==================================="
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."

command -v python3 >/dev/null 2>&1 || { echo "❌ Python 3 is required but not installed. Aborting." >&2; exit 1; }
command -v node >/dev/null 2>&1 || { echo "❌ Node.js is required but not installed. Aborting." >&2; exit 1; }
command -v psql >/dev/null 2>&1 || { echo "❌ PostgreSQL is required but not installed. Aborting." >&2; exit 1; }

echo "✅ All prerequisites found"
echo ""

# Database setup
echo "🗄️  Setting up database..."
read -p "Database name (default: executive_coach): " DB_NAME
DB_NAME=${DB_NAME:-executive_coach}

# Check if database exists
if psql -lqt | cut -d \| -f 1 | grep -qw $DB_NAME; then
    echo "⚠️  Database '$DB_NAME' already exists"
    read -p "Drop and recreate? (y/N): " RECREATE
    if [ "$RECREATE" = "y" ] || [ "$RECREATE" = "Y" ]; then
        dropdb $DB_NAME
        createdb $DB_NAME
        echo "✅ Database recreated"
    fi
else
    createdb $DB_NAME
    echo "✅ Database created"
fi

# Run schema
echo "📊 Running database schema..."
psql $DB_NAME < database/schema.sql
echo "✅ Schema applied"

# Enable pgvector (optional, for future)
psql $DB_NAME -c "CREATE EXTENSION IF NOT EXISTS vector;" 2>/dev/null || echo "⚠️  pgvector not available (optional)"

echo ""

# Backend setup
echo "🔧 Setting up backend..."
cd backend

# Create virtual environment
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created"
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
echo "✅ Backend dependencies installed"

# Setup environment file
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "📝 Created .env file - PLEASE EDIT WITH YOUR API KEYS"
    echo ""
    echo "Required:"
    echo "  - ANTHROPIC_API_KEY"
    echo "  - OPENAI_API_KEY"
    echo "  - DATABASE_URL=postgresql://localhost/$DB_NAME"
    echo ""
    read -p "Press enter to continue after editing .env..."
fi

cd ..

echo ""

# Frontend setup
echo "🎨 Setting up frontend..."
cd frontend

# Install dependencies
npm install
echo "✅ Frontend dependencies installed"

# Setup environment
if [ ! -f ".env.local" ]; then
    echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
    echo "✅ Created .env.local"
fi

cd ..

echo ""
echo "✨ Setup complete!"
echo ""
echo "To start the application:"
echo ""
echo "Terminal 1 (Backend):"
echo "  cd backend"
echo "  source venv/bin/activate"
echo "  python main.py"
echo ""
echo "Terminal 2 (Frontend):"
echo "  cd frontend"
echo "  npm run dev"
echo ""
echo "Then visit: http://localhost:3000"
echo ""
echo "⚠️  IMPORTANT: Make sure you've added your API keys to backend/.env"
echo ""
