def build_review_prompt(code: str, language: str = "python") -> str:
    ticks = "```"

    template = (
        "Ты — старший Python/Backend разработчик и техлид. "
        "Проведи строгое и полезное ревью следующего кода на языке {lang}.\n\n"

        "Верни ответ СТРОГО в формате JSON со следующей структурой "
        "(без лишнего текста вокруг):\n"

        "{{\n"
        '    "summary": "Краткое резюме качества кода в 1-2 предложениях",\n'
        '    "overall_risk": "low",\n'
        '    "score": 80,\n'
        '    "issues": [\n'
        "        {{\n"
        '            "title": "Название проблемы",\n'
        '            "severity": "low",\n'
        '            "category": "bug",\n'
        '            "line_start": 1,\n'
        '            "line_end": 1,\n'
        '            "explanation": "Описание проблемы",\n'
        '            "recommendation": "Как исправить"\n'
        "        }}\n"
        "    ],\n"
        '    "strengths": ["Что сделано хорошо"],\n'
        '    "tests_to_add": ["Какие тесты добавить"],\n'
        '    "assumptions": []\n'
        "}}\n\n"

        "Вот код для анализа:\n"
        f"{ticks}{{lang}}\n"
        "{code_content}\n"
        f"{ticks}\n"
    )

    return template.format(
        lang=language,
        code_content=code,
    )