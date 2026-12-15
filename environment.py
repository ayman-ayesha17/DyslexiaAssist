"""Environment and system information utilities."""

from __future__ import annotations

import platform
import sys
from dataclasses import dataclass, asdict


@dataclass
class EnvironmentInfo:
    """Stores information about the runtime environment."""

    operating_system: str
    python_version: str
    platform_name: str

    def to_dict(self) -> dict:
        """Convert environment information to a dictionary."""
        return asdict(self)


def get_environment_info() -> EnvironmentInfo:
    """Return information about the current execution environment."""

    return EnvironmentInfo(
        operating_system=platform.system(),
        python_version=sys.version.split()[0],
        platform_name=platform.platform(),
    )


def is_supported_environment() -> bool:
    """Check whether the application is running on a supported OS."""

    return platform.system() in {"Windows", "Linux", "Darwin"}


if __name__ == "__main__":
    info = get_environment_info()

    print("Environment Information")
    print("-----------------------")
    print(f"Operating System : {info.operating_system}")
    print(f"Python Version   : {info.python_version}")
    print(f"Platform         : {info.platform_name}")
    print(f"Supported        : {is_supported_environment()}")