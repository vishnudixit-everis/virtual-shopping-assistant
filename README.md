# GenAI-Powered Virtual Shopping Assistant

An enterprise-grade AI-powered virtual shopping platform combining Computer Vision, Generative AI, Conversational AI, and Personalized Recommendations.

## 🚀 Features

### Core AI Capabilities
- **Virtual Try-On Engine**: AI-powered clothing visualization with body detection and garment warping
- **Conversational AI Stylist**: LLM-powered shopping assistant with memory and context
- **Personalized Recommendations**: Hybrid recommendation system with collaborative + content-based filtering
- **Visual Search**: CLIP-powered image similarity search
- **AI Outfit Generation**: Stable Diffusion + ControlNet for outfit previews
- **Product Intelligence RAG**: Knowledge-aware product recommendations

### Computer Vision Pipelines
- **Body Detection**: MediaPipe Pose for landmark detection
- **Face Analysis**: MediaPipe FaceMesh for accessory fitting
- **Clothing Segmentation**: SAM (Segment Anything Model)
- **Object Detection**: YOLOv8 for product detection

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Frontend (Next.js + React)                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐          │
│  │  Home    │ │  Try-On  │ │ AI Chat  │ │  Visual  │ │  Outfit  │          │
│  │  Page    │ │  Studio  │ │ Stylist  │ │  Search  │ │Generator │          │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘          │
└───────┼────────────┼────────────┼────────────┼────────────┼────────────────┘
        │            │            │            │            │
        └────────────┴────────────┴────────────┴────────────┘
                                  │
                    ┌─────────────▼─────────────┐
                    │      API Gateway          │
                    │   (FastAPI + WebSocket)   │
                    └─────────────┬─────────────┘
                                  │
    ┌─────────────────────────────┼─────────────────────────────┐
    │                             │                             │
┌───▼───┐ ┌───────┐ ┌────────┐ ┌─▼────────┐ ┌───────┐ ┌────────┐
│ Auth  │ │Product│ │Try-On  │ │   AI     │ │Visual │ │Recommend│
│Service│ │Service│ │Service │ │  Chat    │ │Search │ │ Engine  │
└───┬───┘ └───┬───┘ └────┬───┘ └────┬─────┘ └───┬───┘ └────┬───┘
    │         │          │          │           │          │
    └─────────┴──────────┴──────────┴───────────┴──────────┘
                                  │
        ┌─────────────────────────┼─────────────────────────┐
        │                         │                         │
┌───────▼───────┐  ┌──────────────▼──────────────┐  ┌───────▼───────┐
│  PostgreSQL   │  │     AI Inference Engine     │  │    Redis      │
│   Database    │  │ ┌────────┐ ┌────────────┐   │  │    Cache      │
└───────────────┘  │ │MediaPipe │ │ CLIP/BLIP │   │  └───────────────┘
                   │ └────────┘ └────────────┘   │
┌───────────────┐  │ ┌────────┐ ┌────────────┐   │  ┌───────────────┐
│ Vector Store  │  │ │  SAM   │ │Stable Diff │   │  │    Celery     │
│ (Qdrant/FAISS)│  │ └────────┘ └────────────┘   │  │    Workers    │
└───────────────┘  │ ┌────────┐ ┌────────────┐   │  └───────────────┘
                   │ │ YOLOv8 │ │    LLM     │   │
                   │ └────────┘ └────────────┘   │
                   └─────────────────────────────┘
```

## 📁 Project Structure

```
virtual-shopping-assistant/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/      # REST API endpoints
│   │   ├── core/                  # Config, security, logging
│   │   ├── models/                # SQLAlchemy models
│   │   ├── schemas/               # Pydantic schemas
│   │   ├── services/              # Business logic
│   │   ├── ml/                    # ML pipelines
│   │   │   ├── vision/            # Computer vision
│   │   │   ├── tryon/             # Virtual try-on
│   │   │   ├── generation/        # AI generation
│   │   │   ├── search/            # Visual search
│   │   │   └── recommendations/   # Rec engine
│   │   ├── chat/                  # Conversational AI
│   │   └── tasks/                 # Celery tasks
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── app/                       # Next.js 14 app router
│   ├── components/                # React components
│   └── package.json
├── ml-models/                     # Model weights & configs
├── k8s/                           # Kubernetes manifests
├── monitoring/                    # Prometheus, Grafana
└── docker-compose.yml
```

## 🛠️ Tech Stack

### Backend
- FastAPI + Python 3.11
- PyTorch + ONNX Runtime
- MediaPipe, OpenCV, SAM
- Hugging Face Transformers
- LangChain + LLM APIs
- PostgreSQL + Redis
- Celery + RabbitMQ
- Qdrant Vector DB

### Frontend
- Next.js 14 + React 18
- Tailwind CSS + ShadCN UI
- React Query + Zustand
- Framer Motion
- Socket.IO Client

### AI/ML Models
- CLIP/BLIP for embeddings
- Stable Diffusion + ControlNet
- MediaPipe Pose/FaceMesh
- SAM for segmentation
- YOLOv8 for detection
- Sentence Transformers

## 🚀 Quick Start

```bash
# Clone and configure
git clone https://github.com/vishnudixit-everis/virtual-shopping-assistant.git
cd virtual-shopping-assistant
cp .env.example .env

# Start with Docker
docker-compose up -d

# Access
# Frontend: http://localhost:3000
# API Docs: http://localhost:8000/docs
# Grafana: http://localhost:3001
```

## 📊 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/v1/tryon/process` | Virtual try-on processing |
| `POST /api/v1/chat/message` | AI stylist chat |
| `GET /api/v1/recommendations` | Personalized recommendations |
| `POST /api/v1/search/visual` | Visual similarity search |
| `POST /api/v1/outfits/generate` | AI outfit generation |
| `WS /ws/tryon` | Real-time try-on updates |

## 🔐 Security Features

- JWT authentication with refresh tokens
- RBAC with role-based permissions
- Image upload validation & sanitization
- Rate limiting & DDoS protection
- Prompt injection defense
- OWASP best practices

## 📈 Performance

- GPU-optimized inference (TensorRT)
- Model quantization (INT8/FP16)
- Redis caching layer
- CDN for static assets
- Async processing with Celery
- Horizontal scaling with K8s

## 📝 License

MIT License - see LICENSE file for details.
