import pandas as pd

##==> Load Transcript
def load_transcripts(file_path = "data/input/transcripts.xlsx"):
    df = pd.read_excel(file_path)

    return df
