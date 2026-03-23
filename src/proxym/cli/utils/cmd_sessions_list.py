"""Command utilities for listing items."""

from ..context import make_client, print_json_if_yaml, print_table


# Configuration for different list commands
LIST_CONFIGS = {
    "sessions": {
        "endpoint": "/v1/sessions",
        "item_name": "sessions",
        "columns": ["id", "project_id", "age_seconds", "idle_seconds", "history_length"],
        "widths": [20, 25, 12, 12, 14],
        "empty_message": "No active sessions."
    },
    "servers": {
        "endpoint": "/v1/mcp/servers", 
        "item_name": "servers",
        "columns": ["name", "url", "transport", "enabled", "priority"],
        "widths": [20, 40, 10, 8, 8],
        "empty_message": "No MCP servers registered."
    }
}


def cmd_list_items(args, config_key: str):
    """Generic command to list items from an API endpoint using configuration."""
    config = LIST_CONFIGS[config_key]
    
    with make_client() as c:
        r = c.get(config["endpoint"])
        data = r.json()

    items = data.get(config["item_name"], [])
    if print_json_if_yaml(args, data):
        return

    print(f"\n  {config['item_name'].title()} ({len(items)})\n")
    if not items:
        print(f"  {config['empty_message']}\n")
        return

    print_table(items, config["columns"], config["widths"])
    print()
