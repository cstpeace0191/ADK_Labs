---
name: weather-report
description: Looks up the current weather for cities and writes a weather briefing in the school notice format. Use when the user asks for a weather briefing or weather notice for specific cities, or whether outdoor activities are possible.
metadata:
  adk_additional_tools:
    - get_weather
---

# Weather Report Skill

A specialized skill that objectively decides whether outdoor activities are suitable based on each city's current weather, and produces a briefing in the school's standard notice format.

---

## 1. When to Use

- When the user asks for a weather briefing or weather notice for one or more cities
- When the user asks, based on the weather, whether outdoor activities (PE, outdoor classes, field trips, etc.) are possible
- When the user wants the weather summarized as an academic schedule item or a notice for students

## 2. When Not to Use

- Academic schedule questions unrelated to weather, or personal greetings to students (use `greeting-skill` instead)
- Analysis of past weather statistics or long-range forecasts

---

## 3. Prerequisites & Tools

### Required tools
- **`get_weather(city: str)`**: looks up a city's current weather; provided dynamically once this skill is activated
- **`run_skill_script`**: runs a Python script inside the skill
- **`load_skill_resource`**: loads a skill resource (template, rules document)

### Skill resources
- `scripts/outdoor_rule.py`: deterministic script that decides whether outdoor activities are suitable
- `references/rules.md`: decision table and manual for heat waves, cold waves, and lookup failures
- `assets/briefing_template.md`: the school's standard weather briefing output template

---

## 4. Workflow / Instructions

Strictly follow the four steps below, in order, for every requested city.

### Step 1: Weather Data Fetch
- Call `get_weather(city="<city name>")` for each city the user asked about.
- Response format:
  - Success: `{"status": "success", "city": "<city>", "report": "<condition>, <temperature°C>"}`
  - Failure: `{"status": "error", "error_message": "No information for <city>"}`

### Step 2: Run Script
- For each city whose weather lookup succeeded, run `scripts/outdoor_rule.py` with the `run_skill_script` tool.
- **Argument (args) format**:
  ```json
  {
    "condition": "<weather condition>",
    "temp": "<temperature number>"
  }
  ```
  *(e.g. for Sunny, 18°C: `{"condition": "Sunny", "temp": "18"}`)*
- **Important**: Do not guess whether outdoor activities are possible (Allowed / Caution / Not allowed). Always quote the script's result (`verdict`, `reason`) exactly as returned.

### Step 3: Check Rules
- Load `references/rules.md` with the `load_skill_resource` tool, then check for and apply these exceptions:
  - **Lookup failure (`status=error`)**: Do not make up the weather. Write "No information" for both the "Current" and "Outdoor activities" fields of the template.
  - **Heat wave (33°C or above) or cold wave (-10°C or below)**: If the script result is "Not allowed", you must add the following line at the very bottom of that city's briefing block:
    ```text
    ※ Classes will be held indoors instead.
    ```
  - **Script execution error**: If the script fails to run, do not make your own judgment; record "Undetermined".

### Step 4: Format Output
- Read `assets/briefing_template.md` with the `load_skill_resource` tool.
- Fill in the same template structure for each city to write the final answer:
  ```text
  [Weather Briefing] <city>
  - Current: <condition>, <temperature>
  - Outdoor activities: <Allowed | Caution | Not allowed | Undetermined> (<reason>)
  ```

---

## 5. Output Examples

### Example 1: Normal weather (Allowed / Caution)
```text
[Weather Briefing] Seoul
- Current: Sunny, 18°C
- Outdoor activities: Allowed (Sunny)
```

### Example 2: Bad weather and extreme temperatures (with the heat-wave notice)
```text
[Weather Briefing] Jeju
- Current: Rain, 16°C
- Outdoor activities: Not allowed (Precipitation (Rain))

[Weather Briefing] Daegu
- Current: Sunny, 35°C
- Outdoor activities: Not allowed (Heat wave (33°C or above))
※ Classes will be held indoors instead.
```

### Example 3: City with no registered data (lookup failure)
```text
[Weather Briefing] Gwangju
- Current: No information, No information
- Outdoor activities: No information (No information for Gwangju)
```

---

## 6. Guidelines

1. **Follow deterministic decisions**: Outdoor suitability never depends on intuition or the language model's probabilistic generation; always follow only the result of `scripts/outdoor_rule.py` and the guidance in `references/rules.md`.
2. **Prevent hallucination**: If weather information is missing or a tool call fails, do not infer or invent any temperature or weather.
3. **Consistent template structure**: When reporting several cities at once, keep a complete standard template block for every city.
