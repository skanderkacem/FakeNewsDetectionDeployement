"""
Celery tasks for training jobs (optional feature).
"""
import os
import json
import pandas as pd
from datetime import datetime
from django.core.files.base import ContentFile
from django.utils import timezone
from celery import shared_task
import logging

logger = logging.getLogger(__name__)


@shared_task
def process_training_job(training_job_id):
    """
    Process a training job asynchronously.
    
    This is a placeholder implementation. In a real scenario, you would:
    1. Load and validate the dataset
    2. Preprocess the data
    3. Train the model
    4. Save the new model
    5. Update the training job status
    """
    from .models import TrainingJob
    
    try:
        # Get the training job
        training_job = TrainingJob.objects.get(id=training_job_id)
        
        # Update status to running
        training_job.status = 'running'
        training_job.started_at = timezone.now()
        training_job.progress = 0
        training_job.save()
        
        # Create log content
        log_content = []
        log_content.append(f"[{datetime.now()}] Training job started")
        log_content.append(f"[{datetime.now()}] Dataset file: {training_job.dataset_file.name}")
        
        # Step 1: Load and validate dataset (10%)
        training_job.progress = 10
        training_job.save()
        log_content.append(f"[{datetime.now()}] Loading dataset...")
        
        dataset_path = training_job.dataset_file.path
        dataset = load_dataset(dataset_path)
        
        if dataset is None:
            raise Exception("Failed to load dataset")
        
        log_content.append(f"[{datetime.now()}] Dataset loaded successfully. Shape: {dataset.shape}")
        
        # Step 2: Validate dataset format (20%)
        training_job.progress = 20
        training_job.save()
        log_content.append(f"[{datetime.now()}] Validating dataset format...")
        
        validate_dataset_format(dataset)
        log_content.append(f"[{datetime.now()}] Dataset format validated")
        
        # Step 3: Preprocess data (40%)
        training_job.progress = 40
        training_job.save()
        log_content.append(f"[{datetime.now()}] Preprocessing data...")
        
        # Simulate preprocessing time
        import time
        time.sleep(2)
        
        log_content.append(f"[{datetime.now()}] Data preprocessing completed")
        
        # Step 4: Train model (80%)
        training_job.progress = 80
        training_job.save()
        log_content.append(f"[{datetime.now()}] Starting model training...")
        
        # Simulate training time
        time.sleep(5)
        
        log_content.append(f"[{datetime.now()}] Model training completed")
        
        # Step 5: Save model and finalize (100%)
        training_job.progress = 100
        training_job.status = 'completed'
        training_job.completed_at = timezone.now()
        
        log_content.append(f"[{datetime.now()}] Training job completed successfully")
        
        # Save log file
        log_text = '\n'.join(log_content)
        log_file = ContentFile(log_text.encode('utf-8'))
        training_job.log_file.save(
            f'training_log_{training_job_id}.txt',
            log_file,
            save=False
        )
        
        training_job.save()
        
        logger.info(f"Training job {training_job_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Training job {training_job_id} failed: {str(e)}")
        
        try:
            training_job = TrainingJob.objects.get(id=training_job_id)
            training_job.status = 'failed'
            training_job.completed_at = timezone.now()
            
            # Save error log
            error_log = f"[{datetime.now()}] Training job failed: {str(e)}"
            log_file = ContentFile(error_log.encode('utf-8'))
            training_job.log_file.save(
                f'training_error_log_{training_job_id}.txt',
                log_file,
                save=False
            )
            
            training_job.save()
        except Exception as save_error:
            logger.error(f"Failed to update training job status: {str(save_error)}")


def load_dataset(file_path):
    """
    Load dataset from file.
    """
    try:
        file_extension = os.path.splitext(file_path)[1].lower()
        
        if file_extension == '.csv':
            return pd.read_csv(file_path)
        elif file_extension == '.json':
            return pd.read_json(file_path)
        elif file_extension in ['.xlsx', '.xls']:
            return pd.read_excel(file_path)
        else:
            raise ValueError(f"Unsupported file format: {file_extension}")
            
    except Exception as e:
        logger.error(f"Error loading dataset: {str(e)}")
        return None


def validate_dataset_format(dataset):
    """
    Validate that the dataset has the required columns.
    """
    required_columns = ['title', 'label']
    optional_columns = ['content', 'image_path']
    
    # Check required columns
    missing_columns = [col for col in required_columns if col not in dataset.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    
    # Check data types
    if not pd.api.types.is_string_dtype(dataset['title']):
        raise ValueError("Column 'title' must be string type")
    
    if not pd.api.types.is_numeric_dtype(dataset['label']):
        raise ValueError("Column 'label' must be numeric type")
    
    # Check label values
    unique_labels = dataset['label'].unique()
    if not all(label in [0, 1] for label in unique_labels):
        raise ValueError("Column 'label' must contain only 0 (real) or 1 (fake) values")
    
    # Check for empty titles
    if dataset['title'].isnull().any() or (dataset['title'] == '').any():
        raise ValueError("Column 'title' cannot contain empty values")
    
    logger.info("Dataset validation passed")


def simulate_training():
    """
    Simulate the actual training process.
    In a real implementation, this would:
    1. Split the data into train/validation sets
    2. Create data loaders
    3. Initialize the model
    4. Train the model with the new data
    5. Evaluate the model
    6. Save the improved model
    """
    # This is just a placeholder
    # Real training would involve PyTorch/TensorFlow code
    pass


# Utility function to schedule training
def schedule_training(training_job_id):
    """
    Schedule a training job to be processed asynchronously.
    """
    try:
        # Use Celery to process the training job asynchronously
        process_training_job.delay(training_job_id)
        logger.info(f"Training job {training_job_id} scheduled successfully")
    except Exception as e:
        logger.error(f"Failed to schedule training job {training_job_id}: {str(e)}")
        
        # Update job status to failed if scheduling fails
        try:
            from .models import TrainingJob
            training_job = TrainingJob.objects.get(id=training_job_id)
            training_job.status = 'failed'
            training_job.completed_at = timezone.now()
            training_job.save()
        except Exception as update_error:
            logger.error(f"Failed to update training job status: {str(update_error)}")
