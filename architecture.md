# Playable Ads SaaS Backend - Architecture Documentation

## Overview

This is a minimal backend prototype for a SaaS platform that generates playable ads. The system follows a microservices architecture with asynchronous job processing, built using FastAPI, PostgreSQL, AWS S3, and SQS.

## System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend UI   │    │   FastAPI API   │    │  Background     │
│   (HTML/CSS/JS) │◄──►│   Server        │    │  Worker         │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │                        │
                              ▼                        ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   PostgreSQL    │    │   AWS Services  │
                       │   Database      │    │   (S3 + SQS)    │
                       └─────────────────┘    └─────────────────┘
```

## Project Structure

```
Playable_Ads/
├── app/                    # Main application package
│   ├── __init__.py        # Package initializer
│   ├── main.py            # FastAPI application and routes
│   ├── database.py        # Database models and connection
│   ├── schemas.py         # Pydantic request/response schemas
│   └── aws_services.py    # AWS S3 and SQS integration
├── static/                # Frontend UI files
│   ├── index.html         # Main UI interface
│   ├── style.css          # UI styling
│   └── script.js          # Frontend JavaScript
├── worker.py              # Background job processor
├── requirements.txt       # Python dependencies
├── Dockerfile            # Container configuration
├── docker-compose.yml    # Multi-service orchestration
├── .env                  # Environment variables
├── .env.example          # Environment template
├── init_db.sql           # Database schema SQL
├── create_tables.py      # Database table creation script
└── README.md             # Setup and usage guide
```

## Core Components

### 1. FastAPI Application (`app/main.py`)

**Purpose**: Main HTTP API server that handles all client requests and coordinates with other services.

#### Key Classes and Functions:

**`app = FastAPI(title="Playable Ads API")`**
- Main FastAPI application instance
- Configured with CORS middleware for cross-origin requests
- Serves static files for the UI

**API Endpoints:**

**`create_project(project: ProjectCreate, db: Session)`**
- **Route**: `POST /projects`
- **Purpose**: Creates a new ad project
- **Input**: ProjectCreate schema (title, description)
- **Output**: ProjectResponse with created project data
- **Process**: 
  1. Creates new Project database record
  2. Commits to database
  3. Returns project details with auto-generated ID

**`upload_asset(project_id: int, file: UploadFile, db: Session)`**
- **Route**: `POST /projects/{project_id}/assets`
- **Purpose**: Uploads video/image assets to S3 and links to project
- **Input**: Project ID and file upload
- **Output**: Success message with S3 path
- **Process**:
  1. Validates project exists
  2. Reads file content
  3. Generates unique S3 key with UUID
  4. Uploads to S3 via aws_services
  5. Creates Asset database record with S3 path

**`get_job_status(job_id: int, db: Session)`**
- **Route**: `GET /jobs/{job_id}`
- **Purpose**: Retrieves current status of rendering job
- **Input**: Job ID
- **Output**: JobResponse with status and timestamps
- **Process**: Queries Job table and returns current status

**`render_project(project_id: int, db: Session)`**
- **Route**: `POST /projects/{project_id}/render`
- **Purpose**: Queues asynchronous rendering job
- **Input**: Project ID
- **Output**: Job ID and queued status
- **Process**:
  1. Validates project exists
  2. Retrieves all project assets
  3. Creates new Job record with "pending" status
  4. Sends message to SQS queue with job details
  5. Returns job ID for status tracking

**`log_analytics(analytics: AnalyticsCreate, db: Session)`**
- **Route**: `POST /analytics`
- **Purpose**: Logs user interaction events
- **Input**: AnalyticsCreate schema (project_id, event_type)
- **Output**: Success confirmation
- **Process**: Creates Analytics database record

### 2. Database Layer (`app/database.py`)

**Purpose**: Defines database models, connection management, and ORM relationships.

#### Configuration:

**`DATABASE_URL`**: PostgreSQL connection string from environment
**`engine`**: SQLAlchemy database engine
**`SessionLocal`**: Database session factory
**`Base`**: Declarative base for all models

#### Database Models:

**`Project` Class**
- **Table**: `projects`
- **Purpose**: Stores ad project metadata
- **Fields**:
  - `id`: Primary key (auto-increment)
  - `title`: Project name (required)
  - `description`: Optional project description
  - `created_at`: Timestamp (auto-generated)
- **Relationships**: One-to-many with Asset model

**`Asset` Class**
- **Table**: `assets`
- **Purpose**: Tracks uploaded files and their S3 locations
- **Fields**:
  - `id`: Primary key
  - `project_id`: Foreign key to projects table
  - `filename`: Original file name
  - `s3_path`: Full S3 URL path
  - `created_at`: Upload timestamp
- **Relationships**: Many-to-one with Project model

**`Job` Class**
- **Table**: `jobs`
- **Purpose**: Tracks rendering job status and progress
- **Fields**:
  - `id`: Primary key
  - `project_id`: Foreign key to projects table
  - `status`: Current job state (pending/processing/done/failed)
  - `created_at`: Job creation timestamp
  - `updated_at`: Last status update timestamp

**`Analytics` Class**
- **Table**: `analytics`
- **Purpose**: Logs user interaction events for tracking
- **Fields**:
  - `id`: Primary key
  - `project_id`: Foreign key to projects table
  - `event_type`: Type of event (play/click/impression)
  - `created_at`: Event timestamp

**`get_db()` Function**
- **Purpose**: Database session dependency injection
- **Returns**: SQLAlchemy session for database operations
- **Usage**: Used as FastAPI dependency for automatic session management

### 3. Data Validation (`app/schemas.py`)

**Purpose**: Pydantic models for request/response validation and serialization.

**`ProjectCreate` Schema**
- **Purpose**: Validates project creation requests
- **Fields**: title (required), description (optional)

**`ProjectResponse` Schema**
- **Purpose**: Formats project data in API responses
- **Fields**: id, title, description, created_at
- **Config**: `from_attributes = True` for ORM compatibility

**`JobResponse` Schema**
- **Purpose**: Formats job status in API responses
- **Fields**: id, project_id, status, created_at, updated_at

**`AnalyticsCreate` Schema**
- **Purpose**: Validates analytics logging requests
- **Fields**: project_id, event_type

### 4. AWS Integration (`app/aws_services.py`)

**Purpose**: Handles all AWS service interactions (S3 storage and SQS messaging).

**`AWSServices` Class**

**Initialization**:
- Creates S3 and SQS clients with credentials from environment
- Stores bucket name and queue URL for operations

**`upload_to_s3(file_content, key)` Method**
- **Purpose**: Uploads file content to S3 bucket
- **Input**: File bytes and S3 object key
- **Output**: Full S3 URL path
- **Error Handling**: Catches ClientError and raises custom exception

**`send_sqs_message(message_body)` Method**
- **Purpose**: Sends job message to SQS queue
- **Input**: JSON string with job details
- **Output**: SQS message ID
- **Usage**: Triggered when render job is queued

**`receive_sqs_messages()` Method**
- **Purpose**: Polls SQS queue for new messages
- **Output**: List of messages (max 1 per call)
- **Configuration**: 20-second long polling for efficiency

**`delete_sqs_message(receipt_handle)` Method**
- **Purpose**: Removes processed message from queue
- **Input**: Message receipt handle from SQS
- **Usage**: Called after successful job processing

**`aws_services` Instance**: Global singleton for use across application

### 5. Background Worker (`worker.py`)

**Purpose**: Processes rendering jobs asynchronously, handling video/image processing with FFmpeg and PIL.

#### Key Functions:

**`check_ffmpeg()` Function**
- **Purpose**: Verifies FFmpeg availability on system
- **Returns**: Boolean indicating if FFmpeg is installed
- **Usage**: Prevents video processing failures

**`process_video(input_path, output_dir, filename)` Function**
- **Purpose**: Converts videos to multiple resolutions using FFmpeg
- **Input**: Local file path, output directory, base filename
- **Output**: List of processed video file paths
- **Resolutions**: 480p (854x480) and 720p (1280x720)
- **Settings**: H.264 codec, CRF 23 quality, AAC audio

**`process_image(input_path, output_dir, filename)` Function**
- **Purpose**: Resizes images to multiple dimensions using PIL
- **Input**: Local file path, output directory, base filename
- **Output**: List of processed image file paths
- **Sizes**: 800x600 and 1200x900 pixels
- **Settings**: JPEG format, 85% quality, Lanczos resampling

**`download_from_s3(s3_path, local_path)` Function**
- **Purpose**: Downloads asset from S3 to local temporary file
- **Input**: S3 URL and local file path
- **Process**: Parses S3 URL to extract bucket and key

**`upload_to_s3(local_path, s3_key)` Function**
- **Purpose**: Uploads processed file to output S3 bucket
- **Input**: Local file path and desired S3 key
- **Output**: Full S3 URL of uploaded file

**`process_render_job(job_data)` Function**
- **Purpose**: Main job processing orchestrator
- **Input**: Job data from SQS message (job_id, project_id, asset_paths)
- **Process**:
  1. Updates job status to "processing"
  2. Creates temporary directory for file operations
  3. Downloads each asset from S3
  4. Determines file type (video/image) and processes accordingly
  5. Uploads all processed files to output bucket
  6. Updates job status to "done" or "failed"
  7. Cleans up temporary files

**`main()` Function**
- **Purpose**: Worker main loop
- **Process**:
  1. Continuously polls SQS queue
  2. Processes received messages
  3. Deletes successfully processed messages
  4. Handles errors with retry logic

### 6. Frontend UI (`static/`)

#### HTML Structure (`index.html`)
- **Purpose**: Provides web interface for all API operations
- **Sections**:
  - Project creation form
  - Asset upload form
  - Render job initiation
  - Job status checking
  - Analytics event logging
  - Results display area

#### Styling (`style.css`)
- **Purpose**: Modern, responsive design for the UI
- **Features**:
  - Card-based layout
  - Mobile-friendly responsive design
  - Success/error color coding
  - Clean typography and spacing

#### JavaScript Logic (`script.js`)
- **Purpose**: Handles all client-side API interactions
- **Key Functions**:
  - Form submission handlers for each API endpoint
  - Fetch API calls with proper error handling
  - JSON response formatting and display
  - Form validation and reset after successful operations

### 7. Configuration Files

#### Docker Configuration (`Dockerfile`)
- **Purpose**: Containerizes the application
- **Features**:
  - Python 3.11 slim base image
  - FFmpeg installation for video processing
  - Application dependencies installation
  - Uvicorn server configuration

#### Docker Compose (`docker-compose.yml`)
- **Purpose**: Orchestrates multi-service deployment
- **Services**:
  - `db`: PostgreSQL database with health checks
  - `api`: FastAPI application server
  - `worker`: Background job processor
- **Features**:
  - Service dependencies and health checks
  - Volume persistence for database
  - Environment variable injection

#### Environment Configuration (`.env`)
- **Purpose**: Stores sensitive configuration
- **Variables**:
  - Database connection string
  - AWS credentials and region
  - S3 bucket names (input and output)
  - SQS queue URL

## Data Flow

### 1. Project Creation Flow
```
Client → POST /projects → FastAPI → PostgreSQL → Response
```

### 2. Asset Upload Flow
```
Client → POST /projects/{id}/assets → FastAPI → AWS S3 → PostgreSQL → Response
```

### 3. Rendering Flow
```
Client → POST /projects/{id}/render → FastAPI → PostgreSQL (Job) → AWS SQS → Response
Worker → SQS Poll → Download S3 → Process (FFmpeg/PIL) → Upload S3 → Update Job Status
```

### 4. Status Check Flow
```
Client → GET /jobs/{id} → FastAPI → PostgreSQL → Response
```

## Security Considerations

1. **AWS Credentials**: Stored in environment variables, not in code
2. **Database**: Uses parameterized queries via SQLAlchemy ORM
3. **File Upload**: Validates file types and generates unique S3 keys
4. **CORS**: Configured for development (should be restricted in production)

## Scalability Features

1. **Asynchronous Processing**: SQS decouples API from heavy processing
2. **Horizontal Scaling**: Worker processes can be scaled independently
3. **Cloud Storage**: S3 provides unlimited storage capacity
4. **Database**: PostgreSQL supports read replicas and sharding
5. **Containerization**: Docker enables easy deployment and scaling

## Error Handling

1. **API Level**: HTTP status codes and error messages
2. **Database Level**: Transaction rollback on failures
3. **AWS Level**: Retry logic and error logging
4. **Worker Level**: Job status updates on failures
5. **Frontend Level**: User-friendly error display

## Monitoring and Logging

1. **SQS Metrics**: Available in AWS CloudWatch
2. **Database Logs**: PostgreSQL query logging
3. **Application Logs**: Python logging to stdout
4. **Job Status**: Tracked in database for audit trail

This architecture provides a solid foundation for a playable ads SaaS platform with room for future enhancements like user authentication, payment processing, and advanced analytics.