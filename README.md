# Guardian Articles Agent 🤖📰

A production-ready LangGraph agent that finds and extracts the top 3 most read articles from The Guardian using the Model Context Protocol (MCP) and Tavily API.

## 🎯 Features

- **LangGraph Orchestration**: Sophisticated agentic workflow with state management
- **MCP Integration**: Uses Model Context Protocol for standardized tool communication
- **Tavily Search**: AI-powered web search specifically for Guardian.co.uk
- **Content Extraction**: Retrieves full article content and creates summaries
- **LangSmith Monitoring**: Full observability and tracing of agent execution
- **Production Ready**: Error handling, logging, and configuration management

## 🏗️ Architecture

```
┌─────────────────────────────────────────┐
│         Guardian Agent (LangGraph)       │
│  - Agent Node (Reasoning)               │
│  - Tool Node (Tool Execution)           │
│  - Summarizer Node (Final Output)       │
└──────────────┬──────────────────────────┘
               │ MCP Protocol
               │ (JSON-RPC over stdio)
               │
       ┌───────▼────────┐
       │  Tavily MCP    │
       │    Server      │
       │                │
       │  Tools:        │
       │  - search      │
       │  - extract     │
       └────────────────┘
```

## 📋 Prerequisites

- Python 3.10 or higher
- OpenAI API key (for GPT-4o)
- Tavily API key (for web search)
- LangSmith API key (for monitoring - optional but recommended)

## 🚀 Quick Start

### 1. Clone and Setup

```bash
cd /path/to/guardian-agent
bash setup.sh
```

### 2. Configure API Keys

Edit the `.env` file with your API keys:

```bash
# OpenAI API Key (required)
OPENAI_API_KEY=sk-...

# Tavily API Key (required) - Get it from https://tavily.com
TAVILY_API_KEY=tvly-...

# LangSmith API Key (optional) - Get it from https://smith.langchain.com
LANGSMITH_API_KEY=lsv2_pt_...
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=guardian-agent
```

**Where to get API keys:**
- OpenAI: https://platform.openai.com/api-keys
- Tavily: https://app.tavily.com/home (Free tier: 1,000 requests/month)
- LangSmith: https://smith.langchain.com/settings

### 3. Run the Agent

```bash
# Activate virtual environment
source venv/bin/activate

# Run the agent
python src/agent.py
```

## 📁 Project Structure

```
guardian-agent/
├── config/
│   └── mcp_config.json          # MCP server configuration
├── logs/                         # Application logs (created automatically)
├── src/
│   ├── agent.py                  # Main LangGraph agent
│   └── tavily_mcp_server.py      # Tavily MCP server implementation
├── .env                          # API keys (create from .env.example)
├── .env.example                  # Environment template
├── requirements.txt              # Python dependencies
├── setup.sh                      # Setup script
└── README.md                     # This file
```

## 🔧 Configuration

### Agent Settings

Edit `.env` to customize agent behavior:

```bash
# Model to use (gpt-4o, gpt-4-turbo, gpt-3.5-turbo)
AGENT_MODEL=gpt-4o

# Temperature for LLM (0.0 = deterministic, 1.0 = creative)
AGENT_TEMPERATURE=0.0

# Number of articles to extract
MAX_ARTICLES=3
```

### MCP Server Configuration

The `config/mcp_config.json` file defines MCP server connections. You can add more servers if needed:

```json
{
  "mcpServers": {
    "tavily": {
      "url": "https://mcp.tavily.com/mcp/",
      "transport": "sse",
      "description": "Tavily search and extract API"
    }
  }
}
```

## 🎭 How It Works

### Agent Workflow

1. **Agent Node**: 
   - Receives the task to find top 3 Guardian articles
   - Plans the approach using chain-of-thought reasoning
   - Decides which tools to call

2. **Tool Node**:
   - Executes `tavily_search` to find popular Guardian articles
   - Executes `tavily_extract` to get full article content
   - Returns results to the agent

3. **Summarizer Node**:
   - Processes extracted articles
   - Creates concise summaries
   - Formats final output

### MCP Tools

**tavily_search**
```python
{
    "query": "most read articles guardian",
    "include_domains": ["theguardian.com"],
    "max_results": 5,
    "search_depth": "advanced"
}
```

**tavily_extract**
```python
{
    "urls": ["https://www.theguardian.com/article1", ...],
    "extract_depth": "advanced"
}
```

## 📊 Monitoring with LangSmith

LangSmith provides full observability:

1. Visit https://smith.langchain.com
2. Navigate to your project: `guardian-agent`
3. View:
   - Agent execution traces
   - Tool calls and responses
   - Token usage
   - Latency metrics
   - Error logs

## 🧪 Testing

### Manual Test

Run the agent and verify output:

```bash
python src/agent.py
```

Expected output:
```
╭──────────────────────────────────────╮
│ Guardian Articles Agent              │
│ Powered by LangGraph + MCP + Tavily  │
│ Model: gpt-4o                        │
╰──────────────────────────────────────╯

[yellow]Initializing MCP tools...[/yellow]
[green]✓ Loaded 2 MCP tools[/green]
  - tavily_search: Search the web using Tavily's AI-powered...
  - tavily_extract: Extract full content from specific URLs...

[yellow]Building LangGraph workflow...[/yellow]
[green]✓ LangGraph workflow built successfully[/green]

[blue]→ Agent reasoning...[/blue]
[green]→ Executing tools...[/green]
[magenta]→ Creating summary...[/magenta]

╭─ Final Summary ─╮
│                 │
│ 1. Article 1... │
│ 2. Article 2... │
│ 3. Article 3... │
│                 │
╰─────────────────╯

✓ Task completed successfully!
```

### Test MCP Server Standalone

```bash
# Set environment variable
export TAVILY_API_KEY=your_key_here

# Run MCP server
python src/tavily_mcp_server.py
```

## 🐛 Troubleshooting

### Common Issues

**1. `ModuleNotFoundError: No module named 'mcp'`**
```bash
source venv/bin/activate
pip install -r requirements.txt
```

**2. `OPENAI_API_KEY not found`**
- Make sure you created `.env` file
- Check API key is correctly set in `.env`

**3. `TAVILY_API_KEY not found`**
- Get free API key from https://tavily.com
- Add to `.env` file

**4. Agent returns no articles**
- Check Guardian website is accessible
- Try different search queries
- Verify Tavily API key is valid

**5. LangSmith not showing traces**
- Verify `LANGSMITH_API_KEY` is set
- Check `LANGSMITH_TRACING=true`
- Ensure project name matches

### Debug Mode

Enable verbose logging:

```bash
export LANGCHAIN_VERBOSE=true
python src/agent.py
```

## 🔒 Security Best Practices

1. **Never commit `.env` file** - It's in `.gitignore`
2. **Rotate API keys regularly**
3. **Use environment variables** for production deployments
4. **Monitor API usage** to detect anomalies
5. **Set rate limits** for production use

## 📈 Performance

- Average execution time: 10-30 seconds
- Token usage: ~2,000-5,000 tokens per run
- Tavily API calls: 2-4 per run

## 🔄 Customization

### Change Target Website

Edit `src/agent.py`, line ~210:

```python
query = f"""
Find the {MAX_ARTICLES} most read articles on theguardian.com right now.
...
Use the tavily_search tool with include_domains=['theguardian.com'] to find articles,
"""
```

Change `theguardian.com` to any other domain.

### Add More Tools

1. Create a new MCP server in `src/`
2. Add server configuration to `config/mcp_config.json`
3. Update `agent.py` to load additional servers

### Modify Summarization

Edit the `summarizer_node` method in `src/agent.py` to change output format.

## 📚 Learn More

- [LangGraph Documentation](https://langchain-ai.github.io/langgraph/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [Tavily API](https://docs.tavily.com/)
- [LangSmith](https://docs.smith.langchain.com/)

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

MIT License - feel free to use this in your own projects!

## 🎓 Credits

Built with:
- [LangGraph](https://github.com/langchain-ai/langgraph) - Agentic workflow orchestration
- [LangChain](https://github.com/langchain-ai/langchain) - LLM framework
- [Model Context Protocol](https://github.com/modelcontextprotocol) - Tool integration standard
- [Tavily](https://tavily.com) - AI-powered web search
- [OpenAI](https://openai.com) - GPT-4 language model

---

**Questions or issues?** Open an issue or reach out!

Happy building! 🚀
