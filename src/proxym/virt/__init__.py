"""VM Orchestrator: manage isolated dev environments via CloneBox or libvirt.

Each tool/account combo gets an isolated VM with:
  - Dedicated browser profile (preserved cache/sessions)
  - Shared code directory (virtiofs mount from host)
  - Network access through the AI proxy
  - Snapshot/restore for quick switching between projects

Architecture:
  Host (code + proxym)
    └── KVM VMs (via CloneBox or virsh)
        ├── windsurf-work       (Windsurf + browser profile A)
        ├── windsurf-oss        (Windsurf + browser profile B)
        ├── cursor-client1      (Cursor + separate account)
        └── vscode-dev          (VS Code + Roo Code)

Code is on the host, mounted read-write via virtiofs.
Browser profiles are inside the VM (isolated per account).

Backend selection:
  - If clonebox is installed → use CloneBoxAdapter (preferred)
  - Otherwise → fall back to direct virsh commands
"""

from __future__ import annotations

import fnmatch
import json
import subprocess
import time
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

# Backend detection
_CLONEBOX_AVAILABLE: bool | None = None


def _check_clonebox() -> bool:
    """Check if clonebox is available (cached)."""
    global _CLONEBOX_AVAILABLE
    if _CLONEBOX_AVAILABLE is None:
        try:
            from proxym.virt.clonebox_adapter import CloneBoxAdapter
            _CLONEBOX_AVAILABLE = CloneBoxAdapter().is_available()
        except Exception:
            _CLONEBOX_AVAILABLE = False
    return _CLONEBOX_AVAILABLE


class VMBackend(str, Enum):
    CLONEBOX = "clonebox"
    VIRSH = "virsh"


class VMState(str, Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"
    CREATING = "creating"


@dataclass
class ProjectsConfig:
    """Configuration for shared project mounts from the host."""
    root: str = "~/github"                     # projects_root on host
    guest_mount: str = "/home/dev/github"      # mount point inside VM
    include: list[str] = field(default_factory=list)  # glob patterns to include
    exclude: list[str] = field(default_factory=list)  # glob patterns to exclude

    def filter_projects(self, projects: list[str]) -> list[str]:
        """Filter project names by include/exclude patterns."""
        result = projects
        if self.include:
            result = [p for p in result
                      if any(fnmatch.fnmatch(p, pat) for pat in self.include)]
        if self.exclude:
            result = [p for p in result
                      if not any(fnmatch.fnmatch(p, pat) for pat in self.exclude)]
        return result


@dataclass
class VMConfig:
    """Configuration for a development VM."""
    id: str = ""
    name: str = ""                       # e.g., "windsurf-work"
    account_id: str = ""                 # linked account
    tool: str = ""                       # tool type
    backend: str = "auto"                # "clonebox" | "virsh" | "auto"

    # Resources
    vcpus: int = 4
    memory_mb: int = 6144
    disk_gb: int = 20

    # Base image
    base_image: str = "ubuntu-24.04"     # qcow2 base or clonebox image
    overlay_path: str = ""               # cow overlay per VM

    # Mounts: host → VM
    code_mount_host: str = ""            # e.g., /home/user/github
    code_mount_guest: str = "/home/dev/github"  # mount point in VM

    # Projects filtering
    projects_include: list[str] = field(default_factory=list)
    projects_exclude: list[str] = field(default_factory=list)

    # Networking
    proxy_address: str = "10.0.0.1:4000"  # AI proxy on host
    forward_ports: list[int] = field(default_factory=lambda: [3000, 8080])

    # Browser profile
    browser_profile_id: str = ""          # maps to account's browser profile
    browser_profile_path: str = ""        # inside VM, persisted as overlay
    preserve_browser_cache: bool = True

    # State
    state: VMState = VMState.STOPPED
    created_at: float = field(default_factory=time.time)
    last_started_at: float = 0.0
    snapshot_name: str = ""


@dataclass
class VMStatus:
    """Runtime status of a VM."""
    id: str
    name: str
    state: VMState
    account_id: str
    tool: str
    backend: str = "virsh"
    uptime_seconds: float = 0
    cpu_usage_pct: float = 0
    memory_used_mb: int = 0
    code_mount: str = ""
    ip_address: str = ""


class VMOrchestrator:
    """Manages VMs for isolated dev environments.

    Backend selection:
      - CloneBox (preferred): uses clonebox CLI with YAML profiles
      - virsh (fallback): direct libvirt virsh commands

    Set backend="auto" (default) to auto-detect.
    """

    def __init__(self, config_dir: str = "~/.config/proxym/vms",
                 images_dir: str = "~/.local/share/proxym/images",
                 overlays_dir: str = "~/.local/share/proxym/overlays",
                 profiles_dir: str = "~/.config/proxym/profiles",
                 projects_root: str = "~/github"):
        self.config_dir = Path(config_dir).expanduser()
        self.images_dir = Path(images_dir).expanduser()
        self.overlays_dir = Path(overlays_dir).expanduser()
        self.profiles_dir = Path(profiles_dir).expanduser()
        self.projects_root = Path(projects_root).expanduser()
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.overlays_dir.mkdir(parents=True, exist_ok=True)
        self.vms: dict[str, VMConfig] = {}
        self._clonebox = None
        self._load_configs()

    def _load_configs(self) -> None:
        for f in self.config_dir.glob("*.json"):
            try:
                data = json.loads(f.read_text())
                vm = VMConfig(**{k: v for k, v in data.items()
                                if k in VMConfig.__dataclass_fields__})
                vm.state = VMState(data.get("state", "stopped"))
                self.vms[vm.id] = vm
            except Exception as e:
                logger.warning("vm_config_load_failed", file=f.name, error=str(e))

    def _save_config(self, vm: VMConfig) -> None:
        path = self.config_dir / f"{vm.id}.json"
        path.write_text(json.dumps(asdict(vm), indent=2, default=str))

    def _get_clonebox(self):
        """Get or create the CloneBox adapter (lazy init)."""
        if self._clonebox is None:
            if _check_clonebox():
                from proxym.virt.clonebox_adapter import CloneBoxAdapter
                self._clonebox = CloneBoxAdapter(
                    profiles_dir=str(self.profiles_dir),
                )
        return self._clonebox

    def _resolve_backend(self, config: VMConfig) -> VMBackend:
        """Determine which backend to use for a VM."""
        if config.backend == "clonebox":
            return VMBackend.CLONEBOX
        if config.backend == "virsh":
            return VMBackend.VIRSH
        # auto: prefer clonebox if available
        if self._get_clonebox() is not None:
            return VMBackend.CLONEBOX
        return VMBackend.VIRSH

    # ── VM Lifecycle ─────────────────────────────────────────

    def create_vm(self, config: VMConfig) -> VMConfig:
        """Create a new VM with overlay disk and virtiofs mount.

        Uses CloneBox if available, otherwise falls back to virsh.
        Automatically mounts projects_root via virtiofs.
        """
        if not config.id:
            config.id = f"proxym-{config.name}-{int(time.time()) % 10000}"

        # Default code mount to projects_root
        if not config.code_mount_host:
            config.code_mount_host = str(self.projects_root)

        backend = self._resolve_backend(config)
        config.backend = backend.value

        if backend == VMBackend.CLONEBOX:
            self._create_vm_clonebox(config)
        else:
            self._create_vm_virsh(config)

        config.state = VMState.STOPPED
        self.vms[config.id] = config
        self._save_config(config)
        logger.info("vm_created", id=config.id, name=config.name, backend=backend.value)
        return config

    def _create_vm_clonebox(self, config: VMConfig) -> None:
        """Create VM via clonebox CLI."""
        cb = self._get_clonebox()
        if cb is None:
            raise RuntimeError("CloneBox not available")

        profile_path = cb.get_profile_path(config.tool) if config.tool else None
        extra: dict[str, Any] = {}
        if config.memory_mb:
            extra["memory"] = str(config.memory_mb)
        if config.vcpus:
            extra["vcpus"] = str(config.vcpus)

        result = cb.create_vm(config.id, profile_path=profile_path, extra_args=extra)
        if not result.success:
            logger.error("clonebox_create_failed", error=result.stderr)

    def _create_vm_virsh(self, config: VMConfig) -> None:
        """Create VM via direct virsh/qemu-img commands (fallback)."""
        overlay = self.overlays_dir / f"{config.id}.qcow2"
        base = self.images_dir / f"{config.base_image}.qcow2"

        if base.exists():
            self._run(f"qemu-img create -f qcow2 -b {base} -F qcow2 {overlay}")
            config.overlay_path = str(overlay)
        else:
            logger.warning("base_image_missing", image=config.base_image,
                          hint=f"Place {config.base_image}.qcow2 in {self.images_dir}")
            config.overlay_path = str(overlay)

        self._generate_domain_xml(config)

    def start_vm(self, vm_id: str) -> bool:
        """Start a VM using the appropriate backend."""
        vm = self.vms.get(vm_id)
        if not vm:
            return False

        if vm.backend == VMBackend.CLONEBOX.value:
            cb = self._get_clonebox()
            if cb:
                result = cb.start_vm(vm.id)
                if result.success:
                    vm.state = VMState.RUNNING
                    vm.last_started_at = time.time()
                    self._save_config(vm)
                    return True
                logger.error("vm_start_failed", id=vm_id, error=result.stderr)
                return False

        result = self._run(f"virsh start {vm.id}", check=False)
        if result.returncode == 0:
            vm.state = VMState.RUNNING
            vm.last_started_at = time.time()
            self._save_config(vm)
            logger.info("vm_started", id=vm_id)
            return True

        logger.error("vm_start_failed", id=vm_id, error=result.stderr)
        return False

    def stop_vm(self, vm_id: str, force: bool = False) -> bool:
        """Stop a VM (graceful shutdown or force destroy)."""
        vm = self.vms.get(vm_id)
        if not vm:
            return False

        if vm.backend == VMBackend.CLONEBOX.value:
            cb = self._get_clonebox()
            if cb:
                result = cb.stop_vm(vm.id)
                if result.success:
                    vm.state = VMState.STOPPED
                    self._save_config(vm)
                    return True
                return False

        cmd = f"virsh destroy {vm.id}" if force else f"virsh shutdown {vm.id}"
        result = self._run(cmd, check=False)
        if result.returncode == 0:
            vm.state = VMState.STOPPED
            self._save_config(vm)
            logger.info("vm_stopped", id=vm_id, force=force)
            return True
        return False

    def pause_vm(self, vm_id: str) -> bool:
        """Pause (suspend) a VM."""
        vm = self.vms.get(vm_id)
        if not vm:
            return False
        result = self._run(f"virsh suspend {vm.id}", check=False)
        if result.returncode == 0:
            vm.state = VMState.PAUSED
            self._save_config(vm)
            return True
        return False

    def resume_vm(self, vm_id: str) -> bool:
        """Resume a paused VM."""
        vm = self.vms.get(vm_id)
        if not vm:
            return False
        result = self._run(f"virsh resume {vm.id}", check=False)
        if result.returncode == 0:
            vm.state = VMState.RUNNING
            self._save_config(vm)
            return True
        return False

    def snapshot_vm(self, vm_id: str, name: str = "") -> bool:
        """Create a snapshot for quick restore."""
        vm = self.vms.get(vm_id)
        if not vm:
            return False
        snap_name = name or f"snap-{int(time.time())}"

        if vm.backend == VMBackend.CLONEBOX.value:
            cb = self._get_clonebox()
            if cb:
                result = cb.snapshot(vm.id, snap_name)
                if result.success:
                    vm.snapshot_name = snap_name
                    self._save_config(vm)
                    return True
                return False

        result = self._run(
            f"virsh snapshot-create-as {vm.id} {snap_name} --atomic",
            check=False,
        )
        if result.returncode == 0:
            vm.snapshot_name = snap_name
            self._save_config(vm)
            return True
        return False

    def restore_snapshot(self, vm_id: str, snapshot_name: str = "") -> bool:
        """Restore a previously saved snapshot."""
        vm = self.vms.get(vm_id)
        if not vm:
            return False
        snap = snapshot_name or vm.snapshot_name
        if not snap:
            return False

        if vm.backend == VMBackend.CLONEBOX.value:
            cb = self._get_clonebox()
            if cb:
                return cb.restore_snapshot(vm.id, snap).success

        result = self._run(f"virsh snapshot-revert {vm.id} {snap}", check=False)
        return result.returncode == 0

    def delete_vm(self, vm_id: str) -> bool:
        """Delete a VM and all its resources."""
        vm = self.vms.get(vm_id)
        if not vm:
            return False

        if vm.backend == VMBackend.CLONEBOX.value:
            cb = self._get_clonebox()
            if cb:
                cb.delete_vm(vm.id)
        else:
            self.stop_vm(vm_id, force=True)
            self._run(f"virsh undefine {vm.id} --snapshots-metadata", check=False)
            overlay = Path(vm.overlay_path)
            if overlay.exists():
                overlay.unlink()

        cfg = self.config_dir / f"{vm.id}.json"
        if cfg.exists():
            cfg.unlink()
        del self.vms[vm_id]
        logger.info("vm_deleted", id=vm_id)
        return True

    # ── Status & Listing ─────────────────────────────────────

    def get_status(self, vm_id: str) -> VMStatus | None:
        """Get current status of a VM, querying the backend for live state."""
        vm = self.vms.get(vm_id)
        if not vm:
            return None

        ip = ""

        if vm.backend == VMBackend.CLONEBOX.value:
            cb = self._get_clonebox()
            if cb:
                health = cb.health(vm.id)
                if health.success:
                    # Parse clonebox health output for state
                    out = health.stdout.lower()
                    if "running" in out:
                        vm.state = VMState.RUNNING
                    elif "stopped" in out or "shut off" in out:
                        vm.state = VMState.STOPPED
                    elif "paused" in out:
                        vm.state = VMState.PAUSED
        else:
            # Query actual state from libvirt
            result = self._run(f"virsh domstate {vm.id}", check=False)
            if result.returncode == 0:
                state_str = result.stdout.strip()
                state_map = {
                    "running": VMState.RUNNING,
                    "shut off": VMState.STOPPED,
                    "paused": VMState.PAUSED,
                }
                vm.state = state_map.get(state_str, VMState.ERROR)

        uptime = 0.0
        if vm.state == VMState.RUNNING and vm.last_started_at:
            uptime = time.time() - vm.last_started_at

        # Get IP via DHCP lease (works for both backends)
        if vm.state == VMState.RUNNING:
            ip = self._get_vm_ip(vm.id)

        return VMStatus(
            id=vm.id,
            name=vm.name,
            state=vm.state,
            account_id=vm.account_id,
            tool=vm.tool,
            backend=vm.backend,
            uptime_seconds=uptime,
            code_mount=vm.code_mount_host,
            ip_address=ip,
        )

    def _get_vm_ip(self, vm_id: str) -> str:
        """Extract VM IP address from virsh DHCP leases."""
        ip_result = self._run(
            f"virsh domifaddr {vm_id} --source agent", check=False
        )
        if ip_result.returncode == 0:
            for line in ip_result.stdout.splitlines():
                if "ipv4" in line:
                    for p in line.split():
                        if "/" in p and "." in p:
                            return p.split("/")[0]
        return ""

    def list_vms(self) -> list[VMStatus]:
        return [s for vm_id in self.vms if (s := self.get_status(vm_id))]

    # ── Project Switching ────────────────────────────────────

    def switch_project(self, vm_id: str, new_project_path: str) -> bool:
        """Hot-swap the code mount to a different project directory.

        Uses virtiofs or 9p — requires VM to use shared filesystem.
        For simplicity, we update the config and remount.
        """
        vm = self.vms.get(vm_id)
        if not vm:
            return False

        old_path = vm.code_mount_host
        vm.code_mount_host = new_project_path
        self._save_config(vm)

        if vm.state == VMState.RUNNING:
            # For virtiofs, we'd need to update the shared memory backend
            # Simpler approach: SSH into VM and remount
            ip = ""
            status = self.get_status(vm_id)
            if status:
                ip = status.ip_address
            if ip:
                self._run(
                    f"ssh -o StrictHostKeyChecking=no dev@{ip} "
                    f"'sudo mount -t 9p -o trans=virtio code_share {vm.code_mount_guest}'",
                    check=False,
                )

        logger.info("project_switched", vm=vm_id, old=old_path, new=new_project_path)
        return True

    # ── Libvirt XML Generation ───────────────────────────────

    def _generate_domain_xml(self, vm: VMConfig) -> str:
        """Generate libvirt domain XML for the VM."""
        xml = f"""<domain type='kvm'>
  <name>{vm.id}</name>
  <memory unit='MiB'>{vm.memory_mb}</memory>
  <vcpu>{vm.vcpus}</vcpu>

  <os>
    <type arch='x86_64' machine='q35'>hvm</type>
    <boot dev='hd'/>
  </os>

  <features>
    <acpi/><apic/>
  </features>

  <cpu mode='host-passthrough'/>

  <devices>
    <!-- Overlay disk -->
    <disk type='file' device='disk'>
      <driver name='qemu' type='qcow2'/>
      <source file='{vm.overlay_path}'/>
      <target dev='vda' bus='virtio'/>
    </disk>

    <!-- Network (NAT with port forwards) -->
    <interface type='network'>
      <source network='default'/>
      <model type='virtio'/>
    </interface>

    <!-- Shared filesystem: host code → VM /code -->
    <filesystem type='mount' accessmode='passthrough'>
      <driver type='virtiofs'/>
      <source dir='{vm.code_mount_host}'/>
      <target dir='code_share'/>
    </filesystem>

    <!-- Console -->
    <serial type='pty'><target port='0'/></serial>
    <console type='pty'><target type='serial' port='0'/></console>

    <!-- VGA for GUI tools -->
    <graphics type='spice' autoport='yes'>
      <listen type='address' address='127.0.0.1'/>
    </graphics>
    <video><model type='virtio' heads='1' primary='yes'/></video>

    <!-- Shared memory for virtiofs -->
    <memballoon model='virtio'/>
  </devices>

  <memoryBacking>
    <source type='memfd'/>
    <access mode='shared'/>
  </memoryBacking>
</domain>"""

        xml_path = self.config_dir / f"{vm.id}.xml"
        xml_path.write_text(xml)

        # Define in libvirt
        self._run(f"virsh define {xml_path}", check=False)
        return xml

    # ── Helpers ───────────────────────────────────────────────

    @staticmethod
    def _run(cmd: str, check: bool = True) -> subprocess.CompletedProcess:
        try:
            return subprocess.run(
                cmd, shell=True, capture_output=True, text=True,
                timeout=30,
            )
        except subprocess.TimeoutExpired:
            return subprocess.CompletedProcess(cmd, 1, "", "timeout")
        except Exception as e:
            return subprocess.CompletedProcess(cmd, 1, "", str(e))

    @staticmethod
    def check_libvirt_available() -> dict:
        """Check if libvirt is available on this system."""
        checks = {}
        for cmd, label in [
            ("virsh version", "libvirt"),
            ("qemu-img --version", "qemu"),
            ("virt-install --version", "virt-install"),
        ]:
            try:
                result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=5)
                checks[label] = result.returncode == 0
            except Exception:
                checks[label] = False
        return checks
