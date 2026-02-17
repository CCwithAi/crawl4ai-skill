# Crawl4AI MCP Server

A fully functioning [Model Context Protocol (MCP)](https://modelcontextprotocol.io) server that exposes [Crawl4AI](https://crawl4ai.com) web crawling capabilities as structured tools. Connect it to Claude Desktop, Claude Code, or any MCP-compatible client to give your AI assistant the ability to crawl the web.

## MCP Tools

| Tool | Description |
|------|-------------|
| `crawl_url` | Crawl a single URL → returns title, markdown, and links |
| `crawl_batch` | Crawl multiple URLs concurrently |
| `extract_data` | Extract structured data via a CSS schema (LLM-free) |
| `generate_markdown` | Return filtered, LLM-friendly markdown (pruning or BM25) |

## Quick Start (MCP)

### 1. Install dependencies

```bash
git clone https://github.com/brettdavies/crawl4ai-skill.git
cd crawl4ai-skill

pip install mcp crawl4ai
crawl4ai-setup        # installs Playwright browsers
```

### 2. Configure Claude Desktop

Add the following to your Claude Desktop configuration file:

**macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "crawl4ai": {
      "command": "python",
      "args": ["-m", "crawl4ai_mcp.server"],
      "cwd": "/path/to/crawl4ai-skill"
    }
  }
}
```

Replace `/path/to/crawl4ai-skill` with the absolute path to this repository.

### 3. Restart Claude Desktop

The **crawl4ai** server will appear in the MCP tools panel. You can now ask Claude to crawl pages, extract data, or generate markdown from any URL.

### 4. Run the server directly (testing)

```bash
python -m crawl4ai_mcp.server
```

The server communicates over stdio (standard MCP transport).

---

## Features

- **Web Crawling**: Extract content from any website with full JavaScript support
- **Data Extraction**: Schema-based CSS extraction (LLM-free) and LLM-based extraction
- **Markdown Generation**: Clean, well-formatted markdown output optimized for LLM consumption
- **Content Filtering**: Relevance-based filtering using BM25 and quality-based pruning
- **Session Management**: Persistent sessions for authenticated crawling
- **Batch Processing**: Concurrent multi-URL crawling
- **CLI & SDK**: Both command-line interface and Python SDK support

## Installation (Skill / ZIP)

### Import as ZIP (Claude Desktop Skill)

1. Download or clone this repository
2. Create a ZIP file of the `crawl4ai` directory:

   ```bash
   cd crawl4ai-skill
   zip -r crawl4ai.zip crawl4ai/
   ```

3. In Claude Desktop, go to Settings → Developer → Import Skill
4. Select the `crawl4ai.zip` file

### Git Clone

```bash
git clone https://github.com/brettdavies/crawl4ai-skill.git
cd crawl4ai-skill
```

Then add the skill directory to Claude's skills folder or import via Claude Desktop.

## MCP Tool Examples

### crawl_url

```json
{
  "url": "https://example.com",
  "headless": true,
  "word_count_threshold": 10
}
```

Response includes `title`, `markdown`, and `links` (internal + external).

### crawl_batch

```json
{
  "urls": ["https://example.com", "https://example.org"],
  "max_concurrent": 3
}
```

### extract_data (CSS schema)

```json
{
  "url": "https://news.ycombinator.com",
  "schema": {
    "name": "HN Stories",
    "baseSelector": ".athing",
    "fields": [
      { "name": "title", "selector": ".titleline > a", "type": "text" },
      { "name": "link",  "selector": ".titleline > a", "type": "attribute", "attribute": "href" }
    ]
  }
}
```

### generate_markdown (BM25 filtered)

```json
{
  "url": "https://docs.python.org/3/library/asyncio.html",
  "filter_type": "bm25",
  "query": "event loop"
}
```

---

## Prerequisites

This skill requires the Crawl4AI Python library:

```bash
pip install crawl4ai
crawl4ai-setup

# Verify installation
crawl4ai-doctor
```

## Quick Start

### CLI Usage (Recommended for Quick Tasks)

```bash
# Basic crawling - returns markdown
crwl https://example.com

# Get markdown output
crwl https://example.com -o markdown

# JSON output with cache bypass
crwl https://example.com -o json -v --bypass-cache
```

### Python SDK Usage

```python
import asyncio
from crawl4ai import AsyncWebCrawler

async def main():
    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun("https://example.com")
        print(result.markdown[:500])

asyncio.run(main())
```

## Documentation

- **[SKILL.md](crawl4ai/SKILL.md)** - Complete skill documentation with examples
- **[CLI Guide](crawl4ai/references/cli-guide.md)** - Command-line interface reference
- **[SDK Guide](crawl4ai/references/sdk-guide.md)** - Python SDK quick reference
- **[Complete SDK Reference](crawl4ai/references/complete-sdk-reference.md)** - Full API documentation (5900+ lines)

## Common Use Cases

### Documentation to Markdown

```bash
crwl https://docs.example.com -o markdown > docs.md
```

### E-commerce Product Monitoring

```bash
# Generate schema once (uses LLM)
python crawl4ai/scripts/extraction_pipeline.py --generate-schema https://shop.com "extract products"

# Use schema for extraction (no LLM costs)
crwl https://shop.com -e extract_css.yml -s product_schema.json -o json
```

### News Aggregation

```bash
# Multiple sources with filtering
for url in news1.com news2.com news3.com; do
  crwl "https://$url" -f filter_bm25.yml -o markdown-fit
done
```

## Scripts

The skill includes helper scripts in `crawl4ai/scripts/`:

- **basic_crawler.py** - Simple markdown extraction
- **batch_crawler.py** - Multi-URL processing
- **extraction_pipeline.py** - Schema generation and extraction

## Testing

Run the test suite to verify the skill works correctly:

```bash
cd crawl4ai/tests
python run_all_tests.py
```

## Marketplace

This skill is available on Claude Skills marketplaces:

- [Skills.pub](https://skills.pub/)

## License

MIT License - see [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues, questions, or feature requests, please open an issue on the GitHub repository.

## Changelog

See [CHANGELOG.md](CHANGELOG.md) for version history and updates.
