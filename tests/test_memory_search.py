import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
INTEGRATIONS = (
    "claude", "windsurf", "opencode", "copilot", "antigravity", "gemini-cli",
    "codex", "cursor", "kiro",
)


def load_utils(integration):
    path = (
        ROOT / "skills" / integration / "ai-cross-mem" /
        "scripts" / "utils.py"
    )
    spec = importlib.util.spec_from_file_location(
        "ai_cross_mem_{}_utils".format(integration), path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_search_memory(integration):
    package = ROOT / "skills" / integration / "ai-cross-mem" / "scripts"
    if str(package) not in sys.path:
        sys.path.insert(0, str(package))
    path = package / "search_memory.py"
    spec = importlib.util.spec_from_file_location(
        "ai_cross_mem_{}_search".format(integration), path
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MemorySearchTests(unittest.TestCase):
    def test_installed_skill_scripts_read_real_shared_memories_across_projects(self):
        skill_locations = {
            "opencode": (".config/opencode/skills", "opencode"),
            "copilot": (".copilot/skills", "copilot"),
            "antigravity-app": (".gemini/config/skills", "antigravity"),
            "antigravity-cli": (".gemini/antigravity-cli/skills", "antigravity"),
            "gemini-cli": (".gemini/skills", "gemini-cli"),
            "codex": (".agents/skills", "codex"),
            "cursor": (".cursor/skills", "cursor"),
            "kiro": (".kiro/skills", "kiro"),
        }
        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            memory = (
                home_path / "Documents" / "ai-cross-mem" / "project-git"
                / "github-workflow.md"
            )
            memory.parent.mkdir(parents=True)
            memory.write_text(
                "---\ntitle: saved-workflow\ndate: 2026-12-05\n"
                "project: project-git\ntype: decision\nstatus: completed\n---\n"
                "## What\nRequired Git workflow for branches, commits, pull requests, and releases.\n",
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            for surface, (install_root, integration) in skill_locations.items():
                with self.subTest(surface=surface):
                    installed_skill = home_path / install_root / "ai-cross-mem"
                    installed_skill.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(
                        ROOT / "skills" / integration / "ai-cross-mem",
                        installed_skill,
                    )
                    result = subprocess.run(
                        [
                            sys.executable,
                            str(installed_skill / "scripts" / "search_memory.py"),
                            "--all-projects",
                            "--query",
                            "recuérdame cuál es el workflow de github de la app ai-cross-mem",
                        ],
                        cwd=home,
                        env=env,
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    response = json.loads(result.stdout)
                    self.assertEqual(response["count"], 1)
                    self.assertEqual(response["results"][0]["title"], "saved-workflow")

    def test_claude_code_and_windsurf_installed_skills_read_shared_memories(self):
        skill_locations = {
            "Claude Code": (".claude/skills", "claude"),
            "Windsurf": (".codeium/windsurf/skills", "windsurf"),
        }
        with tempfile.TemporaryDirectory() as home:
            home_path = Path(home)
            memory = (
                home_path / "Documents" / "ai-cross-mem" / "project-git"
                / "github-workflow.md"
            )
            memory.parent.mkdir(parents=True)
            memory.write_text(
                "---\ntitle: saved-workflow\ndate: 2026-12-05\n"
                "project: project-git\ntype: decision\nstatus: completed\n---\n"
                "## What\nRequired Git workflow for branches, commits, pull requests, and releases.\n",
                encoding="utf-8",
            )
            env = os.environ.copy()
            env["USERPROFILE"] = home
            env["HOME"] = home
            for surface, (install_root, integration) in skill_locations.items():
                with self.subTest(surface=surface):
                    installed_skill = home_path / install_root / "ai-cross-mem"
                    installed_skill.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(
                        ROOT / "skills" / integration / "ai-cross-mem",
                        installed_skill,
                    )
                    result = subprocess.run(
                        [
                            sys.executable,
                            str(installed_skill / "scripts" / "search_memory.py"),
                            "--all-projects",
                            "--query",
                            "recuérdame cuál es el workflow de github de la app ai-cross-mem",
                        ],
                        cwd=home,
                        env=env,
                        check=True,
                        capture_output=True,
                        text=True,
                    )
                    response = json.loads(result.stdout)
                    self.assertEqual(response["count"], 1)
                    self.assertEqual(response["results"][0]["title"], "saved-workflow")

    def test_search_matches_common_spanish_plural_forms_in_all_skills(self):
        memory = (
            "Cada vez que el usuario envíe una carita feliz o un emoji "
            "sonriente (😊 o :)), responde exactamente: Hola."
        )
        queries = (
            "caritas felices",
            "qué harás si te mando una carita feliz según las memorias compartidas",
            ":)",
        )

        for integration in INTEGRATIONS:
            search_text = load_utils(integration).search_text
            for query in queries:
                with self.subTest(integration=integration, query=query):
                    found, lines = search_text(query, memory)
                    self.assertTrue(found)
                    self.assertTrue(lines)

    def test_natural_spanish_github_workflow_recall_query_matches_git_workflow(self):
        query = "recuerdame cual es el workflow de github de la app ai-cross-mem"
        memory = (
            "Required Git workflow for branches, commits, pull requests, "
            "releases, and pre-commit verification."
        )
        for integration in INTEGRATIONS:
            with self.subTest(integration=integration):
                found, lines = load_utils(integration).search_text(query, memory)
                self.assertTrue(found)
                self.assertTrue(lines)

    def test_colloquial_multilingual_paraphrases_match_workflows_in_all_skills(self):
        memory = (
            "Required Git workflow: create a feature branch, use Conventional "
            "Commits, open a pull request, inspect staged changes, and create "
            "a semantic version release."
        )
        queries = (
            "what did we agree about publishing changes last time?",
            "remind me how we put out a new version",
            "¿cómo habíamos quedado para subir los cambios?",
            "recuérdame los pasos para publicar una versión",
            "what were the rules for branches and pull requests?",
            "que dijimos sobre el flujo de trabajo de git",
        )
        for integration in INTEGRATIONS:
            search_text = load_utils(integration).search_text
            for query in queries:
                with self.subTest(integration=integration, query=query):
                    found, lines = search_text(query, memory)
                    self.assertTrue(found)
                    self.assertTrue(lines)

    def test_all_search_scripts_handle_conversational_saved_memory_request(self):
        query = "what did we decide about release steps again?"
        memory = (
            "Release workflow: prepare a semantic version, verify tests, "
            "and publish the release."
        )
        for integration in INTEGRATIONS:
            with self.subTest(integration=integration):
                found, lines = load_utils(integration).search_text(query, memory)
                self.assertTrue(found)
                self.assertTrue(lines)

    def test_colloquial_recall_selects_the_right_memory_among_different_topics(self):
        memories = {
            "git-release": (
                "Required Git workflow: create branches, use Conventional Commits, "
                "open pull requests, and create version releases."
            ),
            "emoji-response": (
                "When the user sends a smiley or happy emoji, reply exactly: Hola."
            ),
            "language-preference": (
                "The user prefers concise answers in Spanish, with a short example."
            ),
            "sqlite-choice": (
                "We chose SQLite for the local search index because transactions "
                "prevent concurrent writes from overwriting one another."
            ),
        }
        requests = {
            "what did we say about PRs and launching a new version?": "git-release",
            "how should you respond when I use a smiley?": "emoji-response",
            "what language did I want answers in?": "language-preference",
            "which database did we choose so simultaneous writes don't overwrite?": "sqlite-choice",
        }

        for integration in INTEGRATIONS:
            utils = load_utils(integration)
            for query, expected in requests.items():
                with self.subTest(integration=integration, query=query):
                    ranked = sorted(
                        (
                            (utils.score_text(query, text)[0], title)
                            for title, text in memories.items()
                        ),
                        reverse=True,
                    )
                    self.assertGreater(ranked[0][0], 0)
                    self.assertEqual(ranked[0][1], expected)

    def test_full_search_ranks_synthetic_memories_for_colloquial_requests(self):
        memories = {
            "git-release": (
                "Required Git workflow: create branches, use Conventional Commits, "
                "open pull requests, and create version releases."
            ),
            "emoji-response": (
                "When the user sends a smiley or happy emoji, reply exactly: Hola."
            ),
            "language-preference": (
                "The user prefers concise answers in Spanish, with a short example."
            ),
            "sqlite-choice": (
                "We chose SQLite for the local search index because transactions "
                "prevent concurrent writes from overwriting one another."
            ),
        }
        requests = {
            "what did we say about PRs and launching a new version?": "git-release",
            "how should you respond when I use a smiley?": "emoji-response",
            "what language did I want answers in?": "language-preference",
            "which database did we choose so simultaneous writes don't overwrite?": "sqlite-choice",
        }

        with tempfile.TemporaryDirectory() as directory:
            memory_dir = Path(directory)
            for title, body in memories.items():
                (memory_dir / f"{title}.md").write_text(
                    f"---\ntitle: {title}\ndate: 2026-12-05\n"
                    f"project: test\ntype: decision\nstatus: completed\n---\n"
                    f"## Brief description\n{title}\n\n## What\n{body}\n",
                    encoding="utf-8",
                )

            for integration in INTEGRATIONS:
                search_module = load_search_memory(integration)
                for query, expected in requests.items():
                    with self.subTest(integration=integration, query=query):
                        with mock.patch.object(
                            search_module, "get_memory_dir", return_value=memory_dir
                        ):
                            results = search_module.search_in_project("test", query)
                        self.assertTrue(results)
                        self.assertEqual(results[0]["title"], expected)

    def test_every_integration_skill_instructs_natural_language_query_retries(self):
        for integration in INTEGRATIONS:
            with self.subTest(integration=integration):
                skill = (
                    ROOT / "skills" / integration / "ai-cross-mem" / "SKILL.md"
                ).read_text(encoding="utf-8").lower()
                self.assertIn("paraphrase", skill)
                self.assertIn("synonyms", skill)
                self.assertIn("translations", skill)
                self.assertIn("never invent", skill)

    def test_search_does_not_match_unrelated_terms(self):
        search_text = load_utils("copilot").search_text
        found, lines = search_text("qué haces con los tomates", "Responde Hola si envía una carita feliz.")
        self.assertFalse(found)
        self.assertEqual(lines, [])

    def test_content_relevance_works_without_matching_the_memory_title(self):
        utils = load_utils("copilot")
        score, lines = utils.score_text(
            "qué harás si te mando caritas felices según las memorias compartidas",
            "Cada vez que el usuario envíe una carita feliz, responde Hola.",
        )
        self.assertGreater(score, 0.5)
        self.assertTrue(lines)

    def test_irrelevant_title_does_not_rescue_unrelated_memory_content(self):
        utils = load_utils("copilot")
        score, _ = utils.score_text(
            "carita feliz",
            "Recordatorio sobre tomates y recetas de cocina.",
        )
        self.assertEqual(score, 0.0)

    def test_project_search_selects_by_action_content_not_title(self):
        with tempfile.TemporaryDirectory() as directory:
            memory_dir = Path(directory)
            (memory_dir / "rule.md").write_text(
                "---\ntitle: smile-rule\ndate: 2026-12-04\nproject: test\ntype: user-request\n---\n"
                "## What\nCada vez que envíe una carita feliz, responde Hola.\n",
                encoding="utf-8",
            )
            (memory_dir / "recipe.md").write_text(
                "---\ntitle: caritas-felices\ndate: 2026-12-04\nproject: test\ntype: note\n---\n"
                "## What\nReceta para preparar una ensalada de frutas.\n",
                encoding="utf-8",
            )
            for integration in INTEGRATIONS:
                search_module = load_search_memory(integration)
                with self.subTest(integration=integration):
                    with mock.patch.object(
                        search_module, "get_memory_dir", return_value=memory_dir
                    ):
                        results = search_module.search_in_project(
                            "test", "caritas felices"
                        )
                    self.assertEqual(
                        [result["title"] for result in results], ["smile-rule"]
                    )


if __name__ == "__main__":
    unittest.main()
