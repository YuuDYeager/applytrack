from fastapi import FastAPI

app = FastAPI(title="ApplyTrack API")


@app.get("/")
def home():
    return {
        "message": "ApplyTrack Backend Running Successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
