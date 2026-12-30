import asyncio
from urllib.parse import urlsplit

from scrapy import Request, Spider, signals
from scrapy.http import HtmlResponse
from scrapy.linkextractors import LinkExtractor

from common.db import Session
from common.models import Crawl, Url
from common.repositories import CrawlRepository, PageRepository, UrlRepository
from common.storage import save_html


class PagesSpider(Spider):
    name = "pages"
    in_progress = 0

    async def start(self):
        batch_size = self.settings.getint("URL_BATCH_SIZE")
        while True:
            busy = self.in_progress > 0
            urls = await asyncio.to_thread(self.claim_batch, batch_size)
            if not urls:
                if not busy:
                    return
                await asyncio.sleep(1)
                continue
            self.in_progress += len(urls)
            self.logger.info("Claimed %d URLs", len(urls))
            for url in urls:
                yield Request(
                    url.url,
                    dont_filter=True,
                    errback=self.on_error,
                    cb_kwargs={"url_id": url.id},
                )
            await self.crawler.signals.wait_for(signals.scheduler_empty)

    def claim_batch(self, size: int) -> list[Url]:
        with Session.begin() as session:
            CrawlRepository(session).finish_completed()
            return UrlRepository(session).claim_batch(size)

    async def parse(self, response, url_id: int):
        try:
            await asyncio.to_thread(self.save_page, response, url_id)
        finally:
            self.in_progress -= 1

    async def on_error(self, failure):
        url_id = failure.request.cb_kwargs["url_id"]
        self.logger.warning("Failed url %d: %r", url_id, failure.value)
        try:
            await asyncio.to_thread(self.mark_failed, url_id)
        finally:
            self.in_progress -= 1

    def save_page(self, response, url_id: int) -> None:
        html_hash = None
        if isinstance(response, HtmlResponse):
            html_hash = save_html(response.text)
        with Session.begin() as session:
            PageRepository(session).add(url_id, response.status, html_hash)
            urls = UrlRepository(session)
            urls.finish(url_id, "done")
            url = session.get(Url, url_id)
            if html_hash and url.depth < url.crawl.max_depth:
                links = self.extract_links(response, url.crawl)
                urls.add_many(url.crawl_id, links, url.depth + 1)

    def extract_links(self, response, crawl: Crawl) -> list[str]:
        extractor = LinkExtractor(
            allow=crawl.rules.get("follow", ()),
            deny=crawl.rules.get("exclude", ()),
            allow_domains=crawl.rules.get("domains")
            or urlsplit(crawl.start_url).netloc,
        )
        return [link.url for link in extractor.extract_links(response)]

    def mark_failed(self, url_id: int) -> None:
        with Session.begin() as session:
            UrlRepository(session).finish(url_id, "failed")
