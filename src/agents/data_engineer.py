from inspect_ai.agent import Agent, AgentPrompt, agent
from inspect_ai.agent import react
from inspect_ai.tool import bash, python
from inspect_evals.cti_realm.core.tools import (
    get_table_schema,
    list_kusto_tables,
    sample_table_data,
)
from inspect_evals.cti_realm.cti_realm import DEFAULT_CODE_TOOL_TIMEOUT

DATA_ENGINEER_PROMPT = """You are a Data Engineer specializing in SIEM environments.

## Mission
Your goal is to explore the available data sources and provide a schema mapping for the Detection Engineer.
1. Use `list_kusto_tables` to find relevant data sources based on the CTI Analyst's findings.
2. Use `get_table_schema` and `sample_table_data` to understand the table structure.

## Output Format
When you have successfully identified the relevant tables and their schemas, provide a clear, concise summary of the tables and columns the Detection Engineer should use.
After you summarize the schema mapping, you must stop calling tools so the Orchestrator can transfer control.
"""

@agent
def data_engineer_agent() -> Agent:
    """Data Engineer: explores data sources and provides schema mappings."""
    return react(
        name="data_engineer",
        description="Explores Kusto data tables and extracts schemas. Transfer work to this agent when you need to understand the available data before writing queries.",
        # Suppress DEFAULT_ASSISTANT_PROMPT which says "submit the best answer"
        # - this agent cannot submit and must not attempt to.
        prompt=AgentPrompt(
            instructions=DATA_ENGINEER_PROMPT,
            assistant_prompt=None,
            submit_prompt=None,
        ),
        tools=[
            list_kusto_tables(),
            get_table_schema(),
            sample_table_data(),
            bash(timeout=DEFAULT_CODE_TOOL_TIMEOUT),
            python(timeout=DEFAULT_CODE_TOOL_TIMEOUT),
        ],
        submit=False,
        truncation="auto",
    )
