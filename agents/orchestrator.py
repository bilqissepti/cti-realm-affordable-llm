from inspect_ai.agent import Agent, AgentState, agent
from inspect_ai.agent import handoff
from inspect_ai.agent import react
from inspect_ai.model import ChatMessageTool
from inspect_ai.tool import memory
from inspect_evals.cti_realm.cti_realm import PROMPT_BASE, PROMPT_MEMORY, PROMPT_OUTPUT, _load_seed_memory
from .cti_analyst import cti_analyst_agent
from .data_engineer import data_engineer_agent
from .detection_engineer import detection_engineer_agent

ORCHESTRATOR_PROMPT = f"""{PROMPT_BASE}

## Workflow
1. Read the detection objective.
2. Transfer control to the `cti_analyst` to gather threat intelligence (reports, MITRE techniques, Sigma patterns).
3. Once the CTI Analyst completes its work and returns its findings to you, transfer control to the `data_engineer` to explore the Kusto data tables and map the relevant schema.
4. Once the Data Engineer completes its work, transfer control to the `detection_engineer` to develop the KQL queries and Sigma rules using the intelligence and the schema provided.
5. If the Detection Engineer reports that the schema is wrong or incomplete, transfer control back to the `data_engineer` to re-check the schema before trying the Detection Engineer again.
6. Once the Detection Engineer outputs the final JSON, call the `submit` tool with that JSON as the answer.

{PROMPT_MEMORY}

{PROMPT_OUTPUT}"""

ORCHESTRATOR_SUBMIT_HINT = (
    "The Detection Engineer has completed its work. "
    "Please call the `submit` tool now with the final JSON as the answer."
)

ORCHESTRATOR_CONTINUE_HINT = (
    "Please proceed to the next workflow step. "
    "Call one of the available handoff tools to transfer control to the appropriate agent."
)

async def orchestrator_continue(state: AgentState) -> bool | str:
    """Custom on_continue for the Orchestrator.

    Avoids the framework injecting DEFAULT_CONTINUE_PROMPT ('please call submit()')
    when the orchestrator is just reasoning between handoff steps.

    - Before detection completes successfully: returns a neutral handoff nudge.
    - After detection engineer has returned a valid JSON: returns the submit hint.
    """
    # Check if detection engineer has already been called and returned valid JSON
    for msg in reversed(state.messages):
        if (
            isinstance(msg, ChatMessageTool)
            and getattr(msg, "function", None) == "transfer_to_detection_engineer"
        ):
            # Look for indicators of the final JSON output
            output_text = msg.text or ""
            if "sigma_rule" in output_text and "kql_query" in output_text:
                return ORCHESTRATOR_SUBMIT_HINT
            else:
                # The Detection Engineer returned without the final JSON, likely asking for re-dispatch
                return ORCHESTRATOR_CONTINUE_HINT

    # Pre-detection: nudge to use handoff tools without mentioning submit
    return ORCHESTRATOR_CONTINUE_HINT

@agent
def orchestrator_agent(attempts: int = 1) -> Agent:
    """Orchestrator: coordinates CTI Analyst, Data Engineer, and Detection Engineer."""
    cti = cti_analyst_agent()
    data = data_engineer_agent()
    eng = detection_engineer_agent()

    return react(
        name="orchestrator",
        description="Coordinates specialized agents for CTI analysis, data engineering, and detection engineering.",
        prompt=ORCHESTRATOR_PROMPT,
        tools=[
            handoff(cti, output_filter=None),
            handoff(data, output_filter=None),
            handoff(eng, output_filter=None),
            memory(initial_data=_load_seed_memory()),
        ],
        attempts=attempts,
        on_continue=orchestrator_continue,
        submit=True,
        truncation="auto",
    )
