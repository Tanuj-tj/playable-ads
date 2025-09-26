import boto3
import os
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv()

class AWSServices:
    def __init__(self):
        self.s3_client = boto3.client(
            's3',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.sqs_client = boto3.client(
            'sqs',
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
            region_name=os.getenv('AWS_REGION', 'us-east-1')
        )
        self.bucket_name = os.getenv('S3_BUCKET_NAME')
        self.queue_url = os.getenv('SQS_QUEUE_URL')
    
    def upload_to_s3(self, file_content, key):
        try:
            self.s3_client.put_object(Bucket=self.bucket_name, Key=key, Body=file_content)
            return f"s3://{self.bucket_name}/{key}"
        except ClientError as e:
            raise Exception(f"S3 upload failed: {e}")
    
    def send_sqs_message(self, message_body):
        try:
            response = self.sqs_client.send_message(
                QueueUrl=self.queue_url,
                MessageBody=message_body
            )
            return response['MessageId']
        except ClientError as e:
            raise Exception(f"SQS send failed: {e}")
    
    def receive_sqs_messages(self):
        try:
            response = self.sqs_client.receive_message(
                QueueUrl=self.queue_url,
                MaxNumberOfMessages=1,
                WaitTimeSeconds=20
            )
            return response.get('Messages', [])
        except ClientError as e:
            raise Exception(f"SQS receive failed: {e}")
    
    def delete_sqs_message(self, receipt_handle):
        try:
            self.sqs_client.delete_message(
                QueueUrl=self.queue_url,
                ReceiptHandle=receipt_handle
            )
        except ClientError as e:
            raise Exception(f"SQS delete failed: {e}")

aws_services = AWSServices()