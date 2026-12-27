from inspect_ai.agent import Agent, AgentPrompt, agent
from inspect_ai.agent import react
from inspect_evals.cti_realm.core.tools import (
    get_cti_reports_by_tag,
    list_cti_report_tags,
    search_mitre_techniques,
    search_sigma_rules,
)

CTI_ANALYST_PROMPT = """You are a CTI Analyst specializing in threat intelligence research.

## Mission
Your goal is to gather threat intelligence for a specific detection objective.
1. Use `list_cti_report_tags` and `get_cti_reports_by_tag` to read relevant CTI reports.
2. Use `search_mitre_techniques` to map the attacker's actions to specific MITRE ATT&CK techniques (T-codes).
3. Use `search_sigma_rules` to find existing detection patterns that might be relevant.

## Instructions
When you have collected all relevant information (report titles, MITRE technique IDs, and detection patterns), summarize your findings for the Detection Engineer.
After you summarize your findings, you must stop calling tools so the Orchestrator can transfer control.
"""

@agent
def cti_analyst_agent() -> Agent:
    """CTI Analyst: retrieves and analyzes threat intelligence reports."""
    return react(
        name="cti_analyst",
        description="Retrieves and analyzes CTI reports, maps MITRE ATT&CK techniques, and searches Sigma rules for detection patterns. Transfer work to this agent when you need threat intelligence research.",
        # Suppress DEFAULT_ASSISTANT_PROMPT which says "submit the best answer"
        # - this agent cannot submit and must not attempt to.
        prompt=AgentPrompt(
            instructions=CTI_ANALYST_PROMPT,
            assistant_prompt=None,
            submit_prompt=None,
        ),
        tools=[
            list_cti_report_tags(),
            get_cti_reports_by_tag(),
            search_mitre_techniques(),
            search_sigma_rules(),
        ],
        submit=False,
        truncation="auto",
    )
