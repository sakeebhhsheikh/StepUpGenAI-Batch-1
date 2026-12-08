import os
script_dir = os.path.dirname(os.path.realpath(__file__))
os.chdir(script_dir)
print(f"Updated CWD: {os.getcwd()}")

from lanchain_code import (
    load_config,
    load_llm,
    get_classification_chain,
    get_tone_chain,
    get_knowledge_chain,
    get_resolution_chain,
    get_final_report_chain,
    run_classification,
    apply_routing,
    apply_evaluations,
    apply_final_reports

)

def run_full_pipeline(df):
    # Load config
    config = load_config()

    # Initialize LLM
    llm = load_llm(config)

    # Initialize chains
    classification_chain = get_classification_chain(llm, config)

    tone_chain = get_tone_chain(llm)
    knowledge_chain = get_knowledge_chain(llm)
    resolution_chain = get_resolution_chain(llm)

    final_chain = get_final_report_chain(llm)

    # Execute pipeline
    df = run_classification(df, classification_chain)

    df = apply_routing(df)

    df = apply_evaluations(
        df,
        tone_chain,
        knowledge_chain,
        resolution_chain
    )

    df = apply_final_reports(df, final_chain)

    return df
