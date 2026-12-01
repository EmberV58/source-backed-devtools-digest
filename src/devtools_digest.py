"""Aggregate developer-tool pages into a small content workflow."""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str, base_url: str = "https://api.infrai.cc") -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    def request(self, path: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        for attempt in range(3):
            request = Request(
                self.base_url + path,
                data=body,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                method="POST",
            )
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                try:
                    envelope = json.loads(error.read().decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    if status >= 500:
                        raise InfraiError("transport_error", str(error), status) from error
                    raise
            except URLError as error:
                raise InfraiError("transport_error", str(error), 0) from error

            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                detail = envelope.get("error", {})
                raise InfraiError(detail.get("code", "request_rejected"), detail, status)
            return envelope
        raise InfraiError("request_rejected", {}, 429)

    def search(self, query: str) -> Mapping[str, Any]:
        return self.request("/v1/web/search", {
            "query": query,
            "max_results": 5,
            "include_domains": [],
            "exclude_domains": [],
        })

    def scrape(self, url: str) -> Mapping[str, Any]:
        return self.request("/v1/web/scrape", {"url": url, "format": "markdown"})

    def publish(self, queue: str, payload: Mapping[str, Any]) -> Mapping[str, Any]:
        return self.request("/v1/queue/publish", {
            "queue": queue,
            "payload": {"client_id": str(uuid.uuid4()), **payload},
        })


@dataclass(frozen=True)
class ToolListing:
    title: str
    url: str
    excerpt: str


def select_listings(results: list[Mapping[str, Any]]) -> list[ToolListing]:
    """Keep source-backed entries so an editor can trace every suggestion."""
    selected: list[ToolListing] = []
    seen: set[str] = set()
    for item in results:
        url = str(item.get("url", ""))
        if not url or url in seen:
            continue
        seen.add(url)
        selected.append(ToolListing(
            title=str(item.get("title", "Untitled tool")),
            url=url,
            excerpt=str(item.get("snippet", "")),
        ))
    return selected


def collect_devtools(client: InfraiClient, query: str, queue: str) -> list[ToolListing]:
    found = client.search(query).get("data", {})
    raw = found.get("results", found if isinstance(found, list) else [])
    listings = select_listings(raw if isinstance(raw, list) else [])
    enriched: list[ToolListing] = []
    for listing in listings[:3]:
        page = client.scrape(listing.url).get("data", {})
        excerpt = str(page.get("content", listing.excerpt))[:500]
        enriched.append(ToolListing(listing.title, listing.url, excerpt))
    for listing in enriched:
        client.publish(queue, {
            "title": listing.title,
            "url": listing.url,
            "excerpt": listing.excerpt,
        })
    return enriched


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    query = os.environ.get("DEVTOOLS_QUERY", "developer tools for content teams")
    queue = os.environ.get("DEVTOOLS_QUEUE", "devtools-content-review")
    listings = collect_devtools(InfraiClient(key), query, queue)
    print(json.dumps({"query": query, "listings": [item.__dict__ for item in listings]}, indent=2))


if __name__ == "__main__":
    main()
