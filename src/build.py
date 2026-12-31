import json
import os
import random
import re
import shutil
import zipfile
from html import escape
from pathlib import Path

from jinja2 import ChoiceLoader, Environment, FileSystemLoader
from mistletoe import Document
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn, TimeRemainingColumn
from tqdm import tqdm

from renderer.fifty_ohm_html_renderer import FiftyOhmHtmlRenderer
from renderer.fifty_ohm_html_slide_renderer import FiftyOhmHtmlSlideRenderer
from renderer.index import Index

from .config import Config
from hb_beta import diff_filter
from convert_latex import convert_latex


class Navigation:
    """
    Helper class that processes a TOC and provides previous and next chapter/section idents and URLs
    """

    def __init__(self, edition: str, toc: dict) -> None:
        self.edition = edition
        self.chapters = toc["chapters"]

        self.sections = {}
        for chapter in self.chapters:
            for section in chapter['sections']:
                self.sections[section['ident']] = section

    def previous_chapter(self, chapter: dict) -> dict | None:
        """Determine previous chapter for navigation (None if this is the first chapter)."""
        index = self.chapters.index(chapter)
        if index == 0:
            return None
        else:
            previous_chapter = self.chapters[index-1]
            if not previous_chapter["disabled"]:
                return previous_chapter
            else:
                return self.previous_chapter(previous_chapter)

    def previous_chapter_url(self, chapter: dict) -> str | None:
        previous_chapter = self.previous_chapter(chapter)
        if previous_chapter is None:
            return None
        else:
            return self.__ident_to_chapter_url(previous_chapter["ident"])

    def this_chapter_url(self, chapter: dict) -> str:
        return self.__ident_to_chapter_url(chapter["ident"])

    def next_chapter(self, chapter: dict) -> dict | None:
        """Determine next chapter for navigation (None if this is the last chapter)."""
        index = self.chapters.index(chapter)
        if index+1 == len(self.chapters):
            return None
        else:
            next_chapter = self.chapters[index+1]
            if not next_chapter["disabled"]:
                return next_chapter
            else:
                return self.next_chapter(next_chapter)

    def next_chapter_url(self, chapter: dict) -> str | None:
        next_chapter = self.next_chapter(chapter)
        if next_chapter is None:
            return None
        else:
            return self.__ident_to_chapter_url(next_chapter["ident"])

    def previous_section(self, chapter: dict, section: dict) -> str | None:
        index = chapter["sections"].index(section)
        if index == 0:
            return None
        else:
            previous_section = chapter["sections"][index-1]
            if not previous_section["disabled"]:
                return previous_section
            else:
                return self.previous_section(chapter, previous_section)

    def previous_section_url(self, chapter: dict, section: dict) -> str | None:
        previous_section = self.previous_section(chapter, section)
        if previous_section is None:
            return None
        else:
            return self.__ident_to_section_url(previous_section["ident"])

    def this_section_url(self, section: dict) -> str:
        return self.__ident_to_section_url(section["ident"])

    def this_section_markdown(self, section: dict) -> str:
        return section["ident"]+".md"

    def next_section(self, chapter: dict, section: dict) -> str | None:
        index = chapter["sections"].index(section)
        if index+1 == len(chapter["sections"]):
            return None
        else:
            next_section = chapter["sections"][index+1]
            if not next_section["disabled"]:
                return next_section
            else:
                return self.next_section(chapter, next_section)

    def next_section_url(self, chapter: dict, section: dict) -> str | None:
        next_section = self.next_section(chapter, section)
        if next_section is None:
            return None
        else:
            return self.__ident_to_section_url(next_section["ident"])

    def section_preceding_chapter_url(self, chapter: dict) -> str | None:
        """Determine last section of preceding chapter"""
        index = self.chapters.index(chapter)
        if index == 0:
            return None
        else:
            previous_section = self.chapters[index-1]["sections"][-1]
            if not previous_section["disabled"]:
                return self.__ident_to_section_url(previous_section["ident"])
            else:
                # FIXME: check logic here
                return self.previous_section_url(self.chapters[index-1], previous_section)

    def section_first_of_chapter_url(self, chapter: dict) -> str:
        """Determine first section of chapter"""
        next_section = chapter["sections"][0]
        if not next_section["disabled"]:
            return self.__ident_to_section_url(next_section["ident"])
        else:
            return self.next_section_url(chapter, next_section)

    def get_section(self, ident: str) -> dict | None:
        """Return section from ident. Useful for e.g. linking section."""
        return self.sections.get(ident)

    def __ident_to_chapter_url(self, ident):
        return f"{self.edition}_chapter_{ident}.html"

    def __ident_to_section_url(self, ident):
        return f"{self.edition}_{ident}.html"


class Build:
    def __init__(self, config: Config):
        self.config = config

        self.ui_labels = self.__load_ui_labels()
        self.env = Environment(loader=self.__template_loader())
        self.env.filters["shuffle_answers"] = self.__filter_shuffle_answers
        self.env.filters["diff"] = diff_filter  # FIXME: remove after beta
        self.env.globals["ui"] = self.__ui
        self.env.globals["lang"] = self.config.language
        self.env.globals["languages"] = self.config.languages
        self.env.globals["generator_status"] = self.config.generator_status
        self.env.globals["release_id"] = self.config.release_id
        self.env.globals["beta"] = self.config.beta
        self.env.globals["feedback_url"] = self.config.feedback_url
        self.env.globals["review_workflow"] = self.config.review_workflow
        self.env.globals["buttons"] = getattr(self.config, "buttons", {})
        self.omitted_questions = {}
        self.questions, self.rationales_for_pruned = self.__parse_katalog(self.config.p_data_fragenkatalog)

        # FIXME:Revert after beta
        if self.config.p_data_fragenkatalog_upstream is not None:
            self.questions_upstream, _ = self.__parse_katalog(self.config.p_data_fragenkatalog_upstream)
        else:
            # Loading the regular pool as upstream pool will create empty diffs
            self.questions_upstream, _ = self.__parse_katalog(self.config.p_data_fragenkatalog)

        self.question_index = {}
        self.question_token_pattern = re.compile(r"^\s*\[question:([\w\d]+)\]", re.MULTILINE)

        self.index_entries = {}
        self.index_token_pattern = Index.pattern

    def __template_loader(self):
        loaders = []
        language_templates = self.config.p_generator_extra_content_language / "templates"
        default_templates = self.config.p_generator_extra_content_default / "templates"
        if language_templates.exists():
            loaders.append(FileSystemLoader(language_templates))
        if default_templates.exists():
            loaders.append(FileSystemLoader(default_templates))
        loaders.append(FileSystemLoader(self.config.p_templates))
        return ChoiceLoader(loaders)

    def __load_ui_labels(self) -> dict:
        labels = {}
        default_path = self.config.p_generator_extra_content_default / "labels.json"
        language_path = self.config.p_generator_extra_content_language / "labels.json"
        for path in (default_path, language_path):
            if path.exists():
                labels.update(json.loads(path.read_text(encoding="utf-8")))
        return labels

    def __ui(self, key: str, default: str = "") -> str:
        return str(self.ui_labels.get(key, default))

    def __rationale_text(self, value):
        if value is None:
            return None
        if isinstance(value, list):
            cleaned = [str(item).strip() for item in value if str(item).strip()]
            return "; ".join(cleaned) if cleaned else None
        text = str(value).strip()
        return text or None

    def __parse_katalog(self, path: Path):
        with path.open() as file:
#           fragenkatalog = json.load(file)  # FIXME::revert after beta
            fragenkatalog = json.loads(''.join(file.readlines()).replace('\\u00df', 'ss'))

            questions = {}

            for exampart in fragenkatalog["sections"]:
                for chapter in exampart["sections"]:
                    if "questions" in chapter:
                        for question in chapter["questions"]:
                            questions[question["number"]] = question
                    if "sections" in chapter:
                        for section in chapter["sections"]:
                            for question in section["questions"]:
                                questions[question["number"]] = question

            # Collect rationales of pruned questions of they exists. FIXME: Remove after beta
            if "pruned" in fragenkatalog:
                rationales_for_pruned = fragenkatalog["pruned"]
            else:
                rationales_for_pruned = {}
            return questions, rationales_for_pruned

    def __annotate_book(self, book: dict, title: str, edition: str) -> None:
        """Annotate the data struture obtained from the JSON ToC by adding title and edition and
        checking if sections are part of the given edition. If they are not, insert a 'disabled'
        key that can be used to gray out these sections when rendering."""
        book['title'] = title
        book['edition'] = edition
        for chapter in book["chapters"]:
            chapter["disabled"] = True
            for section in chapter["sections"]:
                if section["class"] in edition:
                    section["disabled"] = False
                    chapter["disabled"] = False
                else:
                    section["disabled"] = True

    def __question_data(self, number, metadata_json):
        """Resolve current/comparison data and metadata without changing rendering."""
        is_pruned = number in self.rationales_for_pruned
        question = None
        question_upstream = None
        metadata = None
        rationale = None

        if number in self.questions:
            question = self.questions[number]
            rationale = self.__rationale_text(question.get("HB.rationale"))
            # FIXME: Remove after beta
            if number in self.questions_upstream:
                question_upstream = self.questions_upstream[number]
            else:
                question_upstream = question.copy()
                question_upstream['question'] = None  # This is how we encode new questions

        elif number in self.questions_upstream:
            question_upstream = self.questions_upstream[number]
            question = question_upstream.copy()
            question['question'] = None  # This is how we encode pruned questions
            rationale = self.__rationale_text(self.rationales_for_pruned.get(number))
        elif is_pruned:
            question = {"question": None}
            question_upstream = {"question": None}
            rationale = self.__rationale_text(self.rationales_for_pruned.get(number))

        if number in metadata_json:
            metadata = metadata_json[number]

        if question is None and question_upstream is None:
            tqdm.write(
                f"\033[31mQuestion #{number} is missing"
                + (" (Question not in question pool)")
                + "\033[0m"
            )
            question = {"question": f"Frage {number} nicht gefunden"}
            question_upstream = {"question": f"Frage {number} nicht gefunden"}
            metadata = {"layout": "not-found", "picture_a": ""}

        metadata = self._question_metadata(number, metadata, question, warn=not is_pruned)

        return question, question_upstream, metadata, rationale

    def _question_warning(self, number, field):
        if not hasattr(self, '_question_data_warnings'):
            self._question_data_warnings = {}
        fields = self._question_data_warnings.setdefault(number, [])
        if field not in fields:
            fields.append(field)
            tqdm.write(f'Question #{number}: missing or invalid {field}; using a rendering fallback')

    def _question_metadata(self, number, metadata, question, *, warn=True):
        if not isinstance(metadata, dict):
            if warn:
                self._question_warning(number, 'metadata')
            metadata = {}
        result = {}
        for field in ('layout', 'picture_question', 'picture_a', 'picture_b', 'picture_c', 'picture_d'):
            value = metadata.get(field)
            if type(value) not in (str, int) or (field != 'layout' and value != '' and not re.fullmatch(r'[\w-]+', str(value))):
                if warn and (field in metadata or (field != 'layout' and question.get(field) is not None)):
                    self._question_warning(number, field)
                value = question.get(field, '') if field != 'layout' else ''
                if type(value) not in (str, int) or (value != '' and not re.fullmatch(r'[\w-]+', str(value))):
                    value = ''
            result[field] = value
        return result

    def _load_question_metadata(self):
        with self.config.p_data_metadata.open() as file:
            metadata = json.load(file)
        if not isinstance(metadata, dict):
            raise ValueError(f'Question metadata must be a JSON object: {self.config.p_data_metadata}')
        return metadata

    def _question_answers(self, number, question, question_upstream, metadata):
        if number in self.questions:
            for letter in "abcd":
                if f"answer_{letter}" not in question and metadata[f"picture_{letter}"] == "":
                    self._question_warning(number, f"answer_{letter}")
        if "answer_a" not in question:
            return [], []
        return ([question.get(f"answer_{letter}", "") for letter in "abcd"],
                [question_upstream.get(f"answer_{letter}", "") for letter in "abcd"])

    def _hide_question(self, number, context):
        if not getattr(self.config, "hide_missing_questions", False):
            return False
        question = self.questions.get(number)
        reason = None
        if question is None:
            reason = "retired" if number in self.rationales_for_pruned or number in self.questions_upstream else "missing"
        elif question.get("question") is None:
            reason = "retired"
        elif not question.get("question", "").strip() and not question.get("picture_question"):
            # Legacy catalogs keep their question image in the separate metadata file.
            metadata = self._load_question_metadata()
            record = self._question_metadata(number, metadata.get(number), question)
            if record["picture_question"] == "":
                reason = "empty"
        if reason is None:
            return False
        if not hasattr(self, "omitted_questions"):
            self.omitted_questions = {}
        entry = self.omitted_questions.setdefault(number, {"number": number, "reason": reason, "contexts": []})
        if context not in entry["contexts"]:
            entry["contexts"].append(context)
        return True

    def __build_question(self, number, template_file="html/question.html"):
        """Combines the original question dataset from BNetzA with our internal metadata"""

        if self._hide_question(number, template_file):
            return ""

        question_template = self.env.get_template(template_file)

        with (self.config.p_data_metadata).open() as file:
            metadata_json = json.load(file)
            if not isinstance(metadata_json, dict):
                raise ValueError(f'Question metadata must be a JSON object: {self.config.p_data_metadata}')

            question, question_upstream, metadata, rationale = self.__question_data(number, metadata_json)

            answers, answers_upstream = self._question_answers(number, question, question_upstream, metadata)

            if any(metadata[f"picture_{letter}"] != "" for letter in "abcd"):
                alt_text_a = self.__picture_handler(metadata["picture_a"]) if metadata["picture_a"] != "" else ""
                alt_text_b = self.__picture_handler(metadata["picture_b"]) if metadata["picture_b"] != "" else ""
                alt_text_c = self.__picture_handler(metadata["picture_c"]) if metadata["picture_c"] != "" else ""
                alt_text_d = self.__picture_handler(metadata["picture_d"]) if metadata["picture_d"] != "" else ""

                answer_pictures = [
                    metadata["picture_a"],
                    metadata["picture_b"],
                    metadata["picture_c"],
                    metadata["picture_d"],
                ]

                alt_text_answers = [
                    alt_text_a,
                    alt_text_b,
                    alt_text_c,
                    alt_text_d,
                ]

            else:
                answer_pictures = []
                alt_text_answers = []

            if "picture_question" in question and metadata["picture_question"] != "":
                picture_question = metadata["picture_question"]
                alt_text_question = self.__picture_handler(picture_question)
            else:
                picture_question = ""
                alt_text_question = ""

            solution_file = self.config.p_data_solutions / f"{number}.md"

            if question["question"] is not None:
                question_parsed = convert_latex(question["question"])
            else:
                question_parsed = None

            if question_upstream["question"] is not None:
                question_upstream_parsed = convert_latex(question_upstream["question"])
            else:
                question_upstream_parsed = None

            if answers and answers[0] is not None:
                answers_parsed = [convert_latex(a) for a in answers]
            else:
                answers_parsed = answers

            if answers_upstream and answers_upstream[0] is not None:
                answers_upstream_parsed = [convert_latex(a) for a in answers_upstream]
            else:
                answers_upstream_parsed = answers_upstream

            return question_template.render(
                question=question_parsed,
                question_upstream=question_upstream_parsed,
                number=number,
                layout=metadata["layout"],
                picture_question=picture_question,
                answers=answers_parsed,
                answers_upstream=answers_upstream_parsed,
                answer_pictures=answer_pictures,
                alt_text_answers=alt_text_answers,
                alt_text_question=alt_text_question,
                has_solution=solution_file.exists(),
                rationale=rationale if self.config.show_rationale else None,
                data_warnings=getattr(self, '_question_data_warnings', {}).get(number, []),
            )

    def __build_question_slide(self, input):
        return self.__build_question(input, template_file="slide/question.html")

    def __build_page(self, content, course_wrapper=False, sidebar=None):
        page_template = self.env.get_template("html/page.html")
        return page_template.render(content=content, course_wrapper=course_wrapper, sidebar=sidebar)

    def __copy_picture(self, id):
        file = f"{id}.svg"
        try:
            shutil.copyfile(self.config.p_data_pictures / file, self.config.p_build_pictures / file)
            if (self.config.p_data_pictures / f"{id}.txt").exists():
                return (self.config.p_data_pictures / f"{id}.txt").read_text()
            else:
                return self.__ui("missing_description")
        except FileNotFoundError:
            tqdm.write(f"\033[31mPicture #{id} not found\033[0m")
            # Keep the page usable and make the missing referenced drawing visible.
            (self.config.p_build_pictures / file).write_text(
                '<svg xmlns="http://www.w3.org/2000/svg" width="240" height="72" viewBox="0 0 240 72">'
                '<rect x="1" y="1" width="238" height="70" fill="#fff3cd" stroke="#856404"/>'
                f'<text x="12" y="44" font-family="sans-serif" font-size="20">? {escape(str(id))}</text></svg>',
                encoding='utf-8',
            )
            return f'? {id}'

    def __picture_handler(self, id):
        self.config.p_build_pictures.mkdir(parents=True, exist_ok=True)
        return self.__copy_picture(id)

    def __photo_handler(self, id):
        self.config.p_build_photos.mkdir(parents=True, exist_ok=True)
        file = f"{id}.png"
        try:
            shutil.copyfile(self.config.p_data_photos / file, self.config.p_build_photos / file)
            if (self.config.p_data_photos / f"{id}.txt").exists():
                return (self.config.p_data_photos / f"{id}.txt").read_text()
            else:
                return self.__ui("missing_description")
        except FileNotFoundError:
            tqdm.write(f"\033[31mPhoto #{id} not found\033[0m")

    def __chapter_abstract(self, chapter: dict) -> str:
        chapter_file = self.config.p_data_chapters / f"{chapter['ident']}.md"
        if not chapter_file.exists():
            tqdm.write(f"\033[31mChapter lead {chapter_file} not found\033[0m")
            # TODO : Fallback. Remove when markdowns exist in all languages
            if "abstract" in chapter:
                return f"<p>{chapter['abstract']}</p>"
            else:
                return ""
        text = chapter_file.read_text(encoding="utf-8").replace("ß", "ss")
        with FiftyOhmHtmlRenderer(
            question_renderer=self.__build_question,
            picture_handler=self.__picture_handler,
            photo_handler=self.__photo_handler,
            include_handler=self.__include_handler,
            ui_labels=self.ui_labels,
            navigation=self.navigation,
        ) as renderer:
            return renderer.render_inner(Document(text))

    def __build_chapter_index(self, edition, edition_name, number, chapter):
        chapter_template = self.env.get_template("html/chapter.html")

        with (self.config.p_build / self.navigation.this_chapter_url(chapter)).open("w") as file:
            result = chapter_template.render(
                edition=edition,
                name=edition_name,
                number=number,
                chapter=chapter,
                abstract=self.__chapter_abstract(chapter),
                previous_chapter_url=self.navigation.previous_chapter_url(chapter),
                next_chapter_url=self.navigation.next_chapter_url(chapter),
                previous_section_url=self.navigation.section_preceding_chapter_url(chapter),
                next_section_url=self.navigation.section_first_of_chapter_url(chapter),
                repo=self.config.get_config_value('repo_base_url'),
                class_map=self.class_map
            )

            result = self.__build_page(result, course_wrapper=True)
            file.write(result)

    def __include_handler(self, include):
        with (self.config.p_data_html / f"{include}.html").open() as file:
            code = file.read()
            svg_list = re.findall(r"(\d+)\.svg", code or "")
            for id in svg_list:
                self.__copy_picture(id)
            return code

    def __build_section(
        self,
        edition,
        edition_name,
        section,
        section_id,
        chapter,
        chapter_number=None,
    ):
        section_template = self.env.get_template("html/section.html")

        with (self.config.p_build / self.navigation.this_section_url(section)).open("w") as file:
            # Use provided chapter_number or fall back to chapter dict
            chapter_num = str(chapter_number) if chapter_number is not None else chapter.get("number", "0")
            section_num = str(section_id)

            # Set the section URL for references
            section_filename = self.navigation.this_section_url(section)

            with FiftyOhmHtmlRenderer(
                question_renderer=self.__build_question,
                picture_handler=self.__picture_handler,
                photo_handler=self.__photo_handler,
                include_handler=self.__include_handler,
                ui_labels=self.ui_labels,
                edition=edition,
                chapter=chapter_num,
                section=section_num,
                section_url=section_filename,
                navigation=self.navigation,
            ) as renderer:
                # First pass: collect all figures and assign hierarchical numbers
                doc = Document(section["content"])
                renderer.collect_figures(doc)

                # Second pass: render with hierarchical numbers
                section["content"] = renderer.render(doc)

                # FIXME: Remove repo and markdown fter beta
                result = section_template.render(
                    edition=edition,
                    name=edition_name,
                    section=section,
                    section_id=section_id,
                    chapter=chapter,
                    chapter_id=chapter_number,
                    previous_chapter_url=self.navigation.this_chapter_url(chapter),
                    next_chapter_url=self.navigation.next_chapter_url(chapter),
                    previous_section_url=self.navigation.previous_section_url(chapter, section),
                    next_section_url=self.navigation.next_section_url(chapter, section),
                    repo=self.config.get_config_value('repo_base_url'),
                    markdown=self.navigation.this_section_markdown(section),
                    class_map=self.class_map
                )

                result = self.__build_page(result, course_wrapper=True)
                file.write(result)

    def __build_chapter_slidedeck(
        self, edition, chapter, sections, next_chapter, chapter_number=None, progress: Progress = None
    ):
        with (self.config.p_build / f"{edition}_slide_{chapter['ident']}.html").open("w") as file:
            slide_template = self.env.get_template("slide/slide.html")
            help_template = self.env.get_template("slide/help.html")
            next_template = self.env.get_template("slide/next.html")

            # Use provided chapter_number or fall back to chapter dict
            chapter_num = str(chapter_number) if chapter_number is not None else chapter.get("number", "0")

            # Set the slide URL for references (all sections in one file)
            # Note: filename uses original edition (e.g., "N"), not modified edition with "S" (e.g., "NS")
            slide_filename = f"{edition}_slide_{chapter['ident']}.html"

            with FiftyOhmHtmlSlideRenderer(
                question_renderer=self.__build_question_slide,
                picture_handler=self.__picture_handler,
                photo_handler=self.__photo_handler,
                include_handler=self.__include_handler,
                ui_labels=self.ui_labels,
                edition=edition,
                chapter=chapter_num,
                section="0",  # Will be updated per section
                section_url=slide_filename,
            ) as renderer:
                result = "<section>\n"
                result += f'<section data-background="#f3dad8">\n<h1>{chapter["title"]}</h1>\n</section>\n'
                result += help_template.render()
                result += "</section>\n"

                section_counter = 0
                slides_task = progress.add_task("Rendering slides ...")
                for section in progress.track(filter(lambda s: not s["disabled"], sections), task_id=slides_task):
                    progress.update(slides_task, description=f"Rendering slides of {section['title']}")

                    if section["slide"] is None:
                        continue

                    section_counter += 1
                    # Update section number for this section
                    renderer.section = str(section_counter)
                    # Reset figure counter for each section
                    renderer.figure_counter = 0
                    renderer.figure_map = {}

                    if not section["slide"].startswith("---"):
                        section["slide"] = "---\n" + section["slide"]

                    # First pass: collect figures
                    doc = Document(section["slide"])
                    renderer.collect_figures(doc)

                    # Second pass: render with hierarchical numbers
                    tmp = f'<section data-background="#f3dad8">\n<h1>{section["title"]}</h1>\n</section>\n'
                    tmp += renderer.render(doc)
                    result += f"<section>{tmp}</section>\n"

                progress.remove_task(slides_task)

                result += next_template.render(
                    edition=edition,
                    next_chapter=next_chapter,
                    chapter=chapter,
                )

                result = slide_template.render(content=result)
                file.write(result)

    def __filter_shuffle_answers(self, seq):
        answers = []
        firstrun = True
        for answer in seq:
            if firstrun:
                answers.append({"content": answer, "correct": True})
                firstrun = False
            else:
                answers.append({"content": answer, "correct": False})
        random.shuffle(answers)
        return answers

    def __build_book_index(self, book):
        # We produce a normal index and a flat index where all sections are rolled out (see #6).
        # The latter is not used in production but was requested during the beta phase, thus we
        # create this silently for those who know the URL to the file.
        for file_stem in "course_index", "course_unfolded_index":
            template = self.env.get_template(f"html/{file_stem}.html")
            with (self.config.p_build / f"{book['edition']}_{file_stem}.html").open("w") as file:
                result = template.render(
                    book=book,
                    disabled_label=self.disabled_label,
                )
                result = self.__build_page(result)
                file.write(result)

    def __build_slide_index(self, book):
        template = self.env.get_template("slide/slide_index.html")
        with (self.config.p_build / f"{book['edition']}_slide_index.html").open("w") as file:
            result = template.render(
                book=book,
            )
            result = self.__build_page(result)
            file.write(result)

    def build_unified_edition(self, toc_file: Path, edition: str, title: str, class_map: dict):
        """The Swiss way of generating editions: In contrast to upstream, we use one unified table
        of contents and disable those sections that are not relevant to the current edition. This
        ensures consistent numbering of chapters, sections, images etc. For now, we keep upstream
        designators 'N', 'E', and 'A' internally. This method expects the following parameters:

        :param toc_file: File name of JSON ToC, searched in self.config.p_data_toc
        :param edition: Which edition to build from the unified ToC ('NE', 'A', 'NEA')
        :param title: The tile of the edition.
        :param class_map: A dict with labels for each class. Inserted into the chapter overview.

        Note that in contrast to upstream, we cannot pull the edition title from the ToC file
        anymore and must pass it to this method instead.
        """
        self.config.p_build.mkdir(exist_ok=True)

        edition = edition.upper()

        with (
            # FIXME: Consider adding toc_file to config.json
            (self.config.p_data_toc / toc_file).open() as file,
            Progress(
                TaskProgressColumn(),
                BarColumn(),
                TimeRemainingColumn(),
                TextColumn("[progress.description]{task.description}"),
                transient=True,
            ) as progress,
        ):
            chapter_task = progress.add_task(f"Building edition {edition} ...")
            book = json.loads(file.read().replace('ß', 'ss'))
            # FIXME: Not ideal to store this here since it may change during the
            # lifetime of the Builder
            self.class_map = class_map
            self.disabled_label = {"A": "HB3", "NE": "HB9", "NEA": ""}[edition]
            self.__annotate_book(book, title, edition)
            edition_name = book["title"]
            self.navigation = Navigation(edition, book)

            # Create index pages for chapters and slides.
            self.__build_book_index(book)
            self.__build_slide_index(book)

            chapters = book["chapters"]

            for chapter_number, chapter in enumerate(progress.track(chapters, task_id=chapter_task), 1):
                progress.update(chapter_task, description=f"Building edition {edition}: Chapter {chapter['title']}")

                self.__build_chapter_index(edition, edition_name, chapter_number, chapter)

                # Open, parse and render each section.
                section_task = progress.add_task(description="Rendering sections ...")
                for section_number, section in enumerate(progress.track(chapter["sections"], task_id=section_task), 1):
                    progress.update(section_task, description=f"Rendering section {section['title']}")

                    if section["disabled"]:
                        continue

                    # Read section and slide content from the corresponding files.
                    ident = section["ident"]
                    section["content"] = None
                    section["slide"] = None
                    with (self.config.p_data_sections / f"{ident}.md").open() as sfile:
                        section_content = sfile.read().replace('ß', 'ss')
                        section["content"] = section_content
                    with (self.config.p_data_slides / f"{ident}.md").open() as sfile:
                        section_content = sfile.read().replace('ß', 'ss')
                        section["slide"] = section_content

                    if section["content"] is not None:
                        self.__collect_question_occurrences(
                            edition,
                            chapter["title"],
                            ident,
                            section["title"],
                            section["content"],
                        )
                        self.__collect_index_occurrences(
                            edition,
                            chapter["title"],
                            ident,
                            section["title"],
                            section["content"],
                        )

                    self.__build_section(
                        edition,
                        edition_name,
                        section,
                        section_number,
                        chapter,
                        chapter_number,
                    )

                progress.remove_task(section_task)
                # Build the slidedeck after all sections have been processed, as they require the files to be read.
                self.__build_chapter_slidedeck(
                    edition, chapter, chapter["sections"], self.navigation.next_chapter(chapter), chapter_number, progress
                )

            progress.remove_task(chapter_task)

    def build_assets(self):
        self.config.p_build.mkdir(exist_ok=True)
        shutil.copytree(
            self.config.p_assets, self.config.p_build_assets, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git")
        )

        # Configure only the generated asset; never rewrite the source script.
        script_path = self.config.p_build_assets / "script.js"
        script = script_path.read_text(encoding="utf-8")
        if not self.config.shuffle_answers:
            script = script.replace("    shuffleChildren(els[i]);\n", "")
        script_path.write_text(script, encoding="utf-8")

    def __parse_snippets(self):
        snippets = {}

        for md_file in Path(self.config.p_data_snippets).glob("*.md"):
            with md_file.open() as file:
                snippets[md_file.stem] = file.read()

        with FiftyOhmHtmlRenderer(
            question_renderer=self.__build_question,
            picture_handler=self.__picture_handler,
            photo_handler=self.__photo_handler,
            include_handler=self.__include_handler,
            ui_labels=self.ui_labels,
        ) as renderer:
            for key, value in snippets.items():
                snippets[key] = renderer.render_inner(Document(value))
                # Remove leading <p> and trailing </p>:
                snippets[key] = snippets[key][3:-4]

        return snippets

    def __parse_contents(self):
        static = []

        for static_file in Path(self.config.p_data_static).glob("*.html"):
            if "sidebar" not in static_file.stem:
                with static_file.open() as file:
                    content = file.read()
                sidebar_file = self.config.p_data_static / f"{static_file.stem}_sidebar.html"
                if not sidebar_file.exists():
                    sidebar = ""
                else:
                    with sidebar_file.open() as file:
                        sidebar = file.read()

                static.append(
                    {
                        "url_part": static_file.stem,
                        "content": content,
                        "sidebar": sidebar if sidebar != "" else None,
                    }
                )
        return static

    def __build_index(self, snippets):
        template = self.env.get_template("html/index.html")
        result = template.render({"snippets": snippets})

        with (self.config.p_build / "index.html").open("w") as file:
            result = self.__build_page(result)

            file.write(result)

    def __build_course_page(self, snippets, template, page):
        template = self.env.get_template(f"html/{template}.html")
        result = template.render({"snippets": snippets})

        with (self.config.p_build / f"{page}.html").open("w") as file:
            result = self.__build_page(result)
            file.write(result)

    def __build_html_page(self, contents, page):
        for content in contents:
            if content["url_part"] == page:
                with (self.config.p_build / f"{page}.html").open("w") as file:
                    result = self.__build_page(content=content["content"], sidebar=content["sidebar"])
                    file.write(result)

    def build_website(self):
        self.config.p_build.mkdir(exist_ok=True)

        snippets = self.__parse_snippets()
        contents = self.__parse_contents()
        self.__build_index(snippets)
        self.__build_course_page(snippets, "kurse-karte", "kurse_vor_ort_karte")
        self.__build_course_page(snippets, "kurse-liste", "kurse_vor_ort_liste")
        self.__build_course_page(snippets, "patenkarte", "patenkarte")
        self.__build_course_page(snippets, "todo", "todo")
        if self.config.review_workflow:
            self.__build_course_page(snippets, "diff", "diff")
        self.__build_html_page(contents, "pruefung")
        self.__build_html_page(contents, "infos")
        self.__build_html_page(contents, "imprint")
        self.__build_html_page(contents, "privacy")
        self.__build_html_page(contents, "contributors")
        self.__build_html_page(contents, "suche")

    def build_solutions(self):
        for solution_file in self.config.p_data_solutions.glob("*.md"):
            if self._hide_question(solution_file.stem, "solution_page"):
                (self.config.p_build / f"{solution_file.stem}.html").unlink(missing_ok=True)
                continue
            with solution_file.open() as file:
                content = file.read()
                with (self.config.p_build / f"{solution_file.stem}.html").open("w") as file:
                    with FiftyOhmHtmlRenderer(
                        question_renderer=self.__build_question,
                        picture_handler=self.__picture_handler,
                        photo_handler=self.__photo_handler,
                        include_handler=self.__include_handler,
                        ui_labels=self.ui_labels,
                    ) as renderer:
                        question = self.__build_question(
                            solution_file.stem, template_file="html/solution_question.html"
                        )
                        solution_template = self.env.get_template("html/solution.html")
                        solution = renderer.render(Document(content))
                        page = solution_template.render(
                            question=question,
                            solution=solution,
                            number=solution_file.stem,
                            repo=self.config._optional_config_value("repo_base_url"),
                        )
                        page = self.__build_page(page, course_wrapper=False)
                        file.write(page)

    def __collect_question_occurrences(
        self,
        edition: str,
        chapter_title: str,
        section_ident: str,
        section_title: str,
        section_content: str,
    ):
        for question_number in self.question_token_pattern.findall(section_content or ""):
            if self._hide_question(question_number, f"{edition}:{section_ident}"):
                continue
            question_entry = self.question_index.setdefault(
                question_number,
                {
                    "has_solution": self.__has_solution(question_number),
                    "section": section_ident,
                    "chapter_title": chapter_title,
                    "section_title": section_title,
                    "editions": [],
                },
            )
            if edition not in question_entry["editions"]:
                question_entry["editions"].append(edition)

    def __has_solution(self, question_number: str) -> bool:
        if self._hide_question(question_number, "solution_link"):
            return False
        return (self.config.p_data_solutions / f"{question_number}.md").exists()

    def __collect_index_occurrences(
        self,
        edition: str,
        chapter_title: str,
        section_ident: str,
        section_title: str,
        section_content: str,
    ):
        for match in self.index_token_pattern.finditer(section_content or ""):
            first = match.group(1).strip()
            second = match.group(2).strip() if match.group(2) else None

            normalized_first = FiftyOhmHtmlRenderer._normalize_index_part(first)
            if second:
                normalized_second = FiftyOhmHtmlRenderer._normalize_index_part(second)
                anchor_id = f"index_{normalized_first}__{normalized_second}"
            else:
                anchor_id = f"index_{normalized_first}"

            entry_key = f"{section_ident}#{anchor_id}"
            index_entry = self.index_entries.setdefault(
                entry_key,
                {
                    "term": first,
                    "subterm": second,
                    "anchor_id": anchor_id,
                    "section": section_ident,
                    "chapter_title": chapter_title,
                    "section_title": section_title,
                    "editions": [],
                },
            )
            if edition not in index_entry["editions"]:
                index_entry["editions"].append(edition)

    def build_question_index(self):
        tqdm.write("Creating question index")
        for question_data in self.question_index.values():
            question_data["editions"] = sorted(question_data["editions"])

        path = self.config.p_build_assets / "question_index.json"
        with (path).open("w", encoding="utf-8") as file:
            json.dump(self.question_index, file, ensure_ascii=False, indent=2, sort_keys=True)
            file.write("\n")
        if getattr(self.config, "hide_missing_questions", False):
            omitted = getattr(self, "omitted_questions", {})
            report = {"schema_version": 1, "language": self.config.language,
                      "hidden_question_count": len(omitted),
                      "questions": [{**omitted[number], "contexts": sorted(omitted[number]["contexts"])}
                                    for number in sorted(omitted)]}
            (self.config.p_build / "omitted-questions.json").write_text(
                json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )

    def build_index(self):
        tqdm.write("Creating index")
        for index_data in self.index_entries.values():
            index_data["editions"] = sorted(index_data["editions"])

        entries = sorted(
            self.index_entries.values(),
            key=lambda item: (
                item["term"].casefold(),
                (item["subterm"] or "").casefold(),
                item["section"],
                item["anchor_id"],
            ),
        )

        path = self.config.p_build_assets / "index.json"
        with (path).open("w", encoding="utf-8") as file:
            json.dump(entries, file, ensure_ascii=False, indent=2)
            file.write("\n")

    def build_zip(self, zip_name: str | None = None) -> Path:
        """Create a zip archive of the complete build output directory.

        The zip file is written into the build directory itself and is excluded
        from the archive contents.
        """

        build_dir = self.config.p_build
        build_dir.mkdir(parents=True, exist_ok=True)

        zip_path = build_dir / (zip_name if zip_name is not None else f"{build_dir.name}.zip")
        zip_path = zip_path.resolve()

        # If a previous archive exists, remove it first to avoid zipping stale data.
        if zip_path.exists():
            zip_path.unlink()

        tqdm.write(f"Creating zip archive: {zip_path}")

        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            # os.walk includes dotfiles; sort for stable archives.
            for root, dirs, files in os.walk(build_dir):
                dirs.sort()
                files.sort()

                root_path = Path(root)
                for filename in files:
                    file_path = (root_path / filename).resolve()
                    if file_path == zip_path:
                        continue

                    arcname = file_path.relative_to(build_dir.resolve())
                    zf.write(file_path, arcname=arcname)

        return zip_path
