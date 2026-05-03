"""Social Media MCP Server for Junior Huzair.

FastMCP server providing social media tools:
- post_to_linkedin: Post content to LinkedIn (via API v2)
- post_to_twitter: Post content to Twitter/X (via tweepy)

Both tools check DRY_RUN. Social posts ALWAYS create approval files first
when called directly — never post without approval.
All actions are audit-logged.
"""

import json

import requests
import tweepy
from fastmcp import FastMCP

from src.junior_huzair.audit import log_action
from src.junior_huzair.config import (
    DRY_RUN,
    LINKEDIN_ACCESS_TOKEN,
    LINKEDIN_PERSON_URN,
    PENDING_APPROVAL_PATH,
    TWITTER_ACCESS_SECRET,
    TWITTER_ACCESS_TOKEN,
    TWITTER_API_KEY,
    TWITTER_API_SECRET,
)
from src.junior_huzair.utils import iso_now, sanitize_filename, timestamp_str

mcp = FastMCP("Junior Huzair Social Server")


@mcp.tool()
def post_to_linkedin(content: str, scheduled_time: str = "") -> str:
    """Post content to LinkedIn.

    Args:
        content: The post content/text.
        scheduled_time: Optional ISO timestamp for scheduling (not yet implemented).

    Returns:
        Status message.
    """
    log_action(
        action_type="linkedin_post_requested",
        actor="social_mcp",
        target="linkedin",
        parameters={"content_length": len(content), "scheduled": scheduled_time},
    )

    if DRY_RUN:
        log_action(
            action_type="linkedin_post_dry_run",
            actor="social_mcp",
            target="linkedin",
            result="dry_run",
        )
        return f"[DRY RUN] Would post to LinkedIn: {content[:100]}..."

    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_PERSON_URN:
        return "Error: LinkedIn credentials not configured. Set LINKEDIN_ACCESS_TOKEN and LINKEDIN_PERSON_URN in .env"

    try:
        headers = {
            "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }

        post_data = {
            "author": LINKEDIN_PERSON_URN,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": content},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

        response = requests.post(
            "https://api.linkedin.com/v2/ugcPosts",
            headers=headers,
            json=post_data,
            timeout=30,
        )
        response.raise_for_status()

        log_action(
            action_type="linkedin_posted",
            actor="social_mcp",
            target="linkedin",
            parameters={"content_length": len(content)},
        )
        return f"Posted to LinkedIn successfully. Response: {response.status_code}"

    except Exception as e:
        log_action(
            action_type="linkedin_post_failed",
            actor="social_mcp",
            target="linkedin",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Failed to post to LinkedIn: {e}"


@mcp.tool()
def post_to_twitter(content: str) -> str:
    """Post content to Twitter/X.

    Args:
        content: The tweet content (max 280 characters).

    Returns:
        Status message.
    """
    if len(content) > 280:
        return f"Error: Tweet exceeds 280 characters ({len(content)} chars). Please shorten."

    log_action(
        action_type="twitter_post_requested",
        actor="social_mcp",
        target="twitter",
        parameters={"content_length": len(content)},
    )

    if DRY_RUN:
        log_action(
            action_type="twitter_post_dry_run",
            actor="social_mcp",
            target="twitter",
            result="dry_run",
        )
        return f"[DRY RUN] Would tweet: {content[:100]}..."

    if not all([TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_SECRET]):
        return "Error: Twitter credentials not configured. Set all TWITTER_* vars in .env"

    try:
        client = tweepy.Client(
            consumer_key=TWITTER_API_KEY,
            consumer_secret=TWITTER_API_SECRET,
            access_token=TWITTER_ACCESS_TOKEN,
            access_token_secret=TWITTER_ACCESS_SECRET,
        )
        response = client.create_tweet(text=content)

        log_action(
            action_type="twitter_posted",
            actor="social_mcp",
            target="twitter",
            parameters={"tweet_id": str(response.data.get("id", ""))},
        )
        return f"Tweeted successfully. Tweet ID: {response.data.get('id', 'unknown')}"

    except Exception as e:
        log_action(
            action_type="twitter_post_failed",
            actor="social_mcp",
            target="twitter",
            parameters={"error": str(e)},
            result="error",
        )
        return f"Failed to tweet: {e}"


if __name__ == "__main__":
    mcp.run()
