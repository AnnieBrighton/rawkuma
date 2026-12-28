#!/usr/bin/env python3

from __future__ import annotations

import asyncio
import re
from urllib.parse import unquote
from booksHTML import (
    ChapterEntry, HTMLinterface, LatestPage, getHTML,
    _parse_html, _xpath_elements, _xpath_strings,
)
from zoneinfo import ZoneInfo
from Chrome import Chrome, ChromeTab
from datetime import datetime, timedelta
from urllib.parse import urlsplit

class rawkumaHTML(getHTML, HTMLinterface):
    def __init__(self, chrome: Chrome) -> None:
        super().__init__(chrome)
        self.get_url: str|None = None

    async def getTEXT4HTML(self, url: str) -> None:
        tab = ChromeTab(self.chrome)
        await tab.open()
        await tab.get(url, timeout=180000)
        self.get_url = url

        self.html = _parse_html(await tab.getDOM())
        await asyncio.sleep(2)

        await tab.close()
        return

    # URLが自身とマッチ判定
    @staticmethod
    def isMatchURL(url: str) -> re.Match[str] | None:
        return re.match(r"^https?://rawkuma\.(com|net)/", url)

    # 漫画リストURLからbookeyを取得
    @staticmethod
    def getBookKey(url: str) -> str | None:
        """
        「https://rawkuma.com/manga/oshi-no-ko/」 → 「oshi-no-ko」
        「https://rawkuma.net/series/mahouka-koukou-no-yuutousei」 → 「mahouka-koukou-no-yuutousei」
        """
        types = [
            r"^https?://rawkuma.com/manga/([^/]+)/?$",
            r"^https?://rawkuma.net/manga/([^/]+)/?$",
            r"^https?://rawkuma.net/series/([^/]+)/?$",
            r"^/series/([^/]+)/?$",
        ]

        for type in types:
            lists = re.search(type, url)
            if lists is not None:
                return lists[1]

        return None

    # 漫画リストページURLリスト取得
    @staticmethod
    def getUpdateListUrl(limit: int) -> list[str]:
        return [
            f"https://rawkuma.net/library?page={page}"
            for page in range(1, limit + 1)
        ]

    #
    def getImageList(self) -> list[str]:
        """ チャプターページ(https://rawkuma.net/series/xxx/chapter/yy)からイメージリスト情報を取得 """
        # イメージリストを取得
        # //*[@id="readerContent"]/div[1]/div/div/div/img/@src
        return _xpath_strings(self._loaded_html, '//*[@id="readerContent"]/div[1]/div/div/div/img/@src')

    # URLリストを取得
    def getURLlists(self) -> list[ChapterEntry]:
        """ 個別の漫画ページ(https://rawkuma.net/series/xxx)からチャプター情報を取得 """
        # チャプターリストを取得
        # //*[@id="v11ChapterList"]/div
        lists = _xpath_elements(self._loaded_html,
            '//*[@id="v11ChapterList"]/div'
        )

        vals: list[ChapterEntry] = []
        for list in lists:
            href = _xpath_strings(list, "./a/@href")
            if href and href[0].startswith("/"):
                url = unquote(f"{urlsplit(self.get_url).scheme}://{urlsplit(self.get_url).netloc}{href[0]}")
            else:
                url = unquote(href[0]) if href else None
            nums = _xpath_strings(list, './a/text()')
            dates = _xpath_strings(list, './span[@class="chapterAge"]/text()')
            vals.append(
                (
                    url,
                    nums[0] if nums else None,
                    self._getTimeStamp("%Y-%m-%dT%H:%M:%SZ", dates[0]) if dates else None,
                )
            )
        return vals

    # TAGリストを取得
    def getTAGlist(self) -> list[str]:
        """ 個別の漫画ページ(https://rawkuma.net/series/xxx)からTAG情報を取得 """
        # Genres:情報を取得
        # //*[@id="detailContent"]/div/section[1]/div[2]/div[3]/a
        return _xpath_strings(self._loaded_html,
            '//*[@id="detailContent"]/div/section[1]/div[2]/div[3]/a/text()'
        )

    # artistリストを取得
    def getARTIST(self) -> list[str]:
        # Artist
        return []

    # Titleを取得
    def getTitle(self) -> list[str]:
        """ 個別の漫画ページ(https://rawkuma.net/series/xxx)からタイトル情報を取得 """
        # Alternative Titles
        # /html/body/main/article/section/div/div[2]/div[1]/div
        lists = _xpath_strings(self._loaded_html,
            '//article/section/div/div//h1[contains(@itemprop,"name")]/../div/text()'
        )
        titles = str(lists[0]).split(",") if lists else []
        return [val.strip() for val in titles]

    def getDescription(self) -> str:
        """ 個別の漫画ページ(https://rawkuma.net/series/xxx)から詳細情報を取得 """
        # Synopsis Strategic Lovers
        # //*[@id="detailContent"]/div/section[1]/div[2]/p
        lists = _xpath_strings(self._loaded_html,
            '//*[@id="detailContent"]/div/section[1]/div[2]/p/text()'
        )
        return "\n".join([str(var).strip() for var in lists])

    # 登録時刻を取得
    def getPostedOn(self) -> datetime | None:
        # Posted On
        return None

    # 更新時刻を取得
    def getUpdatedOn(self) -> datetime | None:
        """ 個別の漫画ページ(https://rawkuma.net/series/xxx)から更新情報を取得 """
        # Updated On
        # //*[@id="detailContent"]/div/section/aside/div/div[span/text()="Last Update"]/b/text()
        lists = _xpath_strings(self._loaded_html, '//*[@id="detailContent"]/div/section/aside/div/div[span/text()="Last Update"]/b/text()')
        if lists:
            return self._getTimeStamp("%Y-%m-%dT%H:%M:%S%z", lists[0].strip())
        else:
            return None

    def getThumbnail(self) -> str | None:
        """ 個別の漫画ページ(https://rawkuma.net/series/xxx)からサムネイル情報を取得 """
        # //*[@id="detailContent"]/div/section[1]/div[1]/div[1]/img/@src
        lists = _xpath_strings(self._loaded_html, '//*[@id="detailContent"]/div/section[1]/div[1]/div[1]/img/@src')
        return re.sub(r"^//", r"https://", lists[0]) if lists else None

    def getURL2Chapter(self, url: str) -> str:
        chapter = "0000.000.000"
        list = re.search(r"^https?://.*/chapter/([0-9]+)\.([0-9]+)\.([0-9]+)/$", url)
        if list:
            chapter = "%04d.%03d.%03d" % (int(list.group(1)), int(list.group(2)), int(list.group(3)))
        else:
            # https://rawkuma.net/series/mahouka-koukou-no-yuutousei/chapter/57.2
            list = re.search(r"^https?://.*/chapter/([0-9]+)\.([0-9]+)/?$", url)
            if list:
                chapter = "%04d.%03d.000" % (int(list.group(1)), int(list.group(2)))
            else:
                # https://rawkuma.net/series/mahouka-koukou-no-yuutousei/chapter/77
                list = re.search(r"^https?://.*/chapter/([0-9]+)\.[0-9]*/?$", url)
                if list:
                    chapter = "%04d.000.000" % int(list.group(1))

        return chapter

    # 検索ページからのURL取得
    def getLatestPage(self) -> list[LatestPage]:
        """ 検索ページ(https://rawkuma.net/library?page=xx)から個別漫画ページのURLを取得する """
        # //div[@id="v17LatestResults"]/article[@class="v17LatestCard"]/a/@href
        search_lists = _xpath_elements(self._loaded_html, '//div[@id="v17LatestResults"]/article[@class="v17LatestCard"]')

        results: list[LatestPage] = []
        for list in search_lists:
            href = _xpath_strings(list, './a/@href')
            if href:
                if href[0].startswith("/"):
                    url = f"{urlsplit(self.get_url).scheme}://{urlsplit(self.get_url).netloc}{href[0]}"
                else:
                    url = href[0]
                
                a: LatestPage = {
                    'url': unquote(url),
                    'chapter': [],
                }

                for chap in _xpath_elements(list, './div[@class="v17LatestBody"]/div[@class="v17LatestChapters"]/a'):
                    href = _xpath_strings(chap, './@href')
                    if href:
                        if href[0].startswith("/"):
                            url = f"{urlsplit(self.get_url).scheme}://{urlsplit(self.get_url).netloc}{href[0]}"
                        else:
                            url = href[0]
                        a['chapter'].append({'url': unquote(url),
                                             'num': _xpath_strings(chap, './span/text()')[0].strip(),
                                             'date': _xpath_strings(chap, './span/text()')[1].strip()})

                results.append(a)

        return results

    def _getTimeStamp(self, timefmt: str, timestamp: str) -> datetime:
        # 「10 minutes ago」「2 hours ago」「1 days ago」「05-04-2023」

        if timestamp == "Just now":
            return datetime.now(ZoneInfo("Asia/Tokyo")).replace(minute=0, second=0, microsecond=0)

        date = None

        s = re.search(r"(\d+) secs? ago", timestamp)
        m = re.search(r"(\d+) minu?t?e?s? ago", timestamp)
        h = re.search(r"(\d+) hours? ago", timestamp)
        d = re.search(r"(\d+) days? ago", timestamp)
        w = re.search(r"(\d+) weeks? ago", timestamp)
        mo = re.search(r"(\d+) months? ago", timestamp)
        y = re.search(r"(\d+) year? ago", timestamp)

        if s is None and m is None and h is None and d is None and mo is None and y is None and w is None:
            return datetime.strptime(timestamp, timefmt).astimezone(ZoneInfo("Asia/Tokyo")).replace(minute=0, second=0, microsecond=0)
        else:
            date = datetime.now(ZoneInfo("Asia/Tokyo")) - timedelta(
                seconds=int(s.group(1)) if s is not None else 0,
                minutes=int(m.group(1)) if m is not None else 0,
                hours=int(h.group(1)) if h is not None else 0,
                days=int(d.group(1)) if d is not None else int(w.group(1)) * 7 if w is not None else int(mo.group(1)) * 30 if mo is not None else int(y.group(1)) * 365 if y is not None else 0,
            )

            if y is not None:
                return date.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
            elif m is not None:
                return date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            elif d is not None or w is not None:
                return date.replace(hour=0, minute=0, second=0, microsecond=0)
            else:
                return date.replace(minute=0, second=0, microsecond=0)
