"""Verify component inputs once and use them for staging and notices."""

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

from ocs.internal import sources, strategies
from ocs.internal.sources import SourceError
from ocs.manifest import Component, Source, Toolchain


@dataclass(frozen=True)
class VerifiedComponent:
    component: Component
    archives: dict[str, Path]
    texts: dict[Path, bytes]
    dependencies: strategies.Dependencies

    def write_notices(self, dest: Path) -> None:
        dest.mkdir(parents=True, exist_ok=True)
        path: Path
        text: bytes
        for path, text in self.texts.items():
            (dest / path).parent.mkdir(exist_ok=True)
            (dest / path).write_bytes(text)
        notice: Path = self.component.dir / "NOTICE"
        if notice.is_file():
            shutil.copyfile(notice, dest / "NOTICE")
        dependency_note: str = self.dependencies.write_notices(dest)
        statement: str = source_statement(self.component, dependency_note)
        (dest / "SOURCE").write_text(statement, encoding="utf-8")


def verify_component(component: Component, toolchain: Toolchain, cache: Path) -> VerifiedComponent:
    problems: list[str] = license_problems(component, toolchain)
    if problems:
        raise SourceError("\n".join(problems))

    archives: dict[str, Path] = {
        source.name: sources.fetch(source, cache) for source in component.sources
    }
    texts: dict[Path, bytes] = read_licenses(component, archives)
    dependencies: strategies.Dependencies = strategies.check_dependencies(
        component, archives, toolchain, cache
    )
    return VerifiedComponent(component, archives, texts, dependencies)


def license_problems(component: Component, toolchain: Toolchain) -> list[str]:
    """Check licence declarations before downloading any sources."""
    problems: list[str] = [
        f"{component.name}: licence {single_license} is not on the allowlist in toolchains.toml"
        for single_license in component.licenses
        if single_license not in toolchain.allowed_licenses
    ]
    problems += [
        f"{component.name}: source {source.name} has no licence file"
        for source in component.sources
        if not source.license_files
    ]
    return problems


def read_licenses(component: Component, archives: dict[str, Path]) -> dict[Path, bytes]:
    """Check each licence against its pin before writing anything."""
    problems: list[str] = []
    texts: dict[Path, bytes] = {}
    source: Source
    for source in component.sources:
        found: dict[str, bytes] = sources.read_files(
            archives[source.name], set(source.license_files)
        )
        path: str
        expected: str
        for path, expected in source.license_files.items():
            source_label: str = f"{component.name}: licence file {path} of source {source.name}"
            if path not in found:
                problems.append(f"{source_label} is not in the archive")
                continue
            actual: str = hashlib.sha256(found[path]).hexdigest()
            if actual != expected:
                problems.append(f"{source_label} has changed: expected {expected}, got {actual}")
            texts[Path(source.name, path.replace("/", "__"))] = found[path]
    if problems:
        raise SourceError("\n".join(problems))
    return texts


def source_statement(component: Component, dependency_note: str = "") -> str:
    """Say where the source code is, as the EPL and the MPL ask of anyone who ships binaries."""
    name: str = f"{component.name} {component.version}"
    text: str = f"{name} was built from the source code listed here. The source code is available\n"
    text += f"under the same licences: {', '.join(component.licenses)}."
    text += " Their texts are next to this file.\n"
    text += dependency_note
    source: Source
    for source in component.sources:
        text += f"\n{source.name} {source.ref}\n"
        text += f"  project: {source.repo}\n"
        text += f"  commit:  {source.commit}\n"
        text += f"  archive: {source.url}\n"
        text += f"  sha256:  {source.sha256}\n"
    return text


def write_notices(name: str, inputs: dict[str, VerifiedComponent], dest: Path) -> None:
    """Include the notices of every direct and transitive dependency."""
    inputs[name].write_notices(dest)
    part: str
    dependency: VerifiedComponent
    for part, dependency in inputs.items():
        if part != name:
            dependency.write_notices(dest / "contains" / part)
