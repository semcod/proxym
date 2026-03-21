"""Unified CLI for Proxym — AI proxy management.

Usage:
  proxym serve                     # start the proxy server
  proxym status                    # show system status
  proxym accounts list             # manage accounts
  proxym accounts add --name Work --provider anthropic --api-key sk-ant-...
  proxym accounts costs            # cost breakdown
  proxym vm create --tool windsurf --account work-anthropic
  proxym vm start windsurf-work
  proxym vm open windsurf-work     # SPICE viewer
  proxym vm ssh windsurf-work      # SSH into VM
  proxym vm switch windsurf-work --project other-project
  proxym browser list              # show host browser profiles
  proxym browser assign {profile} --account {id}
  proxym browser sync {vm_id}
  proxym models                    # list available models
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

import httpx
from proxym.config import get_settings


def _client(base: str = None, key: str = None):
    """Create HTTP client with configuration from settings."""
    settings = get_settings()
    base_url = base or settings.default_proxy_url
    api_key = key or settings.default_api_key
    
    return httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        timeout=10,
    )


def _print_json(data):
    print(json.dumps(data, indent=2, ensure_ascii=False))


def _print_table(rows: list[dict], columns: list[str], widths: list[int] | None = None):
    if not rows:
        print("  (empty)")
        return
    if not widths:
        widths = [max(len(c), max(len(str(r.get(c, ""))[:40]) for r in rows)) for c in columns]
    header = "  ".join(c.ljust(w) for c, w in zip(columns, widths))
    print(f"\033[1m{header}\033[0m")
    print("  ".join("─" * w for w in widths))
    for r in rows:
        line = "  ".join(str(r.get(c, ""))[:w].ljust(w) for c, w in zip(columns, widths))
        print(line)


# ── Serve ────────────────────────────────────────────────────

def cmd_serve(args):
    """Start the proxy server (delegates to proxym.main:cli)."""
    from proxym.main import cli as server_cli
    # Re-parse remaining args for the server
    sys.argv = ["proxym-server"]
    if args.host:
        sys.argv += ["--host", args.host]
    if args.port:
        sys.argv += ["--port", str(args.port)]
    if args.reload:
        sys.argv.append("--reload")
    server_cli()


# ── Status ───────────────────────────────────────────────────

def cmd_status(args):
    c = _client(args.proxy, args.key)
    try:
        health = c.get("/health").json()
        budget = c.get("/v1/budget").json()
        costs = c.get("/dashboard/costs").json()
        system = c.get("/dashboard/system").json()
    except httpx.ConnectError:
        print(f"\033[31mCannot connect to proxy at {args.proxy}\033[0m")
        sys.exit(1)

    print(f"\033[1m=== Proxym Status ===\033[0m")
    print(f"  Version:  {health.get('version', '?')}")
    print(f"  Budget:   ${budget.get('daily_remaining_usd', 0):.2f}/day remaining, "
          f"${budget.get('monthly_remaining_usd', 0):.2f}/month remaining")
    print(f"  Accounts: {costs.get('accounts_active', 0)}/{costs.get('accounts_count', 0)} active")
    print(f"  Costs:    ${costs.get('daily_total_usd', 0):.4f} today, "
          f"${costs.get('monthly_total_usd', 0):.4f} this month")
    print(f"  Requests: {costs.get('total_requests', 0)} total")
    by = costs.get("by_provider", {})
    if by:
        print(f"  By provider: {', '.join(f'{k}=${v:.4f}' for k, v in by.items())}")
    libvirt = system.get("libvirt", {})
    if any(libvirt.values()):
        print(f"  Libvirt:  {'✓' if libvirt.get('libvirt') else '✗'} libvirt, "
              f"{'✓' if libvirt.get('qemu') else '✗'} qemu")


# ── Accounts ─────────────────────────────────────────────────

def cmd_accounts_list(args):
    c = _client(args.proxy, args.key)
    data = c.get("/dashboard/accounts").json()
    accounts = data.get("accounts", [])
    if not accounts:
        print("No accounts configured. Use: proxym accounts add ...")
        return
    rows = []
    for a in accounts:
        rows.append({
            "id": a["id"],
            "name": a["name"],
            "provider": a["provider"],
            "plan": a.get("plan", ""),
            "active": "✓" if a["active"] else "✗",
            "budget": a.get("over_budget", False) and "OVER" or "ok",
            "daily$": f"${a['usage']['daily_cost']:.4f}",
            "total$": f"${a['usage']['total_cost']:.4f}",
            "reqs": str(a["usage"]["total_requests"]),
            "tools": str(len(a.get("tools", []))),
        })
    _print_table(rows, ["id", "name", "provider", "plan", "active", "budget", "daily$", "total$", "reqs", "tools"])


def cmd_accounts_add(args):
    c = _client(args.proxy, args.key)
    body = {
        "name": args.name,
        "provider": args.provider,
        "api_key": args.api_key or "",
        "email": args.email or "",
        "daily_budget_usd": args.daily_budget,
        "monthly_budget_usd": args.monthly_budget,
        "tags": args.tags.split(",") if args.tags else [],
    }
    result = c.post("/dashboard/accounts", json=body).json()
    print(f"\033[32mAccount created: {result.get('id')} ({result.get('name')})\033[0m")


def cmd_accounts_costs(args):
    c = _client(args.proxy, args.key)
    data = c.get("/dashboard/costs/detailed").json()
    summary = data.get("summary", {})
    print(f"\033[1m=== Cost Summary ===\033[0m")
    print(f"  Today:    ${summary.get('daily_total_usd', 0):.4f}")
    print(f"  Month:    ${summary.get('monthly_total_usd', 0):.4f}")
    print(f"  Requests: {summary.get('total_requests', 0)}")
    print()
    accounts = data.get("accounts", [])
    if accounts:
        rows = []
        for a in accounts:
            budget = a.get("budget", {})
            rows.append({
                "name": a["name"],
                "provider": a["provider"],
                "daily": f"${a['daily_cost']:.4f}",
                "monthly": f"${a['monthly_cost']:.4f}",
                "reqs": str(a["daily_requests"]),
                "remaining": f"${budget.get('daily_remaining_usd', 0):.2f}/d" if budget else "-",
                "status": "⚠ OVER" if a.get("over_budget") else "✓",
            })
        _print_table(rows, ["name", "provider", "daily", "monthly", "reqs", "remaining", "status"])


# ── VMs ──────────────────────────────────────────────────────

def cmd_vm_list(args):
    c = _client(args.proxy, args.key)
    data = c.get("/dashboard/vms").json()
    vms = data.get("vms", [])
    if not vms:
        print("No VMs configured. Use: proxym vm create ...")
        return
    rows = []
    for v in vms:
        rows.append({
            "id": v["id"],
            "name": v["name"],
            "state": v["state"],
            "tool": v.get("tool", ""),
            "ip": v.get("ip", ""),
            "mount": v.get("code_mount", ""),
        })
    _print_table(rows, ["id", "name", "state", "tool", "ip", "mount"])


def cmd_vm_create(args):
    c = _client(args.proxy, args.key)
    body = {
        "name": args.name,
        "tool": args.tool or "",
        "account_id": args.account or "",
        "vcpus": args.cpus,
        "memory_mb": args.memory,
        "code_mount_host": args.mount or "",
        "base_image": args.image,
        "project": args.project or "",
    }
    result = c.post("/dashboard/vms", json=body).json()
    print(f"\033[32mVM created: {result.get('id')} ({result.get('name')})\033[0m")


def cmd_vm_action(args):
    c = _client(args.proxy, args.key)
    result = c.post(f"/dashboard/vms/{args.vm_id}/{args.action}").json()
    if result.get("ok"):
        print(f"\033[32mVM {args.vm_id}: {args.action} OK\033[0m")
    else:
        print(f"\033[31mVM {args.vm_id}: {args.action} FAILED\033[0m")


def cmd_vm_switch(args):
    c = _client(args.proxy, args.key)
    result = c.post(f"/dashboard/vms/{args.vm_id}/switch-project",
                    json={"project_path": args.project}).json()
    if result.get("ok"):
        print(f"\033[32mVM {args.vm_id}: switched to {args.project}\033[0m")
    else:
        print(f"\033[31mFailed to switch project\033[0m")


def cmd_vm_open(args):
    """Open SPICE viewer for a VM (virt-viewer)."""
    vm_id = args.vm_id
    print(f"Opening SPICE viewer for {vm_id}...")
    try:
        subprocess.Popen(["virt-viewer", "--connect", "qemu:///session", vm_id],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        print("\033[31mvirt-viewer not found. Install: sudo apt install virt-viewer\033[0m")
        sys.exit(1)


def cmd_vm_ssh(args):
    """SSH into a VM (auto-detect IP via dashboard)."""
    c = _client(args.proxy, args.key)
    data = c.get("/dashboard/vms").json()
    vms = data.get("vms", [])
    target = next((v for v in vms if v["id"] == args.vm_id or v["name"] == args.vm_id), None)
    if not target:
        print(f"\033[31mVM '{args.vm_id}' not found\033[0m")
        sys.exit(1)
    ip = target.get("ip", "")
    if not ip:
        print(f"\033[31mVM '{args.vm_id}' has no IP address (not running?)\033[0m")
        sys.exit(1)
    user = args.user or "dev"
    os.execvp("ssh", ["ssh", "-o", "StrictHostKeyChecking=no", f"{user}@{ip}"])


def cmd_vm_logs(args):
    """Show cloud-init logs and tool logs from a VM."""
    c = _client(args.proxy, args.key)
    data = c.get("/dashboard/vms").json()
    vms = data.get("vms", [])
    target = next((v for v in vms if v["id"] == args.vm_id or v["name"] == args.vm_id), None)
    if not target:
        print(f"\033[31mVM '{args.vm_id}' not found\033[0m")
        sys.exit(1)
    ip = target.get("ip", "")
    if not ip:
        print(f"\033[31mVM '{args.vm_id}' has no IP — not running?\033[0m")
        sys.exit(1)
    user = "dev"
    cmd = "tail -n 100 /var/log/cloud-init-output.log 2>/dev/null || echo 'No cloud-init log'"
    os.execvp("ssh", ["ssh", "-o", "StrictHostKeyChecking=no", f"{user}@{ip}", cmd])


# ── Browser ──────────────────────────────────────────────────

def cmd_browser_list(args):
    """List detected browser profiles on the host."""
    try:
        from proxym.virt.browser_profiles import detect_all_profiles
    except ImportError:
        print("\033[31mBrowser profiles module not available.\033[0m")
        sys.exit(1)
    profiles = detect_all_profiles()
    if not profiles:
        print("No browser profiles detected.")
        return
    rows = []
    for p in profiles:
        rows.append({
            "browser": p.browser,
            "name": p.name,
            "path": str(p.path)[:50],
            "size": f"{p.size_mb:.1f}MB",
            "sessions": "✓" if p.has_sessions else "✗",
            "accounts": ", ".join(p.accounts_detected[:3]) or "-",
        })
    _print_table(rows, ["browser", "name", "path", "size", "sessions", "accounts"])


def cmd_browser_assign(args):
    """Assign a browser profile to an account."""
    c = _client(args.proxy, args.key)
    result = c.post(f"/dashboard/accounts/{args.account}/bind-tool", json={
        "tool_type": "browser",
        "tool_name": f"browser-{args.profile}",
        "browser_profile": args.profile,
    }).json()
    if result.get("ok"):
        print(f"\033[32mProfile '{args.profile}' assigned to account {args.account}\033[0m")
    else:
        print(f"\033[31mFailed to assign profile\033[0m")


def cmd_browser_sync(args):
    """Sync browser profile host ↔ VM."""
    c = _client(args.proxy, args.key)
    result = c.post(f"/dashboard/vms/{args.vm_id}/browser-sync").json()
    if result.get("ok"):
        print(f"\033[32mBrowser profile synced for VM {args.vm_id}\033[0m")
    else:
        print(f"\033[31mFailed to sync browser profile\033[0m")


def cmd_browser_snapshot(args):
    """Save browser state from VM as snapshot."""
    c = _client(args.proxy, args.key)
    result = c.post(f"/dashboard/vms/{args.vm_id}/browser-snapshot").json()
    if result.get("ok"):
        print(f"\033[32mBrowser snapshot saved for VM {args.vm_id}\033[0m")
    else:
        print(f"\033[31mFailed to snapshot browser\033[0m")


# ── Models ───────────────────────────────────────────────────

def cmd_models(args):
    c = _client(args.proxy, args.key)
    data = c.get("/v1/models").json()
    models = data.get("data", [])
    rows = []
    for m in models:
        in_cost = m["input_cost_per_1m"]
        out_cost = m["output_cost_per_1m"]
        rows.append({
            "model": m["id"],
            "provider": m["owned_by"],
            "in$/1M": "FREE" if in_cost == 0 else f"${in_cost:.2f}",
            "out$/1M": "FREE" if out_cost == 0 else f"${out_cost:.2f}",
            "ctx": f"{m['context_window'] // 1000}K",
            "tiers": m["tier_range"],
        })
    _print_table(rows, ["model", "provider", "in$/1M", "out$/1M", "ctx", "tiers"])


# ── Main ─────────────────────────────────────────────────────

def main():
    settings = get_settings()
    
    parser = argparse.ArgumentParser(
        prog="proxym",
        description="Proxym — intelligent AI proxy with VM isolation",
    )
    parser.add_argument("--proxy", default=settings.default_proxy_url, help="Proxy URL")
    parser.add_argument("--key", default=settings.default_api_key, help="API key")

    sub = parser.add_subparsers(dest="command")

    # serve
    serve_p = sub.add_parser("serve", help="Start the proxy server")
    serve_p.add_argument("--host", default=None)
    serve_p.add_argument("--port", type=int, default=None)
    serve_p.add_argument("--reload", action="store_true")

    # status
    sub.add_parser("status", help="Show system status")

    # models
    sub.add_parser("models", help="List available models")

    # accounts
    acct = sub.add_parser("accounts", help="Manage accounts")
    acct_sub = acct.add_subparsers(dest="acct_cmd")
    acct_sub.add_parser("list", help="List accounts")
    acct_sub.add_parser("costs", help="Show cost breakdown")
    add_p = acct_sub.add_parser("add", help="Add account")
    add_p.add_argument("--name", required=True)
    add_p.add_argument("--provider", required=True)
    add_p.add_argument("--api-key", default="")
    add_p.add_argument("--email", default="")
    add_p.add_argument("--daily-budget", type=float, default=5.0)
    add_p.add_argument("--monthly-budget", type=float, default=60.0)
    add_p.add_argument("--tags", default="")

    # vm
    vm = sub.add_parser("vm", help="Manage VMs")
    vm_sub = vm.add_subparsers(dest="vm_cmd")
    vm_sub.add_parser("list", help="List VMs")

    create_p = vm_sub.add_parser("create", help="Create VM")
    create_p.add_argument("--name", default="")
    create_p.add_argument("--tool", default="")
    create_p.add_argument("--account", default="")
    create_p.add_argument("--mount", default="")
    create_p.add_argument("--project", default="")
    create_p.add_argument("--cpus", type=int, default=4)
    create_p.add_argument("--memory", type=int, default=6144)
    create_p.add_argument("--image", default="ubuntu-24.04")

    for action in ["start", "stop", "pause", "resume", "snapshot"]:
        act_p = vm_sub.add_parser(action, help=f"{action.title()} a VM")
        act_p.add_argument("vm_id")

    switch_p = vm_sub.add_parser("switch", help="Switch project in VM")
    switch_p.add_argument("vm_id")
    switch_p.add_argument("--project", required=True)

    open_p = vm_sub.add_parser("open", help="Open SPICE viewer")
    open_p.add_argument("vm_id")

    ssh_p = vm_sub.add_parser("ssh", help="SSH into VM")
    ssh_p.add_argument("vm_id")
    ssh_p.add_argument("--user", default="dev")

    logs_p = vm_sub.add_parser("logs", help="Show VM logs")
    logs_p.add_argument("vm_id")

    # browser
    br = sub.add_parser("browser", help="Manage browser profiles")
    br_sub = br.add_subparsers(dest="br_cmd")
    br_sub.add_parser("list", help="List host browser profiles")

    assign_p = br_sub.add_parser("assign", help="Assign profile to account")
    assign_p.add_argument("profile")
    assign_p.add_argument("--account", required=True)

    sync_p = br_sub.add_parser("sync", help="Sync browser profile host ↔ VM")
    sync_p.add_argument("vm_id")

    snap_p = br_sub.add_parser("snapshot", help="Save browser state from VM")
    snap_p.add_argument("vm_id")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # ── Dispatch ──────────────────────────────────────────────
    top_dispatch = {
        "serve": cmd_serve,
        "status": cmd_status,
        "models": cmd_models,
    }

    if args.command in top_dispatch:
        top_dispatch[args.command](args)

    elif args.command == "accounts":
        acct_dispatch = {
            "list": cmd_accounts_list,
            "add": cmd_accounts_add,
            "costs": cmd_accounts_costs,
        }
        if args.acct_cmd in acct_dispatch:
            acct_dispatch[args.acct_cmd](args)
        else:
            acct.print_help()

    elif args.command == "vm":
        vm_dispatch = {
            "list": cmd_vm_list,
            "create": cmd_vm_create,
            "switch": cmd_vm_switch,
            "open": cmd_vm_open,
            "ssh": cmd_vm_ssh,
            "logs": cmd_vm_logs,
        }
        if args.vm_cmd in vm_dispatch:
            vm_dispatch[args.vm_cmd](args)
        elif args.vm_cmd in ("start", "stop", "pause", "resume", "snapshot"):
            args.action = args.vm_cmd
            cmd_vm_action(args)
        else:
            vm.print_help()

    elif args.command == "browser":
        br_dispatch = {
            "list": cmd_browser_list,
            "assign": cmd_browser_assign,
            "sync": cmd_browser_sync,
            "snapshot": cmd_browser_snapshot,
        }
        if args.br_cmd in br_dispatch:
            br_dispatch[args.br_cmd](args)
        else:
            br.print_help()


if __name__ == "__main__":
    main()
