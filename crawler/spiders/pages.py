import asyncio

from scrapy import Request, Spider, signals

from common.db import Session
from common.models import Url
from common.repositories import UrlRepository


class PagesSpider(Spider):
    name = "pages"

    async def start(self):
        batch_size = self.settings.getint("URL_BATCH_SIZE")
        while urls := await asyncio.to_thread(self.claim_batch, batch_size):
            self.logger.info("Claimed %d URLs", len(urls))
            for url in urls:

                yield Request(url.url, dont_filter=True, cb_kwargs={"url_id": url.id})
            await self.crawler.signals.wait_for(signals.scheduler_empty)

    def claim_batch(self, size: int) -> list[Url]:
        with Session.begin() as session:
            return UrlRepository(session).claim_batch(size)

    def parse(self, response, url_id: int):
        self.logger.info("Fetched url %d (%d)", url_id, response.status)
