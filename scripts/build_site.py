"""Baut die statische Seite aus content/articles/*.md nach dist/."""
import shutil

import markdown
import yaml
from jinja2 import Environment, FileSystemLoader

from utils import ARTICLES_DIR, DIST_DIR, STATIC_DIR, TEMPLATES_DIR, amazon_link, load_config


def parse_article(path):
    text = path.read_text(encoding="utf-8")
    _, frontmatter_raw, body = text.split("---", 2)
    meta = yaml.safe_load(frontmatter_raw)
    meta["html"] = markdown.markdown(body.strip(), extensions=["extra", "sane_lists"])
    meta["url"] = f"artikel/{meta['slug']}/"
    return meta


def load_articles():
    articles = [parse_article(p) for p in sorted(ARTICLES_DIR.glob("*.md"))]
    articles.sort(key=lambda a: a["date"], reverse=True)
    return articles


def render_site(config, articles):
    env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)
    env.filters["amazon_link"] = lambda url: amazon_link(url, config.get("amazon_affiliate_tag", ""))

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    index_tpl = env.get_template("index.html")
    (DIST_DIR / "index.html").write_text(
        index_tpl.render(config=config, articles=articles), encoding="utf-8"
    )

    article_tpl = env.get_template("article.html")
    for article in articles:
        out_dir = DIST_DIR / "artikel" / article["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(
            article_tpl.render(config=config, article=article), encoding="utf-8"
        )

    if STATIC_DIR.exists():
        shutil.copytree(STATIC_DIR, DIST_DIR / "static", dirs_exist_ok=True)

    write_sitemap(config, articles)
    (DIST_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {config['base_url'].rstrip('/')}/sitemap.xml\n",
        encoding="utf-8",
    )


def write_sitemap(config, articles):
    base = config["base_url"].rstrip("/")
    urls = [f"{base}/"] + [f"{base}/{a['url']}" for a in articles]
    body = "\n".join(f"  <url><loc>{u}</loc></url>" for u in urls)
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'
    (DIST_DIR / "sitemap.xml").write_text(sitemap, encoding="utf-8")


def main():
    config = load_config()
    articles = load_articles()
    render_site(config, articles)
    print(f"Seite gebaut: {len(articles)} Artikel -> dist/")


if __name__ == "__main__":
    main()
