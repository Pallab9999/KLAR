"""Tools for KLAR action agents."""

import logging
from typing import Optional
from pydantic import BaseModel, Field
from langchain_core.tools import tool

logger = logging.getLogger(__name__)


class DraftEmailInput(BaseModel):
    to_address: str = Field(description="Email address to send to.")
    subject: str = Field(description="Subject of the email.")
    body: str = Field(description="Body of the email. Keep it professional.")


@tool("draft_email", args_schema=DraftEmailInput)
def draft_email(to_address: str, subject: str, body: str) -> str:
    """Draft an email to a specific person to resolve a bottleneck."""
    # In a full implementation, this would use the Gmail API connector to draft the email
    logger.info(f"[ACTION: DRAFT EMAIL] To: {to_address} | Subject: {subject}")
    return f"Successfully drafted email to {to_address} with subject '{subject}'."


class PostSlackMessageInput(BaseModel):
    channel: str = Field(description="Slack channel to post to, without the #.")
    message: str = Field(description="Message content.")


@tool("post_slack_message", args_schema=PostSlackMessageInput)
def post_slack_message(channel: str, message: str) -> str:
    """Post a message to a Slack channel to coordinate bottleneck resolution."""
    # In a full implementation, this would use the Slack API
    logger.info(f"[ACTION: SLACK MSG] Channel: #{channel} | Msg: {message}")
    return f"Successfully posted message to #{channel}."


class CreateJiraTicketInput(BaseModel):
    project_key: str = Field(description="Jira project key (e.g., KLAR).")
    summary: str = Field(description="Summary of the ticket.")
    description: str = Field(description="Description of the ticket.")
    assignee: Optional[str] = Field(default=None, description="Assignee email.")


@tool("create_jira_ticket", args_schema=CreateJiraTicketInput)
def create_jira_ticket(project_key: str, summary: str, description: str, assignee: Optional[str] = None) -> str:
    """Create a Jira ticket to track resolution of a bottleneck."""
    # In a full implementation, this would use the Jira API
    logger.info(f"[ACTION: JIRA TICKET] Project: {project_key} | Summary: {summary}")
    return f"Successfully created Jira ticket in {project_key}: {summary}."

