import os
import pandas as pd

script_dir = os.path.dirname(os.path.realpath(__file__))
os.chdir(script_dir)
print(f"Updated CWD: {os.getcwd()}")

from fastapi import FastAPI, File, UploadFile

from QA_pipeline import run_full_pipeline

app = FastAPI()


@app.post("/evaluate-file/")
async def evaluate_file(file: UploadFile = File(...)):

    file_extenstion = file.filename.split('.')[1].lower().strip()
    input_path = f'data/transcript.{file_extenstion}'
    output_path = f'data/output.{file_extenstion}'

    with open(input_path, 'wb') as fobj:
        content = await file.read()
        fobj.write(content)


    df = pd.read_excel(input_path)
    # print(df)

    df = run_full_pipeline(df)

    df.to_excel(output_path, index=False)

    return {"filepath": output_path, "message":"transcript processed Successfully..."}


