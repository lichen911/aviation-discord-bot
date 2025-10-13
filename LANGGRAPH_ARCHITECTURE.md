# LangGraph Architecture

This document explains the LangGraph-based architecture of the ADS-B Discord Bot.

## Overview

The bot uses LangGraph to manage conversation state and tool execution with SQLite-based persistence for conversation history across sessions.

## Architecture Components

### 1. LangGraph Agent (`src/utils/langgraph_agent.py`)

The core AI agent built using LangGraph's StateGraph:

```
┌─────────────┐
│   START     │
└──────┬──────┘
       │
       ▼
┌─────────────┐      ┌──────────────┐
│    Agent    │─────▶│    Tools     │
│   (Claude)  │      │  (ADS-B API) │
└──────┬──────┘      └──────┬───────┘
       │                    │
       │◀───────────────────┘
       │
       ▼
┌─────────────┐
│     END     │
└─────────────┘
```

**Flow:**
1. **START** → User message enters the graph
2. **Agent Node** → Claude processes the message with system prompt and conversation history
3. **Decision** → Should we call a tool or respond?
   - If tool needed → Route to **Tools Node**
   - If no tool needed → Route to **END**
4. **Tools Node** → Execute ADS-B query and return results
5. **Loop back** → Agent node processes tool results and generates final response
6. **END** → Return response to user

### 2. State Management

**AgentState:**
```python
class AgentState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]
```

- Uses LangGraph's `add_messages` reducer to automatically manage message history
- Messages include: HumanMessage, AIMessage, and ToolMessage
- State is persisted to SQLite between conversations

### 3. SQLite Persistence

**AsyncSqliteSaver:**
- Stores conversation state in a SQLite database (default: `conversations.db`)
- Each Discord channel gets a unique thread_id
- Conversation history persists across bot restarts
- Enables context continuity in long-running conversations

**Database Schema** (managed automatically by LangGraph):
- `checkpoints` - Stores graph state at each step
- `checkpoint_writes` - Stores pending writes
- Thread-based isolation ensures separate conversations per channel

### 4. Tool Integration

**ADS-B Tool:**
- Converted to LangChain StructuredTool format
- Uses Pydantic models for input validation
- Maintains the same functionality as before but wrapped for LangGraph compatibility

```python
QueryAircraftInput (Pydantic Model)
    ↓
StructuredTool.from_function()
    ↓
Bound to ChatAnthropic LLM
    ↓
Available in ToolNode
```

## Key Features

### 1. Automatic Message History Management
- LangGraph's `add_messages` reducer handles message ordering
- System prompt automatically prepended to conversations
- No manual history tracking needed

### 2. Conversation Persistence
- SQLite checkpointer saves state after each graph execution
- Thread ID based on Discord channel ID
- Conversations resume seamlessly after bot restarts

### 3. Conditional Routing
- `_should_continue()` decides whether to call tools or end
- Checks for `tool_calls` in the last message
- Automatic loop handling for multi-step tool usage

### 4. Error Handling
- Graceful handling of API errors
- Authentication error detection
- Timeout handling in tool execution

## Comparison with Previous Architecture

### Before (Simple AI Agent):
```
User → AIAgent.process_message() → Manual tool execution loop → Response
         ├─ Manual history management
         ├─ In-memory conversation state
         └─ Custom message formatting
```

### After (LangGraph):
```
User → LangGraph.ainvoke() → StateGraph workflow → Response
         ├─ Automatic history via add_messages
         ├─ SQLite-persisted state
         └─ Standard LangChain message types
```

## Benefits of LangGraph Architecture

1. **State Management**: Automatic handling via StateGraph
2. **Persistence**: Built-in checkpointing with SQLite
3. **Composability**: Easy to add new nodes and tools
4. **Debuggability**: Graph structure makes flow explicit
5. **Scalability**: Can add parallel tool execution, human-in-the-loop, etc.
6. **Standard**: Uses LangChain ecosystem conventions

## Future Enhancements

With LangGraph, we can easily add:

1. **Parallel Tool Execution**: Run multiple ADS-B queries simultaneously
2. **Human-in-the-Loop**: Add approval steps for certain queries
3. **Memory Management**: Add separate memory nodes for long-term context
4. **Multi-Agent**: Add specialized sub-agents (e.g., route planning, weather)
5. **Conditional Branches**: Different workflows based on query complexity
6. **Streaming**: Stream responses as they're generated
7. **Checkpointing**: Save and restore graph state at any point

## Configuration

**Environment Variables:**
- `ANTHROPIC_API_KEY` - Required for Claude API
- `ANTHROPIC_MODEL` - Model selection (default: claude-3-5-sonnet-20241022)
- `SQLITE_DB_PATH` - Database file path (default: conversations.db)

## Dependencies

- `langgraph>=0.2.0` - Graph-based workflow engine
- `langgraph-checkpoint-sqlite>=2.0.0` - SQLite persistence
- `langchain-anthropic>=0.3.0` - Anthropic integration
- `langchain-core>=0.3.0` - Core LangChain abstractions

## Debugging Tips

### View Conversation History
The SQLite database can be inspected directly:
```bash
sqlite3 conversations.db
.tables
SELECT * FROM checkpoints WHERE thread_id = 'CHANNEL_ID';
```

### Enable Debug Logging
```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Visualize Graph
LangGraph supports graph visualization (requires graphviz):
```python
from IPython.display import Image, display
display(Image(graph.get_graph().draw_mermaid_png()))
```

## Thread ID Strategy

Currently using Discord channel ID as thread ID:
- **Pros**: Natural conversation grouping per channel
- **Cons**: All users in a channel share the same conversation thread

**Alternative strategies:**
- User ID: Separate conversations per user
- User ID + Channel ID: Separate per user per channel
- Time-based: New thread every N hours
