"""Downloads the pinned jars of a Java component, stages them and collects their licences.

Plain `javac` has no lock file, so the source lock of the component pins every jar itself.
"""

import shutil
from dataclasses import dataclass, replace
from pathlib import Path

from ocs.internal.manifest import Component, Jar, Toolchain
from ocs.internal.sources.download import SourceError, fetch_url
from ocs.internal.sources.spdx import allows

MAVEN_CENTRAL: str = "https://repo1.maven.org/maven2"
# The address of one file in a repository, by the start of the repository's own address.
TEXT_URLS: dict[str, str] = {
    "https://github.com/": "https://raw.githubusercontent.com/{repo}/{commit}/{path}",
    "https://bitbucket.org/": "https://bitbucket.org/{repo}/raw/{commit}/{path}",
}


@dataclass(frozen=True)
class Java:
    jars: tuple[Jar, ...]
    archives: dict[str, Path]  # by file name
    texts: dict[Path, bytes]

    def prepare_dependencies(self, dest: Path) -> None:
        """Copy the checked jars, under the names that Maven Central gives them."""
        dest.mkdir(parents=True, exist_ok=True)
        name: str
        archive: Path
        for name, archive in self.archives.items():
            shutil.copyfile(archive, dest / name)

    def write_notices(self, dest: Path) -> str:
        """Write the notices of the jars that we ship, and return their lines for SOURCE."""
        shipped: list[Jar] = [jar for jar in self.jars if not jar.build_only]
        if not shipped:
            return ""
        path: Path
        text: bytes
        for path, text in self.texts.items():
            target: Path = dest / "jars" / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text)
        jar_list: str = "".join(
            f"{jar.group}:{jar.artifact} {jar.version} {jar.license}\n" for jar in shipped
        )
        (dest / "JARS").write_text(jar_list, encoding="utf-8")
        statement: str = "It also contains jars from Maven Central, listed in JARS. We ship them\n"
        statement += "unchanged. Their source code is in the source jars named here.\n"
        jar: Jar
        for jar in shipped:
            # Every build of a release has the same source code, under this classifier.
            source_jar: Jar = replace(jar, classifier="sources")
            statement += f"\n{jar.artifact} {jar.version}\n"
            statement += f"  licence: {jar.license}\n"
            statement += f"  project: {jar.repo}\n"
            statement += f"  commit:  {jar.commit}\n"
            if jar.reason:
                statement += f"  reason:  {jar.reason}\n"
            statement += f"  jar:     {jar_url(jar)}\n"
            statement += f"  sha256:  {jar.sha256}\n"
            statement += f"  sources: {jar_url(source_jar)}\n"
        return statement


def jar_url(jar: Jar) -> str:
    group: str = jar.group.replace(".", "/")
    return f"{MAVEN_CENTRAL}/{group}/{jar.artifact}/{jar.version}/{jar.file_name}"


def text_url(jar: Jar, path: str) -> str:
    host: str = next(host for host in TEXT_URLS if jar.repo.startswith(host))
    repo: str = jar.repo.removeprefix(host)
    return TEXT_URLS[host].format(repo=repo, commit=jar.commit, path=path)


def check_dependencies(component: Component, toolchain: Toolchain, cache: Path) -> Java:
    problems: list[str] = [
        f"{component.name}: jar {jar.file_name} has licence {jar.license}, which the allowlist in "
        "toolchains.toml does not permit"
        for jar in component.jars
        if not allows(jar.license, toolchain.allowed_licenses)
    ]
    if problems:
        raise SourceError("\n".join(problems))
    archives: dict[str, Path] = {}
    texts: dict[Path, bytes] = {}
    jar: Jar
    for jar in component.jars:
        archives[jar.file_name] = fetch_url(jar_url(jar), jar.sha256, cache)
        path: str
        sha256: str
        for path, sha256 in jar.license_files.items():
            text: bytes = fetch_url(text_url(jar, path), sha256, cache).read_bytes()
            if not jar.build_only:
                directory: str = jar.file_name.removesuffix(".jar")
                texts[Path(directory, path.replace("/", "__"))] = text
    return Java(component.jars, archives, texts)
