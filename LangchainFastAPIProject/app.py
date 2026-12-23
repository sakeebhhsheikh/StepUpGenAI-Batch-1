import os
import uuid
import pandas as pd

from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse

from src.pipeline.inference import run_full_pipeline


app = FastAPI(
    title="Customer Support QA Evaluator",
    version="1.0"
)


@app.get("/")
def health_check():
    return {"message": "QA Evaluator API is running"}


@app.post("/evaluate-file")
async def evaluate_file(file: UploadFile = File(...)):

    # -----------------------------
    # Validate file type
    # -----------------------------
    
    allowed_extensions = [".csv", ".xlsx"]

    file_extension = os.path.splitext(file.filename)[1].lower()

    if file_extension not in allowed_extensions:
        return {
            "error": "Please upload a CSV or XLSX file"
        }

    # -----------------------------
    # Create temporary paths
    # -----------------------------

    input_path = f"data/input/{uuid.uuid4()}{file_extension}"
    output_path = f"data/output/output_{uuid.uuid4()}.xlsx"

    # -----------------------------
    # Save uploaded file
    # -----------------------------

    # “Start reading the file, and while waiting for it to finish, the server can do other work.”

    with open(input_path, "wb") as f:
        content = await file.read()
        f.write(content)

    # -----------------------------
    # Load dataframe dynamically
    # -----------------------------

    if file_extension == ".csv":
        df = pd.read_csv(input_path)

    elif file_extension == ".xlsx":
        df = pd.read_excel(input_path)

    # -----------------------------
    # Run pipeline
    # -----------------------------

    output_df = run_full_pipeline(df)

    # -----------------------------
    # Save output
    # -----------------------------

    output_df.to_excel(output_path, index=False)

    # -----------------------------
    # Return output file
    # -----------------------------

    return FileResponse(
        path=output_path,
        filename="qa_output.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


# uvicorn app:app --reload