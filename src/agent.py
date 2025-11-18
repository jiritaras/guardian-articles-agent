#!/usr/bin/env python3
"""
Guardian Articles Agent
LangGraph agent that finds and extracts top 3 most read articles from Guardian.co.uk
"""

import asyncio
import os
import sys
from datetime import datetime
from typing import Annotated, TypedDict, Sequence
from operator import add
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from langchain_mcp_adapters.tools import load_mcp_tools

# Load environment variables
load_dotenv()

# Initialize console for rich output
console = Console()

# Configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
LANGSMITH_API_KEY = os.getenv("LANGSMITH_API_KEY")
AGENT_MODEL = os.getenv("AGENT_MODEL", "gpt-4o")
AGENT_TEMPERATURE = float(os.getenv("AGENT_TEMPERATURE", "0.0"))
MAX_ARTICLES = int(os.getenv("MAX_ARTICLES", "3"))

# Validate required API keys
if not OPENAI_API_KEY:
    console.print("[red]Error: OPENAI_API_KEY not found in environment[/red]")
    sys.exit(1)

if not TAVILY_API_KEY:
    console.print("[red]Error: TAVILY_API_KEY not found in environment[/red]")
    sys.exit(1)


# Define the agent state
class AgentState(TypedDict):
    """State of the agent throughout execution."""
    messages: Annotated[Sequence[BaseMessage], add]
    articles_found: Annotated[list, "URLs of articles found"]
    articles_content: Annotated[dict, "Extracted content of articles"]
    task_complete: Annotated[bool, "Whether the task is complete"]


class GuardianAgent:
    """LangGraph agent for extracting Guardian articles."""
    
    def __init__(self):
        """Initialize the Guardian agent."""
        self.llm = None
        self.tools = []
        self.graph = None
        self.app = None
        self.mcp_session = None
        self.mcp_read = None
        self.mcp_write = None
        self.mcp_client_context = None
        
    async def initialize_mcp_tools(self):
        """Initialize MCP tools from Tavily server."""
        console.print("[yellow]Initializing MCP tools...[/yellow]")

        # Get the path to the MCP server
        server_path = Path(__file__).parent / "tavily_mcp_server.py"

        # Create server parameters for stdio connection
        server_params = StdioServerParameters(
            command="python",
            args=[str(server_path.absolute())],
            env={
                "TAVILY_API_KEY": TAVILY_API_KEY,
                "PYTHONPATH": str(Path(__file__).parent.parent)
            }
        )

        try:
            # Connect to MCP server and keep connection alive
            self.mcp_client_context = stdio_client(server_params)
            self.mcp_read, self.mcp_write = await self.mcp_client_context.__aenter__()

            # Create session and keep it alive
            self.mcp_session = ClientSession(self.mcp_read, self.mcp_write)
            await self.mcp_session.__aenter__()

            # Initialize the connection
            await self.mcp_session.initialize()

            # Load tools from MCP server
            self.tools = await load_mcp_tools(self.mcp_session)

            console.print(f"[green]✓ Loaded {len(self.tools)} MCP tools[/green]")
            for tool in self.tools:
                console.print(f"  - {tool.name}: {tool.description[:60]}...")

            return True

        except Exception as e:
            console.print(f"[red]Error initializing MCP tools: {e}[/red]")
            raise

    async def cleanup(self):
        """Cleanup MCP resources."""
        if self.mcp_session:
            await self.mcp_session.__aexit__(None, None, None)
        if self.mcp_client_context:
            await self.mcp_client_context.__aexit__(None, None, None)
    
    def build_graph(self):
        """Build the LangGraph workflow."""
        console.print("[yellow]Building LangGraph workflow...[/yellow]")
        
        # Initialize LLM with tools
        self.llm = ChatOpenAI(
            model=AGENT_MODEL,
            temperature=AGENT_TEMPERATURE,
            api_key=OPENAI_API_KEY
        ).bind_tools(self.tools)
        
        # Create the state graph
        workflow = StateGraph(AgentState)
        
        # Define nodes
        workflow.add_node("agent", self.agent_node)
        workflow.add_node("tools", ToolNode(self.tools))
        workflow.add_node("summarizer", self.summarizer_node)
        
        # Define edges
        workflow.set_entry_point("agent")
        workflow.add_conditional_edges(
            "agent",
            self.should_continue,
            {
                "continue": "tools",
                "summarize": "summarizer",
                "end": END
            }
        )
        workflow.add_edge("tools", "agent")
        workflow.add_edge("summarizer", END)
        
        # Compile the graph with checkpointing
        memory = MemorySaver()
        self.app = workflow.compile(checkpointer=memory)
        
        console.print("[green]✓ LangGraph workflow built successfully[/green]")
    
    def agent_node(self, state: AgentState) -> AgentState:
        """Main agent reasoning node."""
        messages = state["messages"]

        # Call the LLM with the messages
        response = self.llm.invoke(messages)

        # Return updated state with the new message appended
        return {
            "messages": [response],
            "articles_found": state.get("articles_found", []),
            "articles_content": state.get("articles_content", {}),
            "task_complete": state.get("task_complete", False)
        }
    
    def should_continue(self, state: AgentState) -> str:
        """Determine next step based on agent's response."""
        messages = state["messages"]
        last_message = messages[-1]

        # Check if we have tool calls - if yes, execute them
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "continue"

        # Check if we have articles ready to summarize
        articles_content = state.get("articles_content", {})
        if len(articles_content) >= MAX_ARTICLES:
            return "summarize"

        # Check if task is complete
        if state.get("task_complete", False):
            return "end"

        # If no tool calls and no articles, we should end (agent finished reasoning)
        return "end"
    
    def summarizer_node(self, state: AgentState) -> AgentState:
        """Create final summary of extracted articles."""
        articles_content = state.get("articles_content", {})
        
        # Create summary prompt
        summary_prompt = f"""
        Based on the extracted content from {len(articles_content)} Guardian articles, 
        create a concise summary of each article including:
        1. Article title
        2. Main topic
        3. Key points (2-3 sentences)
        4. URL
        
        Format as a numbered list.
        """
        
        # Get summary from LLM
        llm_without_tools = ChatOpenAI(
            model=AGENT_MODEL,
            temperature=0.3,
            api_key=OPENAI_API_KEY
        )
        
        summary_response = llm_without_tools.invoke([
            HumanMessage(content=summary_prompt),
            AIMessage(content=f"Articles data: {str(articles_content)}")
        ])

        return {
            "messages": [summary_response],
            "articles_found": state.get("articles_found", []),
            "articles_content": articles_content,
            "task_complete": True
        }
    
    async def run(self, query: str) -> dict:
        """Run the agent with a query."""
        console.print(Panel.fit(
            f"[bold cyan]Starting Guardian Agent[/bold cyan]\n"
            f"Task: {query}",
            border_style="cyan"
        ))
        
        # Initialize state
        initial_state = {
            "messages": [HumanMessage(content=query)],
            "articles_found": [],
            "articles_content": {},
            "task_complete": False
        }
        
        # Create config with thread ID for checkpointing
        config = {"configurable": {"thread_id": "guardian-agent-1"}}
        
        try:
            # Run the graph
            console.print("\n[yellow]Agent is working...[/yellow]\n")
            
            final_state = None
            async for state in self.app.astream(initial_state, config):
                # Print progress
                if "agent" in state:
                    console.print("[blue]→ Agent reasoning...[/blue]")
                elif "tools" in state:
                    console.print("[green]→ Executing tools...[/green]")
                elif "summarizer" in state:
                    console.print("[magenta]→ Creating summary...[/magenta]")
                
                final_state = state
            
            # Extract final state
            if final_state:
                # Get the last key in the dict (which contains the actual state)
                last_key = list(final_state.keys())[-1]
                result = final_state[last_key]
                
                # Get final message
                final_message = result["messages"][-1]
                
                console.print("\n" + "="*80 + "\n")
                console.print(Panel.fit(
                    Markdown(final_message.content),
                    title="[bold green]Final Summary[/bold green]",
                    border_style="green"
                ))
                
                return {
                    "success": True,
                    "summary": final_message.content,
                    "articles_found": result.get("articles_found", []),
                    "articles_content": result.get("articles_content", {})
                }
            else:
                return {
                    "success": False,
                    "error": "No final state produced"
                }
                
        except Exception as e:
            console.print(f"\n[red]Error running agent: {e}[/red]")
            import traceback
            console.print(traceback.format_exc())
            return {
                "success": False,
                "error": str(e)
            }


async def main():
    """Main entry point."""
    console.print(Panel.fit(
        "[bold magenta]Guardian Articles Agent[/bold magenta]\n"
        f"Powered by LangGraph + MCP + Tavily\n"
        f"Model: {AGENT_MODEL}",
        border_style="magenta"
    ))
    
    try:
        # Create agent
        agent = GuardianAgent()
        
        # Initialize MCP tools
        await agent.initialize_mcp_tools()
        
        # Build graph
        agent.build_graph()
        
        # Define the task
        query = f"""
        Find the {MAX_ARTICLES} newest articles from The Guardian newspaper.

        Steps:
        1. Use tavily_search with query="news" or "latest news"
        2. Set include_domains=['theguardian.com'] to only get Guardian articles
        3. Set time_range='week' to get recent articles (day filter returns too few results)
        4. Set max_results=5 to have enough articles to choose from
        5. Select the top {MAX_ARTICLES} articles from the search results
        6. Use tavily_extract to get the full content of each article URL
        7. Provide a summary for each article including: title, main topic, and key points (2-3 sentences)

        Example tavily_search call:
        - query: "news" or "latest news"
        - include_domains: ['theguardian.com']
        - time_range: 'week'
        - max_results: 5
        """
        
        # Run agent
        result = await agent.run(query)

        # Print final status
        if result["success"]:
            console.print("\n[bold green]✓ Task completed successfully![/bold green]")
        else:
            console.print(f"\n[bold red]✗ Task failed: {result.get('error')}[/bold red]")

        # Cleanup
        await agent.cleanup()

        return result

    except KeyboardInterrupt:
        console.print("\n[yellow]Agent interrupted by user[/yellow]")
        if 'agent' in locals():
            await agent.cleanup()
        sys.exit(0)
    except Exception as e:
        console.print(f"\n[red]Fatal error: {e}[/red]")
        import traceback
        console.print(traceback.format_exc())
        if 'agent' in locals():
            await agent.cleanup()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
