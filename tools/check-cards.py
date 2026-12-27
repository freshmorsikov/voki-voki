#!/usr/bin/env python3
"""Проверка карточек и команд тематических колод по правилам из rules.md.

Запуск из корня проекта:
    python3 tools/check-cards.py                  # все темы в dist/
    python3 tools/check-cards.py game-of-thrones  # одна тема

Ошибки приводят к коду возврата 1, предупреждения — только выводятся.
"""
import json
import re
import sys
from pathlib import Path

DIST = Path(__file__).resolve().parent.parent / 'dist'

TASKS = {
    1: {'Объяснялка'},
    2: {'Наоборотка'},
    3: {'Рисунок'},
    4: {'Жесты'},
    5: {'да-нет-ка'},
    6: {'Блиц', 'Пластилиновая корова', 'Штука', 'Имена', 'Антонимы'},
}
WORD_COUNT = {'Блиц': 3, 'Имена': 6}
MAX_WORDS = {'Рисунок': 4, 'Жесты': 4, 'Пластилиновая корова': 4, 'Штука': 4}
REVERSE_LENGTH = (8, 15)
REVERSE_SUFFIXES = ('ник', 'ец', 'тель', 'ость', 'ие', 'ство')
REVERSE_SUFFIX_SHARE = 0.15
VOWELS = 'аеёиоуыэюя'
CONSONANTS = 'бвгджзклмнпрстфхцчшщ'


def reverse_traps(word):
    """Буквосочетания, которые при чтении задом наперёд звучат иначе (rules.md, задание № 2)."""
    w = word.lower()
    traps = []
    if re.search('ст|зд|тс|дс', w):
        traps.append('ст/зд → ц')
    if re.search('[ьъ]', w):
        traps.append('ь/ъ')
    if re.search(f'[{VOWELS}]й', w):
        traps.append('гласная + й')
    if re.search('(ие|ия|ье|ья)$', w):
        traps.append('окончание -ие/-ия/-ье')
    if re.search(f'[{CONSONANTS}]{{3,}}', w):
        traps.append('три согласные подряд')
    return traps


def normalize(text):
    return re.sub(r'\s+', ' ', text.lower().replace('ё', 'е')).strip(' .!?«»"')


def word_count(text):
    return len(re.findall(r'[\wё]+(?:-[\wё]+)*', text, re.IGNORECASE))


def check_theme(theme_dir):
    errors, warnings = [], []
    name = theme_dir.name

    def error(message):
        errors.append(f'{name}: {message}')

    def warn(message):
        warnings.append(f'{name}: {message}')

    # Команды
    try:
        theme = json.loads((theme_dir / 'themes.json').read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        error(f'themes.json: {exc}')
        theme = None
    if theme is not None:
        if not isinstance(theme.get('theme'), str) or not isinstance(theme.get('teams'), list):
            error('themes.json: нужны поля theme и teams')
        else:
            seen_players = {}
            for team in theme['teams']:
                team_name = team.get('name', '?')
                image = team.get('image')
                if not isinstance(image, str) or not (DIST / image).is_file():
                    error(f'themes.json: у команды «{team_name}» нет файла герба {image!r}')
                players = team.get('players')
                if not isinstance(players, list) or len(players) < 2:
                    error(f'themes.json: в команде «{team_name}» меньше двух игроков')
                    continue
                for player in players:
                    if player in seen_players and seen_players[player] != team_name:
                        warn(f'themes.json: игрок «{player}» есть в командах «{seen_players[player]}» и «{team_name}»')
                    seen_players.setdefault(player, team_name)

    # Карточки
    descriptions = {}
    answers = {}  # нормализованный ответ -> список мест
    names_seen = {}
    reverse_words = []
    for number, allowed in TASKS.items():
        path = theme_dir / f'{number}.json'
        try:
            cards = json.loads(path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError) as exc:
            error(f'{path.name}: {exc}')
            continue
        if not isinstance(cards, list) or not cards:
            error(f'{path.name}: нужен непустой массив карточек')
            continue
        for index, card in enumerate(cards, 1):
            where = f'{path.name} #{index}'
            if not isinstance(card, dict) or set(card) != {'task', 'description', 'words'}:
                error(f'{where}: нужны ровно поля task, description, words')
                continue
            task, description, words = card['task'], card['description'], card['words']
            if task not in allowed:
                error(f'{where}: задание «{task}» не относится к файлу {number}')
                continue
            if descriptions.setdefault(task, description) != description:
                error(f'{where}: у «{task}» другое описание, чем у первой карточки')
            if not isinstance(words, list) or not all(isinstance(w, str) and w.strip() == w and w for w in words):
                error(f'{where}: words должен быть списком непустых строк без пробелов по краям')
                continue
            expected = WORD_COUNT.get(task, 1)
            if len(words) != expected:
                error(f'{where}: у «{task}» должно быть ответов: {expected}, а их {len(words)}')
            for word in words:
                if task in MAX_WORDS and word_count(word) > MAX_WORDS[task]:
                    error(f'{where}: «{word}» длиннее {MAX_WORDS[task]} слов')
                if task == 'Наоборотка':
                    if not re.fullmatch(r'[А-Яа-яЁё]+', word):
                        error(f'{where}: «{word}» должно быть одним словом без пробелов и дефисов')
                    else:
                        reverse_words.append(word)
                        if not REVERSE_LENGTH[0] <= len(word) <= REVERSE_LENGTH[1]:
                            warn(f'{where}: «{word}» — {len(word)} букв, ориентир {REVERSE_LENGTH[0]}–{REVERSE_LENGTH[1]}')
                        if not reverse_traps(word):
                            warn(f'{where}: в «{word}» нет буквосочетаний, которые наоборот звучат иначе')
                if re.search(r'[A-Za-z]', word):
                    error(f'{where}: «{word}» содержит латиницу')
                key = normalize(word)
                if task == 'Имена':
                    if key in names_seen:
                        error(f'{where}: «{word}» уже есть в «Именах» ({names_seen[key]})')
                    names_seen.setdefault(key, where)
                    continue
                answers.setdefault(key, []).append(where)
    for suffix in REVERSE_SUFFIXES:
        same = [w for w in reverse_words if w.lower().endswith(suffix)]
        if reverse_words and len(same) > REVERSE_SUFFIX_SHARE * len(reverse_words):
            warn(f'2.json: на «-{suffix}» кончаются {len(same)} слов из {len(reverse_words)}, ориентир — не больше {REVERSE_SUFFIX_SHARE:.0%}')
    for key, places in answers.items():
        if len(places) > 1:
            error(f'ответ «{key}» повторяется: {", ".join(places)}')
    return errors, warnings


def main():
    themes = sys.argv[1:] or sorted(p.name for p in DIST.iterdir() if (p / 'themes.json').is_file())
    all_errors = []
    for theme in themes:
        errors, warnings = check_theme(DIST / theme)
        for message in warnings:
            print(f'предупреждение  {message}')
        for message in errors:
            print(f'ошибка          {message}')
        all_errors += errors
        print(f'{theme}: ошибок {len(errors)}, предупреждений {len(warnings)}')
    sys.exit(1 if all_errors else 0)


if __name__ == '__main__':
    main()
