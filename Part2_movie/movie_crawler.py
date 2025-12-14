#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Part 2: Scrape https://ssr1.scrape.center/ (page/1 ~ page/10) -> movie.csv

擷取欄位：
- title：電影名稱
- cover_url：電影圖片 URL
- score：評分（若頁面有）
- categories：類型（若頁面有，可能多個用 | 串起來）
- detail_url：電影詳細頁 URL（輔助用，方便檢查）

用法：
  python movie_crawler.py --pages 10 --out movie.csv
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass, asdict
from typing import List, Optional
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup


BASE = "https://ssr1.scrape.center/"


@dataclass
class Movie:
    title: str
    cover_url: str
    score: Optional[str]
    categories: str
    detail_url: str


def fetch_html(url: str, timeout: int = 30) -> str:
    r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    return r.text


def parse_page(html: str) -> List[Movie]:
    soup = BeautifulSoup(html, "lxml")

    cards = soup.select(".el-card")  # 常見結構：每部電影是一張 card
    movies: List[Movie] = []

    for card in cards:
        # 標題：通常在 a.name 或 h2 等
        title_el = card.select_one(".name") or card.select_one("h2") or card.select_one("a[href]")
        title = (title_el.get_text(strip=True) if title_el else "").strip()

        # 詳細頁連結
        link_el = card.select_one("a[href]")
        detail_url = urljoin(BASE, link_el["href"]) if link_el and link_el.has_attr("href") else ""

        # 圖片
        img_el = card.select_one("img")
        cover_url = ""
        if img_el:
            cover_url = img_el.get("src") or img_el.get("data-src") or ""
            cover_url = urljoin(BASE, cover_url)

        # 評分
        score_el = card.select_one(".score") or card.select_one(".el-rate__text") or card.select_one(".score span")
        score = score_el.get_text(strip=True) if score_el else None

        # 類型（可能在 .categories / .category / .el-tag 之類）
        cats = [c.get_text(strip=True) for c in card.select(".categories span, .category span, .el-tag")]
        categories = "|".join([c for c in cats if c])

        if title:  # 基本上要有 title 才算一筆
            movies.append(Movie(title=title, cover_url=cover_url, score=score, categories=categories, detail_url=detail_url))

    # 如果 selector 失敗，給出清楚訊息
    if not movies:
        # 尝试另一套：每个 item 在 .m-b-sm
        items = soup.select(".m-b-sm")
        for it in items:
            title_el = it.select_one(".name") or it.select_one("a[href]")
            title = title_el.get_text(strip=True) if title_el else ""
            link_el = it.select_one("a[href]")
            detail_url = urljoin(BASE, link_el["href"]) if link_el and link_el.has_attr("href") else ""
            img_el = it.select_one("img")
            cover_url = urljoin(BASE, (img_el.get("src") if img_el else "") or "")
            score_el = it.select_one(".score")
            score = score_el.get_text(strip=True) if score_el else None
            cats = [c.get_text(strip=True) for c in it.select(".el-tag, .category span")]
            categories = "|".join([c for c in cats if c])
            if title:
                movies.append(Movie(title=title, cover_url=cover_url, score=score, categories=categories, detail_url=detail_url))

    return movies


def write_csv(path: str, movies: List[Movie]) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["title", "cover_url", "score", "categories", "detail_url"])
        w.writeheader()
        for m in movies:
            w.writerow(asdict(m))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=10, help="要爬的頁數（預設 10）")
    ap.add_argument("--out", default="movie.csv", help="輸出 CSV 路徑（預設 movie.csv）")
    args = ap.parse_args()

    all_movies: List[Movie] = []
    for p in range(1, args.pages + 1):
        url = urljoin(BASE, f"page/{p}")
        print(f"➡️  Fetch: {url}")
        html = fetch_html(url)
        movies = parse_page(html)
        print(f"   ✅  Parsed: {len(movies)} movies")
        all_movies.extend(movies)

    # 去重（依 title + detail_url）
    uniq = {}
    for m in all_movies:
        key = (m.title, m.detail_url)
        uniq[key] = m
    movies = list(uniq.values())

    write_csv(args.out, movies)
    print(f"✅ 完成：輸出 {len(movies)} 筆到 {args.out}")


if __name__ == "__main__":
    main()
