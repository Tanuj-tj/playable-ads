import json
import time
import subprocess
import os
import tempfile
import boto3
from PIL import Image
from dotenv import load_dotenv
from app.aws_services import aws_services
from app.database import SessionLocal, Job

load_dotenv()


# Output bucket for processed files
OUTPUT_BUCKET = os.getenv('OUTPUT_S3_BUCKET')
s3_client = boto3.client('s3')

def check_ffmpeg():
    """Check if FFmpeg is available"""
    try:
        subprocess.run(['ffmpeg', '-version'], capture_output=True, check=True)
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False

def process_video(input_path, output_dir, filename):
    """Convert video to 480p and 720p"""
    if not check_ffmpeg():
        print("FFmpeg not found. Skipping video processing.")
        return []
    
    resolutions = [(854, 480), (1280, 720)]
    output_files = []
    
    for width, height in resolutions:
        output_file = f"{output_dir}/{filename}_{height}p.mp4"
        cmd = [
            'ffmpeg', '-i', input_path, '-vf', f'scale={width}:{height}',
            '-c:v', 'libx264', '-crf', '23', '-c:a', 'aac', '-y', output_file
        ]
        subprocess.run(cmd, check=True)
        output_files.append(output_file)
    
    return output_files

def process_image(input_path, output_dir, filename):
    """Resize image to 800x600 and 1200x900"""
    sizes = [(800, 600), (1200, 900)]
    output_files = []
    
    with Image.open(input_path) as img:
        for width, height in sizes:
            resized = img.resize((width, height), Image.Resampling.LANCZOS)
            output_file = f"{output_dir}/{filename}_{width}x{height}.jpg"
            resized.save(output_file, 'JPEG', quality=85)
            output_files.append(output_file)
    
    return output_files

def download_from_s3(s3_path, local_path):
    """Download file from S3"""
    bucket = s3_path.split('/')[2]
    key = '/'.join(s3_path.split('/')[3:])
    s3_client.download_file(bucket, key, local_path)

def upload_to_s3(local_path, s3_key):
    """Upload file to output S3 bucket"""
    s3_client.upload_file(local_path, OUTPUT_BUCKET, s3_key)
    return f"s3://{OUTPUT_BUCKET}/{s3_key}"

def process_render_job(job_data):
    """Process video/image assets with FFmpeg and PIL"""
    job_id = job_data['job_id']
    project_id = job_data['project_id']
    asset_paths = job_data['asset_paths']
    
    db = SessionLocal()
    try:
        job = db.query(Job).filter(Job.id == job_id).first()
        if job:
            job.status = "processing"
            db.commit()
        
        print(f"Processing job {job_id} for project {project_id}")
        processed_files = []
        
        with tempfile.TemporaryDirectory() as temp_dir:
            for asset_path in asset_paths:
                filename = asset_path.split('/')[-1].split('.')[0]
                local_input = f"{temp_dir}/input_{filename}"
                
                # Download from S3
                download_from_s3(asset_path, local_input)
                
                # Determine file type and process
                if any(ext in asset_path.lower() for ext in ['.mp4', '.avi', '.mov']):
                    output_files = process_video(local_input, temp_dir, filename)
                elif any(ext in asset_path.lower() for ext in ['.jpg', '.jpeg', '.png']):
                    output_files = process_image(local_input, temp_dir, filename)
                else:
                    continue
                
                # Upload processed files
                for output_file in output_files:
                    s3_key = f"processed/{project_id}/{os.path.basename(output_file)}"
                    s3_url = upload_to_s3(output_file, s3_key)
                    processed_files.append(s3_url)
                    print(f"Uploaded: {s3_url}")
        
        if job:
            job.status = "done"
            db.commit()
        
        print(f"Job {job_id} completed. Processed {len(processed_files)} files")
            
    except Exception as e:
        print(f"Job {job_id} failed: {e}")
        if job:
            job.status = "failed"
            db.commit()
    finally:
        db.close()

def main():
    print("Worker started. Polling SQS queue...")
    
    while True:
        try:
            messages = aws_services.receive_sqs_messages()
            
            for message in messages:
                try:
                    job_data = json.loads(message['Body'])
                    process_render_job(job_data)
                    aws_services.delete_sqs_message(message['ReceiptHandle'])
                    print(f"Processed job {job_data['job_id']}")
                except Exception as e:
                    print(f"Error processing message: {e}")
                    
        except Exception as e:
            print(f"Error polling queue: {e}")
            time.sleep(10)

if __name__ == "__main__":
    main()