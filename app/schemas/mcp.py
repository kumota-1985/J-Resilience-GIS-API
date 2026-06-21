from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional, Literal

class MCPToolDefinition(BaseModel):
    name: str = Field(..., description="The unique identifier of the tool")
    description: Optional[str] = Field(None, description="A description of what the tool does and when to call it")
    inputSchema: Dict[str, Any] = Field(
        ..., 
        description="JSON Schema describing the parameters this tool accepts"
    )

class MCPToolsListResponse(BaseModel):
    tools: List[MCPToolDefinition] = Field(..., description="Available tools on the MCP server")
    nextCursor: Optional[str] = Field(None, description="Cursor for pagination if more tools are available")

class MCPToolCallRequest(BaseModel):
    name: str = Field(..., description="The name of the tool to execute")
    arguments: Dict[str, Any] = Field(
        default_factory=dict, 
        description="Arguments matching the tool's inputSchema"
    )

class MCPTextContent(BaseModel):
    type: Literal["text"] = Field("text", description="The type of the content, always 'text'")
    text: str = Field(..., description="The text content itself")

class MCPToolCallResponse(BaseModel):
    content: List[MCPTextContent] = Field(..., description="The content blocks returned by the tool execution")
    isError: bool = Field(False, description="Whether the tool execution failed due to an error")
