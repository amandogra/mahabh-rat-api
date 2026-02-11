#!/bin/bash
# Setup script for Mahabharata API

set -e

echo "========================================"
echo "Mahabharata API - Setup Script"
echo "========================================"
echo ""

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Check prerequisites
echo "Checking prerequisites..."

if ! command_exists python3; then
    echo "❌ Python 3 is not installed. Please install Python 3.9 or higher."
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✓ Python $PYTHON_VERSION found"

if ! command_exists psql; then
    echo "⚠️  PostgreSQL client not found. Make sure PostgreSQL is installed."
    echo "   Continue anyway? (y/n)"
    read -r response
    if [[ ! "$response" =~ ^[Yy]$ ]]; then
        exit 1
    fi
else
    echo "✓ PostgreSQL client found"
fi

# Create virtual environment
echo ""
echo "Creating Python virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo ""
echo "Installing Python dependencies..."
pip install --upgrade pip > /dev/null
pip install -r requirements.txt
echo "✓ Dependencies installed"

# Setup database
echo ""
echo "Database setup:"
echo "  Do you want to create the database now? (y/n)"
read -r response

if [[ "$response" =~ ^[Yy]$ ]]; then
    echo ""
    echo "Enter database details:"
    read -p "Database name [mahabharata]: " DB_NAME
    DB_NAME=${DB_NAME:-mahabharata}
    
    read -p "Database user [postgres]: " DB_USER
    DB_USER=${DB_USER:-postgres}
    
    read -p "Database host [localhost]: " DB_HOST
    DB_HOST=${DB_HOST:-localhost}
    
    read -p "Database port [5432]: " DB_PORT
    DB_PORT=${DB_PORT:-5432}
    
    echo ""
    echo "Creating database '$DB_NAME'..."
    
    # Try to create database
    if psql -U "$DB_USER" -h "$DB_HOST" -p "$DB_PORT" -lqt | cut -d \| -f 1 | grep -qw "$DB_NAME"; then
        echo "⚠️  Database '$DB_NAME' already exists"
        echo "   Drop and recreate? (y/n)"
        read -r drop_response
        if [[ "$drop_response" =~ ^[Yy]$ ]]; then
            dropdb -U "$DB_USER" -h "$DB_HOST" -p "$DB_PORT" "$DB_NAME" || true
            createdb -U "$DB_USER" -h "$DB_HOST" -p "$DB_PORT" "$DB_NAME"
            echo "✓ Database recreated"
        fi
    else
        createdb -U "$DB_USER" -h "$DB_HOST" -p "$DB_PORT" "$DB_NAME"
        echo "✓ Database created"
    fi
    
    # Load schema
    echo ""
    echo "Loading database schema..."
    psql -U "$DB_USER" -h "$DB_HOST" -p "$DB_PORT" -d "$DB_NAME" -f schema.sql
    echo "✓ Schema loaded"
    
    # Create .env file
    echo ""
    echo "Creating .env file..."
    cat > .env << EOF
DB_HOST=$DB_HOST
DB_NAME=$DB_NAME
DB_USER=$DB_USER
DB_PASSWORD=
DB_PORT=$DB_PORT
EOF
    echo "✓ .env file created (edit it to add your database password)"
fi

# Load data
echo ""
echo "Do you want to download and load the Mahabharata text now? (y/n)"
echo "  (This will download ~50MB and take a few minutes)"
read -r response

if [[ "$response" =~ ^[Yy]$ ]]; then
    echo ""
    echo "Loading Mahabharata text..."
    echo "This may take 5-10 minutes..."
    python parser.py load
    echo "✓ Text loaded"
    
    echo ""
    echo "Showing database statistics..."
    python parser.py stats
fi

echo ""
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo ""
echo "Next steps:"
echo ""
echo "1. Activate the virtual environment (if not already active):"
echo "   source venv/bin/activate"
echo ""
echo "2. Edit .env file with your database password (if needed)"
echo ""
echo "3. Start the API server:"
echo "   uvicorn api:app --reload"
echo ""
echo "4. Visit the API documentation:"
echo "   http://localhost:8000/docs"
echo ""
echo "5. Run the example client:"
echo "   python examples.py"
echo ""
echo "For Docker deployment, run:"
echo "   docker-compose up -d"
echo ""
echo "========================================"
