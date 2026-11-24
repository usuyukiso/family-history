# Семейная история — онлайн-книга

Сайт «Биографии моих предков» на MkDocs Material: https://usuyukiso.github.io/family-history/.
Спецификация проекта — `genealogy_site_spec.md`.

## Запуск

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/mkdocs serve        # http://127.0.0.1:8000
.venv/bin/mkdocs build --strict   # проверка: падает на битых ссылках и неизвестных ID
```

## Публикация

Push в `main` запускает `.github/workflows/deploy.yml`: `mkdocs build --strict` и выкладка на GitHub Pages.
Сборка берёт всю историю Git — по ней `hooks/seo.py` ставит даты `lastmod` в sitemap.

## Структура

- `docs/people/P1000-….md` — страница человека (ID `P`).
- `docs/places/PLC1000-….md` — страница населённого пункта (ID `PLC`), список сгруппирован по губерниям.
- `docs/surnames/SUR1000-….md` — страница фамилии (ID `SUR`) и реестр `surnames/index.md`.
- `docs/sources/` — источники, по папке на тип:
  `archives/` — архивные записи (`A`), `books/` — книги (`B`), `documents/` — документы и копии бланков (`D`),
  `photos/` — фото (`F`), `letters/` — письма (`L`), `maps/` — карты (`M`), `websites/` — сайты (`W`),
  `databases/` — базы данных (`DB`).
- `docs/schemes/` — схемы (деревни и приходы, реестр документов, семейные черты), `docs/puzzles/` — загадки.
- `docs/misc/changelog.md` — «Что нового».
- `docs/assets/images/` — изображения; `docs/javascripts/`, `docs/stylesheets/extra.css`, `overrides/` — оформление.
- `internal/` — рабочие материалы, на сайт не попадают: `checks/` (список проверенных документов,
  журнал просмотренных дел), `metrics/` (индексы метрических книг), `revisions/`.
- `scripts/changelog_check.py` — проверяет, что у каждой новой страницы есть строка в «Что нового».

## Хуки (`hooks/`)

| Хук | Что делает |
|---|---|
| `id_links.py` | ссылки по ID (`[A1006]`, `[текст](P1000)`) → настоящие ссылки |
| `family_tree.py` | родословное древо на `docs/tree.md` и в меню «Персоны» из `parents` / `spouses` / `children` |
| `person_kin.py` | схема ближайшей родни на странице персоны |
| `hidden_pages.py` | `hidden: true` — страница только по прямой ссылке, вне поиска и sitemap |
| `verification_status.py` | плашка «проверено автором» (`verified: "ГГГГ-ММ-ДД"`) или «ожидает проверки» |
| `family_list_nav.py` | «Предыдущий / Следующий известный год» на источниках со списком семей (`family_list:`) |
| `document_age.py` | «состаренная» бумага для документов до 1800 г., `paper: grey / white` |
| `delo_title.py` | название дела в «Полном описании» — бордовым |
| `household_tables.py` | узкие номерные графы в таблицах дворов |
| `place_pages.py` | оформление страниц мест |
| `page_tabs.py` | `<!-- h2-tabs -->` — разделы `##` становятся вкладками |
| `nav_counts.py`, `nav_collapsible.py` | счётчики и раскрывающиеся разделы в левом меню |
| `document_registry.py` | данные для схемы «Реестр документов» |
| `replica_credit.py` | строка о скилле, которым сделана копия бланка (`replica_skill:`) |
| `seo.py` | описания страниц, noindex, даты в sitemap |

## Как писать ссылки

Пишите только ID, путь к файлу знать не нужно:

| В тексте | На сайте |
|---|---|
| `[A1006]` | ссылка «A1006» на страницу источника, при наведении — его название |
| `[P1000]` | ссылка с именем человека |
| `[жена](P1000)` | ссылка со своим текстом |

ID берётся из начала имени файла (`A1006-giaso-….md`). Хук превращает его в относительный путь
(`../sources/archives/A1006-….md`), а MkDocs — в адрес страницы. Поэтому base url в текстах не нужен:
сайт одинаково работает локально, на GitHub Pages и на своём домене.

## Новая страница

1. ID — следующий свободный номер с нужной буквой, номера не переиспользуются.
2. Добавить страницу в `nav` в `mkdocs.yml` (и в соответствующий `index.md` раздела).
3. Добавить строку в `docs/misc/changelog.md` (дата, код — что).
4. `mkdocs build --strict` без ошибок.
