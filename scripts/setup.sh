#!/bin/bash
# Development setup script

set -e

echo "🚀 Setting up Virtual Shopping Assistant development environment..."

# Check for required tools
command -v docker >/dev/null 2>&1 || { echo "Docker is required but not installed. Aborting." >&2; exit 1; }
command -v docker-compose >/dev/null 2>&1 || { echo "Docker Compose is required but not installed. Aborting." >&2; exit 1; }

# Create environment files if they don't exist
if [ ! -f backend/.env ]; then
    echo "Creating backend/.env from template..."
    cp backend/.env.example backend/.env
    echo "⚠️  Please update backend/.env with your configuration"
fi

if [ ! -f frontend/.env.local ]; then
    echo "Creating frontend/.env.local..."
    echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > frontend/.env.local
fi

# Create SSL certificates for local development
if [ ! -f nginx/ssl/cert.pem ]; then
    echo "Generating self-signed SSL certificates..."
    mkdir -p nginx/ssl
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout nginx/ssl/key.pem \
        -out nginx/ssl/cert.pem \
        -subj "/CN=localhost"
fi

# Start infrastructure services
echo "Starting infrastructure services..."
docker-compose up -d postgres redis qdrant

# Wait for services to be healthy
echo "Waiting for services to be ready..."
sleep 10

# Run database migrations
echo "Running database migrations..."
docker-compose run --rm backend alembic upgrade head || echo "Migrations skipped (Alembic not configured)"

# Install frontend dependencies
echo "Installing frontend dependencies..."
cd frontend && npm install && cd ..

# Install backend dependencies (for local development)
echo "Installing backend dependencies..."
cd backend && pip install -r requirements.txt && cd ..

echo ""
echo "✅ Development environment setup complete!"
echo ""
echo "To start the development servers:"
echo "  Backend:  cd backend && uvicorn app.main:app --reload"
echo "  Frontend: cd frontend && npm run dev"
echo ""
echo "Or use Docker Compose:"
echo "  docker-compose up"
echo ""
echo "API Documentation: http://localhost:8000/docs"
echo "Frontend: http://localhost:3000"
