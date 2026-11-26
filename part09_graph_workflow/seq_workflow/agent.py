"""Lecture Notes Part 9, slide 100: Code ① sequential workflow and data passing (Agent node → LLM required).

Data flow rules
- Return value → the next node's node_input
- Parameter names other than node_input are bound from ctx.state by default
- Pin down the contract between nodes with Pydantic models
"""
import os

from google.adk import Agent, Event, Workflow
from pydantic import BaseModel

MODEL = os.getenv("ADK_MODEL", "gemini-3.8-flash")

city_generator = Agent(
    name="city_generator", model=MODEL,
    instruction="Output only the name of one arbitrary city. Say nothing else.")


class CityTime(BaseModel):
    time_info: str
    city: str


def lookup_time(node_input: str):  # function node
    return CityTime(time_info="10:10 AM", city=node_input.strip())


city_report = Agent(
    name="city_report", model=MODEL,
    input_schema=CityTime,  # structured input: the previous node's CityTime is passed as JSON
    # Caution: writing {CityTime.time_info} is not a State template; it goes to the model literally.
    #          Instead, instruct the model to use the fields of the input JSON.
    instruction="Using time_info and city from the input JSON, answer with exactly one sentence: 'It is <time_info> in <city>.'")


def done(node_input: str):
    return Event(message=f"{node_input}\n WORKFLOW COMPLETED.")


root_agent = Workflow(name="seq_workflow", edges=[
    ("START", city_generator, lookup_time, city_report, done)])
