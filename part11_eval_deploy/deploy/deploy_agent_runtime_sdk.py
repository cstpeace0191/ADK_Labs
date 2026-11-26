"""Lecture Notes Part 11, slide 126: Agent Runtime is deployed not with gcloud run deploy but with the ADK CLI · agents-cli · Python SDK.

This script shows the third path (Python SDK, google-cloud-aiplatform).
  default (dry-run, 🟢 no key/GCP needed): builds an AdkApp locally and prints only the deployment config.
  --deploy (GCP required)               : actually deploys with client.agent_engines.create(...).

Run (from the part11_eval_deploy folder):
  python deploy/deploy_agent_runtime_sdk.py
  GOOGLE_CLOUD_PROJECT=<id> GOOGLE_CLOUD_LOCATION=us-central1 STAGING_BUCKET=gs://<bucket> \\
      python deploy/deploy_agent_runtime_sdk.py --deploy

Same thing via CLI:  adk deploy agent_engine --project=... --region=... --display_name=weather-agent ./weather_agent
                    (deploy_agent_runtime.sh runtime)

Note: client.runtimes.create in the Google Cloud docs also accepts a Dockerfile (image_spec) and a container image (container_spec)
      (google-cloud-aiplatform ≥ 1.144; the image must follow the Agent Runtime runtime contract). Use this path to put an image
      built with gcloud onto Agent Runtime — gcloud run deploy only creates Cloud Run services.
"""
import argparse
import os
import sys
from pathlib import Path

PART10 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(PART10.parent), str(PART10)]
import common.bootstrap  # noqa: E402,F401  (.env, console UTF-8)

REQUIREMENTS = ["google-cloud-aiplatform[agent_engines,adk]"]


def sdk_info() -> tuple[str, bool]:
    from importlib.metadata import version
    v = version("google-cloud-aiplatform")
    major, minor = (int(x) for x in v.split(".")[:2])
    return v, (major, minor) >= (1, 144)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--deploy", action="store_true", help="actually deploy to Agent Runtime (GCP required)")
    args = ap.parse_args()

    from vertexai.agent_engines import AdkApp
    from weather_agent.agent import root_agent

    app = AdkApp(agent=root_agent)             # wraps the agent as an Agent Runtime execution unit
    project = os.getenv("GOOGLE_CLOUD_PROJECT", "<project-id>")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
    bucket = os.getenv("STAGING_BUCKET", "gs://<staging-bucket>")
    config = {
        "requirements": REQUIREMENTS,
        "staging_bucket": bucket,
        "display_name": "weather-agent",
        "description": "ADK_Labs part11 weather_agent (SDK deployment)",
    }

    v, has_runtimes = sdk_info()
    print(f"google-cloud-aiplatform {v}")
    print(f"  AdkApp(agent={root_agent.name}) created: {type(app).__name__}")
    print(f"  client = vertexai.Client(project={project!r}, location={location!r})")
    print("  client.agent_engines.create(agent=app, config={")
    for k, val in config.items():
        print(f"      {k!r}: {val!r},")
    print("  })")
    print(f"  Dockerfile (image_spec) · image (container_spec) deployment: "
          f"{'possible with client.runtimes.create in this SDK' if has_runtimes else 'requires ≥ 1.144 (not in the current version)'}")
    print("  After deployment: the platform hosts the server and attaches managed sessions (VertexAiSessionService) · Memory Bank")

    if not args.deploy:
        print("\n(dry-run) Pass --deploy to actually deploy.")
        return
    for name in ("GOOGLE_CLOUD_PROJECT", "STAGING_BUCKET"):
        if not os.getenv(name):
            sys.exit(f"The {name} environment variable is required.")

    import vertexai
    client = vertexai.Client(project=project, location=location)
    remote = client.agent_engines.create(agent=app, config=config)
    name = remote.api_resource.name
    print(f"\nDeployment complete: {name}")
    print(f"Query URL: https://{location}-aiplatform.googleapis.com/v1/{name}:query")


if __name__ == "__main__":
    main()
