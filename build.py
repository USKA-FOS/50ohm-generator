import src.build as build
import src.config as config

conf = config.Config()

class_map = {'N': 'HB3', 'E': 'HB3', 'A': 'HB9' }

# Build Everything:
bd = build.Build(conf)
course_titles = bd.ui_labels["course_titles"]
bd.build_website()
bd.build_unified_edition("HB.json", "A", course_titles["A"], class_map)
bd.build_unified_edition("HB.json", "NE", course_titles["NE"], class_map)
bd.build_unified_edition("HB.json", "NEA", course_titles["NEA"], class_map)
bd.build_assets()
bd.build_solutions()
bd.build_question_index()
bd.build_index()
#bd.build_zip()
