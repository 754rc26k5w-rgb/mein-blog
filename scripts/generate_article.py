"""Generiert neue Artikel per Claude API basierend auf config.json und
speichert sie als Markdown-Dateien mit YAML-Frontmatter unter content/articles/.
Vermeidet Themen-Wiederholungen anhand von content/state.json.
"""
import datetime
import json
import os
import sys

import anthropic
import yaml
from slugify import slugify

from utils import ARTICLES_DIR, load_config, load_state, save_state

MODEL = "claude-sonnet-5"
MAX_RECENT_TITLES = 40

SYSTEM_PROMPT = """Du bist Redakteur für einen deutschsprachigen Ratgeber-Blog.
Du schreibst klare, praxisnahe Artikel, die eine konkrete Frage direkt beantworten.
Keine Grundsatzdiskussionen, keine Füllwörter, keine generischen Einleitungen wie
"In der heutigen Zeit...". Antworte AUSSCHLIESSLICH mit einem JSON-Objekt, ohne
Markdown-Codeblock drumherum, mit exakt diesen Feldern:
{
  "title": "Prägnanter, klickstarker Titel",
  "meta_description": "1-2 Sätze, max. 160 Zeichen, für Suchmaschinen",
  "tags": ["tag1", "tag2", "tag3"],
  "content_markdown": "Der vollständige Artikeltext in Markdown, inkl. Zwischenüberschriften (##), ca. 500-900 Wörter"
}"""


def build_user_prompt(config, recent_titles):
    lines = [
        f"Thema/Nische: {config['niche_prompt']}",
        f"Sprache: {config.get('language', 'de')}",
        f"Ton/Zielgruppe: {config.get('site_description', '')}",
    ]
    if recent_titles:
        lines.append(
            "Bereits veröffentlichte Themen (NICHT wiederholen, neues, "
            "noch nicht behandeltes Unterthema wählen):"
        )
        for t in recent_titles:
            lines.append(f"- {t}")
    lines.append("Schreibe jetzt einen neuen Artikel als JSON-Objekt wie vorgegeben.")
    return "\n".join(lines)


def parse_response(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0]
    return json.loads(text)


def generate_one(client, config, recent_titles):
    message = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": build_user_prompt(config, recent_titles)}],
    )
    raw_text = "".join(block.text for block in message.content if block.type == "text")
    return parse_response(raw_text)


def save_article(article):
    today = datetime.date.today().isoformat()
    slug = slugify(article["title"])
    filename = f"{today}-{slug}.md"
    path = ARTICLES_DIR / filename

    frontmatter = {
        "title": article["title"],
        "description": article["meta_description"],
        "tags": article.get("tags", []),
        "date": today,
        "slug": slug,
    }

    ARTICLES_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("---\n")
        f.write(yaml.dump(frontmatter, allow_unicode=True, sort_keys=False))
        f.write("---\n\n")
        f.write(article["content_markdown"].strip() + "\n")

    return slug, today, filename


def main():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Fehler: ANTHROPIC_API_KEY ist nicht gesetzt.", file=sys.stderr)
        sys.exit(1)

    config = load_config()
    state = load_state()
    client = anthropic.Anthropic(api_key=api_key)

    count = int(config.get("articles_per_run", 1))
    recent_titles = [p["title"] for p in state["published"][-MAX_RECENT_TITLES:]]

    for i in range(count):
        article = generate_one(client, config, recent_titles)
        slug, date, filename = save_article(article)
        state["published"].append({"slug": slug, "title": article["title"], "date": date})
        recent_titles.append(article["title"])
        print(f"Erstellt: {filename}")

    save_state(state)


if __name__ == "__main__":
    main()
