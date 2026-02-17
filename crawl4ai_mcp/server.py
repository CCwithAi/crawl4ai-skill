"""
Crawl4AI MCP Server

Exposes Crawl4AI web crawling capabilities as Model Context Protocol (MCP) tools.
"""

import asyncio
import json
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    CallToolResult,
    INVALID_PARAMS,
    INTERNAL_ERROR,
)

server = Server("crawl4ai-mcp")


def _build_text_result(data: Any) -> CallToolResult:
    """Serialize data to a TextContent result."""
    if isinstance(data, str):
        text = data
    else:
        text = json.dumps(data, indent=2, ensure_ascii=False)
    return CallToolResult(content=[TextContent(type="text", text=text)])


def _error_result(code: int, message: str) -> CallToolResult:
    return CallToolResult(
        isError=True,
        content=[TextContent(type="text", text=f"Error ({code}): {message}")],
    )


@server.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="crawl_url",
            description=(
                "Crawl a single URL and return its content as clean markdown. "
                "Supports JavaScript-rendered pages and custom browser options."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL to crawl.",
                    },
                    "js_code": {
                        "type": "string",
                        "description": "Optional JavaScript to execute on the page before extraction.",
                    },
                    "wait_for": {
                        "type": "string",
                        "description": "CSS selector or JS expression to wait for before extracting.",
                    },
                    "headless": {
                        "type": "boolean",
                        "description": "Run browser in headless mode (default: true).",
                        "default": True,
                    },
                    "word_count_threshold": {
                        "type": "integer",
                        "description": "Minimum words per content block to keep (default: 10).",
                        "default": 10,
                    },
                    "remove_forms": {
                        "type": "boolean",
                        "description": "Remove HTML form elements from output (default: true).",
                        "default": True,
                    },
                },
                "required": ["url"],
            },
        ),
        Tool(
            name="crawl_batch",
            description=(
                "Crawl multiple URLs concurrently and return their markdown content. "
                "Results include per-URL success/failure status."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "urls": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of URLs to crawl.",
                        "minItems": 1,
                    },
                    "max_concurrent": {
                        "type": "integer",
                        "description": "Maximum number of parallel browser sessions (default: 5).",
                        "default": 5,
                    },
                    "headless": {
                        "type": "boolean",
                        "description": "Run browsers in headless mode (default: true).",
                        "default": True,
                    },
                    "word_count_threshold": {
                        "type": "integer",
                        "description": "Minimum words per content block to keep (default: 10).",
                        "default": 10,
                    },
                },
                "required": ["urls"],
            },
        ),
        Tool(
            name="extract_data",
            description=(
                "Extract structured data from a URL using a CSS-based extraction schema. "
                "Provide a JSON schema that describes the fields and CSS selectors to use. "
                "This is LLM-free and very efficient."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL to extract data from.",
                    },
                    "schema": {
                        "type": "object",
                        "description": (
                            "JSON extraction schema with 'name', 'baseSelector', and 'fields' keys. "
                            "Example: {\"name\": \"Articles\", \"baseSelector\": \"article\", "
                            "\"fields\": [{\"name\": \"title\", \"selector\": \"h2\", \"type\": \"text\"}]}"
                        ),
                    },
                    "js_code": {
                        "type": "string",
                        "description": "Optional JavaScript to execute before extraction.",
                    },
                    "wait_for": {
                        "type": "string",
                        "description": "CSS selector or JS expression to wait for before extracting.",
                    },
                    "headless": {
                        "type": "boolean",
                        "description": "Run browser in headless mode (default: true).",
                        "default": True,
                    },
                },
                "required": ["url", "schema"],
            },
        ),
        Tool(
            name="generate_markdown",
            description=(
                "Fetch a URL and return a filtered, LLM-friendly markdown representation. "
                "Applies content filtering to remove boilerplate and noise."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL to convert to markdown.",
                    },
                    "filter_type": {
                        "type": "string",
                        "enum": ["pruning", "bm25", "none"],
                        "description": (
                            "Content filter strategy: "
                            "'pruning' removes low-value blocks (default), "
                            "'bm25' ranks by relevance to a query, "
                            "'none' returns raw markdown."
                        ),
                        "default": "pruning",
                    },
                    "query": {
                        "type": "string",
                        "description": "Query string used when filter_type is 'bm25'.",
                    },
                    "threshold": {
                        "type": "number",
                        "description": "Pruning threshold between 0 and 1 (default: 0.48).",
                        "default": 0.48,
                    },
                    "headless": {
                        "type": "boolean",
                        "description": "Run browser in headless mode (default: true).",
                        "default": True,
                    },
                },
                "required": ["url"],
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> CallToolResult:
    if name == "crawl_url":
        return await _crawl_url(arguments)
    elif name == "crawl_batch":
        return await _crawl_batch(arguments)
    elif name == "extract_data":
        return await _extract_data(arguments)
    elif name == "generate_markdown":
        return await _generate_markdown(arguments)
    else:
        return _error_result(INVALID_PARAMS, f"Unknown tool: {name}")


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

async def _crawl_url(args: dict) -> CallToolResult:
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

        url = args.get("url")
        if not url:
            return _error_result(INVALID_PARAMS, "'url' is required")

        browser_cfg = BrowserConfig(headless=args.get("headless", True))

        run_kwargs: dict[str, Any] = {
            "word_count_threshold": args.get("word_count_threshold", 10),
            "remove_forms": args.get("remove_forms", True),
        }
        if args.get("js_code"):
            run_kwargs["js_code"] = args["js_code"]
        if args.get("wait_for"):
            run_kwargs["wait_for"] = args["wait_for"]

        run_cfg = CrawlerRunConfig(**run_kwargs)

        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            result = await crawler.arun(url=url, config=run_cfg)

        if not result.success:
            return _error_result(INTERNAL_ERROR, result.error_message or "Crawl failed")

        output = {
            "url": result.url,
            "title": result.metadata.get("title", "") if result.metadata else "",
            "markdown": result.markdown.raw_markdown if result.markdown else "",
            "links": {
                "internal": [lk["href"] for lk in (result.links.get("internal") or [])],
                "external": [lk["href"] for lk in (result.links.get("external") or [])],
            },
        }
        return _build_text_result(output)

    except ImportError:
        return _error_result(INTERNAL_ERROR, "crawl4ai is not installed. Run: pip install crawl4ai")
    except Exception as exc:
        return _error_result(INTERNAL_ERROR, str(exc))


async def _crawl_batch(args: dict) -> CallToolResult:
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig

        urls = args.get("urls")
        if not urls:
            return _error_result(INVALID_PARAMS, "'urls' is required and must be non-empty")

        max_concurrent = args.get("max_concurrent", 5)
        browser_cfg = BrowserConfig(headless=args.get("headless", True))
        run_cfg = CrawlerRunConfig(
            word_count_threshold=args.get("word_count_threshold", 10),
        )

        semaphore = asyncio.Semaphore(max_concurrent)

        async def crawl_one(url: str) -> dict:
            async with semaphore:
                async with AsyncWebCrawler(config=browser_cfg) as crawler:
                    result = await crawler.arun(url=url, config=run_cfg)
                if result.success:
                    return {
                        "url": url,
                        "success": True,
                        "title": result.metadata.get("title", "") if result.metadata else "",
                        "markdown": result.markdown.raw_markdown if result.markdown else "",
                    }
                return {
                    "url": url,
                    "success": False,
                    "error": result.error_message or "Crawl failed",
                }

        results = await asyncio.gather(*[crawl_one(u) for u in urls])
        return _build_text_result({"results": list(results)})

    except ImportError:
        return _error_result(INTERNAL_ERROR, "crawl4ai is not installed. Run: pip install crawl4ai")
    except Exception as exc:
        return _error_result(INTERNAL_ERROR, str(exc))


async def _extract_data(args: dict) -> CallToolResult:
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
        from crawl4ai.extraction_strategy import JsonCssExtractionStrategy

        url = args.get("url")
        schema = args.get("schema")
        if not url:
            return _error_result(INVALID_PARAMS, "'url' is required")
        if not schema:
            return _error_result(INVALID_PARAMS, "'schema' is required")

        extraction_strategy = JsonCssExtractionStrategy(schema)

        browser_cfg = BrowserConfig(headless=args.get("headless", True))

        run_kwargs: dict[str, Any] = {
            "extraction_strategy": extraction_strategy,
        }
        if args.get("js_code"):
            run_kwargs["js_code"] = args["js_code"]
        if args.get("wait_for"):
            run_kwargs["wait_for"] = args["wait_for"]

        run_cfg = CrawlerRunConfig(**run_kwargs)

        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            result = await crawler.arun(url=url, config=run_cfg)

        if not result.success:
            return _error_result(INTERNAL_ERROR, result.error_message or "Crawl failed")

        extracted = json.loads(result.extracted_content) if result.extracted_content else []
        return _build_text_result({"url": result.url, "data": extracted})

    except ImportError:
        return _error_result(INTERNAL_ERROR, "crawl4ai is not installed. Run: pip install crawl4ai")
    except Exception as exc:
        return _error_result(INTERNAL_ERROR, str(exc))


async def _generate_markdown(args: dict) -> CallToolResult:
    try:
        from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig
        from crawl4ai.content_filter_strategy import PruningContentFilter, BM25ContentFilter
        from crawl4ai.markdown_generation_strategy import DefaultMarkdownGenerator

        url = args.get("url")
        if not url:
            return _error_result(INVALID_PARAMS, "'url' is required")

        filter_type = args.get("filter_type", "pruning")
        threshold = args.get("threshold", 0.48)
        query = args.get("query", "")

        if filter_type == "pruning":
            content_filter = PruningContentFilter(threshold=threshold, threshold_type="fixed")
        elif filter_type == "bm25":
            if not query:
                return _error_result(INVALID_PARAMS, "'query' is required when filter_type is 'bm25'")
            content_filter = BM25ContentFilter(user_query=query)
        else:
            content_filter = None

        md_generator = DefaultMarkdownGenerator(content_filter=content_filter)

        browser_cfg = BrowserConfig(headless=args.get("headless", True))
        run_cfg = CrawlerRunConfig(markdown_generator=md_generator)

        async with AsyncWebCrawler(config=browser_cfg) as crawler:
            result = await crawler.arun(url=url, config=run_cfg)

        if not result.success:
            return _error_result(INTERNAL_ERROR, result.error_message or "Crawl failed")

        md = result.markdown
        output = {
            "url": result.url,
            "raw_markdown": md.raw_markdown if md else "",
            "fit_markdown": md.fit_markdown if md else "",
        }
        return _build_text_result(output)

    except ImportError:
        return _error_result(INTERNAL_ERROR, "crawl4ai is not installed. Run: pip install crawl4ai")
    except Exception as exc:
        return _error_result(INTERNAL_ERROR, str(exc))


def main():
    asyncio.run(_run())


async def _run():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    main()
