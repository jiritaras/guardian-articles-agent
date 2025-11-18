# Example Output

This document shows what you can expect when running the Guardian Agent.

## Successful Execution

```
╭──────────────────────────────────────────────────────────────╮
│ Guardian Articles Agent                                      │
│ Powered by LangGraph + MCP + Tavily                         │
│ Model: gpt-4o                                               │
╰──────────────────────────────────────────────────────────────╯

Initializing MCP tools...
✓ Loaded 2 MCP tools
  - tavily_search: Search the web using Tavily's AI-powered search...
  - tavily_extract: Extract full content from specific URLs. Retriev...

Building LangGraph workflow...
✓ LangGraph workflow built successfully

╭─────────────────────────────────────────────────────────────╮
│ Starting Guardian Agent                                     │
│ Task: Find the 3 most read articles on theguardian.com ... │
╰─────────────────────────────────────────────────────────────╯

Agent is working...

→ Agent reasoning...
→ Executing tools...
→ Agent reasoning...
→ Executing tools...
→ Creating summary...

================================================================================

╭─ Final Summary ─────────────────────────────────────────────╮
│                                                             │
│ # Top 3 Most Read Articles from The Guardian               │
│                                                             │
│ ## 1. Climate Crisis: World Leaders Meet in Emergency      │
│    Summit                                                   │
│                                                             │
│ **Main Topic:** International climate policy               │
│                                                             │
│ **Key Points:** World leaders convened for an emergency    │
│ climate summit following record-breaking temperatures.     │
│ The summit focused on accelerating renewable energy        │
│ adoption and carbon reduction targets. Several countries   │
│ announced new commitments to achieve net-zero emissions.   │
│                                                             │
│ **URL:** https://www.theguardian.com/environment/2024/...  │
│                                                             │
│ ---                                                         │
│                                                             │
│ ## 2. Technology Giants Face New Regulations in EU         │
│                                                             │
│ **Main Topic:** Tech regulation and digital markets        │
│                                                             │
│ **Key Points:** The European Union introduced sweeping     │
│ new regulations for technology companies, targeting        │
│ market dominance and data privacy. The regulations will    │
│ affect how major platforms operate in EU markets and       │
│ could set precedents globally.                             │
│                                                             │
│ **URL:** https://www.theguardian.com/technology/2024/...   │
│                                                             │
│ ---                                                         │
│                                                             │
│ ## 3. Sports: Historic Victory in World Championship       │
│                                                             │
│ **Main Topic:** International sports competition           │
│                                                             │
│ **Key Points:** An underdog team achieved a historic       │
│ victory in the world championship, defeating the defending │
│ champions in a dramatic final. The win sparked celebrations│
│ across the nation and represents a major milestone for the │
│ sport.                                                     │
│                                                             │
│ **URL:** https://www.theguardian.com/sport/2024/...        │
│                                                             │
╰─────────────────────────────────────────────────────────────╯

✓ Task completed successfully!
```

## LangSmith Trace View

When you check LangSmith, you'll see:

```
Guardian Agent Run
├── Agent Node (1st call)
│   ├── Input: "Find the 3 most read articles..."
│   ├── LLM: gpt-4o
│   ├── Tool Call: tavily_search
│   └── Duration: 2.3s
│
├── Tool Node
│   ├── Tool: tavily_search
│   ├── Input: {query: "most read guardian", ...}
│   ├── Output: [5 article URLs]
│   └── Duration: 1.8s
│
├── Agent Node (2nd call)
│   ├── Previous: Tool results
│   ├── LLM: gpt-4o
│   ├── Tool Call: tavily_extract
│   └── Duration: 1.9s
│
├── Tool Node
│   ├── Tool: tavily_extract
│   ├── Input: {urls: [...]}
│   ├── Output: [3 full articles]
│   └── Duration: 3.2s
│
├── Agent Node (3rd call)
│   ├── Previous: Extracted content
│   ├── Decision: "Ready to summarize"
│   └── Duration: 0.8s
│
└── Summarizer Node
    ├── Input: Article contents
    ├── LLM: gpt-4o
    ├── Output: Formatted summary
    └── Duration: 2.5s

Total Duration: 12.5s
Total Tokens: 4,234
Cost: $0.08
```

## Detailed Step-by-Step

### Step 1: Initialization
The agent initializes MCP connection and loads Tavily tools.

### Step 2: First Search
Agent uses `tavily_search` to find popular Guardian articles:
```json
{
  "tool": "tavily_search",
  "arguments": {
    "query": "most read articles guardian",
    "include_domains": ["theguardian.com"],
    "max_results": 5,
    "search_depth": "advanced"
  }
}
```

### Step 3: Content Extraction
Agent selects top 3 URLs and uses `tavily_extract`:
```json
{
  "tool": "tavily_extract",
  "arguments": {
    "urls": [
      "https://www.theguardian.com/article1",
      "https://www.theguardian.com/article2",
      "https://www.theguardian.com/article3"
    ],
    "extract_depth": "advanced"
  }
}
```

### Step 4: Summarization
Agent processes extracted content and creates final summary with:
- Article title
- Main topic
- Key points (2-3 sentences)
- URL

## Token Usage Breakdown

Typical run uses approximately:

- **Search Query**: ~200 tokens
- **Search Results**: ~800 tokens
- **Extract Request**: ~150 tokens
- **Article Content**: ~2,000 tokens
- **Summary Generation**: ~1,000 tokens
- **Final Output**: ~100 tokens

**Total**: ~4,250 tokens (~$0.08 with GPT-4o)

## Common Variations

### Different Domains

Change the target website in the query:
```python
query = """
Find the 3 most read articles on bbc.com right now.
Use include_domains=['bbc.com'] in your search.
"""
```

### More Articles

Change `MAX_ARTICLES` in `.env`:
```bash
MAX_ARTICLES=5
```

### Different Time Range

Add time filter to search:
```python
"time_range": "week"  # day, week, month, year
```

## Error Scenarios

### No Articles Found
```
✗ Task failed: No articles found matching criteria
```

**Solution**: Check Guardian website is accessible, try different query

### API Rate Limit
```
✗ Task failed: Tavily API rate limit exceeded
```

**Solution**: Wait or upgrade Tavily plan

### Invalid API Key
```
Error: TAVILY_API_KEY not found in environment
```

**Solution**: Check .env file configuration

---

This example demonstrates the full capabilities of the Guardian Agent!
