#!/usr/bin/env python3

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
import re
from typing import TypedDict, TypeAlias, cast
from Chrome import Chrome, ChromeTab
from lxml import etree


ChapterEntry: TypeAlias = tuple[str | None, str | None, datetime | None]


class LatestChapter(TypedDict):
    url: str
    num: str
    date: datetime


class LatestPage(TypedDict):
    url: str
    chapter: list[LatestChapter]


def _parse_html(text: str | None) -> etree._Element | None:
    if text is None:
        raise ValueError("HTMLを取得できませんでした。")
    return etree.HTML(text)


def _xpath_strings(element: etree._Element, path: str) -> list[str]:
    # 属性値または text() を選択する XPath に限定する。
    # lxml の smart string は str のサブクラスなので、変換せず保持する。
    return cast("list[str]", element.xpath(path))


def _xpath_elements(element: etree._Element, path: str) -> list[etree._Element]:
    # 要素ノードを選択する XPath に限定する。
    return cast("list[etree._Element]", element.xpath(path))


class getHTML:
    def __init__(self, chrome: Chrome) -> None:
        self.chrome: Chrome = chrome
        self.html: etree._Element | None = None

    async def getTEXT4HTML(self, url: str) -> None:
        tab = ChromeTab(self.chrome)
        await tab.open()
        await tab.get(url)
        text = await tab.getDOM()
        await tab.close()
        self.html = _parse_html(text)
        return

    @property
    def _loaded_html(self) -> etree._Element:
        if self.html is None:
            raise RuntimeError("先に getTEXT4HTML() でHTMLを読み込んでください。")
        return self.html


class HTMLinterface(ABC):
    # URLが自身とマッチ判定
    @staticmethod
    @abstractmethod
    def isMatchURL(url: str) -> re.Match[str] | None:
        pass

    # 漫画リストURLからbookeyを取得
    @staticmethod
    @abstractmethod
    def getBookKey(url: str) -> str | None:
        pass

    # 漫画リストページURLリスト取得
    @staticmethod
    @abstractmethod
    def getUpdateListUrl(limit: int) -> list[str]:
        pass

    # イメージリストを取得
    @abstractmethod
    def getImageList(self) -> list[str]:
        pass

    # チャプターリストを取得
    @abstractmethod
    def getURLlists(self) -> list[ChapterEntry]:
        pass

    # TAGリストを取得
    @abstractmethod
    def getTAGlist(self) -> list[str]:
        pass

    # artistリストを取得
    @abstractmethod
    def getARTIST(self) -> list[str]:
        pass

    # Titleを取得
    @abstractmethod
    def getTitle(self) -> list[str]:
        pass

    # 詳細を取得
    @abstractmethod
    def getDescription(self) -> str:
        pass

    # 登録時刻を取得
    @abstractmethod
    def getPostedOn(self) -> datetime | None:
        pass

    # 更新時刻を取得
    @abstractmethod
    def getUpdatedOn(self) -> datetime | None:
        pass

    # サムネイルイメージ取得
    @abstractmethod
    def getThumbnail(self) -> str | None:
        pass

    # URLからチャプター番号を生成
    @abstractmethod
    def getURL2Chapter(self, url: str) -> str:
        pass

    # 検索ページからのURL取得
    @abstractmethod
    def getLatestPage(self) -> list[LatestPage]:
        pass
