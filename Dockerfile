
# 1. Start with an official Python image
FROM python:3.13-slim

# 2. Prevent Python from creating cache files
ENV PYTHONDONTWRITEBYTECODE=1

# 3. Display Python logs immediately
ENV PYTHONUNBUFFERED=1

# 4. Set the working directory inside the container
WORKDIR /code

# 5. Copy the requirements file
COPY requirements.txt .

# 6. Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# 7. Copy the project files
COPY . .

# 8. Create a non-root application user and give it ownership of the project
RUN useradd --create-home appuser \
    && chown -R appuser:appuser /code

# 9. Switch to the non-root application user
USER appuser

# 10. Document the port used by FastAPI
EXPOSE 8000

# 11. Start the FastAPI application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
