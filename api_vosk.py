from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
import os
import uuid
import json
import wave
from vosk import Model, KaldiRecognizer

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- CONFIGURATION ---
MODEL_PATH = "vosk-model-small-en-us-0.15"   # <-- Chemin vers ton dossier modèle Vosk
SAMPLE_RATE = 16000
# ----------------------

if not os.path.exists(MODEL_PATH):
    print(f"ERREUR : Le modèle Vosk n'a pas été trouvé dans '{MODEL_PATH}'")
    exit(1)

print(f"Chargement du modèle Vosk depuis '{MODEL_PATH}'...")
model = Model(MODEL_PATH)
print("Modèle Vosk chargé !")

@app.post("/transcribe")
async def transcribe(file: UploadFile = File(...)):
    temp_filename = f"temp_{uuid.uuid4()}.wav"
    wf = None
    try:
        # 1. Sauvegarde le fichier reçu
        with open(temp_filename, "wb") as f:
            content = await file.read()
            f.write(content)

        # 2. Vérifie le format audio
        with wave.open(temp_filename, "rb") as wf_check:
            if wf_check.getnchannels() != 1 or wf_check.getframerate() != SAMPLE_RATE:
                return {
                    "error": f"L'audio doit être mono et à {SAMPLE_RATE} Hz. "
                             f"Reçu : {wf_check.getnchannels()} canaux, {wf_check.getframerate()} Hz"
                }

        # 3. Lance la reconnaissance
        wf = wave.open(temp_filename, "rb")
        recognizer = KaldiRecognizer(model, SAMPLE_RATE)
        recognizer.SetWords(True)

        words = []
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if recognizer.AcceptWaveform(data):
                res = json.loads(recognizer.Result())
                if "result" in res:
                    for w in res["result"]:
                        words.append({
                            "word": w["word"],
                            "start": w["start"],
                            "end": w["end"],
                            "confidence": w["conf"]
                        })

        # Résultat final
        res = json.loads(recognizer.FinalResult())
        if "result" in res:
            for w in res["result"]:
                words.append({
                    "word": w["word"],
                    "start": w["start"],
                    "end": w["end"],
                    "confidence": w["conf"]
                })

        return {"words": words}

    except Exception as e:
        return {"error": str(e)}
    finally:
        # Fermer le fichier wave s'il est ouvert
        if wf is not None:
            wf.close()
        # Maintenant on peut supprimer le fichier temporaire
        if os.path.exists(temp_filename):
            os.remove(temp_filename)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)