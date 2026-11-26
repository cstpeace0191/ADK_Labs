"""Lecture Notes Part 10, slide 110 (second example): RequestInput with payload + response_schema.

- payload        : data to display in the UI alongside (suggested itinerary)
- response_schema: a 'hint' of the expected response format — not enforced, so the received value is validated again in code
"""
from google.adk import Event, Workflow
from google.adk.events import RequestInput
from pydantic import BaseModel, ValidationError


class Activity(BaseModel):
    name: str
    hours: float


class ActivitiesList(BaseModel):
    city: str
    activities: list[Activity]


class UserFeedback(BaseModel):
    liked: list[str]
    comment: str = ""


def recommend(node_input: str):
    city = node_input.strip() or "Seoul"
    return ActivitiesList(city=city, activities=[
        Activity(name="Palace walk", hours=2), Activity(name="Market food tour", hours=1.5),
        Activity(name="Han River bike ride", hours=2), Activity(name="Art museum", hours=1.5)])


async def get_feedback(node_input: ActivitiesList):
    lines = "\n".join(f"- {a.name} ({a.hours}h)" for a in node_input.activities)
    yield RequestInput(
        message=f"Here is the suggested itinerary:\n{lines}\nWhich items do you like?",
        payload=node_input.model_dump(),  # data to display in the UI
        response_schema=UserFeedback,
    )


def finalize(node_input):
    try:  # response_schema is not enforced, so validate it yourself
        fb = UserFeedback.model_validate(node_input)
    except ValidationError:
        fb = UserFeedback(liked=[str(node_input)], comment="(free-form response)")
    return Event(message=f"Final itinerary: {', '.join(fb.liked)} / note: {fb.comment or '-'}")


root_agent = Workflow(name="feedback", edges=[("START", recommend, get_feedback, finalize)])
