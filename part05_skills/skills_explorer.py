"""Lecture Notes Part 5 Skills for ADK Agents (slides 63-67): use google.adk.skills directly, without an LLM (🟢 no key needed).

Run: python skills_explorer.py [load|validate|toolset|coding|all]   (default: all)
  load     : L1 list_skills_in_dir → L2/L3 load_skill_from_dir → <available_skills> XML (slides 64-65)
  validate : load-time validation — folder name ≠ name, uppercase name, missing SKILL.md, description over 1,024 chars (slide 65)
  toolset  : tools SkillToolset gives the model — before/after activation (dynamic adk_additional_tools exposure, slides 66-67)
  coding   : skills for coding agents (~/.agents/skills, etc.) use the same SKILL.md format, so the ADK loader reads them (slides 62 · 72)

Version note: based on the lab environment google-adk 2.6.3. Names that exist only in the latest version (2.14) (load_skills_from_dir,
unload_skill, discovery_mode, lifecycle_config) are used if present, otherwise shown as 'missing'.
"""
import asyncio
import os
import pathlib
import sys
import tempfile
import textwrap
from types import SimpleNamespace

import _path  # noqa: F401  (root path + .env)
import google.adk
from google.adk import skills as adk_skills
from google.adk.skills import list_skills_in_dir, load_skill_from_dir

HERE = pathlib.Path(__file__).resolve().parent
SKILLS_DIR = HERE / "skills_agent" / "skills"


def line(title: str) -> None:
    print(f"\n{'=' * 8} {title} {'=' * 8}")


# ------------------------------------------------------------------ load
def demo_load() -> None:
    line("L1: list_skills_in_dir — reads only the frontmatter")
    metas = list_skills_in_dir(SKILLS_DIR)
    for skill_id, fm in metas.items():
        print(f"  {skill_id}: name={fm.name!r}, description {len(fm.description)} chars, metadata={fm.metadata}")

    line("L2 + L3: load_skill_from_dir — body and resources into a Skill object")
    skill = load_skill_from_dir(SKILLS_DIR / "weather-report")
    print(f"  name          : {skill.name}")
    print(f"  instructions  : {len(skill.instructions)} chars (L2, sent to the model on load_skill)")
    res = skill.resources
    print(f"  references/   : {res.list_references()}")
    print(f"  assets/       : {res.list_assets()}")
    print(f"  scripts/      : {res.list_scripts()}")
    first_ref = res.list_references()[0]
    print(f"  get_reference({first_ref!r}) → {res.get_reference(first_ref)[:60]!r}...")

    line("How the L1 list is shown to the model: <available_skills> XML")
    try:
        from google.adk.skills.prompt import format_skills_as_xml
        print(textwrap.indent(format_skills_as_xml([skill.frontmatter]), "  "))
    except ImportError:
        print("  (format_skills_as_xml is not available in this version)")

    print("\n  Public API by version:", len(adk_skills.__all__), "names (2.6.3 = 10, 2.14.0 = 16)")
    for name in ("load_skills_from_dir", "load_skill_from_dir_async"):
        print(f"   - {name}: {'present' if hasattr(adk_skills, name) else 'missing (latest-version feature)'}")


# ------------------------------------------------------------------ validate
def _make_skill(root: pathlib.Path, folder: str, frontmatter: str | None) -> pathlib.Path:
    d = root / folder
    d.mkdir(parents=True)
    if frontmatter is not None:
        (d / "SKILL.md").write_text(f"---\n{frontmatter}\n---\nBody instructions\n", encoding="utf-8")
    return d


def demo_validate() -> None:
    line("Load-time validation: an invalid skill fails before the agent starts")
    cases = [
        ("Valid", "good-skill", "name: good-skill\ndescription: A valid skill"),
        ("Folder name ≠ name", "weather", "name: weather-report\ndescription: Name mismatch"),
        ("Uppercase/underscore", "Weather_Report", "name: Weather_Report\ndescription: Violates kebab-case"),
        ("Missing SKILL.md", "empty-skill", None),
        ("Description > 1,024 chars", "long-skill", "name: long-skill\ndescription: " + "x" * 1025),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        for label, folder, fm in cases:
            d = _make_skill(root, folder, fm)
            try:
                s = load_skill_from_dir(d)
                print(f"  ✔ {label:<22} → loaded: {s.name}")
            except Exception as e:  # noqa: BLE001  (for teaching: show the exception type and message as-is)
                if hasattr(e, "errors"):  # pydantic ValidationError: which field is wrong and why
                    err = e.errors()[0]
                    msg = f"{'.'.join(map(str, err['loc']))}: {err['msg']}"[:90]
                else:
                    msg = str(e).replace(str(root), "<tmp>").splitlines()[0][:90]
                print(f"  ✘ {label:<22} → {type(e).__name__}: {msg}")


# ------------------------------------------------------------------ toolset
async def demo_toolset() -> None:
    line("Tools SkillToolset gives the model: before → after activation")
    sys.path.insert(0, str(HERE))
    from skills_agent.agent import root_agent, skills as toolset  # the lab agent's SkillToolset as-is

    before = await toolset.get_tools(None)
    print(f"  Before activation: {[t.name for t in before]}")

    # What load_skill does: records the skill name in State under _adk_activated_skill_<agent name>
    key = f"_adk_activated_skill_{root_agent.name}"
    ctx = SimpleNamespace(agent_name=root_agent.name, invocation_id="demo-1",
                          state={key: ["weather-report"]})
    after = await toolset.get_tools(ctx)
    print(f"  State[{key!r}] = ['weather-report']")
    print(f"  After activation : {[t.name for t in after]}")
    print("  → get_weather is listed in SKILL.md metadata.adk_additional_tools, so it is exposed only after the skill is activated")
    print("    (remove it from metadata and the model cannot see get_weather and makes up the weather)")

    names = {t.name for t in after}
    for n in ("search_skills", "unload_skill"):
        note = "only when registry= is given" if n == "search_skills" else "2.14 and later"
        print(f"  {n:<14}: {'present' if n in names else 'missing'} ({note})")
    import inspect
    params = inspect.signature(type(toolset).__init__).parameters
    for p in ("discovery_mode", "lifecycle_config"):
        print(f"  SkillToolset({p}=…): {'supported' if p in params else 'not supported — latest (2.14) feature'}")


# ------------------------------------------------------------------ coding agents' skills
def demo_coding() -> None:
    line("Skills for coding agents use the same SKILL.md format → the ADK loader reads them")
    import logging
    logging.getLogger().setLevel(logging.ERROR)  # folders without SKILL.md are skipped with a warning (silenced)
    home = pathlib.Path.home()
    places = {
        "Canonical (npx skills -g)": home / ".agents" / "skills",
        "Claude Code": home / ".claude" / "skills",
        "Antigravity (App·IDE)": home / ".gemini" / "config" / "skills",
        "Antigravity CLI": home / ".gemini" / "antigravity-cli" / "skills",
    }
    for label, path in places.items():
        if not path.is_dir():
            print(f"  {label:<22} {path}  (not found)")
            continue
        try:
            metas = list_skills_in_dir(path)
        except Exception as e:  # noqa: BLE001
            print(f"  {label:<22} {path}  read failed: {type(e).__name__}: {e}")
            continue
        adk = sorted(k for k in metas if k.startswith("google-agents-cli"))
        print(f"  {label:<22} {path}  {len(metas)} skills, of which {len(adk)} are google-agents-cli-*")
    print("  Install: uvx google-agents-cli setup  (details: part13_agents_cli/coding_with_ai/README-EN.md)")


def main() -> None:
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    print(f"google-adk {google.adk.__version__}")
    if mode in ("load", "all"):
        demo_load()
    if mode in ("validate", "all"):
        demo_validate()
    if mode in ("toolset", "all"):
        asyncio.run(demo_toolset())
    if mode in ("coding", "all"):
        demo_coding()


if __name__ == "__main__":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    main()
