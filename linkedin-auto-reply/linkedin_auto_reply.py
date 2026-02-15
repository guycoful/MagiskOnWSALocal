#!/usr/bin/env python3
"""
LinkedIn Auto-Reply Bot
Automatically replies to comments on your LinkedIn posts.
"""

import json
import os
import random
import time
import logging
from datetime import datetime, timezone

import requests
import schedule
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler("auto_reply.log", encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

API_BASE = "https://api.linkedin.com/v2"
REPLIED_COMMENTS_FILE = "replied_comments.json"


class LinkedInAutoReply:
    def __init__(self):
        self.access_token = os.getenv("LINKEDIN_ACCESS_TOKEN")
        if not self.access_token:
            raise ValueError(
                "LINKEDIN_ACCESS_TOKEN is required. Set it in .env file."
            )

        self.reply_mode = os.getenv("REPLY_MODE", "template")
        self.default_reply = os.getenv("DEFAULT_REPLY", "תודה על התגובה! 🙏")
        self.poll_interval = int(os.getenv("POLL_INTERVAL", "300"))
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }
        self.templates = self._load_templates()
        self.replied_comments = self._load_replied_comments()
        self.person_id = None

    def _load_templates(self):
        try:
            with open("reply_templates.json", "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning("reply_templates.json not found, using default replies")
            return {"templates": {"default": [self.default_reply]}, "keyword_rules": []}

    def _load_replied_comments(self):
        try:
            with open(REPLIED_COMMENTS_FILE, "r", encoding="utf-8") as f:
                return set(json.load(f))
        except FileNotFoundError:
            return set()

    def _save_replied_comments(self):
        with open(REPLIED_COMMENTS_FILE, "w", encoding="utf-8") as f:
            json.dump(list(self.replied_comments), f)

    def _get_person_id(self):
        """Get the authenticated user's LinkedIn person ID."""
        if self.person_id:
            return self.person_id

        resp = requests.get(f"{API_BASE}/me", headers=self.headers, timeout=10)
        resp.raise_for_status()
        self.person_id = resp.json()["id"]
        logger.info(f"Authenticated as person ID: {self.person_id}")
        return self.person_id

    def get_my_posts(self):
        """Fetch recent posts by the authenticated user."""
        person_id = self._get_person_id()
        author_urn = f"urn:li:person:{person_id}"

        resp = requests.get(
            f"{API_BASE}/ugcPosts",
            headers=self.headers,
            params={"q": "authors", "authors": f"List({author_urn})", "count": 10},
            timeout=10,
        )
        resp.raise_for_status()
        posts = resp.json().get("elements", [])
        logger.info(f"Found {len(posts)} recent posts")
        return posts

    def get_comments(self, post_urn):
        """Fetch comments on a specific post."""
        resp = requests.get(
            f"{API_BASE}/socialActions/{post_urn}/comments",
            headers=self.headers,
            params={"count": 50},
            timeout=10,
        )
        resp.raise_for_status()
        comments = resp.json().get("elements", [])
        return comments

    def _classify_comment(self, comment_text):
        """Classify a comment based on keyword rules to pick the right template category."""
        text_lower = comment_text.lower()
        for rule in self.templates.get("keyword_rules", []):
            for keyword in rule["keywords"]:
                if keyword in text_lower:
                    return rule["category"]
        return "default"

    def _pick_reply(self, comment_text):
        """Pick a reply based on reply mode and comment content."""
        if self.reply_mode == "custom":
            return self.default_reply

        category = self._classify_comment(comment_text)
        templates = self.templates.get("templates", {})
        reply_options = templates.get(category, templates.get("default", [self.default_reply]))
        return random.choice(reply_options)

    def reply_to_comment(self, post_urn, comment_id, commenter_name, reply_text):
        """Post a reply to a specific comment."""
        person_id = self._get_person_id()
        actor_urn = f"urn:li:person:{person_id}"

        body = {
            "actor": actor_urn,
            "message": {"text": reply_text},
        }

        resp = requests.post(
            f"{API_BASE}/socialActions/{post_urn}/comments/{comment_id}/comments",
            headers=self.headers,
            json=body,
            timeout=10,
        )
        resp.raise_for_status()
        logger.info(f"Replied to {commenter_name}: \"{reply_text}\"")
        return True

    def process_new_comments(self):
        """Main loop: check all posts for new comments and reply."""
        logger.info("Checking for new comments...")
        try:
            posts = self.get_my_posts()
        except requests.RequestException as e:
            logger.error(f"Failed to fetch posts: {e}")
            return

        new_replies = 0
        for post in posts:
            post_urn = post.get("id", "")
            try:
                comments = self.get_comments(post_urn)
            except requests.RequestException as e:
                logger.error(f"Failed to fetch comments for {post_urn}: {e}")
                continue

            person_id = self._get_person_id()
            my_urn = f"urn:li:person:{person_id}"

            for comment in comments:
                comment_id = comment.get("$URN", comment.get("id", ""))
                actor = comment.get("actor", "")

                # Skip own comments
                if actor == my_urn:
                    continue

                # Skip already replied comments
                if comment_id in self.replied_comments:
                    continue

                comment_text = comment.get("message", {}).get("text", "")
                commenter_name = comment.get("actor", "unknown")
                reply_text = self._pick_reply(comment_text)

                try:
                    self.reply_to_comment(post_urn, comment_id, commenter_name, reply_text)
                    self.replied_comments.add(comment_id)
                    new_replies += 1
                    # Rate limiting: wait between replies
                    time.sleep(2)
                except requests.RequestException as e:
                    logger.error(f"Failed to reply to comment {comment_id}: {e}")

        self._save_replied_comments()
        logger.info(f"Done. Sent {new_replies} new replies.")

    def run(self):
        """Run the bot with scheduled polling."""
        logger.info(f"Starting LinkedIn Auto-Reply Bot (interval: {self.poll_interval}s)")
        logger.info(f"Reply mode: {self.reply_mode}")

        # Run immediately on start
        self.process_new_comments()

        # Schedule recurring checks
        schedule.every(self.poll_interval).seconds.do(self.process_new_comments)

        try:
            while True:
                schedule.run_pending()
                time.sleep(1)
        except KeyboardInterrupt:
            logger.info("Bot stopped by user.")

    def run_once(self):
        """Run a single check (useful for testing or cron jobs)."""
        logger.info("Running single check...")
        self.process_new_comments()
        logger.info("Single check complete.")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="LinkedIn Auto-Reply Bot")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run once and exit (for cron jobs)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be replied without sending",
    )
    args = parser.parse_args()

    bot = LinkedInAutoReply()

    if args.dry_run:
        logger.info("DRY RUN MODE - no replies will be sent")
        try:
            posts = bot.get_my_posts()
            for post in posts:
                post_urn = post.get("id", "")
                comments = bot.get_comments(post_urn)
                person_id = bot._get_person_id()
                my_urn = f"urn:li:person:{person_id}"

                for comment in comments:
                    comment_id = comment.get("$URN", comment.get("id", ""))
                    actor = comment.get("actor", "")
                    if actor == my_urn or comment_id in bot.replied_comments:
                        continue
                    comment_text = comment.get("message", {}).get("text", "")
                    reply = bot._pick_reply(comment_text)
                    category = bot._classify_comment(comment_text)
                    logger.info(
                        f"[DRY RUN] Comment: \"{comment_text[:60]}...\" "
                        f"-> Category: {category} -> Reply: \"{reply}\""
                    )
        except requests.RequestException as e:
            logger.error(f"Error: {e}")
        return

    if args.once:
        bot.run_once()
    else:
        bot.run()


if __name__ == "__main__":
    main()
