"""Challenge definition and loader."""
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import yaml


@dataclass
class RepoConfig:
    template_path: str


@dataclass
class GradingConfig:
    public_tests_cmd: str
    hidden_tests_cmd: str
    lint_cmd: Optional[str] = None


@dataclass
class ScoringWeights:
    correctness: float = 1.0
    style: float = 0.0


@dataclass
class Scoring:
    weights: ScoringWeights


@dataclass
class Constraints:
    network: bool = False
    max_cpu_seconds: Optional[int] = None
    max_memory_mb: Optional[int] = None


@dataclass
class Artifacts:
    include_globs: list[str]
    exclude_globs: list[str]


@dataclass
class Challenge:
    id: str
    title: str
    language: str
    difficulty: str
    time_limit_seconds: int
    repo: RepoConfig
    grading: GradingConfig
    scoring: Scoring
    constraints: Constraints
    artifacts: Artifacts
    base_path: Path

    @property
    def template_path(self) -> Path:
        return self.base_path / self.repo.template_path

    @property
    def hidden_tests_path(self) -> Path:
        return self.base_path / "hidden_tests"


def load_challenge(challenge_id: str, challenges_dir: Path = Path("challenges")) -> Challenge:
    """Load challenge definition from YAML file."""
    challenge_path = challenges_dir / challenge_id
    yaml_file = challenge_path / "challenge.yaml"

    if not yaml_file.exists():
        raise FileNotFoundError(f"Challenge not found: {challenge_id}")

    with open(yaml_file, "r") as f:
        data = yaml.safe_load(f)

    # Parse nested structures
    repo = RepoConfig(template_path=data["repo"]["template_path"])

    grading_data = data["grading"]
    grading = GradingConfig(
        public_tests_cmd=grading_data["public_tests_cmd"],
        hidden_tests_cmd=grading_data["hidden_tests_cmd"],
        lint_cmd=grading_data.get("lint_cmd"),
    )

    scoring_data = data["grading"].get("scoring", {})
    weights_data = scoring_data.get("weights", {})
    weights = ScoringWeights(
        correctness=weights_data.get("correctness", 1.0),
        style=weights_data.get("style", 0.0),
    )
    scoring = Scoring(weights=weights)

    constraints_data = data.get("constraints", {})
    constraints = Constraints(
        network=constraints_data.get("network", False),
        max_cpu_seconds=constraints_data.get("max_cpu_seconds"),
        max_memory_mb=constraints_data.get("max_memory_mb"),
    )

    artifacts_data = data.get("artifacts", {})
    artifacts = Artifacts(
        include_globs=artifacts_data.get("include_globs", ["**/*"]),
        exclude_globs=artifacts_data.get("exclude_globs", [
            "**/__pycache__/**", "**/*.pyc", "**/.git/**", "**/node_modules/**",
            "**/.DS_Store", "**/*.log"
        ]),
    )

    return Challenge(
        id=data["id"],
        title=data["title"],
        language=data["language"],
        difficulty=data["difficulty"],
        time_limit_seconds=data["time_limit_seconds"],
        repo=repo,
        grading=grading,
        scoring=scoring,
        constraints=constraints,
        artifacts=artifacts,
        base_path=challenge_path,
    )
