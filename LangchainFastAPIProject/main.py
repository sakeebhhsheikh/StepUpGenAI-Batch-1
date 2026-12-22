import os
import pandas as pd

script_dir = os.path.dirname(os.path.realpath(__file__))
os.chdir(script_dir)
print(f"Updated CWD: {os.getcwd()}")

from fastapi import FastAPI, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse

from src.pipeline.inference import run_full_pipeline

app = FastAPI(
    title="Custormer support QA Evaluator",
    version="1.0"
)

@app.get("/")
def home():
    return {"message" : "QA Evaluator API is running..."}


@app.post("/evaluate-file/")
async def evaluate_file(file: UploadFile = File(...)):
    try:
        file_extenstion = file.filename.split('.')[-1].lower().strip()

        if file_extenstion not in ['xlsx', 'csv']:
            return {"error" : "Please upload a valid file type."}
        
        input_path = f'data/input/transcripts.{file_extenstion}'
        output_path = f'data/output/output.{file_extenstion}'

        with open(input_path, 'wb') as fobj:
            content = await file.read()
            fobj.write(content)

        if file_extenstion == 'csv':
            df = pd.read_csv(input_path)
        elif file_extenstion == 'xlsx':
            df = pd.read_excel(input_path)

        # print(df)

        df = run_full_pipeline(df)

        df.to_excel(output_path, index=False)

        statuscode = 200
    except Exception as e:
        return JSONResponse(
            content={"Error":e}, 
            status_code=403
        )
    # return {"filepath": output_path, "message":"transcript processed Successfully..."}
    return FileResponse(
        path=output_path,
        status_code=statuscode
    )


# python -m pip install -r requirements.txt

# nginx
# apache2