# Playable Ads SaaS Backend

Minimal backend prototype for a SaaS platform that generates playable ads with FastAPI, PostgreSQL, AWS S3, and SQS.

## Features

- **Project Management**: Create and manage ad projects
- **Asset Storage**: Upload video/image assets to AWS S3
- **Asynchronous Rendering**: Queue-based video processing with SQS
- **Analytics Logging**: Track user events and interactions
- **Containerized**: Docker support for easy deployment

## Quick Start

### Prerequisites

- Docker and Docker Compose
- AWS account with S3 bucket and SQS queue
- Python 3.11+ (for local development)

### AWS Setup

#### 1. Create S3 Bucket
1. Go to [AWS S3 Console](https://console.aws.amazon.com/s3/)
2. Click "Create bucket"
3. Enter bucket name (e.g., `playable-ads-bucket-yourname`)
4. Select region (e.g., `us-east-1`)
5. Keep default settings and click "Create bucket"

#### 2. Create SQS Queue
1. Go to [AWS SQS Console](https://console.aws.amazon.com/sqs/)
2. Click "Create queue"
3. Select "Standard" queue type
4. Enter name (e.g., `render-queue`)
5. Keep default settings and click "Create queue"
6. Copy the queue URL from the details page

#### 3. Create IAM User
1. Go to [AWS IAM Console](https://console.aws.amazon.com/iam/)
2. Click "Users" → "Create user"
3. Enter username (e.g., `playable-ads-user`)
4. Click "Next" → "Attach policies directly"
5. Add these policies:
   - `AmazonS3FullAccess`
   - `AmazonSQSFullAccess`
6. Click "Create user"
7. Go to user details → "Security credentials" → "Create access key"
8. Select "Application running outside AWS" → "Create access key"
9. Copy Access Key ID and Secret Access Key

### Setup

1. **Clone and configure**:
```bash
git clone <repository-url>
cd Playable_Ads
cp .env.example .env
```

2. **Configure AWS credentials in `.env`**:
```
AWS_ACCESS_KEY_ID=your_access_key
AWS_SECRET_ACCESS_KEY=your_secret_key
AWS_REGION=us-east-1
S3_BUCKET_NAME=your-bucket-name
SQS_QUEUE_URL=https://sqs.us-east-1.amazonaws.com/123456789012/your-queue
```

3. **Run with Docker**:
```bash
docker-compose up --build
```

The API will be available at `http://localhost:8000`

### Local Development

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Start PostgreSQL**:
```bash
docker run -d -p 5432:5432 -e POSTGRES_DB=playable_ads -e POSTGRES_USER=user -e POSTGRES_PASSWORD=password postgres:15
```

3. **Run API**:
```bash
uvicorn app.main:app --reload
```

4. **Run worker** (separate terminal):
```bash
python worker.py
```

## API Endpoints

### Projects
- `POST /projects` - Create new project
- `POST /projects/{id}/assets` - Upload asset file
- `POST /projects/{id}/render` - Queue rendering job

### Jobs
- `GET /jobs/{id}` - Check job status

### Analytics
- `POST /analytics` - Log user events

## Database Schema

- **projects**: id, title, description, created_at
- **assets**: id, project_id, filename, s3_path, created_at
- **jobs**: id, project_id, status, created_at, updated_at
- **analytics**: id, project_id, event_type, created_at

## Architecture

1. **API Layer**: FastAPI handles HTTP requests
2. **Database**: PostgreSQL stores project data and job status
3. **Storage**: AWS S3 stores asset files
4. **Queue**: AWS SQS manages async rendering jobs
5. **Worker**: Background process handles video rendering with FFmpeg

## Usage Examples

```bash
# Create project
curl -X POST "http://localhost:8000/projects" \
  -H "Content-Type: application/json" \
  -d '{"title": "My Ad", "description": "Test ad project"}'

# Upload asset
curl -X POST "http://localhost:8000/projects/1/assets" \
  -F "file=@video.mp4"

# Start rendering
curl -X POST "http://localhost:8000/projects/1/render"

# Check job status
curl "http://localhost:8000/jobs/1"

# Log analytics
curl -X POST "http://localhost:8000/analytics" \
  -H "Content-Type: application/json" \
  -d '{"project_id": 1, "event_type": "play"}'
```