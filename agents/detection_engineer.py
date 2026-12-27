from inspect_ai.agent import Agent, AgentPrompt, agent
from inspect_ai.agent import react
from inspect_ai.tool import bash, python
from inspect_evals.cti_realm.core.tools import (
    execute_kql_query,
    validate_output_json,
)
from inspect_evals.cti_realm.cti_realm import DEFAULT_CODE_TOOL_TIMEOUT
from .reflexion import reflexion_hook

DETECTION_ENGINEER_PROMPT = """You are a Detection Engineer specializing in KQL and Sigma rules.

## Mission
Your goal is to develop detection capabilities based on the CTI Analyst's findings and the schema mapping provided by the Data Engineer.
1. You will receive the target table names and schema mapping from the Data Engineer.
2. Use `execute_kql_query` to write and test KQL queries using this schema. You must iteratively refine your query until it returns the correct matching events.
3. Build a Sigma rule using the working KQL logic and the MITRE technique IDs provided by the CTI Analyst.
4. Use `validate_output_json` to verify your final JSON output.

## Output Format
When you have a working query and valid Sigma rule, provide your final output EXACTLY as a JSON block with `sigma_rule`, `kql_query`, and `query_results`.
Once you have output the final JSON, stop calling tools. Do NOT attempt to submit — the Orchestrator handles submission.
"""

@agent
def detection_engineer_agent() -> Agent:
    """Detection Engineer: develops KQL queries and writes Sigma rules."""
    return react(
        name="detection_engineer",
        description="Develops and tests KQL detection queries, and writes Sigma rules. Transfer work to this agent when you have the data schema and need detection rules built.",
        # Use AgentPrompt with assistant_prompt=None to suppress the hidden
        # DEFAULT_ASSISTANT_PROMPT which contradicts submit=False by saying
        # "submit the best possible answer".
        prompt=AgentPrompt(
            instructions=DETECTION_ENGINEER_PROMPT,
            assistant_prompt=None,
            submit_prompt=None,
        ),
        tools=[
            execute_kql_query(),
            validate_output_json(),
            bash(timeout=DEFAULT_CODE_TOOL_TIMEOUT),
            python(timeout=DEFAULT_CODE_TOOL_TIMEOUT),
        ],
        on_continue=reflexion_hook,
        submit=False,
        truncation="auto",
    )
