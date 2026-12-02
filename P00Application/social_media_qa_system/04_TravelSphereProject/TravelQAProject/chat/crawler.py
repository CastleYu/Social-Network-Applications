import json
import re
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings

from .constants import (
    CrawlerColumn,
    CrawlerKey,
    CrawlerPath,
    CrawlerRule,
    CrawlerSelector,
    CrawlerValue,
)


@dataclass(frozen=True)
class SpotTarget:
    url: str
    name: str


class CrawlerPaths:
    def __init__(self, source=None, output=None):
        self.repo = Path(settings.BASE_DIR).parents[1]
        self.source = self._path(source or CrawlerPath.SOURCE)
        self.output = self._path(output or CrawlerPath.OUTPUT)

    def _path(self, value):
        path = Path(value)
        return path if path.is_absolute() else self.repo / path


class SpotSource:
    @staticmethod
    def load(path):
        targets = []
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            value = line.strip()
            if not value:
                continue
            parts = value.split(maxsplit=1)
            if len(parts) != 2 or not parts[0].startswith(("http://", "https://")):
                raise ValueError(f"景点源第 {number} 行格式无效")
            targets.append(SpotTarget(url=parts[0], name=parts[1].strip()))
        return tuple(targets)


class FileName:
    @staticmethod
    def clean(value):
        cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value).strip(" .")
        if not cleaned:
            raise ValueError("景点名称无法生成文件名")
        return cleaned


class CtripParser:
    date = re.compile(r"(\d{4}-\d{1,2}-\d{1,2})")
    ip = re.compile(r"：(.*)")
    score = re.compile(r"([\d.]+)分")

    @classmethod
    def row(cls, date, ip, score, comment, like):
        date_match = cls.date.search(date)
        ip_match = cls.ip.search(ip)
        score_match = cls.score.search(score)
        text = comment.strip()
        if not date_match or not ip_match or not score_match or not text:
            return None
        return (
            date_match.group(1),
            ip_match.group(1).strip(),
            score_match.group(1),
            text,
            like.strip(),
        )

    @staticmethod
    def pages(text):
        values = [int(item) for item in re.findall(r"\d+", text)]
        return max(values, default=1)


class ChromeFactory:
    @staticmethod
    def create(driver_path=None, headless=True):
        from selenium import webdriver
        from selenium.webdriver.chrome.service import Service

        options = webdriver.ChromeOptions()
        if headless:
            options.add_argument("--headless=new")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--no-sandbox")
        service = Service(executable_path=driver_path) if driver_path else Service()
        return webdriver.Chrome(service=service, options=options)


class XlsStore:
    header = tuple(item.value for item in CrawlerColumn)

    @classmethod
    def save(cls, path, rows):
        import xlwt

        book = xlwt.Workbook(encoding="utf-8", style_compression=0)
        sheet = book.add_sheet("comments", cell_overwrite_ok=True)
        for column, value in enumerate(cls.header):
            sheet.write(0, column, value)
        for row_number, row in enumerate(rows, start=1):
            for column, value in enumerate(row):
                sheet.write(row_number, column, value)
        book.save(str(path))


class CtripCrawler:
    def __init__(self, driver):
        self.driver = driver

    def crawl(self, target, max_pages=None):
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support import expected_conditions as expected
        from selenium.webdriver.support.ui import WebDriverWait

        self.driver.get(target.url)
        wait = WebDriverWait(self.driver, CrawlerRule.WAIT_SECONDS)
        wait.until(expected.presence_of_all_elements_located((By.CSS_SELECTOR, CrawlerSelector.COMMENT)))
        pagination = self.driver.find_elements(By.CSS_SELECTOR, CrawlerSelector.PAGINATION)
        pages = CtripParser.pages(pagination[0].text) if pagination else 1
        pages = min(pages, max_pages) if max_pages else pages
        rows = []
        for page in range(1, pages + 1):
            rows.extend(self._rows(By))
            if page >= pages:
                break
            comments = self.driver.find_elements(By.CSS_SELECTOR, CrawlerSelector.COMMENT)
            marker = comments[0] if comments else None
            button = self.driver.find_element(By.CSS_SELECTOR, CrawlerSelector.NEXT)
            self.driver.execute_script("arguments[0].click();", button)
            if marker:
                wait.until(expected.staleness_of(marker))
        return tuple(rows)

    def _rows(self, by):
        dates = self.driver.find_elements(by.CSS_SELECTOR, CrawlerSelector.TIME)
        ips = self.driver.find_elements(by.CSS_SELECTOR, CrawlerSelector.IP)
        scores = self.driver.find_elements(by.CSS_SELECTOR, CrawlerSelector.SCORE)[1:]
        comments = self.driver.find_elements(by.CSS_SELECTOR, CrawlerSelector.COMMENT)
        likes = self.driver.find_elements(by.CSS_SELECTOR, CrawlerSelector.LIKE)
        rows = []
        for values in zip(dates, ips, scores, comments, likes):
            row = CtripParser.row(*(item.text for item in values))
            if row:
                rows.append(row)
        return rows


class CrawlRunner:
    def __init__(self, paths=None):
        self.paths = paths or CrawlerPaths()

    def run(self, driver_path=None, headless=True, overwrite=False, max_pages=None):
        self.paths.output.mkdir(parents=True, exist_ok=True)
        results = []
        pending = []
        for target in SpotSource.load(self.paths.source):
            path = self._path(target)
            if path.exists() and not overwrite:
                results.append(self._result(target, path, CrawlerKey.SKIPPED))
            else:
                pending.append(target)
        if pending:
            driver = ChromeFactory.create(driver_path=driver_path, headless=headless)
            try:
                crawler = CtripCrawler(driver)
                results.extend(self._one(crawler, target, max_pages) for target in pending)
            finally:
                driver.quit()
        payload = self._summary(results)
        path = self.paths.output / CrawlerPath.SUMMARY
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return path, payload

    def _one(self, crawler, target, max_pages):
        name = FileName.clean(target.name)
        path = self._path(target)
        part = self.paths.output / CrawlerValue.PART.format(name=name)
        try:
            rows = crawler.crawl(target, max_pages=max_pages)
            if not rows:
                raise ValueError("未采集到有效评论")
            XlsStore.save(part, rows)
            part.replace(path)
            result = self._result(target, path, CrawlerKey.SAVED)
            result[CrawlerKey.ROWS] = len(rows)
            return result
        except Exception as exc:
            result = self._result(target, part, CrawlerKey.FAILED)
            result[CrawlerKey.ERROR] = f"{type(exc).__name__}: {exc}"
            return result

    def _path(self, target):
        name = FileName.clean(target.name)
        return self.paths.output / CrawlerValue.RESULT.format(name=name)

    @staticmethod
    def _result(target, path, state):
        return {
            CrawlerKey.NAME: target.name,
            CrawlerKey.URL: target.url,
            CrawlerKey.PATH: str(path),
            CrawlerKey.STATE: state,
            CrawlerKey.ROWS: 0,
            CrawlerKey.ERROR: "",
        }

    @staticmethod
    def _summary(results):
        return {
            CrawlerKey.SPOTS: results,
            CrawlerKey.SAVED: sum(item[CrawlerKey.STATE] == CrawlerKey.SAVED for item in results),
            CrawlerKey.SKIPPED: sum(item[CrawlerKey.STATE] == CrawlerKey.SKIPPED for item in results),
            CrawlerKey.FAILED: sum(item[CrawlerKey.STATE] == CrawlerKey.FAILED for item in results),
            CrawlerKey.ROWS: sum(item[CrawlerKey.ROWS] for item in results),
        }
