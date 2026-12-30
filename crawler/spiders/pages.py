import asyncio

from scrapy import Request, Spider, signals
from scrapy.http import HtmlResponse

from common.db import Session
from common.models import Url
from common.repositories import PageRepository, UrlRepository
from common.storage import save_html


class PagesSpider(Spider):
    name = "pages"

    async def start(self):
        batch_size = self.settings.getint("URL_BATCH_SIZE")
        while urls := await asyncio.to_thread(self.claim_batch, batch_size):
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
            return UrlRepository(session).claim_batch(size)

    async def parse(self, response, url_id: int):
        await asyncio.to_thread(self.save_page, response, url_id)

    async def on_error(self, failure):
        url_id = failure.request.cb_kwargs["url_id"]
        self.logger.warning("Failed url %d: %r", url_id, failure.value)
        await asyncio.to_thread(self.mark_failed, url_id)

    def save_page(self, response, url_id: int) -> None:
        html_hash = None
        if isinstance(response, HtmlResponse):
            html_hash = save_html(response.text)
        with Session.begin() as session:
            PageRepository(session).add(url_id, response.status, html_hash)
            UrlRepository(session).finish(url_id, "done")

    def mark_failed(self, url_id: int) -> None:
        with Session.begin() as session:
            UrlRepository(session).finish(url_id, "failed")
