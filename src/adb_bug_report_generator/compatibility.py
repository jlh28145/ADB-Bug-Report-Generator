"""Device capability detection and compatibility helpers."""

import shlex
from dataclasses import asdict, dataclass

KNOWN_COMMANDS = (
    "getprop",
    "dumpsys",
    "logcat",
    "bugreport",
    "ifconfig",
    "ip",
    "top",
)


@dataclass(frozen=True)
class DeviceProfile:
    """Detected capabilities and device metadata for a target serial."""

    serial: str
    model: str
    manufacturer: str
    android_version: str
    sdk_level: int | None
    is_emulator: bool
    is_boot_completed: bool
    is_rooted: bool
    accessible_paths: tuple[str, ...]
    available_commands: dict[str, bool]


def detect_device_profile(client, serial):
    """Collect a basic device profile using ADB shell commands."""
    if hasattr(client, "get_device_profile"):
        return client.get_device_profile(serial)

    model = _shell_or_unknown(client, "getprop ro.product.model", serial)
    manufacturer = _shell_or_unknown(client, "getprop ro.product.manufacturer", serial)
    android_version = _shell_or_unknown(client, "getprop ro.build.version.release", serial)
    sdk_level = _parse_int(client.shell_text("getprop ro.build.version.sdk", device=serial))

    emulator_property = client.shell_text("getprop ro.kernel.qemu", device=serial)
    is_emulator = serial.startswith("emulator-") or emulator_property == "1"
    is_boot_completed = detect_boot_completed(client, serial)
    is_rooted = detect_root(client, serial)
    # Never probe third-party application storage during ordinary device profiling.
    accessible_paths = ()
    available_commands = {name: command_exists(client, name, serial) for name in KNOWN_COMMANDS}

    return DeviceProfile(
        serial=serial,
        model=model,
        manufacturer=manufacturer,
        android_version=android_version,
        sdk_level=sdk_level,
        is_emulator=is_emulator,
        is_boot_completed=is_boot_completed,
        is_rooted=is_rooted,
        accessible_paths=accessible_paths,
        available_commands=available_commands,
    )


def profile_to_metadata(profile):
    """Serialize a device profile to metadata-friendly primitives."""
    return asdict(profile)


def _shell_or_unknown(client, command, serial):
    result = client.shell_text(command, device=serial)
    return result or "unknown"


def _probe_shell_text(client, command, serial):
    """Return stdout for probe-style shell commands without failing on non-zero exit."""
    if hasattr(client, "run_shell_command"):
        try:
            return client.run_shell_command(command, device=serial, allow_failure=True).stdout
        except TypeError:
            return client.run_shell_command(command, device=serial).stdout
    return client.shell_text(command, device=serial)


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def detect_root(client, serial):
    result = _probe_shell_text(client, "command -v su >/dev/null 2>&1 && echo available", serial)
    return result == "available"


def detect_boot_completed(client, serial):
    sys_boot = client.shell_text("getprop sys.boot_completed", device=serial)
    dev_boot = client.shell_text("getprop dev.bootcomplete", device=serial)
    return sys_boot == "1" or dev_boot == "1"


def detect_accessible_paths(client, serial, requested=()):
    """Probe only caller-authorized directories; the default is no application probes."""
    paths = []
    for path in requested:
        exists = _probe_shell_text(client, f"test -d {shlex.quote(path)} && echo exists", serial)
        if exists == "exists":
            paths.append(path)
    return paths


def command_exists(client, command, serial):
    result = _probe_shell_text(
        client, f"command -v {command} >/dev/null 2>&1 && echo available", serial
    )
    return result == "available"
