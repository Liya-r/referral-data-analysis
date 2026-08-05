# Use official Python image
FROM python:3.14-slim

# Set working directory inside container
WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code and data
COPY main.py .
COPY *.csv .

# Command to run the application
CMD ["python", "main.py"]