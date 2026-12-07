import os
import json
from dotenv import load_dotenv
import pandas as pd
from tqdm import tqdm

from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

from langchain_core.prompts import PromptTemplate
from langchain_core.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field

# Find the directory where this script is located
script_dir = os.path.dirname(os.path.realpath(__file__))
# Set the CWD to the script's directory
os.chdir(script_dir)
print(f"Updated CWD: {os.getcwd()}")


##==> Load LLM Configuraton from JSON
def load_config(config_path: str = "config.json"):
    load_dotenv()

    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found at: {config_path}")
    
    with open(config_path, "r") as f:
        config = json.load(f)

    return config

##==> Load Transcript
def load_transcripts(file_path = "transcripts.xlsx"):
    df = pd.read_excel(file_path)

    return df


##==> Load LLM model configuration
def load_llm(config):
    provider = os.getenv("LLM_PROVIDER")

    if provider is None:
        raise ValueError("LLM_PROVIDER not set in env")
    
    provider = provider.lower()

    if provider == "openai":
        return ChatOpenAI(
            model = config["llm"]["openai_model"],
            temperature = config["llm"]["temperature"]
        )
    elif provider == "openai":
        return ChatGoogleGenerativeAI(
            model = config["llm"]["gemini_model"],
            temperature = config["llm"]["temperature"]
        )
    else:
        raise ValueError(f"Invalid LLM_PROVIDER: {provider}")

# ============================================================================================================
##==> Build Classification Chain

# Schema
class ClassificationOutput(BaseModel):
    call_type: str = Field(description="Type of customer call")
    confidence: float = Field(description="Confidence score between 0 and 1")

# Chain Builder
def get_classification_chain(llm, config):

    parser = PydanticOutputParser(pydantic_object = ClassificationOutput)

    # prompt
    prompt = PromptTemplate(
        template="""
        You are a call classification assistant.

        Classify the following customer support transcript into one of these categories:
        {labels}

        Transcript:
        {transcript}

        {format_instructions}
        """,
        input_variables=["transcript"],
        partial_variables={
            "format_instructions": parser.get_format_instructions(),
            "labels": config["classification"]["labels"]
        }
    )

    classification_chain = prompt | llm | parser
    return classification_chain
# ============================================================================================================

##==> Routing logic : Set Evaluation Plan in DF

def route_call(call_type):
    if call_type == "billing":
        return ["knowledge_accuracy", "resolution_quality"]
    
    elif call_type == "claims":
        return ["knowledge_accuracy", "resolution_quality"]
    
    elif call_type == "complaint":
        return ["tone_accuracy", "resolution_quality"]
    
    elif call_type == "general_query":
        return ["knowledge_accuracy"]
    
    else:
        return ["knowledge_accuracy"]
    

# Apply Routing to df
def apply_routing(df):
    df["evaluation_plan"] = df["predicted_call_type"].apply(route_call)
    return df

# ============================================================================================================

##==> Get Evaluation Chains

# =============================================================
# Tone Evaluation
# =============================================================
class ToneEvaluation(BaseModel):
    score: int = Field(description="Score between 1 and 5")
    reasoning: str = Field(description="Explanation of the score")

def get_tone_chain(llm):
    parser = PydanticOutputParser(pydantic_object = ToneEvaluation)

    prompt = PromptTemplate(
        template="""
        You are a QA evaluator for customer support calls.

        Evaluate the agent's tone and empathy in the following transcript.

        Consider:
        - Did the agent acknowledge the customer's issue?
        - Was the tone polite and professional?
        - Did the agent show empathy?

        Transcript:
        {transcript}

        {format_instructions}
        """,
        input_variables=["transcript"],
        partial_variables={
            "format_instructions": parser.get_format_instructions()
        }
    )

    return prompt | llm | parser



# =============================================================
# Knowledge Evaluation
# =============================================================
class KnowledgeEvaluation(BaseModel):
    score: int = Field(description="Score between 1 and 5")
    reasoning: str = Field(description="Explanation of the score")

def get_knowledge_chain(llm):
    parser = PydanticOutputParser(pydantic_object = KnowledgeEvaluation)

    prompt = PromptTemplate(
        template="""
        You are a QA evaluator for customer support calls.

        Evaluate the agent's knowledge accuracy and clarity.

        Consider:
        - Did the agent provide correct and relevant information?
        - Was the explanation clear and easy to understand?
        - Did the agent avoid vague or misleading statements?

        IMPORTANT:
        - If the transcript does not contain enough information, give a moderate score (2 or 3) and explain why.

        Transcript:
        {transcript}

        {format_instructions}
        """,
        input_variables=["transcript"],
        partial_variables={
            "format_instructions": parser.get_format_instructions()
        }
    )

    return prompt | llm | parser



# =============================================================
# Resolution Evaluation
# =============================================================

class ResolutionEvaluation(BaseModel):
    score: int = Field(description="Score between 1 and 5")
    reasoning: str = Field(description="Explanation of the score")


def get_resolution_chain(llm):
    parser = PydanticOutputParser(pydantic_object=ResolutionEvaluation)

    prompt = PromptTemplate(
        template="""
        You are a QA evaluator for customer support calls.

        Evaluate the resolution quality of the agent.

        Consider:
        - Did the agent fully resolve the customer's issue?
        - Were next steps clearly communicated?
        - Did the agent confirm resolution before ending?

        Transcript:
        {transcript}

        {format_instructions}
        """,
        input_variables=["transcript"],
        partial_variables={
            "format_instructions": parser.get_format_instructions()
        }
    )

    return prompt | llm | parser

# ============================================================================================================

# Final Report Schema
class FinalReport(BaseModel):
    summary: str = Field(description="Overall evaluation summary")
    recommendations: list[str] = Field(description="List of actionable improvements")


# Final Report Chain
def get_final_report_chain(llm):
    """
    Creates final QA reporting chain.
    """

    parser = PydanticOutputParser(pydantic_object=FinalReport)

    prompt = PromptTemplate(
        template="""
        You are a QA manager reviewing customer support calls.

        Based on the evaluation results below, generate:

        1. A concise summary of the agent's performance
        2. A list of actionable recommendations for improvement

        Evaluation Data:
        {evaluation_output}

        IMPORTANT:
        - Be specific and practical
        - Do not repeat scores
        - Focus on improvement

        {format_instructions}
        """,
        input_variables=["evaluation_output"],
        partial_variables={
            "format_instructions": parser.get_format_instructions()
        }
    )

    return prompt | llm | parser


# ============================================================================================================

###==> Running Pipelines

# Classification Step
def run_classification(df, classification_chain):
    result = []

    for i, row in tqdm(df.iterrows(), total = len(df), desc = "Classifying Communications"):
        
        try:

            output = classification_chain.invoke(
                {"transcript": row["transcript"]}
            )

            result.append(
                {"call_id": row["call_id"],
                "predicted_call_type": output.call_type,
                "confidence": output.confidence}
            )

        except Exception as e:
            print(f"Error at row:{i}: {e}")

            result.append(
                {"call_id": row["call_id"],
                "predicted_call_type": None,
                "confidence": None}
            )

    result_df = pd.DataFrame(result)
    df = df.merge(result_df, on = "call_id")

    return df

# ===========================================================================

# Evaluation Step
def run_evaluations(transcript, eval_plan, tone_chain, knowledge_chain, resolution_chain):
    
    results = {}

    if "tone_accuracy" or "tone_empathy" in eval_plan:
        try:
            tone_result = tone_chain.invoke({"transcript": transcript})
            results["tone"] = tone_result.model_dump()
        except Exception as e:
            results["tone"] = {"error": str(e)}

    if "knowledge_accuracy" in eval_plan:
        try:
            knowledge_result = knowledge_chain.invoke({"transcript": transcript})
            results["knowledge"] = knowledge_result.model_dump()
        except Exception as e:
            results["knowledge"] = {"error": str(e)}
            
    if "resolution_quality" in eval_plan:
        try:
            resolution_result = resolution_chain.invoke({"transcript": transcript})
            results["resolution"] = resolution_result.model_dump()
        except Exception as e:
            results["resolution"] = {"error": str(e)}

    return results


def apply_evaluations(df, tone_chain, knowledge_chain, resolution_chain):

    evaluation_outputs = []

    for i, row in tqdm(df.iterrows(), total=len(df), desc="Running Evaluations"):
        output = run_evaluations(
            transcript = row["transcript"],
            eval_plan=row["evaluation_plan"],
            tone_chain=tone_chain,
            knowledge_chain=knowledge_chain,
            resolution_chain=resolution_chain
        )

        evaluation_outputs.append({
            "call_id": row["call_id"],
            "evaluation_output": output
        })

    eval_df = pd.DataFrame(evaluation_outputs)
    df = df.merge(eval_df, on="call_id")

    return df

# ===========================================================================
# Final Reporting Step
def generate_final_report(evaluation_output, final_chain):
    
    try:
        
        result = final_chain.invoke({"evaluation_output": evaluation_output})

        return {
            "summary": result.summary,
            "recommendations": result.recommendations
        }
    
    except Exception as e:
        return {
            "summary": None,
            "recommendations": None,
            "error": str(e)
        }
    

def apply_final_reports(df, final_chain):

    final_outputs = []

    for i, row in tqdm(df.iterrows(), total=len(df), desc="Generate Final Reports"):
        output = generate_final_report(
            evaluation_output=row["evaluation_output"],
            final_chain=final_chain
        )

        final_outputs.append(
            {
                "call_id": row["call_id"],
                "summary": output.get("summary"),
                "recommendations": output.get("recommendations")
            }
        )

    final_df = pd.DataFrame(final_outputs)
    df = df.merge(final_df, on = "call_id")

    return df

# ===========================================================================
##==> Save Final output to excel file
def save_dataframe(df, file_path = "output.xlsx"):
    df.to_excel(file_path, index = False)
# ===========================================================================
# ===========================================================================


def main():
    
    # load config + data
    config = load_config()
    df = load_transcripts()

    # initialize LLM
    llm = load_llm(config)

    # Create chain objects
    classification_chain = get_classification_chain(llm, config)
    tone_chain = get_tone_chain(llm)
    knowledge_chain = get_knowledge_chain(llm)
    resolution_chain = get_resolution_chain(llm)
    final_chain = get_final_report_chain(llm)

    # Pipeline execution
    df = run_classification(df, classification_chain)
    df = apply_routing(df)
    df = apply_evaluations(df, tone_chain, knowledge_chain, resolution_chain)
    df = apply_final_reports(df, final_chain)    

    # save output
    save_dataframe(df)
    print("\n\nPipeline Executed successfully!!!")

if __name__ == "__main__"    :
    main()