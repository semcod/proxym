"""CLI Shell Schema Generator — extracts command structure from proxym CLI."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


@dataclass
class CLICommand:
    """Represents a CLI command."""
    name: str
    description: str
    arguments: list[dict[str, Any]]
    options: list[dict[str, Any]]
    is_group: bool = False
    subcommands: list["CLICommand"] | None = None


def extract_click_params(func) -> tuple[list[dict], list[dict]]:
    """Extract arguments and options from click-decorated function."""
    args = []
    opts = []

    if not hasattr(func, '__click_params__'):
        return args, opts

    for param in getattr(func, '__click_params__', []):
        param_info = {
            "name": param.name,
            "type": str(param.type).replace('click.types.', ''),
            "required": param.required,
            "help": getattr(param, 'help', None),
            "default": param.default,
            "is_flag": getattr(param, 'is_flag', False),
        }

        if hasattr(param, 'opts') and param.opts:
            opts.append(param_info)
        else:
            args.append(param_info)

    return args, opts


def scan_command_group(group, parent_name: str = "") -> list[CLICommand]:
    """Recursively scan click command group and extract schema."""
    commands = []

    for name, cmd in getattr(group, 'commands', {}).items():
        full_name = f"{parent_name} {name}" if parent_name else name

        if isinstance(cmd, type) and hasattr(cmd, 'commands'):
            # It's a command group
            subcommands = scan_command_group(cmd, full_name)
            args, opts = extract_click_params(cmd.callback) if hasattr(cmd, 'callback') else ([], [])

            commands.append(CLICommand(
                name=full_name,
                description=cmd.help or cmd.short_help or "",
                arguments=args,
                options=opts,
                is_group=True,
                subcommands=subcommands
            ))
        else:
            # It's a command
            args, opts = extract_click_params(cmd.callback) if hasattr(cmd, 'callback') else ([], [])

            commands.append(CLICommand(
                name=full_name,
                description=cmd.help or cmd.short_help or "",
                arguments=args,
                options=opts,
                is_group=False
            ))

    return commands


def generate_cli_schema(cli_group) -> dict[str, Any]:
    """Generate complete CLI schema from click CLI group."""
    commands = scan_command_group(cli_group)

    return {
        "schema_version": "1.0",
        "cli_name": "proxym",
        "commands": [asdict(cmd) for cmd in commands],
        "usage_patterns": generate_usage_patterns(commands),
    }


def generate_usage_patterns(commands: list[CLICommand]) -> list[dict[str, str]]:
    """Generate common usage patterns from commands."""
    patterns = []

    for cmd in commands:
        if cmd.is_group and cmd.subcommands:
            for sub in cmd.subcommands:
                pattern = f"proxym {sub.name}"
                if sub.arguments:
                    pattern += " " + " ".join([f"<{a['name']}>" for a in sub.arguments])
                if sub.options:
                    pattern += " " + " ".join([f"[{o['name']}]" for o in sub.options])

                patterns.append({
                    "pattern": pattern,
                    "description": sub.description,
                    "example": generate_example(sub)
                })
        elif not cmd.is_group:
            pattern = f"proxym {cmd.name}"
            if cmd.arguments:
                pattern += " " + " ".join([f"<{a['name']}>" for a in cmd.arguments])
            if cmd.options:
                pattern += " " + " ".join([f"[{o['name']}]" for o in cmd.options])

            patterns.append({
                "pattern": pattern,
                "description": cmd.description,
                "example": generate_example(cmd)
            })

    return patterns


def generate_example(cmd: CLICommand) -> str:
    """Generate example usage for a command."""
    example = f"proxym {cmd.name}"

    for arg in cmd.arguments:
        if arg['name'] in ['project', 'ticket', 'vm', 'tool']:
            example += f" <{arg['name']}_id>"
        elif arg['type'] == 'STRING':
            example += ' "text"'
        else:
            example += f" {arg['name']}"

    for opt in cmd.options[:2]:  # Show first 2 options
        if opt['is_flag']:
            example += f" --{opt['name']}"

    return example


def save_schema_to_file(schema: dict[str, Any], path: Path) -> None:
    """Save CLI schema to JSON file."""
    with open(path, 'w') as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)


def load_schema_from_file(path: Path) -> dict[str, Any]:
    """Load CLI schema from JSON file."""
    with open(path) as f:
        return json.load(f)


def format_schema_for_llm(schema: dict[str, Any]) -> str:
    """Format CLI schema as string for LLM prompt."""
    # Check if schema has error (fallback schema)
    if schema.get("_error"):
        return """# Proxym CLI Schema (Available Commands)

## Common Commands

- `proxym status` — Check server status
- `proxym ticket list` — List all tickets
- `proxym ticket add <description> -p <project> -t <tool>` — Create ticket
- `proxym project list` — List projects
- `proxym project add <path> --name <name>` — Register project
- `proxym board` — Show kanban board
- `proxym vm list` — List VMs
- `proxym tools list` — List available tools
- `proxym sprint list` — List sprints
- `proxym analyze <ticket_id>` — Analyze ticket
- `proxym q` — Show job queue
- `proxym jobs` — Show job history
"""

    lines = [
        "# Proxym CLI Schema",
        "",
        "Available commands:",
        ""
    ]

    for cmd_data in schema.get('commands', []):
        _format_command(lines, cmd_data, 0)

    lines.extend([
        "",
        "## Common Usage Patterns",
        ""
    ])

    for pattern in schema.get('usage_patterns', [])[:20]:  # Limit to 20 patterns
        lines.append(f"- `{pattern['pattern']}`")
        lines.append(f"  Example: {pattern['example']}")
        lines.append(f"  {pattern['description']}")
        lines.append("")

    return "\n".join(lines)


def _format_command(lines: list, cmd_data: dict, indent: int) -> None:
    """Helper to format command data."""
    prefix = "  " * indent
    name = cmd_data.get('name', '')
    desc = cmd_data.get('description', '').split('\n')[0]  # First line only

    if cmd_data.get('is_group'):
        lines.append(f"{prefix}## {name} group")
        lines.append(f"{prefix}  {desc}")
        for sub in cmd_data.get('subcommands', []):
            _format_command(lines, sub, indent + 1)
    else:
        lines.append(f"{prefix}- `{name}`: {desc}")

        args = cmd_data.get('arguments', [])
        if args:
            lines.append(f"{prefix}  Arguments: {', '.join([a['name'] for a in args])}")

        opts = cmd_data.get('options', [])
        if opts:
            opt_names = [o['name'] for o in opts if not o.get('is_flag', False)][:3]
            if opt_names:
                lines.append(f"{prefix}  Options: {', '.join([f'--{o}' for o in opt_names])}")


# Singleton for CLI schema
_cli_schema_cache: dict[str, Any] | None = None


def get_cli_schema(force_refresh: bool = False) -> dict[str, Any]:
    """Get CLI schema, with caching."""
    global _cli_schema_cache

    if _cli_schema_cache is not None and not force_refresh:
        return _cli_schema_cache

    # Import here to avoid circular imports
    try:
        from proxym.ctl import cli
        _cli_schema_cache = generate_cli_schema(cli)
        return _cli_schema_cache
    except Exception as exc:
        # Return minimal schema if import fails
        return {
            "schema_version": "1.0",
            "cli_name": "proxym",
            "commands": [],
            "usage_patterns": [
                {"pattern": "proxym status", "description": "Check server status", "example": "proxym status"},
                {"pattern": "proxym ticket list", "description": "List all tickets", "example": "proxym ticket list"},
                {"pattern": "proxym project list", "description": "List projects", "example": "proxym project list"},
                {"pattern": "proxym board", "description": "Show kanban board", "example": "proxym board"},
                {"pattern": "proxym vm list", "description": "List VMs", "example": "proxym vm list"},
                {"pattern": "proxym tools list", "description": "List tools", "example": "proxym tools list"},
            ],
            "_error": str(exc)
        }


def get_cli_schema_text() -> str:
    """Get CLI schema formatted as text for LLM prompts."""
    try:
        schema = get_cli_schema()
        return format_schema_for_llm(schema)
    except Exception as exc:
        # Fallback to hardcoded schema
        return """# Proxym CLI Schema (Fallback)

## Common Commands

- `proxym status` — Check server status
- `proxym ticket list` — List all tickets
- `proxym ticket add <description> -p <project> -t <tool>` — Create ticket
- `proxym project list` — List projects
- `proxym project add <path> --name <name>` — Register project
- `proxym board` — Show kanban board
- `proxym vm list` — List VMs
- `proxym tools list` — List available tools
- `proxym sprint list` — List sprints
- `proxym analyze <ticket_id>` — Analyze ticket
"""


if __name__ == "__main__":
    # Generate and save schema when run directly
    import sys

    from proxym.ctl import cli

    schema = generate_cli_schema(cli)

    if len(sys.argv) > 1:
        output_path = Path(sys.argv[1])
        save_schema_to_file(schema, output_path)
        print(f"✓ CLI schema saved to: {output_path}")
        print(f"  Commands: {len(schema['commands'])}")
        print(f"  Usage patterns: {len(schema['usage_patterns'])}")
    else:
        # Print formatted schema
        print(format_schema_for_llm(schema))
