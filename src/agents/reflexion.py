from inspect_ai.agent import AgentState
from inspect_ai.model import ChatMessageTool

REFLEXION_PROMPT = """Your last KQL query failed or returned no results. Before writing a new query:

1. **Diagnose**: What specific error occurred? Was it a syntax issue, a wrong table name, a missing column, or an overly restrictive filter?
2. **Root Cause**: Why did your query fail? Did you check the schema mapping provided by the Data Engineer?
3. **Fix Strategy**: What specific change will you make to fix this?

If you believe the Data Engineer's schema mapping is incorrect or missing a required table/column, output a message explaining what schema information is missing, then stop calling tools so the Orchestrator can re-dispatch to the Data Engineer.

Otherwise, apply your fix and try again. Remember:
- Cross-reference the column names from the Data Engineer's schema mapping
- Use `contains` instead of `==` for string matching
- Remove time filters if results are empty
- Start with a broad query and narrow down"""

SUCCESS_PROMPT = """Your KQL query returned results. Now:
1. Use `validate_output_json` to verify your final JSON is correctly formatted.
2. Once validation passes, output your final JSON as a plain text message.
3. Do NOT call any more tools after outputting the JSON. The Orchestrator will take over."""

async def reflexion_hook(state: AgentState) -> bool | str:
    """Reflexion hook: forces self-critique after failed KQL queries, and gives
    clear exit instructions after successful ones to prevent looping."""
    # Walk backwards through messages to find the last execute_kql_query response
    for message in reversed(state.messages):
        if (
            isinstance(message, ChatMessageTool)
            and getattr(message, "function", None) == "execute_kql_query"
        ):
            response_text = message.text or ""

            # Detect error patterns in the Kusto response
            error_patterns = [
                "Semantic error",
                "Syntax error",
                "error",
                "not found",
                "Unknown",
                "failed",
            ]
            has_error = any(p.lower() in response_text.lower() for p in error_patterns)

            # Detect empty results
            has_empty = (
                '"Rows": []' in response_text
                or '"rows": []' in response_text
                or response_text.strip() == "[]"
            )

            if has_error or has_empty:
                return REFLEXION_PROMPT
            else:
                # Return explicit instructions instead of True to avoid the
                # framework injecting the confusing default continue message.
                return SUCCESS_PROMPT

        # Stop searching if we hit an assistant message (previous turn)
        if hasattr(message, "role") and message.role == "assistant":
            break

    # If the model didn't call any tools in this turn, it is trying to exit
    # (e.g. outputting the final JSON). We MUST return False to break the loop,
    # otherwise the framework intercepts the exit and injects "Please proceed...".
    if state.output and not state.output.message.tool_calls:
        return False

    # No execute_kql_query found in this turn, but tools were called - let it continue.
    return True
