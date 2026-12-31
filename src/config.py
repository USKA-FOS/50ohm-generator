import json
import os
from pathlib import Path


class Config:
    __env_prefix = "OHM"
    BUTTON_NAMES = {"video", "slides", "download_tools", "edit", "review_feedback", "diff", "quiz_mode"}

    def __init__(self, content_path: str = None, build_path: str = None, config_file: str = None):
        selected_file = config_file or os.environ.get("OHM_CONFIG")
        config_path = Path(selected_file or "config/config.json")
        if selected_file and not config_path.is_file():
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        if config_path.is_file():
            with config_path.open() as file:
                self.config = json.load(file)
        else:
            self.config = {}

        self.p_data = Path(self.get_config_value("input") if content_path is None else content_path)
        self.default_language = self._optional_config_value("default_language", "de")
        resources = self.p_data / "generator_extra_content"
        available = sorted(path.name for path in resources.iterdir() if path.is_dir()) if resources.is_dir() else []
        self.languages = self._optional_config_value("languages", available or [self.default_language])
        if isinstance(self.languages, str):
            self.languages = json.loads(self.languages)
        if (
            not isinstance(self.languages, list)
            or not self.languages
            or any(not isinstance(language, str) or not language for language in self.languages)
        ):
            raise ValueError("languages must be a non-empty list of language codes")
        self.language = self._optional_config_value(
            "language", self.p_data.name if self.p_data.name in self.languages else self.default_language
        )
        if self.language not in self.languages:
            self.languages = [*self.languages, self.language]

        self.p_data_toc = self.p_data / "toc"

        self.p_data_contents = self.p_data / "contents"
        self.p_data_questions = self.p_data_contents / "questions"
        self.p_data_html = self.p_data_contents / "html"
        self.p_data_photos = self.p_data_contents / "photos"
        self.p_data_pictures = self.p_data_contents / "drawings"
        self.p_data_chapters = self.p_data_contents / "chapters"
        self.p_data_sections = self.p_data_contents / "sections"
        self.p_data_slides = self.p_data_contents / "slides"
        self.p_data_snippets = self.p_data_contents / "snippets"
        self.p_data_static = self.p_data_contents / "static"
        self.p_data_solutions = self.p_data_contents / "solutions"

        self.p_data_fragenkatalog = self.p_data_questions / self.get_config_value("questions", "fragenkatalog3b.json")
        questions_upstream = self._optional_config_value("questions_upstream")
        if questions_upstream is not None:
            self.p_data_fragenkatalog_upstream = self.p_data_questions / questions_upstream
        else:
            self.p_data_fragenkatalog_upstream = None

        self.p_data_metadata = self._question_metadata_path()

        self.p_build = Path(self.get_config_value("output", "./build") if build_path is None else build_path)
        self.p_build_photos = self.p_build / "photos"
        self.p_build_pictures = self.p_build / "pictures"
        self.p_build_assets = self.p_build / "assets"

        self.p_assets = Path("./assets")
        self.p_templates = Path("./templates")
        self.p_generator_extra_content = self.p_data / "generator_extra_content"
        self.p_generator_extra_content_default = self.p_generator_extra_content / self.default_language
        self.p_generator_extra_content_language = self.p_generator_extra_content / self.language
        self.release_id = self._optional_config_value("release_id")
        self.beta = self._parse_bool(self._optional_config_value("beta", False))
        self.feedback_url = self._optional_config_value("feedback_url")
        # External wrappers may enable the optional live generator status widget.
        self.generator_status = self._parse_bool(self._optional_config_value("generator_status", True))
        self.shuffle_answers = self._parse_bool(self._optional_config_value("shuffle_answers", False))
        self.show_rationale = self._parse_bool(self._optional_config_value("show_rationale", True))
        self.hide_missing_questions = self._parse_bool(self._optional_config_value("hide_missing_questions", False))
        self.buttons = self._optional_config_value("buttons", {})
        if isinstance(self.buttons, str):
            self.buttons = json.loads(self.buttons)
        if not isinstance(self.buttons, dict):
            raise ValueError("buttons must be a JSON object")
        unknown = set(self.buttons) - self.BUTTON_NAMES
        if unknown or any(not isinstance(value, bool) for value in self.buttons.values()):
            raise ValueError(f"buttons requires known keys and JSON boolean values; unknown keys: {sorted(unknown)}")
        self.review_workflow = self._parse_bool(self._optional_config_value("review_workflow", False))

    def _question_metadata_path(self) -> Path:
        filename = self._optional_config_value("question_metadata_file")
        if filename is not None:
            return self.p_data_questions / filename
        preferred = self.p_data_questions / "metadata-ch.json"
        legacy = self.p_data_questions / "metadata3b.json"
        return legacy if not preferred.exists() and legacy.exists() else preferred

    def get_config_value(self, key: str, default=None):
        if key in self.config:
            return self.config[key]
        elif f"{self.__env_prefix}_{key.upper()}" in os.environ.keys():
            return os.environ[f"{self.__env_prefix}_{key.upper()}"]
        elif default is not None:
            return default
        else:
            raise Exception(
                f"ERROR: Required value for '{key}' not found."
                f"Add to config.json or env as '${self.__env_prefix}_{key.upper()}'"
            )

    def _optional_config_value(self, key: str, default=None):
        if key in self.config:
            return self.config[key]
        return os.environ.get(f"{self.__env_prefix}_{key.upper()}", default)

    @staticmethod
    def _parse_bool(value) -> bool:
        if isinstance(value, bool):
            return value
        if value in (None, ""):
            return False
        normalized = str(value).strip().lower()
        if normalized in {"1", "true", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
        raise ValueError(f"Invalid boolean value: {value!r}")
