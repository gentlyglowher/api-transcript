FROM python:3.10-slim

WORKDIR /app

# Installation de ffmpeg (nécessaire pour certains traitements audio)
RUN apt-get update && apt-get install -y ffmpeg wget unzip && rm -rf /var/lib/apt/lists/*

# Copie des dépendances
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Téléchargement du modèle Vosk anglais small pendant la construction de l'image
RUN wget -q https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip && \
    unzip vosk-model-small-en-us-0.15.zip && \
    mv vosk-model-small-en-us-0.15 model && \
    rm vosk-model-small-en-us-0.15.zip

# Copie du code
COPY api_vosk.py .

# Port utilisé par Hugging Face
ENV PORT=7860
EXPOSE 7860

CMD ["uvicorn", "api_vosk:app", "--host", "0.0.0.0", "--port", "7860"]