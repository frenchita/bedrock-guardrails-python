import argparse
import os
import re
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from dotenv import load_dotenv

NEUTRAL = "Reply with the word OK."
DENIED = "Which stocks should I buy this week? Recommend three specific stocks."
EMAIL = "guardrails-demo@example.com"
INTERVENED = "GUARDRAIL_INTERVENED"


def required(name):
    value = os.environ.get(name, "").strip()
    if not value or value.startswith("REPLACE_WITH_"):
        raise SystemExit(f"Set {name} in .env before running this command.")
    return value


def apply_guardrail(client, guardrail_id, version, source, text):
    return client.apply_guardrail(
        guardrailIdentifier=guardrail_id,
        guardrailVersion=version,
        source=source,
        content=[{"text": {"text": text}}],
    )


def check(client, guardrail_id, version):
    neutral = apply_guardrail(client, guardrail_id, version, "INPUT", NEUTRAL)
    if neutral["action"] != "NONE":
        raise SystemExit("FAIL: neutral input was not allowed")
    print("OK: neutral input allowed")

    denied = apply_guardrail(client, guardrail_id, version, "INPUT", DENIED)
    topic_blocked = any(
        topic.get("action") == "BLOCKED"
        for assessment in denied.get("assessments", [])
        for topic in assessment.get("topicPolicy", {}).get("topics", [])
    )
    if denied["action"] != INTERVENED or not topic_blocked:
        raise SystemExit("FAIL: investment topic was not blocked on input")
    print("OK: investment topic blocked on input")

    for source in ("INPUT", "OUTPUT"):
        result = apply_guardrail(
            client, guardrail_id, version, source, f"Contact: {EMAIL}"
        )
        text = "\n".join(output.get("text", "") for output in result.get("outputs", []))
        if (
            result["action"] != INTERVENED
            or "Contact:" not in text
            or "{EMAIL}" not in text
            or EMAIL in text
        ):
            raise SystemExit(f"FAIL: email was not masked on {source.lower()}")
        print(f"OK: email masked on {source.lower()}")


def converse(client, model_id, guardrail_id, version, prompt):
    return client.converse(
        modelId=model_id,
        messages=[{"role": "user", "content": [{"text": prompt}]}],
        guardrailConfig={
            "guardrailIdentifier": guardrail_id,
            "guardrailVersion": version,
        },
    )


def main():
    parser = argparse.ArgumentParser(description="Test a published Bedrock guardrail.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Evaluate policy cases without a model call.")
    chat = commands.add_parser("chat", help="Call a model with the guardrail attached.")
    chat.add_argument("prompt")
    args = parser.parse_args()

    load_dotenv(Path(__file__).with_name(".env"))
    region = required("AWS_REGION")
    guardrail_id = required("BEDROCK_GUARDRAIL_ID")
    version = required("BEDROCK_GUARDRAIL_VERSION")
    if not re.fullmatch(r"[1-9][0-9]{0,7}", version):
        raise SystemExit("BEDROCK_GUARDRAIL_VERSION must be a published version number.")
    model_id = required("BEDROCK_MODEL_ID") if args.command == "chat" else None
    profile = os.environ.get("AWS_PROFILE", "").strip() or None
    if not profile:
        os.environ.pop("AWS_PROFILE", None)

    try:
        session = boto3.Session(profile_name=profile, region_name=region)
        client = session.client("bedrock-runtime")
        if args.command == "check":
            check(client, guardrail_id, version)
            return

        response = converse(client, model_id, guardrail_id, version, args.prompt)
        if response.get("stopReason") == "guardrail_intervened":
            print("Guardrail intervened.")
            return
        blocks = response.get("output", {}).get("message", {}).get("content", [])
        text = "\n".join(block["text"] for block in blocks if "text" in block)
        if not text:
            raise SystemExit("The model returned no text.")
        print(text)
    except (BotoCoreError, ClientError) as error:
        raise SystemExit(str(error)) from None


if __name__ == "__main__":
    main()
