import json
import logging
import os
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.request import Request, urlopen
from urllib.error import URLError

log = logging.getLogger("forgekit.plugins")


class PluginManager:
    def __init__(self):
        self._plugins: dict[str, dict] = {}
        self._config_dir: Optional[str] = None
        self._register_defaults()

    def _register_defaults(self):
        self.register_plugin("file_ops", {
            "name": "file_ops",
            "description": "File operations",
            "version": "1.0.0",
            "author": "forgekit",
            "handler": "local",
            "tools": [
                {
                    "name": "read",
                    "description": "Read a file from the filesystem",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "File path to read"},
                        },
                        "required": ["path"],
                    },
                },
                {
                    "name": "write",
                    "description": "Write content to a file",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "File path to write"},
                            "content": {"type": "string", "description": "Content to write"},
                        },
                        "required": ["path", "content"],
                    },
                },
                {
                    "name": "list",
                    "description": "List files in a directory",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "Directory path", "default": "."},
                        },
                    },
                },
                {
                    "name": "delete",
                    "description": "Delete a file",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "path": {"type": "string", "description": "File path to delete"},
                        },
                        "required": ["path"],
                    },
                },
            ],
        })

        self.register_plugin("terminal", {
            "name": "terminal",
            "description": "Terminal commands",
            "version": "1.0.0",
            "author": "forgekit",
            "handler": "local",
            "tools": [
                {
                    "name": "execute",
                    "description": "Execute a terminal command",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "command": {"type": "string", "description": "Command to execute"},
                            "cwd": {"type": "string", "description": "Working directory", "default": "."},
                        },
                        "required": ["command"],
                    },
                },
            ],
        })

        self.register_plugin("web_search", {
            "name": "web_search",
            "description": "Web search",
            "version": "1.0.0",
            "author": "forgekit",
            "handler": "local",
            "tools": [
                {
                    "name": "search",
                    "description": "Search the web",
                    "inputSchema": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Search query"},
                            "num_results": {"type": "integer", "description": "Number of results", "default": 5},
                        },
                        "required": ["query"],
                    },
                },
            ],
        })

    def register_plugin(self, name: str, config: dict) -> dict:
        if not name or not isinstance(name, str):
            return {"success": False, "error": "name must be a non-empty string"}

        if name in self._plugins:
            return {"success": False, "error": f"Plugin '{name}' already registered. Use reload or unregister first."}

        required_fields = ["description"]
        for field in required_fields:
            if field not in config:
                return {"success": False, "error": f"Missing required field: {field}"}

        plugin = {
            "name": name,
            "description": config.get("description", ""),
            "version": config.get("version", "0.1.0"),
            "author": config.get("author", "unknown"),
            "handler": config.get("handler", "local"),
            "tools": config.get("tools", []),
            "config": config.get("config", {}),
            "enabled": True,
        }

        handler = config.get("handler")
        if callable(handler):
            plugin["handler"] = "local"
            plugin["_callable"] = handler
        elif isinstance(handler, str) and handler.startswith("http"):
            plugin["handler"] = handler

        self._plugins[name] = plugin
        log.info("Registered plugin: %s (v%s)", name, plugin["version"])
        return {"success": True, "plugin": self._sanitize_plugin(plugin)}

    def unregister_plugin(self, name: str) -> dict:
        if name not in self._plugins:
            return {"success": False, "error": f"Plugin '{name}' not found"}
        if name in ("file_ops", "terminal", "web_search"):
            return {"success": False, "error": f"Cannot unregister built-in plugin '{name}'"}
        removed = self._plugins.pop(name)
        log.info("Unregistered plugin: %s", name)
        return {"success": True, "removed": removed["name"]}

    def list_plugins(self) -> list[dict]:
        return [self._sanitize_plugin(p) for p in self._plugins.values()]

    def get_plugin(self, name: str) -> Optional[dict]:
        plugin = self._plugins.get(name)
        if not plugin:
            return None
        return self._sanitize_plugin(plugin)

    def execute_tool(self, plugin_name: str, tool_name: str, params: dict) -> dict:
        plugin = self._plugins.get(plugin_name)
        if not plugin:
            return {"success": False, "error": f"Plugin '{plugin_name}' not found"}

        if not plugin.get("enabled", True):
            return {"success": False, "error": f"Plugin '{plugin_name}' is disabled"}

        tool = None
        for t in plugin.get("tools", []):
            if t["name"] == tool_name:
                tool = t
                break

        if not tool:
            return {"success": False, "error": f"Tool '{tool_name}' not found in plugin '{plugin_name}'"}

        handler_type = plugin.get("handler", "local")

        if callable(handler_type):
            try:
                result = handler_type(tool_name, params)
                return {"success": True, "tool": tool_name, "result": result}
            except Exception as e:
                log.error("Tool execution error (%s/%s): %s", plugin_name, tool_name, e)
                return {"success": False, "error": str(e)}

        if plugin_name in self._plugins and "_callable" in plugin.get("config", {}):
            pass

        if plugin_name == "file_ops":
            return self._execute_file_ops(tool_name, params)
        elif plugin_name == "terminal":
            return self._execute_terminal(tool_name, params)
        elif plugin_name == "web_search":
            return self._execute_web_search(tool_name, params)

        if isinstance(handler_type, str) and handler_type.startswith("http"):
            return self._execute_remote(handler_type, tool_name, params)

        return {
            "success": False,
            "error": f"No handler for tool '{tool_name}' in plugin '{plugin_name}'",
        }

    def _execute_file_ops(self, tool_name: str, params: dict) -> dict:
        try:
            path = params.get("path", ".")
            if tool_name == "read":
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                return {"success": True, "result": {"content": content, "path": path}}

            elif tool_name == "write":
                content = params.get("content", "")
                os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(content)
                return {"success": True, "result": {"written": len(content), "path": path}}

            elif tool_name == "list":
                target = path if os.path.isdir(path) else os.path.dirname(path) or "."
                entries = []
                for entry in os.scandir(target):
                    entries.append({
                        "name": entry.name,
                        "type": "directory" if entry.is_dir() else "file",
                        "size": entry.stat().st_size if entry.is_file() else 0,
                    })
                return {"success": True, "result": {"path": target, "entries": entries}}

            elif tool_name == "delete":
                if os.path.isfile(path):
                    os.remove(path)
                    return {"success": True, "result": {"deleted": path}}
                elif os.path.isdir(path):
                    os.rmdir(path)
                    return {"success": True, "result": {"deleted": path}}
                return {"success": False, "error": f"Path not found: {path}"}

            return {"success": False, "error": f"Unknown file_ops tool: {tool_name}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _execute_terminal(self, tool_name: str, params: dict) -> dict:
        import subprocess
        try:
            command = params.get("command", "")
            cwd = params.get("cwd", ".")
            if not command:
                return {"success": False, "error": "command is required"}

            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=params.get("timeout", 30),
                cwd=cwd,
            )
            return {
                "success": True,
                "result": {
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "returncode": result.returncode,
                },
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timed out"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _execute_web_search(self, tool_name: str, params: dict) -> dict:
        try:
            query = params.get("query", "")
            if not query:
                return {"success": False, "error": "query is required"}
            return {
                "success": True,
                "result": {
                    "query": query,
                    "results": [],
                    "message": "Web search handler not configured. Register a remote plugin or provide a search API endpoint.",
                },
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _execute_remote(self, endpoint: str, tool_name: str, params: dict) -> dict:
        try:
            payload = json.dumps({
                "tool": tool_name,
                "params": params,
            }).encode("utf-8")

            req = Request(
                endpoint,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8")
                result = json.loads(body)
                return {"success": True, "result": result}
        except URLError as e:
            return {"success": False, "error": f"Remote endpoint error: {e}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def load_plugins_from_dir(self, path: str) -> list[dict]:
        self._config_dir = path
        loaded = []
        plugin_dir = Path(path)

        if not plugin_dir.exists():
            return []

        for json_file in plugin_dir.glob("*.json"):
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    config = json.load(f)

                name = config.get("name", json_file.stem)
                result = self.register_plugin(name, config)
                result["source_file"] = str(json_file)
                loaded.append(result)
            except Exception as e:
                log.error("Failed to load plugin from %s: %s", json_file, e)
                loaded.append({"success": False, "file": str(json_file), "error": str(e)})

        return loaded

    def reload_plugins(self) -> dict:
        defaults = {}
        for name in ("file_ops", "terminal", "web_search"):
            if name in self._plugins:
                defaults[name] = self._plugins[name]

        self._plugins.clear()
        self._register_defaults()

        reloaded = 0
        if self._config_dir:
            results = self.load_plugins_from_dir(self._config_dir)
            reloaded = sum(1 for r in results if r.get("success"))

        total = len(self._plugins)
        log.info("Reloaded plugins: %d total (%d from config)", total, reloaded)
        return {
            "success": True,
            "total": total,
            "from_config": reloaded,
            "plugins": self.list_plugins(),
        }

    def to_mcp_tools(self) -> list[dict]:
        mcp_tools = []
        for plugin in self._plugins.values():
            if not plugin.get("enabled", True):
                continue
            for tool in plugin.get("tools", []):
                mcp_tools.append({
                    "name": f"{plugin['name']}__{tool['name']}",
                    "description": f"[{plugin['name']}] {tool['description']}",
                    "inputSchema": tool.get("inputSchema", {"type": "object", "properties": {}}),
                })
        return mcp_tools

    def _sanitize_plugin(self, plugin: dict) -> dict:
        return {
            "name": plugin["name"],
            "description": plugin["description"],
            "version": plugin["version"],
            "author": plugin["author"],
            "handler": plugin["handler"] if isinstance(plugin["handler"], str) else "local",
            "tools": plugin.get("tools", []),
            "enabled": plugin.get("enabled", True),
        }


plugin_manager = PluginManager()
