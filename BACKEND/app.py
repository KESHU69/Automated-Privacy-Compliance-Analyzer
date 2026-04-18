from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from analyzer import analyze_policy
import os
import shutil

# Initialize the API
app = FastAPI(title="Privacy Policy Analyzer API")

# Configure CORS (Allows the frontend to communicate with this backend)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins for development
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods (GET, POST, etc.)
    allow_headers=["*"],
)

# Create a temporary directory to store uploaded PDFs during analysis
UPLOAD_DIR = "temp_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@app.get("/")
def read_root():
    return {"message": "APCA Backend is active. Send a POST request to /api/audit to analyze a document."}

@app.post("/api/audit")
async def audit_document(file: UploadFile = File(...)):
    """Endpoint that receives a PDF, runs the AI audit, and returns the report."""
    
    if not file.filename.endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
    
    # Save the uploaded file temporarily
    file_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        # Run our AI analyzer engine!
        report = analyze_policy(file_path)
        
        # Clean up the temporary file so we don't waste storage
        os.remove(file_path)
        
        return {
            "status": "success", 
            "filename": file.filename, 
            "report": report
        }
        
    except Exception as e:
        # Clean up the file even if the AI crashes
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    # This runs the server on port 8000
    uvicorn.run(app, host="127.0.0.1", port=8000)